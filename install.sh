#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git curl ufw
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
mkdir -p data
chmod 600 .env
echo
echo "Dependencies installed. Edit .env, then run: .venv/bin/python run.py"
