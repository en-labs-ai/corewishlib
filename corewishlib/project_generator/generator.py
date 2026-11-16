"""Project generation logic for scaffolding backend service templates."""

import re
from pathlib import Path

from corewishlib.helpers import ensure_directory
from corewishlib.project_generator.templates import get_templates


def _to_package_name(project_name: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", project_name.strip().lower()).strip("_")
    if not normalized:
        raise ValueError("project_name must contain at least one alphanumeric character")
    if normalized[0].isdigit():
        normalized = f"app_{normalized}"
    return normalized


def _render_template(content: str, project_name: str, package_name: str, template_variant: str) -> str:
    return (
        content.replace("__PROJECT_NAME__", project_name)
        .replace("__PACKAGE_NAME__", package_name)
        .replace("__SERVICE_NAME__", project_name.replace("_", " ").replace("-", " ").title())
        .replace("__TEMPLATE_VARIANT__", template_variant)
    )


def generate_project(
    project_name: str,
    output_dir: Path,
    force: bool = False,
    template_variant: str = "default",
    include_docker: bool = False,
    include_devcontainer: bool = False,
    include_persistence: bool = True,
    include_auth: bool = True,
    include_redis: bool = True,
    include_rabbitmq: bool = True,
    include_minio: bool = True,
    include_vectordb: bool = True,
    include_consul: bool = True,
    include_opensearch: bool = True,
    include_tracing: bool = True,
    include_ai: bool = False,
) -> Path:
    package_name = _to_package_name(project_name)
    output_dir = Path(output_dir).expanduser().resolve()
    target_dir = output_dir / project_name

    if target_dir.exists():
        if not force:
            raise FileExistsError(
                f"Target directory already exists: {target_dir}. "
                "Use --force only for an existing empty directory."
            )
        if any(target_dir.iterdir()):
            raise FileExistsError(
                f"Target directory is not empty: {target_dir}"
            )
    else:
        ensure_directory(str(target_dir))

    for relative_path, template_content in get_templates(
        include_docker=include_docker,
        include_devcontainer=include_devcontainer,
        include_persistence=include_persistence,
        include_auth=include_auth,
        include_redis=include_redis,
        include_rabbitmq=include_rabbitmq,
        include_minio=include_minio,
        include_vectordb=include_vectordb,
        include_consul=include_consul,
        include_opensearch=include_opensearch,
        include_tracing=include_tracing,
        include_ai=include_ai,
    ).items():
        rendered_content = _render_template(template_content, project_name, package_name, template_variant)
        destination = target_dir / _render_template(relative_path, project_name, package_name, template_variant)
        ensure_directory(str(destination.parent))
        destination.write_text(rendered_content, encoding="utf-8")

    return target_dir
