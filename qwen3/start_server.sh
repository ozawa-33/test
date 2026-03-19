#!/bin/bash

# 音声クローニングWebサーバー起動スクリプト

echo "=========================================="
echo "音声クローニングWebサーバーを起動します"
echo "=========================================="

# 必要なディレクトリを確認・作成
echo "ディレクトリを確認中..."
mkdir -p static/uploads
mkdir -p static/generated

# 依存関係をチェック
echo "依存関係をチェック中..."
python -c "import flask, torch, whisper, soundfile; from qwen_tts import Qwen3TTSModel; print('All dependencies OK')" || {
    echo "依存関係が不足しています。requirements.txtからインストールしてください:"
    echo "pip install -r requirement.txt"
    exit 1
}

# ffmpegの確認
command -v ffmpeg >/dev/null 2>&1 || {
    echo "ffmpegが見つかりません。音声変換にはffmpegが必要です。"
    echo "Ubuntu/Debian: sudo apt install ffmpeg"
    echo "CentOS/RHEL: sudo yum install ffmpeg"
    echo "macOS: brew install ffmpeg"
    exit 1
}

echo "環境チェック完了！"
echo "Webサーバーを起動しています..."
echo "ブラウザで http://localhost:5008 にアクセスしてください"
echo "停止するには Ctrl+C を押してください"
echo "=========================================="

# Flaskアプリを起動
python app.py