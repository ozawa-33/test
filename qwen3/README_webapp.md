# 音声クローニング Webアプリケーション

Qwen3 TTSを使用した音声クローニングのWebアプリケーションです。

## 機能

- ✅ クローニング用の音声をアップロードできる機能
- ✅ クローニング音声を選択する機能（デフォルトでsample.wavが指定）  
- ✅ 音声出力したい文字を入力する機能
- ✅ 音声生成する機能
- ✅ 生成された音声を再生できる機能
- ✅ 生成された音声をダウンロードできる機能

## 必要環境

- Python 3.8+
- CUDA対応GPU（DGX Spark環境推奨）
- ffmpeg

## インストール

1. 依存関係をインストール:
   ```bash
   pip install -r requirement.txt
   ```

2. ffmpegをインストール (音声変換用):
   ```bash
   # Ubuntu/Debian
   sudo apt install ffmpeg
   
   # CentOS/RHEL  
   sudo yum install ffmpeg
   
   # macOS
   brew install ffmpeg
   ```

## 使用方法

### サーバー起動

#### 方法1: スクリプトを使用（推奨）
```bash
./start_server.sh
```

#### 方法2: 直接起動
```bash
python app.py
```

### Webインターフェース

1. ブラウザで `http://localhost:5008` にアクセス
2. 参照音声ファイル（sample.wav）をアップロードするか、既存のファイルを選択
3. 読み上げたいテキストを入力
4. 「音声を生成」ボタンをクリック
5. 生成された音声を再生・ダウンロード

## ファイル構成

```
qwen3/
├── app.py                    # メインのFlaskアプリケーション
├── voice_clone_service.py    # 音声クローニングサービス
├── voice_clone.py           # 元のコマンドライン版（既存）
├── requirement.txt          # 依存関係
├── start_server.sh          # サーバー起動スクリプト
├── templates/
│   └── index.html          # メインページのHTMLテンプレート
└── static/
    ├── css/
    │   └── style.css       # カスタムスタイル
    ├── uploads/            # アップロードされた音声ファイル
    └── generated/          # 生成された音声ファイル
```

## API エンドポイント

- `GET /` - メインページ
- `POST /upload` - 音声ファイルアップロード
- `POST /generate` - 音声生成（JSON API）
- `GET /play/<filename>` - 音声再生
- `GET /download/<filename>` - 音声ダウンロード
- `GET /api/audios` - 利用可能な音声ファイル一覧
- `GET /health` - ヘルスチェック

## 設定

### 環境変数
- `PYTORCH_CUDA_ALLOC_CONF`: CUDA メモリ設定（自動設定済み）

### アップロード制限
- 最大ファイルサイズ: 16MB
- 対応形式: WAV, MP3, FLAC, M4A

### デフォルト設定
- ポート: 5008
- ホスト: 0.0.0.0（すべてのインターフェースでリッスン）
- デバッグモード: True

## トラブルシューティング

### よくある問題

1. **モデルが見つからない**
   ```
   ConnectionError: Offline mode enabled but model not found
   ```
   解決: インターネット接続を確認し、初回起動時にモデルダウンロードを待つ

2. **CUDAメモリエラー**
   ```
   RuntimeError: CUDA out of memory
   ```
   解決: GPUメモリを確認し、他のプロセスを終了する

3. **ffmpegが見つからない**
   ```
   FileNotFoundError: ffmpeg
   ```
   解決: ffmpegをインストールしてPATHに追加する

4. **ポート5000が使用中**
   ```
   OSError: [Errno 48] Address already in use
   ```
   解決: app.pyの最後でポート番号を変更（例: port=5009）

### ログの確認

```bash
# サーバーログを確認
tail -f app.log

# エラー詳細の確認
python app.py 2>&1 | tee debug.log
```

## パフォーマンス最適化

1. **事前モデルロード**: アプリ起動時にモデルをロード（デフォルト有効）
2. **ファイルクリーンアップ**: 古いファイル自動削除（10ファイルまで保持）
3. **メモリ管理**: CUDAメモリ最適化設定

## セキュリティ注意事項

- `app.secret_key`を本番環境では安全な値に変更
- アップロードディレクトリのアクセス権限を適切に設定
- 本番環境では`debug=False`に設定

## ライセンス

このプロジェクトのライセンスについては、各依存ライブラリのライセンスを確認してください。