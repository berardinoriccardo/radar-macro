"""Parlato per una storia: una frase per scena con voce neurale italiana (Kokoro, offline).

Uso: python3 strumenti/voce.py storia.json parlato.json cartella_out [voce]
voce: nicola (uomo, predefinita) o sara (donna). Aggiorna le durate delle scene nel json
e scrive cartella_out/parlato.wav. Poi: storia.py per il video e ffmpeg per unire.
Modello: kokoro-multi-lang-v1_0 di sherpa-onnx (env KOKORO_DIR), sherpa-onnx 1.12.x.
"""
import json, os, subprocess, sys
import numpy as np, sherpa_onnx, soundfile as sf

storia, parlato, out = sys.argv[1:4]
voce = sys.argv[4] if len(sys.argv) > 4 else 'nicola'
K = os.environ.get('KOKORO_DIR', '/tmp/kokoro-multi-lang-v1_0')
VELOCITA = float(os.environ.get('VELOCITA', '1.12'))
tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
    kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(model=f'{K}/model.onnx', voices=f'{K}/voices.bin',
        tokens=f'{K}/tokens.txt', data_dir=f'{K}/espeak-ng-data',
        lexicon=f'{K}/lexicon-us-en.txt,{K}/lexicon-zh.txt', lang='it'), num_threads=4)))
sid = {'nicola': 36, 'sara': 35}[voce]
s = json.load(open(storia)); frasi = json.load(open(parlato))
assert len(frasi) == len(s['scene']), 'una frase per scena'
pezzi = []; sr = None
for sc, f in zip(s['scene'], frasi):
    a = tts.generate(f, sid=sid, speed=VELOCITA); sr = a.sample_rate
    x = np.array(a.samples, dtype='float32')
    dur = round(max(len(x) / sr + 0.45, 2.5), 2); sc['durata'] = dur
    pezzi.append(np.concatenate([np.zeros(int(0.1 * sr), 'float32'), x, np.zeros(int(dur * sr) - len(x) - int(0.1 * sr), 'float32')]))
json.dump(s, open(storia, 'w'), ensure_ascii=False, indent=1)
os.makedirs(out, exist_ok=True)
grezzo = os.path.join(out, 'grezzo.wav'); sf.write(grezzo, np.concatenate(pezzi), sr)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', grezzo, '-af', 'highpass=f=70,loudnorm=I=-16:TP=-1.5', '-ar', '44100', os.path.join(out, 'parlato.wav')], check=True)
os.remove(grezzo)
print(f'{len(frasi)} frasi, {sum(sc["durata"] for sc in s["scene"]):.1f} secondi, voce {voce}')
