import os
import argparse
import subprocess

# CUDAメモリ設定
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import torch
import whisper
import soundfile as sf
from qwen_tts import Qwen3TTSModel


def transcribe_reference_audio(audio_path: str, whisper_model_name: str = "base") -> str:
    print(f"[1/3] Loading Whisper model: {whisper_model_name}")
    asr_model = whisper.load_model(whisper_model_name)

    print(f"[2/3] Transcribing reference audio: {audio_path}")
    result = asr_model.transcribe(audio_path, language="ja")
    ref_text = result["text"].strip()

    print("Transcription result:")
    print(ref_text)
    return ref_text


def load_tts_model(model_name: str):
    print(f"[3/3] Loading TTS model: {model_name}")
    model = Qwen3TTSModel.from_pretrained(
        model_name,
        device_map="cuda:0",
        dtype=torch.float16,
        low_cpu_mem_usage=True,
        max_memory={0: "60GiB"},
    )
    return model


def convert_wav_to_mp3(wav_path, mp3_path):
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref-audio", required=True)
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", default="output_voice_clone.mp3")
    parser.add_argument("--whisper-model", default="base")
    parser.add_argument("--tts-model", default="Qwen/Qwen3-TTS-12Hz-1.7B-Base")
    args = parser.parse_args()

    if not os.path.exists(args.ref_audio):
        raise FileNotFoundError(f"Reference audio not found: {args.ref_audio}")

    # 1. Whisper文字起こし
    ref_text = transcribe_reference_audio(args.ref_audio, args.whisper_model)

    # 2. TTSモデルロード
    tts_model = load_tts_model(args.tts_model)

    # 3. 音声生成
    print("Generating cloned voice...")
    wavs, sr = tts_model.generate_voice_clone(
        text=args.text,
        language="Japanese",
        ref_audio=args.ref_audio,
        ref_text=ref_text,
    )

    # 一時wav
    temp_wav = "temp_voice_clone.wav"

    # wav保存
    sf.write(temp_wav, wavs[0], sr)

    # mp3変換
    convert_wav_to_mp3(temp_wav, args.output)

    # 一時ファイル削除
    os.remove(temp_wav)

    duration_sec = len(wavs[0]) / sr
    print(f"Saved: {args.output}")
    print(f"Duration: {duration_sec:.1f}s")
    print(f"Sample rate: {sr}Hz")


if __name__ == "__main__":
    main()