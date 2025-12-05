#!/bin/bash
# Deploy GPXTool render service to Ubuntu tile server
#
# Usage: ./deploy.sh [user@]hostname
# Example: ./deploy.sh user@192.168.1.100

set -e

if [ -z "$1" ]; then
    echo "Usage: $0 [user@]hostname"
    echo "Example: $0 user@192.168.1.100"
    exit 1
fi

TARGET="$1"
REMOTE_DIR="/opt/gpxtool-server"

echo "==> Deploying GPXTool render service to $TARGET"

# Create remote directory
echo "==> Creating remote directory..."
ssh "$TARGET" "sudo mkdir -p $REMOTE_DIR && sudo chown \$USER:\$USER $REMOTE_DIR"

# Copy server files
echo "==> Copying server files..."
scp -r render_service.py requirements.txt "$TARGET:$REMOTE_DIR/"

# Install Python dependencies
echo "==> Installing Python dependencies..."
ssh "$TARGET" "cd $REMOTE_DIR && pip3 install -r requirements.txt"

# Copy systemd service file
echo "==> Installing systemd service..."
scp systemd/gpxtool-render.service "$TARGET:/tmp/"
ssh "$TARGET" "sudo mv /tmp/gpxtool-render.service /etc/systemd/system/ && sudo chmod 644 /etc/systemd/system/gpxtool-render.service"

# Reload systemd and enable service
echo "==> Enabling and starting service..."
ssh "$TARGET" "sudo systemctl daemon-reload && sudo systemctl enable gpxtool-render && sudo systemctl restart gpxtool-render"

# Check status
echo "==> Checking service status..."
ssh "$TARGET" "sudo systemctl status gpxtool-render --no-pager"

echo ""
echo "==> Deployment complete!"
echo "==> Service is running at http://$TARGET:8000"
echo "==> To view logs: ssh $TARGET 'sudo journalctl -u gpxtool-render -f'"
