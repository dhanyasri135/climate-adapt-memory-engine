@echo off
echo 🌿 Climate Adaptation Memory Engine - Setup Script
echo ================================================

echo Step 1: Creating virtual environment...
python -m venv .venv
if errorlevel 1 (
    echo ❌ Failed to create virtual environment
    pause
    exit /b 1
)

echo Step 2: Activating virtual environment...
call .venv\Scripts\activate.bat

echo Step 3: Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)

echo Step 4: Checking for .env file...
if not exist ".env" (
    echo ⚠️  No .env file found. Creating from template...
    copy .env.template .env
    echo ✅ Created .env file from template
    echo 📝 Please edit .env and add your OpenAI API key
) else (
    echo ✅ .env file already exists
)

echo.
echo 🎉 Setup complete!
echo.
echo Next steps:
echo 1. Edit .env and add your OpenAI API key
echo 2. Add PDF documents to the data/ folder
echo 3. Run: python ingest.py
echo 4. Run: streamlit run app.py
echo.
pause
