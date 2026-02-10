# Automated Publishing with GitHub Actions

Your package is configured for **fully automated publishing** using GitHub Actions.

---

## How It Works

| Workflow | Trigger | What It Does |
|----------|---------|--------------|
| `release.yml` | Push tag `v*.*.*` | Builds package, creates GitHub Release with downloads |
| `publish.yml` | Push to main, PRs | Runs CI tests on Python 3.9-3.12 |

---

## Publishing a New Version

### Step 1: Update Version

Edit `pyproject.toml`:
```toml
version = "1.0.1"  # Update this
```

### Step 2: Commit, Tag, and Push

```powershell
# Commit your changes
git add .
git commit -m "Release v1.0.1: description of changes"

# Create a version tag
git tag v1.0.1

# Push everything
git push origin main
git push origin v1.0.1
```

### Step 3: Done!

GitHub Actions automatically:
1. Builds the package (wheel + source)
2. Tests all imports work
3. Creates a GitHub Release
4. Attaches the package files for download

Check progress at: **Repository > Actions tab**

---

## Installing the Package

### Method 1: From Git Repository (Recommended)

```bash
# Latest version
pip install git+https://github.com/ErdalNayir/python_api_helper.git

# Specific version
pip install git+https://github.com/ErdalNayir/python_api_helper.git@v1.0.0
```

### Method 2: From GitHub Release

```bash
pip install https://github.com/ErdalNayir/python_api_helper/releases/download/v1.0.0/corewishlib-1.0.0-py3-none-any.whl
```

### Method 3: With Optional Dependencies

```bash
# FastAPI support
pip install "corewishlib[fastapi] @ git+https://github.com/ErdalNayir/python_api_helper.git@v1.0.0"

# All dependencies
pip install "corewishlib[all] @ git+https://github.com/ErdalNayir/python_api_helper.git@v1.0.0"
```

### Method 4: In requirements.txt

```txt
corewishlib @ git+https://github.com/ErdalNayir/python_api_helper.git@v1.0.0
```

### Method 5: For Private Repositories

```bash
pip install git+https://YOUR_GITHUB_TOKEN@github.com/ErdalNayir/python_api_helper.git@v1.0.0
```

---

## Quick Commands

```powershell
# Release new version
git add .
git commit -m "Release v1.0.1"
git tag v1.0.1
git push origin main
git push origin v1.0.1

# Install package
pip install git+https://github.com/ErdalNayir/python_api_helper.git@v1.0.0
```

---

## Version Tag Format

Use semantic versioning:
- `v1.0.0` - Initial release
- `v1.0.1` - Bug fixes
- `v1.1.0` - New features (backward compatible)
- `v2.0.0` - Breaking changes

**Important:** Tags must match pattern `v*.*.*` (e.g., `v1.0.0`, `v2.1.3`)

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Workflow not running | Make sure you pushed the tag: `git push origin v1.0.0` |
| Build warnings about license | Already fixed in pyproject.toml |
| Permission errors | GITHUB_TOKEN is automatic, no setup needed |
| Package not found | Check Releases page on GitHub |

---

## Manual Trigger

You can manually run the release workflow:
1. Go to repository on GitHub
2. Click **Actions** tab
3. Select **"Build and Release"**
4. Click **"Run workflow"**
