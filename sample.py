import torch
import torchaudio
import os
from zonos.model import Zonos
from zonos.conditioning import make_cond_dict
from zonos.utils import DEFAULT_DEVICE as device

# モデルファイルのパスを指定
model_dir = "./models/Zonos-v0.1-transformer"  # モデルディレクトリ
config_path = os.path.join(model_dir, "config.json")
model_path = os.path.join(model_dir, "model.safetensors")  # または model.pt

# ローカルからモデルをロード
model = Zonos.from_local(
    config_path=config_path,
    model_path=model_path,
    device=device
)

wav, sampling_rate = torchaudio.load("ozawa_voice2.mp3")
speaker = model.make_speaker_embedding(wav, sampling_rate)

torch.manual_seed(421)

cond_dict = make_cond_dict(text="今日は近くの公園へ散歩に行きました。桜の花が満開で、とてもきれいでした。ベンチに座ってお弁当を食べながら、友達とおしゃべりを楽しみました。帰り道は少し肌寒かったけれど、心はあたたかいままでした。", speaker=speaker, language="ja")
conditioning = model.prepare_conditioning(cond_dict)

codes = model.generate(conditioning)

wavs = model.autoencoder.decode(codes).cpu()
torchaudio.save("output.wav", wavs[0], model.autoencoder.sampling_rate)