# Publishing to GitHub (For Private Packages)

## 🎯 Quick Guide: The Right Way for Private Python Packages

For **private** Python packages, you DON'T need PyPI or GitHub Packages registry. Instead, users install directly from your GitHub repository.

---

## 📤 Step 1: Push to GitHub

### 1. Create a GitHub Repository

1. Go to https://github.com/new
2. Name it `corewishlib`
3. **Make it PRIVATE** ✓
4. Click "Create repository"

### 2. Push Your Code

```powershell
# Initialize git (if not already done)
git init

# Add all files
git add .

# Commit
git commit -m "Initial commit: corewishlib v1.0.0"

# Add your GitHub repo as remote (replace YOUR_USERNAME)
git remote add origin https://github.com/YOUR_USERNAME/corewishlib.git

# Push to GitHub
git branch -M main
git push -u origin main
```

### 3. Create a Version Tag (Recommended)

```powershell
git tag v1.0.0
git push origin v1.0.0
```

---

## 📥 Step 2: Install the Package

Once pushed to GitHub, anyone with access can install it:

### Method 1: Direct Install (Simplest)

```bash
pip install git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git
```

### Method 2: Specific Version

```bash
pip install git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git@v1.0.0
```

### Method 3: In requirements.txt

```txt
corewishlib @ git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git@v1.0.0
```

### Method 4: For Teams (No Token in Code)

Users set their token once:

**Windows:**
```powershell
git config --global url."https://YOUR_TOKEN@github.com/".insteadOf "https://github.com/"
```

**Linux/Mac:**
```bash
git config --global url."https://YOUR_TOKEN@github.com/".insteadOf "https://github.com/"
```

Then install normally:
```bash
pip install git+https://github.com/YOUR_USERNAME/corewishlib.git
```

---

## 🔑 Getting Your GitHub Token

1. Go to: https://github.com/settings/tokens
2. Click **"Generate new token (classic)"**
3. Give it a name (e.g., "corewishlib-access")
4. Select scopes:
   - ✅ `repo` (for private repositories)
5. Click **"Generate token"**
6. **Copy the token** (starts with `ghp_`)

---

## 🔄 Updating the Package

When you make changes:

```powershell
# Make your changes...

# Commit
git add .
git commit -m "Update: added new feature"

# Update version in pyproject.toml (e.g., 1.0.0 -> 1.0.1)

# Push
git push origin main

# Create new tag
git tag v1.0.1
git push origin v1.0.1
```

Users update by reinstalling:
```bash
pip install --upgrade git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git@v1.0.1
```

---

## ✅ Why This Approach?

1. **No PyPI account needed** - Works with just GitHub
2. **Private by default** - Repository access controls who can install
3. **Simple for teams** - Everyone with repo access can install
4. **Version control built-in** - Use Git tags for versions
5. **No package registry** - No need to understand PyPI/GitHub Packages complexity

---

## 🚀 Quick Commands

```powershell
# One-time setup
git init
git add .
git commit -m "Initial commit: corewishlib v1.0.0"
git remote add origin https://github.com/YOUR_USERNAME/corewishlib.git
git push -u origin main
git tag v1.0.0
git push origin v1.0.0

# Install command for users
pip install git+https://YOUR_TOKEN@github.com/YOUR_USERNAME/corewishlib.git@v1.0.0
```

Replace:
- `YOUR_USERNAME` with your GitHub username
- `YOUR_TOKEN` with your GitHub personal access token

---

## 📚 For More Details

See [SETUP.md](SETUP.md) for detailed installation instructions.
