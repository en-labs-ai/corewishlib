"""CLI entry point for the corewishlib project generator."""

import argparse
from pathlib import Path

from corewishlib.project_generator.generator import generate_project


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="corewishlib-api",
        description="Generate a clean onion-architecture FastAPI microservice template.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser(
        "create",
        help="Create a new API project template.",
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
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "create":
        target = generate_project(
            project_name=args.project_name,
            output_dir=Path(args.output),
            force=args.force,
            include_docker=args.docker,
            include_devcontainer=args.devcontainer,
        )
        print(f"Project created at: {target}")
        print("Next steps:")
        print(f"  cd {target}")
        print("  copy .env.example .env")
        print("  pip install -e .")
        print("  uvicorn main:app --reload")
        return 0

    parser.error(f"Unsupported command: {args.command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
