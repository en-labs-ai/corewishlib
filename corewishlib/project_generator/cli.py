"""CLI entry point for the corewishlib project generator."""

import argparse
import os
from pathlib import Path

from corewishlib.project_generator.generator import generate_project


PRESET_OVERRIDES = {
    "minimal": {
        "include_persistence": False,
        "include_auth": False,
        "include_redis": False,
        "include_rabbitmq": False,
        "include_minio": False,
        "include_vectordb": False,
        "include_consul": False,
        "include_opensearch": False,
        "include_tracing": False,
    },
    "api-only": {
        "include_redis": False,
        "include_rabbitmq": False,
        "include_minio": False,
        "include_vectordb": False,
        "include_consul": False,
        "include_opensearch": False,
    },
    "worker": {
        "include_auth": False,
        "include_minio": False,
        "include_vectordb": False,
        "include_consul": False,
        "include_opensearch": False,
    },
}


def _resolve_feature_flags(args) -> dict:
    resolved = {
        "include_persistence": not args.no_persistence,
        "include_auth": not args.no_auth,
        "include_redis": not args.no_redis,
        "include_rabbitmq": not args.no_rabbitmq,
        "include_minio": not args.no_minio,
        "include_vectordb": not args.no_vectordb,
        "include_consul": not args.no_consul,
        "include_opensearch": not args.no_opensearch,
        "include_tracing": not args.no_tracing,
        # Opt-in (needs an LLM provider), so presets never switch it off.
        "include_ai": args.ai,
    }
    if args.preset:
        resolved.update(PRESET_OVERRIDES[args.preset])
    return resolved


def _resolve_template_variant(args) -> str:
    if args.preset:
        return args.preset
    if any([
        args.no_persistence,
        args.no_auth,
        args.no_redis,
        args.no_rabbitmq,
        args.no_minio,
        args.no_vectordb,
        args.no_consul,
        args.no_opensearch,
        args.no_tracing,
        args.ai,
    ]):
        return "custom"
    return "default"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="corewishlib-api",
        description="Generate a clean onion-architecture FastAPI microservice template.",
        epilog=(
            "Examples:\n"
            "  corewishlib-api create my_service\n"
            "  corewishlib-api create my_service --docker --devcontainer\n"
            "  corewishlib-api create my_service --minimal\n"
            "  corewishlib-api create my_service --api-only\n"
            "  corewishlib-api create my_service --worker\n"
            "  corewishlib-api create my_service --no-auth --no-persistence --no-redis\n"
            "\n"
            "By default the generator includes all supported features. "
            "Use presets for shortcuts or --no-* flags to remove features selectively."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"corewishlib-api {_corewishlib_version()}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser(
        "create",
        help="Create a new API project template.",
        description=(
            "Create a development-ready FastAPI service scaffold.\n\n"
            "Default behavior includes auth, persistence, migrations, seeding, and optional integrations.\n"
            "Use a preset for a quick starting shape, or remove pieces explicitly with --no-* flags."
        ),
        epilog=(
            "Examples:\n"
            "  corewishlib-api create my_service\n"
            "  corewishlib-api create my_service --docker --devcontainer\n"
            "  corewishlib-api create my_service --minimal\n"
            "  corewishlib-api create my_service --api-only --output ./services\n"
            "  corewishlib-api create my_service --worker --force\n"
            "  corewishlib-api create my_service --no-auth --no-vectordb --no-minio\n"
            "  corewishlib-api create my_service --api-only --ai\n"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    create_parser.add_argument("project_name", help="Project directory and service name.")
    create_parser.add_argument(
        "--output",
        default=".",
        help="Parent directory where the project folder will be created.",
    )
    create_parser.add_argument(
        "--force",
        action="store_true",
        help="Allow generation into an existing empty directory.",
    )
    create_parser.add_argument(
        "--docker",
        action="store_true",
        help="Include Dockerfile, docker-compose, and dockerignore scaffolding.",
    )
    create_parser.add_argument(
        "--devcontainer",
        action="store_true",
        help="Include VS Code devcontainer scaffolding.",
    )
    create_parser.add_argument(
        "--ai",
        action="store_true",
        help=(
            "Include an AI assistant endpoint: a tool-calling agent (corewishlib.ai) "
            "for Claude or any OpenAI-compatible model."
        ),
    )
    preset_group = create_parser.add_mutually_exclusive_group()
    preset_group.add_argument(
        "--minimal",
        dest="preset",
        action="store_const",
        const="minimal",
        help="Generate the leanest scaffold with no auth, persistence, or optional integrations.",
    )
    preset_group.add_argument(
        "--api-only",
        dest="preset",
        action="store_const",
        const="api-only",
        help="Generate a clean web API scaffold with auth and persistence but without optional integrations.",
    )
    preset_group.add_argument(
        "--worker",
        dest="preset",
        action="store_const",
        const="worker",
        help="Generate an internal-service style scaffold with persistence, Redis, and RabbitMQ but no public auth-focused extras.",
    )
    create_parser.add_argument(
        "--no-persistence",
        action="store_true",
        help="Generate the template without database, migrations, and seeding scaffolding.",
    )
    create_parser.add_argument(
        "--no-auth",
        action="store_true",
        help="Generate the template without user/auth endpoints and authorization helpers.",
    )
    create_parser.add_argument(
        "--no-redis",
        action="store_true",
        help="Generate the template without Redis integration bootstrap.",
    )
    create_parser.add_argument(
        "--no-rabbitmq",
        action="store_true",
        help="Generate the template without RabbitMQ integration bootstrap.",
    )
    create_parser.add_argument(
        "--no-minio",
        action="store_true",
        help="Generate the template without MinIO integration bootstrap.",
    )
    create_parser.add_argument(
        "--no-vectordb",
        action="store_true",
        help="Generate the template without vector database integration bootstrap.",
    )
    create_parser.add_argument(
        "--no-consul",
        action="store_true",
        help="Generate the template without Consul integration bootstrap.",
    )
    create_parser.add_argument(
        "--no-opensearch",
        action="store_true",
        help="Generate the template without OpenSearch logging integration.",
    )
    create_parser.add_argument(
        "--no-tracing",
        action="store_true",
        help="Generate the template without OpenTelemetry distributed tracing bootstrap.",
    )
    return parser


def _corewishlib_version() -> str:
    from corewishlib import __version__

    return __version__


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "create":
        feature_flags = _resolve_feature_flags(args)
        target = generate_project(
            project_name=args.project_name,
            output_dir=Path(args.output),
            force=args.force,
            template_variant=_resolve_template_variant(args),
            include_docker=args.docker,
            include_devcontainer=args.devcontainer,
            **feature_flags,
        )
        copy_cmd = "copy" if os.name == "nt" else "cp"
        print(f"Project created at: {target}")
        print("Next steps:")
        print(f"  cd {target}")
        print(f"  {copy_cmd} .env.example .env")
        print("  python -m pip install -e .[dev]")
        if feature_flags["include_persistence"]:
            print("  python scripts/manage_db.py upgrade")
            print("  python scripts/manage_db.py seed")
        print("  uvicorn main:app --reload")
        print("Then open http://127.0.0.1:8000/docs — and run `pytest` to check the scaffold.")
        return 0

    parser.error(f"Unsupported command: {args.command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
