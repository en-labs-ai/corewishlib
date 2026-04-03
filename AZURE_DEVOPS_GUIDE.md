# Azure DevOps CI/CD For `corewishlib`

This repository already contains GitHub Actions workflows in `.github/workflows`.

This guide explains how to run the same package flow in Azure DevOps and publish the library to an Azure Artifacts Python feed so it can be installed with `pip`.

## Files Added

- `azure-pipelines-ci.yml`
- `azure-pipelines-release.yml`

## What Each Pipeline Does

### `azure-pipelines-ci.yml`

Runs on pushes and pull requests to `main` or `master`.

It will:

- build the package
- install the generated wheel
- verify key imports
- publish the `dist/` folder as a pipeline artifact
- use the Python already installed on your self-hosted agent

### `azure-pipelines-release.yml`

Runs on tags matching `v*`.

It will:

- build the package
- smoke test the wheel
- authenticate to Azure Artifacts
- upload the package to your Azure Artifacts Python feed
- publish the built `dist/` folder as a pipeline artifact
- use the Python already installed on your self-hosted agent

## Self-Hosted Agent Requirement

Your current pipelines use a self-hosted pool, so Azure DevOps will not download Python versions automatically unless your agent is configured for that.

Because of that, the YAML files are set up to use `python` from the agent `PATH` instead of `UsePythonVersion@0`.

Your self-hosted agent machine must have:

- Python 3.9 or newer installed
- `python` available on `PATH`
- `pip` available

You can verify this directly on the agent machine:

```bash
python --version
python -m pip --version
```

If the agent only has Python 3.6 or 3.7, install Python 3.11 and restart the Azure Pipelines agent service.

## Azure DevOps Setup

### 1. Create a Python feed in Azure Artifacts

In Azure DevOps:

1. Open your project
2. Go to `Artifacts`
3. Create a new feed
4. Copy the feed name

Then update `azure-pipelines-release.yml`:

```yaml
variables:
  azureFeed: 'YOUR_FEED_NAME'
```

Replace `YOUR_FEED_NAME` with your actual feed name.

If your feed is in another project, use the full feed path format supported by Azure DevOps, for example:

```yaml
artifactFeed: 'ProjectName/FeedName'
```

## Creating Pipelines In Azure DevOps

Create two pipelines:

### CI pipeline

- source file: `azure-pipelines-ci.yml`

### Release pipeline

- source file: `azure-pipelines-release.yml`

## Versioning

Your package version is currently taken from `pyproject.toml`.

Before publishing a new version:

1. Update `version` in `pyproject.toml`
2. Update `__version__` in `corewishlib/__init__.py`
3. Commit the change
4. Create and push a git tag like `v2.0.0`

Example:

```bash
git tag v2.0.0
git push origin v2.0.0
```

That tag will trigger `azure-pipelines-release.yml`.

## Installing From Azure Artifacts With `pip`

Consumers can install from your Azure Artifacts feed after authenticating.

### Option 1. Use `pip.ini` on Windows

Create or update:

```text
%APPDATA%\pip\pip.ini
```

Example:

```ini
[global]
index-url = https://pkgs.dev.azure.com/<ORG>/<PROJECT>/_packaging/<FEED>/pypi/simple/
extra-index-url = https://pypi.org/simple
```

Then install:

```bash
pip install corewishlib
pip install "corewishlib[fastapi]"
pip install "corewishlib[all]"
```

### Option 2. Use `artifacts-keyring`

This is often the easiest approach for developer machines:

```bash
pip install keyring artifacts-keyring
pip install corewishlib --index-url https://pkgs.dev.azure.com/<ORG>/<PROJECT>/_packaging/<FEED>/pypi/simple/
```

### Option 3. Use a PAT in CI or server environments

If you install from the feed in another pipeline or server:

```bash
pip install corewishlib --index-url https://<USERNAME>:<PAT>@pkgs.dev.azure.com/<ORG>/<PROJECT>/_packaging/<FEED>/pypi/simple/
```

Use a dedicated PAT with packaging read permissions only.

## Recommended Pattern

- Use `azure-pipelines-ci.yml` for validation on branch changes
- Use `azure-pipelines-release.yml` only for version tags
- Publish only tagged versions to Azure Artifacts
- Keep `extra-index-url = https://pypi.org/simple` so public dependencies still resolve normally
- On self-hosted agents, prefer one known-good Python version such as `3.11` unless you intentionally manage multiple installed versions yourself

## Notes

- Azure Artifacts Python packages are private unless your organization/feed access allows broader use.
- `pip install corewishlib` will only work after the client is configured to authenticate to your feed.
- The publish pipeline uses Azure DevOps built-in `TwineAuthenticate@1`, so you do not need to store PyPI-style credentials manually for Azure Artifacts publishing.
