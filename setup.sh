#!/bin/bash

# A2A Framework Setup Script

echo "🚀 Setting up A2A Framework..."
echo "================================"

# Check Python version
echo "Checking Python version..."
python3 --version

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create .env file from example
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file and add your API keys"
else
    echo "✅ .env file already exists"
fi

# Create necessary directories
echo "Creating output directories..."
mkdir -p output/terraform
mkdir -p output/logs

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your API keys:"
echo "   - OPENAI_API_KEY"
echo "   - ANTHROPIC_API_KEY"
echo "   - GOOGLE_API_KEY"
echo ""
echo "2. Add sample architecture diagrams to examples/sample_diagrams/"
echo ""
echo "3. Test the framework:"
echo "   python3 test_runner.py"
echo ""
echo "4. Run the framework:"
echo "   python3 main.py examples/sample_diagrams/your_diagram.png"
echo ""
echo "🎉 A2A Framework is ready to use!"
