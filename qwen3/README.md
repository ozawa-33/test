

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
sudo apt install ffmpeg
```

```
python voice_clone.py \
  --ref-audio voice_sample.wav \
  --text "最近DGX Sparkを買いまして、色々遊んでいるんですが、これがなかなか面白いんですよ。" \
  --output output_voice_clone.mp3
```