"""Copione per la voce di Meta (o la tua) su una storia muta.

Uso: python3 strumenti/copione.py storia.json parlato.json cartella [--durate]
--durate: prima imposta la durata di ogni scena dal testo (2,6 parole al secondo + 0,8 s di respiro, minimo 3 s),
          da usare quando non si genera una voce; poi rilancia storia.py.
Scrive cartella/copione_voce.md (frase per frase, con i tempi, da incollare nell'editor di Instagram o Facebook
e far leggere alla voce di Meta) e cartella/parlato.srt (sottotitoli con gli stessi tempi).
"""
import json, os, sys

storia, parlato, out = sys.argv[1:4]
s = json.load(open(storia)); frasi = json.load(open(parlato))
assert len(frasi) == len(s['scene']), 'una frase per scena'
if '--durate' in sys.argv:
    for sc, f in zip(s['scene'], frasi):
        sc['durata'] = round(max(len(f.split()) / 2.6 + 0.8, 3), 1)
    json.dump(s, open(storia, 'w'), ensure_ascii=False, indent=1)
mmss = lambda v: f"{int(v // 60)}:{v % 60:04.1f}"
srt = lambda v: f"00:{int(v // 60):02d}:{int(v % 60):02d},{int(round((v % 1) * 1000)):03d}"
t = 0; righe = []; sub = []
for i, (sc, f) in enumerate(zip(s['scene'], frasi), 1):
    a, t = t, t + sc['durata']
    righe.append(f"### Scena {i} · da {mmss(a)} a {mmss(t)} · {sc.get('titolo', '')}\n\n{f}\n")
    sub.append(f"{i}\n{srt(a)} --> {srt(t - 0.1)}\n{f}\n")
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'copione_voce.md'), 'w').write(
    f"# Copione per la voce · {s.get('marchio', '')} · totale {t:.1f} secondi\n\n"
    "Come fare (2 minuti), con storia.mp4 (muta):\n"
    "1. Apri l'editor di Instagram o Facebook e carica storia.mp4 (per la sintesi vocale di Meta di solito serve l'editor dei reel o l'app Edits).\n"
    "2. Per ogni scena aggiungi un testo con la frase qui sotto, mettilo all'inizio della scena (i tempi sono indicati) e attiva la sintesi vocale scegliendo la voce.\n"
    "3. Se non vuoi il testo a schermo, rendilo trasparente o portalo fuori dall'inquadratura: la voce resta.\n"
    "In alternativa: leggi tu le frasi con \"Voce fuori campo\", oppure importa parlato.srt come sottotitoli.\n\n"
    + "\n".join(righe))
open(os.path.join(out, 'parlato.srt'), 'w').write("\n".join(sub))
print(f"{len(frasi)} frasi, {t:.1f} secondi")
