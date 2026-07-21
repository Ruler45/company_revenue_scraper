#!/bin/bash

set -e

echo "========================================="
echo "Company Revenue Scraper (Playwright)"
echo "========================================="

PROJECT_DIR=$(pwd)
SERVICE_NAME="revenue-scraper"

echo "Updating packages..."
sudo apt update
sudo apt upgrade -y

echo "Installing dependencies..."

sudo apt install -y \
    python3 \
    python3-venv \
    python3-pip \
    git \
    wget \
    unzip \
    curl

#############################################################
# Create virtual environment only if it doesn't exist
#############################################################

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

#############################################################
# Install Playwright Browser
#############################################################

echo "Installing Playwright Chromium..."

if [ ! -d "$HOME/.cache/ms-playwright" ]; then
    echo "Installing Playwright Chromium..."
    python -m playwright install chromium
    python -m playwright install-deps chromium
else
    echo "Playwright Chromium already installed."
fi

#############################################################

#############################################################

mkdir -p logs
mkdir -p data

# Create checkpoint only if it doesn't exist
[ -f data/last_rank.txt ] || echo "0" > data/last_rank.txt

# Create output file only if it doesn't exist
[ -f data/revenue.csv ] || touch data/revenue.csv

# Create failed log only if it doesn't exist
[ -f data/failed.csv ] || touch data/failed.csv

#############################################################

echo "Installing systemd service..."

sudo tee /etc/systemd/system/${SERVICE_NAME}.service >/dev/null <<EOF
[Unit]
Description=Company Revenue Scraper
After=network-online.target
Wants=network-online.target

[Service]
Type=simple

User=$(whoami)
WorkingDirectory=$PROJECT_DIR

Environment=DATA_DIR=$PROJECT_DIR/data

ExecStart=$PROJECT_DIR/.venv/bin/python \
    $PROJECT_DIR/revenue_scraper_playwright.py

Restart=always
RestartSec=20
StartLimitIntervalSec=0

StandardOutput=append:$PROJECT_DIR/logs/service.log
StandardError=append:$PROJECT_DIR/logs/service-error.log

[Install]
WantedBy=multi-user.target
EOF

#############################################################

sudo systemctl daemon-reload
sudo systemctl enable ${SERVICE_NAME}

if systemctl is-active --quiet ${SERVICE_NAME}; then
    echo "Restarting service..."
    sudo systemctl restart ${SERVICE_NAME}
else
    echo "Starting service..."
    sudo systemctl start ${SERVICE_NAME}
fi

echo ""
echo "========================================="
echo "Setup Complete"
echo "========================================="
echo ""

sudo systemctl status ${SERVICE_NAME} --no-pager