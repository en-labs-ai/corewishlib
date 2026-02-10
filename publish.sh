#!/bin/bash
# Build and Publish corewishlib to GitHub Packages
# Usage: ./publish.sh

set -e

echo "🔧 corewishlib Publishing Script"
echo "================================"
echo ""

# Check if required tools are installed
echo "📋 Checking dependencies..."
if ! command -v python &> /dev/null; then
    echo "❌ Python is not installed. Please install Python 3.9 or higher."
    exit 1
fi

if ! python -m pip show build &> /dev/null; then
    echo "📦 Installing build..."
    pip install build
fi

if ! python -m pip show twine &> /dev/null; then
    echo "📦 Installing twine..."
    pip install twine
fi

echo "✅ All dependencies are installed"
echo ""

# Get version from pyproject.toml
VERSION=$(grep '^version = ' pyproject.toml | cut -d'"' -f2)
echo "📦 Building corewishlib v$VERSION"
echo ""

# Clean previous builds
echo "🧹 Cleaning previous builds..."
rm -rf dist/ build/ *.egg-info
echo "✅ Cleaned"
echo ""

# Build the package
echo "🏗️  Building package..."
python -m build
echo "✅ Build complete"
echo ""

# List built files
echo "📦 Built packages:"
ls -lh dist/
echo ""

# Check if GitHub credentials are set
if [ -z "$GITHUB_USERNAME" ]; then
    read -p "Enter your GitHub username: " GITHUB_USERNAME
fi

if [ -z "$GITHUB_TOKEN" ]; then
    read -sp "Enter your GitHub Personal Access Token: " GITHUB_TOKEN
    echo ""
fi

echo ""
echo "🚀 Publishing to GitHub Packages..."
echo ""

# Publish to GitHub Packages
python -m twine upload \
  --repository-url https://upload.pypi.org/legacy/ \
  --username __token__ \
  --password "$GITHUB_TOKEN" \
  --verbose \
  dist/*

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Successfully published corewishlib v$VERSION to GitHub Packages!"
    echo ""
    echo "📥 To install, run:"
    echo "   pip install corewishlib \\"
    echo "     --index-url https://__token__:YOUR_TOKEN@pypi.pkg.github.com/$GITHUB_USERNAME/simple/"
    echo ""
else
    echo ""
    echo "❌ Publishing failed. Please check your credentials and try again."
    exit 1
fi
