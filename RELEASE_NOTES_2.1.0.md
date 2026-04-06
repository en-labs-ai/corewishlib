# corewishlib 2.1.0

Release date: 2026-04-06

## Overview

This release significantly expands `corewishlib` as a backend platform toolkit.

The biggest improvement is the project generator. It now supports:

- development-ready onion architecture scaffolding by default
- optional Docker and devcontainer generation
- subtractive `--no-*` feature flags
- grouped preset shortcuts for common service shapes

This release also improves packaging and delivery guidance by adding Azure DevOps pipeline support for validation and release publishing workflows.

## Highlights

### 1. Project generator became much more flexible

The `corewishlib-api` generator now supports multiple template styles without requiring users to manually remove code after generation.

New subtractive feature flags:

- `--no-auth`
- `--no-persistence`
- `--no-redis`
- `--no-rabbitmq`
- `--no-minio`
- `--no-vectordb`
- `--no-consul`
- `--no-opensearch`

These flags remove feature areas from the generated project instead of enabling them. The default template still remains full-featured.

### 2. Added generator presets for common project types

To make generation faster for common use cases, the CLI now supports grouped shortcuts:

- `--minimal`
  - lean scaffold
  - no auth
  - no persistence
  - no optional integrations

- `--api-only`
  - keeps auth and persistence
  - removes optional infrastructure integrations

- `--worker`
  - keeps persistence
  - keeps Redis and RabbitMQ
  - removes auth-facing and non-worker-oriented integrations

The generated project README now also states which template variant was used.

### 3. Improved template composition and generated output quality

The generator now adjusts multiple parts of the scaffold consistently based on the selected feature set:

- generated files
- `pyproject.toml` dependency selection
- `.env.example`
- settings model
- service container wiring
- route modules
- generated project README
- Dockerfile content

When persistence is disabled, the scaffold now switches to in-memory repositories instead of simply removing database files and leaving a broken template behind.

When auth is disabled, auth routes, user entities, repositories, DTOs, and authorization helpers are removed cleanly.

### 4. Better backend template ergonomics

The generated backend template remains focused on real service development and now supports more combinations cleanly:

- full development-ready API by default
- auth + persistence
- persistence without auth
- auth without persistence using in-memory stores
- fully minimal API skeleton

This makes the generator useful both for production-style services and for smaller internal tools or starter APIs.

### 5. Azure DevOps pipeline support

Added Azure DevOps pipeline configuration and documentation for teams publishing the library outside GitHub Releases.

New repository additions include:

- Azure CI pipeline YAML
- Azure release pipeline YAML
- Azure DevOps setup/publishing guide

The Azure guidance covers:

- validation pipeline setup
- release pipeline setup
- Azure Artifacts publishing flow
- `pip` installation from Azure Artifacts feeds
- self-hosted agent considerations

## Detailed Changes

### CLI and generator

- Extended `corewishlib.project_generator.cli` with subtractive feature flags
- Added grouped scaffold presets
- Added feature resolution logic so presets map to actual generator flags
- Added template variant propagation so generated projects know which preset they came from

### Generator templates

- Refactored template rendering to support feature-aware output
- Added dynamic README rendering for generated projects
- Added feature-aware `pyproject.toml` dependency generation
- Added feature-aware `.env.example` generation
- Added feature-aware settings generation
- Added feature-aware service container generation
- Added in-memory repository generation for non-persistent templates
- Added integration-aware file removal for Redis, RabbitMQ, MinIO, vector DB, Consul, and OpenSearch

### Documentation

- Updated root README with:
  - new generator CLI options
  - preset usage examples
  - explanation that flags are subtractive by default

### Delivery and CI/CD

- Added Azure DevOps YAML files for CI and release
- Added Azure DevOps publishing guide
- Improved pipeline guidance for self-hosted agent usage

## Compatibility Notes

- Existing default generator behavior remains intact
- New CLI options are additive from the library perspective and do not break old `corewishlib-api create <name>` usage
- Presets are convenience shortcuts and do not replace explicit `--no-*` flags

## Suggested tag body

```md
`corewishlib` 2.1.0 expands the project generator into a much more flexible backend scaffolding tool.

Highlights:
- new subtractive generator flags such as `--no-auth`, `--no-persistence`, and `--no-redis`
- new presets: `--minimal`, `--api-only`, and `--worker`
- cleaner template generation with in-memory fallback paths when persistence is disabled
- generated project README now shows the selected template variant
- added Azure DevOps CI/release pipeline support and publishing guide

This release keeps the default scaffold fully featured while making it much easier to generate smaller or more specialized backend service templates.
```
