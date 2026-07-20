#!/bin/bash

set -e

echo "========================================="
echo "Company Revenue Scraper Setup"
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
# Install Google Chrome
#############################################################

if ! command -v google-chrome >/dev/null 2>&1; then
    echo "Installing Google Chrome..."

    wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb

    sudo apt install -y ./google-chrome-stable_current_amd64.deb

    rm google-chrome-stable_current_amd64.deb
fi

#############################################################
# Install matching ChromeDriver
#############################################################

if ! command -v chromedriver >/dev/null 2>&1; then

    echo "Installing ChromeDriver..."

    CHROME_VERSION=$(google-chrome --product-version | cut -d '.' -f 1)

    DRIVER_VERSION=$(curl -s \
        https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_$CHROME_VERSION)

    wget -q \
    https://storage.googleapis.com/chrome-for-testing-public/$DRIVER_VERSION/linux64/chromedriver-linux64.zip

    unzip chromedriver-linux64.zip

    sudo mv chromedriver-linux64/chromedriver /usr/local/bin/

    sudo chmod +x /usr/local/bin/chromedriver

    rm -rf chromedriver-linux64*
fi

#############################################################

echo "Creating virtual environment..."

python3 -m venv .venv

source .venv/bin/activate

pip install --upgrade pip

pip install -r requirements.txt

#############################################################

mkdir -p logs
mkdir -p data

touch data/last_rank.txt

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

ExecStart=$PROJECT_DIR/.venv/bin/python $PROJECT_DIR/revenue_scraper.py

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

sudo systemctl start ${SERVICE_NAME}

echo ""
echo "========================================="
echo "Setup Complete"
echo "========================================="
echo ""

sudo systemctl status ${SERVICE_NAME} --no-pager