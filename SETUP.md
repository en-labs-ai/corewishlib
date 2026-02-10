# Quick Setup Guide

## 🚀 For Publishers (Maintainers)

### First Time Setup

1. **Install build tools:**
   ```bash
   pip install build twine
   ```

2. **Get GitHub Personal Access Token:**
   - Go to: https://github.com/settings/tokens
   - Click "Generate new token (classic)"
   - Select scopes: `write:packages`, `read:packages`, `repo`
   - Copy the token (e.g., `ghp_xxxxxxxxxxxx`)

3. **Set environment variables:**
   
   **Linux/Mac:**
   ```bash
   export GITHUB_USERNAME="your-username"
   export GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
   ```
   
   **Windows (PowerShell):**
   ```powershell
   $env:GITHUB_USERNAME="your-username"
   $env:GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
   ```

4. **Update `pyproject.toml` with your GitHub repo URL** (line 100-101)

### Publish Package

**Option 1: Using the script (Easiest)**

Linux/Mac:
```bash
chmod +x publish.sh
./publish.sh
```

Windows:
```powershell
.\publish.ps1
```

**Option 2: Manual steps**

```bash
# Build
python -m build

# Publish
python -m twine upload \
  --repository-url https://upload.pypi.org/legacy/ \
  --username __token__ \
  --password $GITHUB_TOKEN \
  dist/*
```

---

## 📥 For Users (Installing the Package)

### Method 1: Direct Install (Simplest for Testing)

```bash
pip install git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git
```

Replace:
- `YOUR_TOKEN` with your GitHub token (e.g., `ghp_xxxxxxxxxxxx`)
- `YOUR_USERNAME` with the repository owner's username

**Example:**
```bash
pip install git+https://ghp_abc123xyz@github.com/john-doe/corewishlib.git
```

### Method 2: From GitHub Packages (For Production)

```bash
pip install corewishlib \
  --index-url https://__token__:YOUR_TOKEN@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

### Method 3: Configure pip globally (Best for Teams)

**Linux/Mac** - Edit `~/.pip/pip.conf`:
```ini
[global]
extra-index-url = https://__token__:YOUR_TOKEN@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

**Windows** - Edit `%APPDATA%\pip\pip.ini`:
```ini
[global]
extra-index-url = https://__token__:YOUR_TOKEN@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

Then install normally:
```bash
pip install corewishlib
```

### Method 4: In requirements.txt

```txt
# For direct GitHub install
corewishlib @ git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git@v1.0.0

# Or with extra index URL
--extra-index-url https://__token__:YOUR_TOKEN@pypi.pkg.github.com/YOUR_USERNAME/simple/
corewishlib==1.0.0
```

### Method 5: In Docker

```dockerfile
FROM python:3.9-slim

ARG GITHUB_TOKEN
ENV GITHUB_TOKEN=${GITHUB_TOKEN}

RUN pip install git+https://${GITHUB_TOKEN}@github.com/YOUR_USERNAME/corewishlib.git

# Or from packages
RUN pip install corewishlib \
    --index-url https://__token__:${GITHUB_TOKEN}@pypi.pkg.github.com/YOUR_USERNAME/simple/
```

Build:
```bash
docker build --build-arg GITHUB_TOKEN=ghp_xxxxxxxxxxxx -t myapp .
```

---

## ✅ Verify Installation

```bash
python -c "import corewishlib; print(corewishlib.__version__)"
```

Expected output: `1.0.0`

---

## 🔄 Updating the Package

### For Publishers

1. Update version in `pyproject.toml`
2. Run `./publish.sh` or `.\publish.ps1`
3. Create a git tag:
   ```bash
   git tag v1.0.1
   git push origin v1.0.1
   ```

### For Users

```bash
pip install --upgrade corewishlib
```

---

## 🆘 Troubleshooting

### "Could not find a version that satisfies the requirement"
- Check if the token has `read:packages` permission
- Verify the repository URL is correct
- Make sure the package was successfully published

### "401 Unauthorized"
- Token may be expired - generate a new one
- Token may not have the required scopes

### "No matching distribution found"
- Package may still be indexing (wait a few minutes)
- Check package name spelling
- Verify package was published (check GitHub Packages tab)

### Import errors after installation
- Ensure all optional dependencies are installed:
  ```bash
  pip install corewishlib[all]
  ```

---

## 📚 More Help

- Full documentation: See [README.md](README.md)
- Publishing guide: See [PUBLISHING.md](PUBLISHING.md)
- GitHub Packages docs: https://docs.github.com/en/packages

---

## 🎯 Quick Commands Reference

```bash
# Build only
python -m build

# Install from GitHub repo
pip install git+https://TOKEN@github.com/USER/corewishlib.git

# Install specific version
pip install git+https://TOKEN@github.com/USER/corewishlib.git@v1.0.0

# Install with all features
pip install corewishlib[all]

# Uninstall
pip uninstall corewishlib

# Show package info
pip show corewishlib
```
