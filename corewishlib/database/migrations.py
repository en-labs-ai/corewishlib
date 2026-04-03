"""
Helpers for Alembic-based database migrations.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class MigrationConfig:
    config_path: str = "alembic.ini"
    script_location: str = "alembic"
    db_url: Optional[str] = None


def create_alembic_config(config: MigrationConfig):
    try:
        from alembic.config import Config
    except ImportError as exc:
        raise ImportError(
            "alembic is not installed. Install with: pip install corewishlib[migrations]"
        ) from exc

    alembic_config = Config(config.config_path)
    alembic_config.set_main_option("script_location", config.script_location)
    if config.db_url:
        alembic_config.set_main_option("sqlalchemy.url", config.db_url)
    return alembic_config


def upgrade_database(config: MigrationConfig, revision: str = "head") -> None:
    from alembic import command

    command.upgrade(create_alembic_config(config), revision)


def downgrade_database(config: MigrationConfig, revision: str = "-1") -> None:
    from alembic import command

    command.downgrade(create_alembic_config(config), revision)


def create_migration(
    config: MigrationConfig,
    message: str,
    autogenerate: bool = True,
) -> None:
    from alembic import command

    command.revision(
        create_alembic_config(config),
        message=message,
        autogenerate=autogenerate,
    )
