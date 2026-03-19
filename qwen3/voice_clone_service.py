import os
import subprocess
import uuid
from typing import Tuple

# CUDAメモリ設定
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import torch
import whisper
import soundfile as sf
from qwen_tts import Qwen3TTSModel


class VoiceCloneService:
    def __init__(self, whisper_model_name: str = "base", tts_model_name: str = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"):
        self.whisper_model_name = whisper_model_name
        self.tts_model_name = tts_model_name
        self.whisper_model = None
        self.tts_model = None
        
    def load_models(self):
        """モデルをロードする（初回のみ）"""
        if self.whisper_model is None:
            print(f"Loading Whisper model: {self.whisper_model_name}")
            self.whisper_model = whisper.load_model(self.whisper_model_name)
            
        if self.tts_model is None:
            print(f"Loading TTS model: {self.tts_model_name}")
            self.tts_model = Qwen3TTSModel.from_pretrained(
                self.tts_model_name,
                device_map="cuda:0",
                dtype=torch.float16,
                low_cpu_mem_usage=True,
                max_memory={0: "60GiB"},
            )
    
    def transcribe_audio(self, audio_path: str) -> str:
        """音声ファイルを文字起こしする"""
        if self.whisper_model is None:
            self.load_models()
            
        print(f"Transcribing audio: {audio_path}")
        result = self.whisper_model.transcribe(audio_path, language="ja")
        ref_text = result["text"].strip()
        print(f"Transcription result: {ref_text}")
        return ref_text
    
    def generate_cloned_voice(self, text: str, ref_audio_path: str, output_dir: str = "static/generated") -> Tuple[str, str, float, int]:
        """
        音声クローニングを実行する
        
        Returns:
            Tuple[wav_path, mp3_path, duration_sec, sample_rate]
        """
        if self.tts_model is None:
            self.load_models()
            
        # 参照音声を文字起こし
        ref_text = self.transcribe_audio(ref_audio_path)
        
        # 音声生成
        print("Generating cloned voice...")
        wavs, sr = self.tts_model.generate_voice_clone(
            text=text,
            language="Japanese",
            ref_audio=ref_audio_path,
            ref_text=ref_text,
        )
        
        # 一意なファイル名を生成
        unique_id = str(uuid.uuid4())
        wav_filename = f"voice_clone_{unique_id}.wav"
        mp3_filename = f"voice_clone_{unique_id}.mp3"
        
        wav_path = os.path.join(output_dir, wav_filename)
        mp3_path = os.path.join(output_dir, mp3_filename)
        
        # ディレクトリが存在しない場合は作成
        os.makedirs(output_dir, exist_ok=True)
        
        # wav保存
        sf.write(wav_path, wavs[0], sr)
        
        # mp3変換
        self._convert_wav_to_mp3(wav_path, mp3_path)
        
        duration_sec = len(wavs[0]) / sr
        
        print(f"Generated audio saved to: {mp3_path}")
        print(f"Duration: {duration_sec:.1f}s, Sample rate: {sr}Hz")
        
        return wav_path, mp3_path, duration_sec, sr
    
    def _convert_wav_to_mp3(self, wav_path: str, mp3_path: str):
        """WAVファイルをMP3に変換する"""
        print("Converting to mp3 with ffmpeg...")
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            wav_path,
            "-codec:a",
            "libmp3lame",
            "-qscale:a",
            "2",
            mp3_path,
        ]
        subprocess.run(cmd, check=True)
    
    def get_available_reference_audios(self, uploads_dir: str = "static/uploads") -> list:
        """利用可能な参照音声ファイルのリストを取得する"""
        if not os.path.exists(uploads_dir):
            return []
            
        audio_extensions = ['.wav', '.mp3', '.flac', '.m4a']
        audio_files = []
        
        for filename in os.listdir(uploads_dir):
            if any(filename.lower().endswith(ext) for ext in audio_extensions):
                audio_files.append(filename)
                
        return sorted(audio_files)
    
    def cleanup_old_files(self, directory: str, max_files: int = 10):
        """古いファイルを削除して容量を管理する"""
        if not os.path.exists(directory):
            return
            
        files = []
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                files.append((filepath, os.path.getctime(filepath)))
                
        # 作成日時でソート
        files.sort(key=lambda x: x[1])
        
        # 古いファイルを削除
        while len(files) > max_files:
            old_file = files.pop(0)[0]
            try:
                os.remove(old_file)
                print(f"Cleaned up old file: {old_file}")
            except Exception as e:
                print(f"Failed to remove {old_file}: {e}")