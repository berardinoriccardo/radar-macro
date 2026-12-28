"""Parlato per una storia: una frase per scena, voce italiana naturale (Chatterbox Multilingual, licenza MIT).

Uso: python3 strumenti/voce.py storia.json parlato.json cartella_out [voce.flac]
- voce.flac: campione di voce italiana da imitare (predefinito: il campione italiano ufficiale
  della demo Chatterbox, scaricato da storage.googleapis.com/chatterbox-demo-samples/mtl_prompts/it_m1.flac).
  Con la tua voce: registra 10 secondi puliti e passa quel file.
- Aggiorna le durate delle scene nel json e scrive cartella_out/parlato.wav (e frasi/NN.wav).
Serve un ambiente Python con chatterbox-tts e "setuptools<81" (CPU va bene: circa 6 s di calcolo per 1 s di voce).
"""
import json, os, subprocess, sys, urllib.request
import torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

storia, parlato, out = sys.argv[1:4]
voce = sys.argv[4] if len(sys.argv) > 4 else os.path.join(out, 'it_m1.flac')
if not os.path.exists(voce):
    os.makedirs(out, exist_ok=True)
    urllib.request.urlretrieve('https://storage.googleapis.com/chatterbox-demo-samples/mtl_prompts/it_m1.flac', voce)
ESAGERAZIONE = float(os.environ.get('ESAGERAZIONE', '0.55'))
CFG = float(os.environ.get('CFG', '0.45'))
VELOCITA = float(os.environ.get('VELOCITA', '1.12'))  # >1 accelera senza cambiare il tono
PAUSA = float(os.environ.get('PAUSA', '0.25'))  # secondi di silenzio dopo ogni frase
torch.manual_seed(int(os.environ.get('SEME', '7')))
m = ChatterboxMultilingualTTS.from_pretrained(device='cuda' if torch.cuda.is_available() else 'cpu')
s = json.load(open(storia)); frasi = json.load(open(parlato))
assert len(frasi) == len(s['scene']), 'una frase per scena'
os.makedirs(os.path.join(out, 'frasi'), exist_ok=True)
pezzi = []
for i, (sc, f) in enumerate(zip(s['scene'], frasi), 1):
    file_frase = os.path.join(out, 'frasi', f'{i:02d}.wav')
    if not os.path.exists(file_frase):
        w = m.generate(f, language_id='it', audio_prompt_path=voce, exaggeration=ESAGERAZIONE, cfg_weight=CFG)
        ta.save(file_frase, w, m.sr)
    veloce = file_frase.replace('.wav', '_v.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', file_frase, '-af', f'atempo={VELOCITA}', veloce], check=True)
    w, sr = ta.load(veloce); os.remove(veloce)
    dur = round(max(w.shape[-1] / sr + 0.1 + PAUSA, 2.5), 2); sc['durata'] = dur
    pad = int(dur * sr) - w.shape[-1] - int(0.1 * sr)
    pezzi.append(torch.cat([torch.zeros(1, int(0.1 * sr)), w, torch.zeros(1, pad)], dim=1))
json.dump(s, open(storia, 'w'), ensure_ascii=False, indent=1)
grezzo = os.path.join(out, 'grezzo.wav'); ta.save(grezzo, torch.cat(pezzi, dim=1), sr)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', grezzo, '-af', 'highpass=f=70,loudnorm=I=-16:TP=-1.5', '-ar', '44100', os.path.join(out, 'parlato.wav')], check=True)
os.remove(grezzo)
print(f'{len(frasi)} frasi, {sum(sc["durata"] for sc in s["scene"]):.1f} secondi')
