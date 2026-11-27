@echo off
echo ========================================================
echo   Flagsmith Lens - GitHub Setup and Push Script
echo ========================================================
echo.

if "%1"=="" (
    echo Usage: push_to_github.bat https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
    echo.
    echo Example:
    echo   push_to_github.bat https://github.com/dev/flagsmith-lens.git
    exit /b 1
)

echo [1/5] Initializing Git repository...
git init -b main

echo [2/5] Staging all files...
git add .

echo [3/5] Creating initial commit...
git commit -m "feat: initial open source release of flagsmith-lens for Toggle Wars Track 03"

echo [4/5] Setting remote origin to %1...
git remote remove origin 2>nul
git remote add origin %1

echo [5/5] Pushing to GitHub...
git push -u origin main

echo.
echo ========================================================
echo   Repository pushed successfully!
echo ========================================================
