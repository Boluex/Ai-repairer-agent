#!/bin/bash
# install_deps.sh

echo "🔧 Installing system dependencies..."

sudo apt update

# Core tools
sudo apt install -y curl git wget unzip build-essential

# GUI (for Tkinter)
sudo apt install -y python3-tk tk-dev tcl-dev

# OCR
sudo apt install -y tesseract-ocr libtesseract-dev

# Rust
if ! command -v rustc &> /dev/null; then
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    source "$HOME/.cargo/env"
fi

# Ollama
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
fi

# Python packages
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install duckduckgo-search beautifulsoup4 requests pytesseract pillow

echo "✅ All dependencies installed!"