import os
import shutil
import uuid
import json
from datetime import datetime

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
from werkzeug.utils import secure_filename

from voice_clone_service import VoiceCloneService

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'  # 本番環境では環境変数から読み込み

# 設定
UPLOAD_FOLDER = 'static/uploads'
GENERATED_FOLDER = 'static/generated'
VOICE_NAMES_FILE = os.path.join(UPLOAD_FOLDER, 'voice_names.json')
ALLOWED_EXTENSIONS = {'wav', 'mp3', 'flac', 'm4a'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# サービスクラスのインスタンスを作成
voice_service = VoiceCloneService()

def allowed_file(filename):
    """アップロード可能なファイルかチェック"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def load_voice_names() -> dict:
    """保存された音声ファイルの表示名を読み込む"""
    if os.path.exists(VOICE_NAMES_FILE):
        try:
            with open(VOICE_NAMES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_voice_names(names: dict):
    """音声ファイルの表示名をJSONに保存する"""
    ensure_directories()
    with open(VOICE_NAMES_FILE, 'w', encoding='utf-8') as f:
        json.dump(names, f, ensure_ascii=False, indent=2)


def get_voice_label(filename: str, names: dict) -> str:
    """ファイル名から Dropdown 表示ラベルを生成する"""
    if filename == 'sample.wav':
        return 'サンプル（sample.wav）'
    custom_name = names.get(filename, '')
    if custom_name:
        return f'{custom_name}（{filename}）'
    return f'（{filename}）'

def ensure_directories():
    """必要なディレクトリが存在することを確認"""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(GENERATED_FOLDER, exist_ok=True)

# アプリのディレクトリ（app.pyがある場所）
APP_DIR = os.path.dirname(os.path.abspath(__file__))

def setup():
    """アプリケーション開始前の初期化"""
    ensure_directories()
    
    # プロジェクトルートのsample.wavをuploadsフォルダへコピー（初回のみ）
    src_sample = os.path.join(APP_DIR, 'sample.wav')
    dst_sample = os.path.join(UPLOAD_FOLDER, 'sample.wav')
    if os.path.exists(src_sample) and not os.path.exists(dst_sample):
        shutil.copy2(src_sample, dst_sample)
        print(f"Copied sample.wav to {dst_sample}")
    elif not os.path.exists(dst_sample):
        print(f"Warning: Default sample.wav not found at {src_sample}")
        print("Please upload a sample.wav file to use as the default reference audio.")

@app.route('/')
def index():
    """メインページ"""
    available_audios = voice_service.get_available_reference_audios(UPLOAD_FOLDER)
    names = load_voice_names()
    # デフォルトでsample.wavを選択
    default_audio = 'sample.wav' if 'sample.wav' in available_audios else (available_audios[0] if available_audios else None)
    audio_list = [{'filename': f, 'label': get_voice_label(f, names)} for f in available_audios]

    return render_template('index.html',
                         audio_list=audio_list,
                         available_audios=available_audios,
                         default_audio=default_audio)

@app.route('/upload', methods=['POST'])
def upload_file():
    """音声ファイルアップロード"""
    if 'file' not in request.files:
        flash('ファイルが選択されていません')
        return redirect(request.url)
    
    file = request.files['file']
    if file.filename == '':
        flash('ファイルが選択されていません')
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # 同じ名前のファイルがある場合はタイムスタンプを追加
        base, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{base}_{timestamp}{ext}"
        
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        flash(f'ファイル "{filename}" がアップロードされました')
        return redirect(url_for('index'))
    else:
        flash('許可されていないファイル形式です。WAV, MP3, FLAC, M4Aファイルをアップロードしてください。')
        return redirect(url_for('index'))

@app.route('/generate', methods=['POST'])
def generate_voice():
    """音声生成"""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        ref_audio_filename = data.get('ref_audio', '')
        
        if not text:
            return jsonify({'error': 'テキストが入力されていません'}), 400
        
        if not ref_audio_filename:
            return jsonify({'error': '参照音声が選択されていません'}), 400
        
        output_filename = data.get('output_filename', '').strip()
        
        ref_audio_path = os.path.join(UPLOAD_FOLDER, ref_audio_filename)
        if not os.path.exists(ref_audio_path):
            return jsonify({'error': f'参照音声ファイルが見つかりません: {ref_audio_filename}'}), 400
        
        # 古いファイルをクリーンアップ
        voice_service.cleanup_old_files(GENERATED_FOLDER, max_files=10)
        
        # 音声生成
        wav_path, mp3_path, duration, sample_rate = voice_service.generate_cloned_voice(
            text=text,
            ref_audio_path=ref_audio_path,
            output_dir=GENERATED_FOLDER
        )
        
        # ファイル名だけ返す（パスではなく）
        mp3_filename = os.path.basename(mp3_path)
        # ダウンロード用のカスタムファイル名（拡張子を付与）
        if output_filename:
            if not output_filename.lower().endswith('.mp3'):
                output_filename += '.mp3'
        else:
            output_filename = mp3_filename
        
        return jsonify({
            'success': True,
            'audio_file': mp3_filename,
            'download_name': output_filename,
            'duration': round(duration, 1),
            'sample_rate': sample_rate,
            'text': text
        })
        
    except Exception as e:
        print(f"Error generating voice: {e}")
        return jsonify({'error': f'音声生成中にエラーが発生しました: {str(e)}'}), 500

@app.route('/play/<filename>')
def play_audio(filename):
    """生成された音声ファイルを再生用に提供"""
    try:
        file_path = os.path.join(GENERATED_FOLDER, secure_filename(filename))
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=False)
        else:
            return jsonify({'error': 'ファイルが見つかりません'}), 404
    except Exception as e:
        print(f"Error playing audio: {e}")
        return jsonify({'error': 'ファイルの再生に失敗しました'}), 500

@app.route('/download/<filename>')
def download_audio(filename):
    """生成された音声ファイルをダウンロード"""
    try:
        file_path = os.path.join(GENERATED_FOLDER, secure_filename(filename))
        if os.path.exists(file_path):
            # クエリパラメータでカスタム名を指定可能
            custom_name = request.args.get('name', '')
            download_name = secure_filename(custom_name) if custom_name else f"cloned_voice_{filename}"
            return send_file(file_path, as_attachment=True, download_name=download_name)
        else:
            return jsonify({'error': 'ファイルが見つかりません'}), 404
    except Exception as e:
        print(f"Error downloading audio: {e}")
        return jsonify({'error': 'ファイルのダウンロードに失敗しました'}), 500

@app.route('/delete_upload/<filename>', methods=['POST'])
def delete_upload(filename):
    """アップロード済み音声ファイルを削除"""
    try:
        safe_name = secure_filename(filename)
        if not safe_name or safe_name != filename:
            return jsonify({'error': '無効なファイル名です'}), 400
        file_path = os.path.join(UPLOAD_FOLDER, safe_name)
        if os.path.exists(file_path):
            os.remove(file_path)
            # 保存済みの表示名も削除
            names = load_voice_names()
            if safe_name in names:
                del names[safe_name]
                save_voice_names(names)
            return jsonify({'success': True, 'message': f'{safe_name} を削除しました'})
        else:
            return jsonify({'error': 'ファイルが見つかりません'}), 404
    except Exception as e:
        print(f"Error deleting upload: {e}")
        return jsonify({'error': f'削除に失敗しました: {str(e)}'}), 500

@app.route('/clear_uploads', methods=['POST'])
def clear_uploads():
    """アップロード済み音声ファイルをすべて削除（sample.wavは保持）"""
    try:
        deleted = []
        for filename in os.listdir(UPLOAD_FOLDER):
            if filename in ('sample.wav', 'voice_names.json'):
                continue  # 保持するファイルはスキップ
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            if os.path.isfile(file_path):
                os.remove(file_path)
                deleted.append(filename)
        # 削除したファイルの表示名も削除
        names = load_voice_names()
        for filename in deleted:
            names.pop(filename, None)
        save_voice_names(names)
        return jsonify({'success': True, 'deleted': deleted, 'message': f'{len(deleted)}件のファイルを削除しました（sample.wavは保持）'})
    except Exception as e:
        print(f"Error clearing uploads: {e}")
        return jsonify({'error': f'クリアに失敗しました: {str(e)}'}), 500

@app.route('/rename_audio', methods=['POST'])
def rename_audio():
    """音声ファイルの表示名を更新"""
    try:
        data = request.get_json()
        filename = data.get('filename', '').strip()
        new_name = data.get('name', '').strip()

        if not filename:
            return jsonify({'error': 'ファイル名が指定されていません'}), 400

        safe_name = secure_filename(filename)
        if not safe_name or safe_name != filename:
            return jsonify({'error': '無効なファイル名です'}), 400

        file_path = os.path.join(UPLOAD_FOLDER, safe_name)
        if not os.path.exists(file_path):
            return jsonify({'error': 'ファイルが見つかりません'}), 404

        names = load_voice_names()
        if new_name:
            names[filename] = new_name
        else:
            names.pop(filename, None)
        save_voice_names(names)

        label = get_voice_label(filename, names)
        return jsonify({'success': True, 'label': label})
    except Exception as e:
        print(f"Error renaming audio: {e}")
        return jsonify({'error': f'名前の更新に失敗しました: {str(e)}'}), 500


@app.route('/api/audios')
def get_available_audios():
    """利用可能な音声ファイルのリストをAPI経由で取得"""
    available_audios = voice_service.get_available_reference_audios(UPLOAD_FOLDER)
    names = load_voice_names()
    audio_list = [{'filename': f, 'label': get_voice_label(f, names)} for f in available_audios]
    return jsonify({'audios': audio_list})

@app.route('/health')
def health_check():
    """ヘルスチェック"""
    return jsonify({'status': 'OK', 'timestamp': datetime.now().isoformat()})

@app.errorhandler(413)
def too_large(e):
    """ファイルサイズが大きすぎる場合のエラーハンドラ"""
    flash('ファイルサイズが大きすぎます。16MB以下のファイルをアップロードしてください。')
    return redirect(url_for('index'))

if __name__ == '__main__':
    # アプリケーションの初期化
    setup()

    # モデルを事前ロード
    # ※ use_reloader=False にしているため、ここが完了してからサーバー起動ログが出る
    print("=" * 50)
    print("[1/3] Initializing directories...")
    print("[2/3] Loading models (this may take a while)...")
    voice_service.load_models()
    print("[3/3] Models loaded successfully!")
    print("=" * 50)

    # サーバー起動
    # use_reloader=False: リローダーによる子プロセス分岐を無効化し、
    #                     モデルロード完了後にサーバー起動ログが出るようにする
    print(f"Starting server on http://0.0.0.0:5008")
    app.run(host='0.0.0.0', port=5008, debug=True, use_reloader=False)