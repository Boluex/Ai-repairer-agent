#!/bin/bash
echo "🔧 Installing AI Tech Repairer Agent..."

# Detect OS
if [ "$(id -u)" -ne 0 ]; then
    echo "⚠️  This script must be run as root. Using sudo."
    exec sudo "$0" "$@"
fi

# Install dependencies
apt update && apt install -y python3 python3-pip python3-tk

# Ensure directories exist
mkdir -p /opt/ai_repair_agent
cp -r * /opt/ai_repair_agent/
chmod +x /opt/ai_repair_agent/rust_executor/rust_executor

# Add to PATH
echo 'export PATH="/opt/ai_repair_agent:$PATH"' >> /root/.profile

# Start agent
echo "✅ Installation complete!"
echo "🚀 Starting agent..."
python3 /opt/ai_repair_agent/agent_listener.py