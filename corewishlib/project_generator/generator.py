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


def _render_template(content: str, project_name: str, package_name: str) -> str:
    return (
        content.replace("__PROJECT_NAME__", project_name)
        .replace("__PACKAGE_NAME__", package_name)
        .replace("__SERVICE_NAME__", project_name.replace("_", " ").replace("-", " ").title())
    )


def generate_project(
    project_name: str,
    output_dir: Path,
    force: bool = False,
    include_docker: bool = False,
    include_devcontainer: bool = False,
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
    ).items():
        rendered_content = _render_template(template_content, project_name, package_name)
        destination = target_dir / _render_template(relative_path, project_name, package_name)
        ensure_directory(str(destination.parent))
        destination.write_text(rendered_content, encoding="utf-8")

    return target_dir
