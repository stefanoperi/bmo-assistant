#!/bin/bash
# Complete setup script for BMO Assistant

set -e

echo "🤖 BMO Assistant - Setup Script"
echo "======================================"
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "✅ Python version: $PYTHON_VERSION"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "📦 Upgrading pip..."
pip install --upgrade pip setuptools wheel -q

# Install requirements
echo "📦 Installing dependencies from requirements.txt..."
if [ -f "src/requirements.txt" ]; then
    pip install -r src/requirements.txt -q
elif [ -f "requirements.txt" ]; then
    pip install -r requirements.txt -q
else
    echo "⚠️  No requirements.txt found!"
    exit 1
fi

# Download models
echo ""
echo "📥 Downloading models..."
bash download_models.sh

echo ""
echo "======================================"
echo "✅ Setup complete!"
echo ""
echo "🚀 To start BMO Assistant, run:"
echo "   source .venv/bin/activate"
echo "   python -m src.main"
echo ""
