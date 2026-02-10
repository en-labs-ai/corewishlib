# Setup and Publish corewishlib to GitHub (PowerShell)
# This script helps you prepare and push your package to GitHub
# Users can then install it directly from the repository

Write-Host "corewishlib GitHub Setup Script" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Check if git is installed
try {
    git --version | Out-Null
} catch {
    Write-Host "Git is not installed. Please install Git first." -ForegroundColor Red
    exit 1
}

# Get version from pyproject.toml
$version = (Select-String -Path "pyproject.toml" -Pattern '^version = "(.+)"').Matches.Groups[1].Value
Write-Host "Package: corewishlib v$version" -ForegroundColor Cyan
Write-Host ""

# Check if already a git repository
if (-not (Test-Path ".git")) {
    Write-Host "Initializing Git repository..." -ForegroundColor Yellow
    git init
    git add .
    git commit -m "Initial commit: corewishlib v$version"
    Write-Host "Git repository initialized" -ForegroundColor Green
    Write-Host ""
}

# Check if remote is configured
$remotes = git remote
if ($remotes -notcontains "updated-remote") {
    Write-Host ""
    Write-Host "Git remote 'origin' is not configured." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Please create a GitHub repository and add it as remote:" -ForegroundColor Cyan
    Write-Host "  1. Go to: https://github.com/new" -ForegroundColor White
    Write-Host "  2. Create a NEW PRIVATE repository named 'corewishlib'" -ForegroundColor White
    Write-Host "  3. Run this command to add the remote:" -ForegroundColor White
    Write-Host ""
    Write-Host "     git remote add origin https://github.com/YOUR_USERNAME/corewishlib.git" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  4. Then run this script again" -ForegroundColor White
    Write-Host ""
    exit 0
}

# Get remote URL
$remoteUrl = git remote get-url updated-remote
Write-Host "Remote repository: $remoteUrl" -ForegroundColor Cyan
Write-Host ""

# Ask if user wants to push
$response = Read-Host "Do you want to push to GitHub now? (y/n)"
if ($response -eq "y" -or $response -eq "Y") {
    Write-Host ""
    Write-Host "Pushing to GitHub..." -ForegroundColor Yellow
    
    git branch -M main
    git push -u updated-remote main
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "Successfully pushed to GitHub!" -ForegroundColor Green
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Cyan
        Write-Host "HOW TO INSTALL YOUR PACKAGE" -ForegroundColor Cyan
        Write-Host "========================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "Users can install your package using:" -ForegroundColor Yellow
        Write-Host ""
        
        # Extract username and repo from remote URL
        if ($remoteUrl -match "github.com[:/](.+)/(.+?)(\.git)?$") {
            $username = $matches[1]
            $repo = $matches[2]
            
            Write-Host "METHOD 1: Direct from Git (with GitHub Token)" -ForegroundColor Cyan
            Write-Host "  pip install git+https://YOUR_TOKEN@github.com/$username/$repo.git" -ForegroundColor White
            Write-Host ""
            Write-Host "METHOD 2: Specific version/tag" -ForegroundColor Cyan
            Write-Host "  pip install git+https://YOUR_TOKEN@github.com/$username/$repo.git@v$version" -ForegroundColor White
            Write-Host ""
            Write-Host "METHOD 3: In requirements.txt" -ForegroundColor Cyan
            Write-Host "  corewishlib @ git+https://YOUR_TOKEN@github.com/$username/$repo.git@v$version" -ForegroundColor White
            Write-Host ""
            Write-Host "Replace YOUR_TOKEN with a GitHub Personal Access Token" -ForegroundColor Yellow
            Write-Host "Create one at: https://github.com/settings/tokens" -ForegroundColor White
            Write-Host ""
            Write-Host "========================================" -ForegroundColor Cyan
            Write-Host ""
            Write-Host "RECOMMENDED: Create a Git Tag" -ForegroundColor Cyan
            Write-Host "  git tag v$version" -ForegroundColor White
            Write-Host "  git push origin v$version" -ForegroundColor White
            Write-Host ""
        }
    } else {
        Write-Host ""
        Write-Host "Push failed. Please check your credentials and try again." -ForegroundColor Red
        Write-Host ""
        Write-Host "If this is your first push to a new repository, you may need to:" -ForegroundColor Yellow
        Write-Host "  1. Authenticate with GitHub" -ForegroundColor White
        Write-Host "  2. Ensure the repository exists" -ForegroundColor White
        Write-Host "  3. Check you have write permissions" -ForegroundColor White
    }
} else {
    Write-Host ""
    Write-Host "Push cancelled. Run this script again when ready." -ForegroundColor Yellow
}
