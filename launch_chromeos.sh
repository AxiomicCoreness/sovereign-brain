#!/bin/bash
set -euo pipefail

USB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK_DIR="/tmp/mrchromebox"

mkdir -p "$WORK_DIR"
cp "$USB_DIR"/*.sh "$WORK_DIR/"
sed -i 's/\r$//' "$WORK_DIR"/*.sh
chmod +x "$WORK_DIR"/*.sh

cd "$WORK_DIR"
sudo bash ./firmware-util.sh
