#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 依存関係チェック
if ! command -v marp &> /dev/null; then
    echo "[ERROR] marp-cli が見つかりません。以下を実行してインストールしてください:"
    echo "  npm install -g @marp-team/marp-cli"
    exit 1
fi

echo "[INFO] Marp Slide Editor を起動中... http://localhost:5001"
python app.py
