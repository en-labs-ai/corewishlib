# Publishing to GitHub Packages

This guide explains how to publish `corewishlib` to GitHub Packages (private) and install it via pip.

---

## 📦 Prerequisites

1. **GitHub Account** with a repository for this project
2. **Personal Access Token (PAT)** with `write:packages` and `read:packages` permissions
3. **Python 3.9+** and `pip` installed
4. **Build tools**: `pip install build twine`

---

## 🔑 Step 1: Create GitHub Personal Access Token

1. Go to GitHub → **Settings** → **Developer settings** → **Personal access tokens** → **Tokens (classic)**
2. Click **Generate new token (classic)**
3. Give it a descriptive name (e.g., "corewishlib-packages")
4. Select scopes:
   - ✅ `write:packages` (upload packages)
   - ✅ `read:packages` (download packages)
   - ✅ `repo` (if repository is private)
5. Click **Generate token**
6. **Copy the token** (you won't see it again!)

---

## 📝 Step 2: Update `pyproject.toml`

Add your GitHub repository URL to the project configuration:

```toml
[project.urls]
Homepage = "https://github.com/YOUR_USERNAME/corewishlib"
Repository = "https://github.com/YOUR_USERNAME/corewishlib"
```

**Replace `YOUR_USERNAME` with your actual GitHub username.**

---

## 🏗️ Step 3: Build the Package

From your project root directory:

```bash
# Install build tools if not already installed
pip install --upgrade build twine

# Clean previous builds (optional)
rm -rf dist/ build/ *.egg-info

# Build the package
python -m build
```

This creates two files in `dist/`:
- `corewishlib-1.0.0.tar.gz` (source distribution)
- `corewishlib-1.0.0-py3-none-any.whl` (wheel distribution)

---

## 🚀 Step 4: Publish to GitHub Packages

### Option A: Using `twine` (Recommended)

```bash
# Set your GitHub credentials
export GITHUB_USERNAME="your-github-username"
export GITHUB_TOKEN="ghp_yourPersonalAccessToken"

# Upload to GitHub Packages
python -m twine upload \
  --repository-url https://upload.pypi.org/legacy/ \
  --username __token__ \
  --password $GITHUB_TOKEN \
  dist/*
```

**For GitHub Packages specifically:**

```bash
python -m twine upload \
  --repository-url https://maven.pkg.github.com/YOUR_USERNAME/corewishlib \
  --username YOUR_USERNAME \
  --password ghp_yourPersonalAccessToken \
  dist/*
```

### Option B: Using GitHub Actions (Automated)

Create `.github/workflows/publish.yml`:

```yaml
name: Publish to GitHub Packages

on:
  release:
    types: [created]
  workflow_dispatch:

jobs:
  publish:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install build twine
      
      - name: Build package
        run: python -m build
      
      - name: Publish to GitHub Packages
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.GITHUB_TOKEN }}
        run: |
          python -m twine upload \
            --repository-url https://upload.pypi.org/legacy/ \
            dist/*
```

**To trigger:** Create a new release on GitHub or manually trigger the workflow.

---

## 📥 Step 5: Install from GitHub Packages

### Method 1: Install with pip + GitHub Token

```bash
pip install corewishlib \
  --index-url https://__token__:ghp_yourPersonalAccessToken@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

### Method 2: Configure pip (Recommended for Teams)

Create or edit `~/.pip/pip.conf` (Linux/Mac) or `%APPDATA%\pip\pip.ini` (Windows):

```ini
[global]
extra-index-url = https://__token__:ghp_yourPersonalAccessToken@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

Then install normally:

```bash
pip install corewishlib
```

### Method 3: Install from requirements.txt

```txt
# requirements.txt
--extra-index-url https://__token__:ghp_yourPersonalAccessToken@pypi.pkg.github.com/YOUR_USERNAME/simple/
corewishlib==1.0.0
```

```bash
pip install -r requirements.txt
```

### Method 4: Install from GitHub Repository Directly

If you prefer to install directly from the GitHub repo (without using GitHub Packages):

```bash
# Install from main branch
pip install git+https://ghp_yourToken@github.com/YOUR_USERNAME/corewishlib.git

# Install specific version/tag
pip install git+https://ghp_yourToken@github.com/YOUR_USERNAME/corewishlib.git@v1.0.0

# Install specific branch
pip install git+https://ghp_yourToken@github.com/YOUR_USERNAME/corewishlib.git@development
```

**For private repos in requirements.txt:**

```txt
corewishlib @ git+https://ghp_yourToken@github.com/YOUR_USERNAME/corewishlib.git@v1.0.0
```

---

## 🔒 Step 6: Secure Token Management

### For Development

Store token in environment variable:

```bash
# Linux/Mac (~/.bashrc or ~/.zshrc)
export GITHUB_TOKEN="ghp_yourPersonalAccessToken"
export GITHUB_USERNAME="your-username"

# Windows (PowerShell)
$env:GITHUB_TOKEN="ghp_yourPersonalAccessToken"
$env:GITHUB_USERNAME="your-username"
```

### For CI/CD (GitHub Actions)

Tokens are automatically available as `${{ secrets.GITHUB_TOKEN }}` in GitHub Actions.

### For Docker

```dockerfile
# Use build args
ARG GITHUB_TOKEN
RUN pip install corewishlib \
    --index-url https://__token__:${GITHUB_TOKEN}@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

Build with:

```bash
docker build --build-arg GITHUB_TOKEN=ghp_yourToken -t myapp .
```

---

## 🔄 Publishing Updates

When you make changes and want to publish a new version:

1. **Update version** in `pyproject.toml`:
   ```toml
   version = "1.0.1"
   ```

2. **Rebuild and publish**:
   ```bash
   python -m build
   python -m twine upload --repository-url ... dist/*
   ```

3. **Create a Git tag** (recommended):
   ```bash
   git tag v1.0.1
   git push origin v1.0.1
   ```

4. **Create a GitHub Release** for automated publishing (if using GitHub Actions)

---

## ✅ Verify Installation

After installing, verify it works:

```bash
python -c "import corewishlib; print(corewishlib.__version__)"
# Output: 1.0.0
```

```python
from corewishlib.config import SettingsLoader
from corewishlib.exceptions import NotFoundException
from corewishlib.responses import success_response

print("✅ corewishlib imported successfully!")
```

---

## 🐛 Troubleshooting

### Issue: "Could not find a version that satisfies the requirement"

**Solution:** Ensure your GitHub token has `read:packages` permission and the repository URL is correct.

### Issue: "401 Unauthorized"

**Solution:** Your token may be expired or doesn't have the right permissions. Generate a new one.

### Issue: Package not found after publishing

**Solution:** GitHub Packages may take a few minutes to index. Wait and try again.

### Issue: "ERROR: No matching distribution found"

**Solution:** 
- Check the package name matches exactly
- Verify the index URL is correct
- Ensure the package was successfully published (check GitHub Packages tab in your repo)

---

## 📚 Additional Resources

- [GitHub Packages Documentation](https://docs.github.com/en/packages)
- [Python Packaging Guide](https://packaging.python.org/)
- [Twine Documentation](https://twine.readthedocs.io/)

---

## 🎯 Quick Reference

```bash
# Build
python -m build

# Publish to GitHub Packages
python -m twine upload \
  --repository-url https://upload.pypi.org/legacy/ \
  --username __token__ \
  --password $GITHUB_TOKEN \
  dist/*

# Install
pip install corewishlib \
  --index-url https://__token__:$GITHUB_TOKEN@pypi.pkg.github.com/YOUR_USERNAME/simple/

# Or install directly from repo
pip install git+https://$GITHUB_TOKEN@github.com/YOUR_USERNAME/corewishlib.git
```

---

**Note:** Replace `YOUR_USERNAME` with your actual GitHub username and `ghp_yourToken` with your actual Personal Access Token throughout this guide.
