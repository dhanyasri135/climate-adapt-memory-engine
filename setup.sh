#!/bin/bash

echo "🌿 Climate Adaptation Memory Engine - Setup Script"
echo "================================================"

echo "Step 1: Creating virtual environment..."
python3 -m venv .venv
if [ $? -ne 0 ]; then
    echo "❌ Failed to create virtual environment"
    exit 1
fi

echo "Step 2: Activating virtual environment..."
source .venv/bin/activate

echo "Step 3: Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "Step 4: Checking for .env file..."
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Creating from template..."
    cp .env.template .env
    echo "✅ Created .env file from template"
    echo "📝 Please edit .env and add your OpenAI API key"
else
    echo "✅ .env file already exists"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your OpenAI API key"
echo "2. Add PDF documents to the data/ folder"
echo "3. Run: python ingest.py"
echo "4. Run: streamlit run app.py"
echo ""
