#!/bin/bash
# GitHub Setup Script for Shopper Spectrum
# This script helps you create a GitHub repository and push your code

echo "🛒 Shopper Spectrum - GitHub Setup"
echo "=================================="
echo ""

# Check if GitHub CLI is installed
if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI is not installed."
    echo ""
    echo "Please install GitHub CLI from: https://cli.github.com/"
    echo ""
    echo "After installation, run: gh auth login"
    echo "Then run this script again."
    exit 1
fi

# Check if already authenticated
if ! gh auth status &> /dev/null; then
    echo "⚠️  You're not authenticated with GitHub CLI."
    echo "Running: gh auth login"
    gh auth login
fi

echo ""
echo "📝 Creating GitHub repository..."
echo ""
read -p "Enter repository name (e.g., 'shopper-spectrum'): " REPO_NAME
read -p "Enter repository description: " REPO_DESC
read -p "Make it public or private? (public/private): " VISIBILITY

# Create repository
gh repo create $REPO_NAME \
    --description "$REPO_DESC" \
    --$VISIBILITY \
    --source=. \
    --remote=origin \
    --push

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Repository created successfully!"
    echo ""
    echo "Your repository is now at: https://github.com/$(gh api user -q .login)/$REPO_NAME"
    echo ""
    echo "Next steps:"
    echo "1. Add any additional changes or files"
    echo "2. Use 'git push' to push any new commits"
    echo "3. Visit the repository on GitHub to add topics, enable GitHub Pages, etc."
else
    echo "❌ Failed to create repository"
    exit 1
fi
