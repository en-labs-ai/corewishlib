"""Project generator: every variant renders, compiles, and wires the features it was asked for."""

import pytest

from corewishlib import __version__
from corewishlib.project_generator.cli import main
from corewishlib.project_generator.generator import generate_project
from corewishlib.project_generator.templates import COREWISHLIB_TEMPLATE_VERSION

VARIANTS = {
    "default": {},
    "minimal": dict(
        include_persistence=False, include_auth=False, include_redis=False, include_rabbitmq=False,
        include_minio=False, include_vectordb=False, include_consul=False, include_opensearch=False,
        include_tracing=False,
    ),
    "no_persistence": dict(include_persistence=False),
    "no_auth": dict(include_auth=False),
    "ai": dict(include_ai=True, include_docker=True, include_devcontainer=True),
    "minimal_ai": dict(include_persistence=False, include_auth=False, include_ai=True),
}


@pytest.mark.parametrize("variant", sorted(VARIANTS))
def test_generated_python_files_compile(tmp_path, variant):
    target = generate_project("demo-service", tmp_path, **VARIANTS[variant])

    python_files = list(target.rglob("*.py"))
    assert python_files
    for path in python_files:
        source = path.read_text(encoding="utf-8")
        compile(source, str(path), "exec")
        assert "__PACKAGE_NAME__" not in source and "__SERVICE_NAME__" not in source

    package = target / "src" / "demo_service"
    has_ai = VARIANTS[variant].get("include_ai", False)
    assert (package / "application" / "assistant" / "tools.py").exists() is has_ai
    assert (target / "tests" / "test_assistant.py").exists() is has_ai
    assert ("ENABLE_AI" in (target / ".env.example").read_text(encoding="utf-8")) is has_ai


def test_template_pins_the_current_library_version(tmp_path):
    assert COREWISHLIB_TEMPLATE_VERSION == __version__
    pyproject = (generate_project("svc", tmp_path, include_ai=True) / "pyproject.toml").read_text(encoding="utf-8")
    assert f">={__version__}" in pyproject
    assert "ai,ai-openai" in pyproject


def test_cli_creates_project_and_refuses_to_overwrite(tmp_path, capsys):
    assert main(["create", "cli_service", "--output", str(tmp_path), "--minimal", "--ai"]) == 0
    assert "Project created at" in capsys.readouterr().out
    assert (tmp_path / "cli_service" / "src" / "cli_service" / "api" / "routes" / "assistant" / "ask.py").exists()
    with pytest.raises(FileExistsError):
        main(["create", "cli_service", "--output", str(tmp_path)])
