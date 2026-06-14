# GitHub Setup Script for Shopper Spectrum (PowerShell - Windows)
# This script helps you create a GitHub repository and push your code

Write-Host "🛒 Shopper Spectrum - GitHub Setup" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Check if GitHub CLI is installed
$ghInstalled = $null -ne (Get-Command gh -ErrorAction SilentlyContinue)

if (-not $ghInstalled) {
    Write-Host "❌ GitHub CLI is not installed." -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install GitHub CLI from: https://cli.github.com/" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "After installation:" -ForegroundColor Yellow
    Write-Host "1. Close and reopen PowerShell" -ForegroundColor Yellow
    Write-Host "2. Run: gh auth login" -ForegroundColor Yellow
    Write-Host "3. Run this script again" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "📝 Creating GitHub repository..." -ForegroundColor Cyan
Write-Host ""

$repoName = Read-Host "Enter repository name (e.g., 'shopper-spectrum')"
$repoDesc = Read-Host "Enter repository description"
$visibility = Read-Host "Make it public or private? (public/private)"

if ($visibility -ne "public" -and $visibility -ne "private") {
    Write-Host "❌ Invalid visibility. Please use 'public' or 'private'." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Creating repository: $repoName..." -ForegroundColor Yellow

# Create repository
& gh repo create $repoName `
    --description $repoDesc `
    --$visibility `
    --source=. `
    --remote=origin `
    --push

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Repository created successfully!" -ForegroundColor Green
    Write-Host ""
    
    $username = gh api user -q '.login'
    $repoUrl = "https://github.com/$username/$repoName"
    
    Write-Host "Your repository is now at: $repoUrl" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Add any additional changes or files" -ForegroundColor Yellow
    Write-Host "2. Use 'git push' to push any new commits" -ForegroundColor Yellow
    Write-Host "3. Visit the repository on GitHub to add topics, enable GitHub Pages, etc." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Commit History:" -ForegroundColor Cyan
    & git log --oneline
} else {
    Write-Host "❌ Failed to create repository" -ForegroundColor Red
    exit 1
}
