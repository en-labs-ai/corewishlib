"""Vector DB services (with a fake SDK — no server needed) and the Helm chart generator."""

import shutil
import subprocess
import threading

import pytest

from corewishlib.storage.vectordb_service import (
    MilvusVectorDBConfig,
    MilvusVectorDBService,
    VectorDBService,
    _normalize_query_vector,
    _normalize_vectors,
)


# ---------------------------------------------------------------------------
# Vector DB
# ---------------------------------------------------------------------------

class _FakeHit:
    def __init__(self, hit_id, score, entity):
        self.id, self.score, self.entity = hit_id, score, entity


class _FakeCollection:
    """Records calls and the thread they ran on."""

    def __init__(self):
        self.rows = []
        self.flushes = 0
        self.threads = set()
        self.fail_search = False

    def insert(self, data):
        self.threads.add(threading.get_ident())
        self.rows.extend(zip(*data))

    def flush(self):
        self.flushes += 1

    def search(self, **kwargs):
        self.threads.add(threading.get_ident())
        if self.fail_search:
            raise ConnectionError("milvus is down")
        return [[_FakeHit(7, 0.93, {"title": "hello"})][: kwargs["limit"]]]

    def delete(self, expr):
        self.rows.clear()

    def query(self, **kwargs):
        return [{"id": 1, "title": "hello"}]

    @property
    def num_entities(self):
        return len(self.rows)


class _FakeConnections:
    def __init__(self):
        self.disconnected = []

    def has_connection(self, alias):
        return True

    def disconnect(self, alias):
        self.disconnected.append(alias)


@pytest.fixture
def milvus(monkeypatch):
    """A MilvusVectorDBService wired to fakes instead of pymilvus."""
    collection, connections = _FakeCollection(), _FakeConnections()
    monkeypatch.setattr(MilvusVectorDBService, "_import_milvus", lambda self: {"connections": connections})
    monkeypatch.setattr(MilvusVectorDBService, "_connect", lambda self: None)
    monkeypatch.setattr(
        MilvusVectorDBService, "_create_collection", lambda self: setattr(self, "collection", collection),
    )

    def build(**overrides):
        config = MilvusVectorDBConfig(
            alias="tenant-a", dimension=2, extra_fields=[{"name": "title", "dtype": "VARCHAR"}], **overrides,
        )
        return VectorDBService(config), collection, connections

    return build


def test_vector_normalization_accepts_lists_tuples_and_numpy():
    assert _normalize_vectors([1, 2]) == [[1.0, 2.0]]
    assert _normalize_vectors([(1, 2), (3, 4)]) == [[1.0, 2.0], [3.0, 4.0]]
    assert _normalize_vectors([]) == []
    assert _normalize_query_vector([[1, 2]]) == [1.0, 2.0]
    with pytest.raises(ValueError):
        _normalize_query_vector([[1, 2], [3, 4]])

    np = pytest.importorskip("numpy")
    assert _normalize_vectors(np.array([1, 2])) == [[1.0, 2.0]]
    assert _normalize_vectors([np.array([1, 2]), np.array([3, 4])]) == [[1.0, 2.0], [3.0, 4.0]]   # list of rows
    assert _normalize_query_vector(np.array([[1, 2]])) == [1.0, 2.0]


async def test_milvus_calls_run_off_the_event_loop_thread(milvus):
    service, collection, connections = milvus()

    assert await service.insert([[0.1, 0.2], [0.3, 0.4]], extra_data={"title": ["a", "b"]}) is True
    matches = await service.search([0.1, 0.2], limit=1)

    assert matches == [{"id": 7, "score": 0.93, "title": "hello"}]
    assert await service.count() == 2 and collection.flushes == 1
    assert threading.get_ident() not in collection.threads        # blocking SDK calls never ran on the loop
    assert (await service.health_check())["status"] == "healthy"
    assert await service.query("id > 0") == [{"id": 1, "title": "hello"}]
    assert await service.delete_by_expr("id > 0") is True and await service.count() == 0

    async with service:
        pass
    assert connections.disconnected == ["tenant-a"]


async def test_milvus_error_policy_and_flush_option(milvus):
    service, collection, _ = milvus(flush_on_insert=False)
    await service.insert([[0.1, 0.2]], extra_data={"title": ["a"]})
    assert collection.flushes == 0

    collection.fail_search = True
    assert await service.search([0.1, 0.2]) == []                                  # default: logged, empty result
    assert await service.insert([[0.1, 0.2]], extra_data={"title": []}) is False   # length mismatch

    strict, strict_collection, _ = milvus(raise_on_error=True)
    strict_collection.fail_search = True
    with pytest.raises(ConnectionError):
        await strict.search([0.1, 0.2])
    with pytest.raises(ValueError):
        await strict.insert([[0.1, 0.2]], extra_data={"title": []})


def test_facade_attribute_lookup_does_not_recurse_when_init_failed():
    broken = VectorDBService.__new__(VectorDBService)      # as if __init__ raised before _backend was set
    assert not hasattr(broken, "insert_many")              # AttributeError, not RecursionError


# ---------------------------------------------------------------------------
# Helm chart
# ---------------------------------------------------------------------------

def _service_config():
    from corewishlib.kubernetes import IngressConfig, ServiceConfig

    return ServiceConfig(
        name="orders-api", image="repo/orders", tag="2.3.1", port=9000,
        env={"LOG_LEVEL": "INFO"}, secret_env=["DATABASE_URL"],
        ingress=IngressConfig(enabled=True, host="api.example.com", tls_enabled=True, tls_secret_name="orders-tls"),
        labels={"team": "payments"},
    )


def test_helm_chart_files_and_values(tmp_path):
    yaml = pytest.importorskip("yaml")
    from corewishlib.kubernetes import HelmChartGenerator

    chart = HelmChartGenerator(_service_config()).generate(str(tmp_path), chart_version="1.2.0")

    assert sorted(p.name for p in (chart / "templates").iterdir()) == [
        "_helpers.tpl", "deployment.yaml", "hpa.yaml", "ingress.yaml", "service.yaml",
    ]
    meta = yaml.safe_load((chart / "Chart.yaml").read_text(encoding="utf-8"))
    assert meta["version"] == "1.2.0" and meta["appVersion"] == "2.3.1"
    values = yaml.safe_load((chart / "values.yaml").read_text(encoding="utf-8"))
    assert values["image"] == {"repository": "repo/orders", "tag": "2.3.1", "pullPolicy": "Always"}
    assert values["env"] == {"LOG_LEVEL": "INFO"} and values["secretEnv"] == ["DATABASE_URL"]
    assert values["ingress"]["host"] == "api.example.com" and values["extraLabels"] == {"team": "payments"}
    # Templates read from values instead of hard-coding the configuration.
    deployment = (chart / "templates" / "deployment.yaml").read_text(encoding="utf-8")
    assert ".Values.image.repository" in deployment and "repo/orders" not in deployment


@pytest.mark.skipif(shutil.which("helm") is None, reason="helm CLI not installed")
def test_helm_chart_lints_and_renders_with_overrides(tmp_path):
    yaml = pytest.importorskip("yaml")
    from corewishlib.kubernetes import HelmChartGenerator, ManifestGenerator

    config = _service_config()
    chart = HelmChartGenerator(config).generate(str(tmp_path))

    lint = subprocess.run(["helm", "lint", "--strict", str(chart)], capture_output=True, text=True)
    assert lint.returncode == 0, lint.stdout + lint.stderr

    def render(*args):
        out = subprocess.run(
            ["helm", "template", "rel", str(chart), "--namespace", "prod", *args],
            capture_output=True, text=True, check=True,
        )
        return {doc["kind"]: doc for doc in yaml.safe_load_all(out.stdout) if doc}

    docs = render()
    expected = ManifestGenerator(config).deployment()
    container = docs["Deployment"]["spec"]["template"]["spec"]["containers"][0]
    assert container["image"] == "repo/orders:2.3.1"
    assert container["env"] == expected["spec"]["template"]["spec"]["containers"][0]["env"]
    assert docs["Deployment"]["spec"]["selector"] == expected["spec"]["selector"]
    assert docs["Deployment"]["metadata"]["namespace"] == "prod"
    assert docs["Ingress"]["spec"]["tls"][0]["secretName"] == "orders-tls"
    assert "replicas" not in docs["Deployment"]["spec"]            # the HPA owns the replica count

    upgraded = render("--set", "image.tag=3.0.0", "--set", "autoscaling.enabled=false", "--set", "ingress.enabled=false")
    assert upgraded["Deployment"]["spec"]["template"]["spec"]["containers"][0]["image"] == "repo/orders:3.0.0"
    assert upgraded["Deployment"]["spec"]["selector"] == docs["Deployment"]["spec"]["selector"]   # stable across tags
    assert upgraded["Deployment"]["spec"]["replicas"] == 2
    assert "Ingress" not in upgraded and "HorizontalPodAutoscaler" not in upgraded
