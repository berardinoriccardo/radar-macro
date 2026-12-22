"""Card social a linee, nello stile del Radar macro, da una specifica JSON.

Uso: python3 strumenti/card_linee.py spec.json uscita.png

La specifica contiene: testata, data, titolo, sottotitolo, fonti, e "pannelli": una lista di
{"titolo", "unita", "decimali", "zero" (bool), "etichette": "anno"|"mese" (trimestri)|"ogni_mese", "riferimenti": [{"valore", "testo"}], "ymax" (tetto facoltativo), "serie": [{"nome", "colore", "dati": [[data, valore], ...]}]}.
I dati devono venire dai dati verificati o dalle stesse fonti ufficiali: lo script non calcola nulla, disegna e basta.
"""
import json, sys, html, subprocess, os, tempfile

MESI = 'gen feb mar apr mag giu lug ago set ott nov dic'.split()


def num(v, dec, segno=False):
    s = f"{v:+.{dec}f}" if segno else f"{v:.{dec}f}"
    if dec == 0 and abs(v) >= 1000:
        s = f"{v:+,.0f}" if segno else f"{v:,.0f}"
        s = s.replace(',', '.')
    else:
        s = s.replace('.', ',')
    s = s.replace('-', '−')
    return '0' if s.strip('+−0,') == '' else s


def etichetta(data):
    p = data.split('-')
    return (f"{int(p[2])} " if len(p) == 3 else '') + f"{MESI[int(p[1]) - 1]} {p[0]}"


def pannello(pn, larg, alt):
    X0, X1, Y0, Y1 = 8, larg - 96, 20, alt - 44
    if pn.get('ymax') is not None:            # tetto dell'asse: i valori più alti si disegnano tagliati (dirlo nel titolo)
        pn = dict(pn, serie=[dict(s, dati=[[d, min(v, pn['ymax'])] for d, v in s['dati']]) for s in pn['serie']])
    date = sorted({d for s in pn['serie'] for d, _ in s['dati']})
    if all(len(d) == 7 for d in date):       # dati mensili: asse sul calendario vero, i mesi mancanti lasciano un vuoto
        n0 = int(date[0][:4]) * 12 + int(date[0][5:7]) - 1
        n1 = int(date[-1][:4]) * 12 + int(date[-1][5:7]) - 1
        date = [f"{k // 12:04d}-{k % 12 + 1:02d}" for k in range(n0, n1 + 1)]
    idx = {d: i for i, d in enumerate(date)}
    valori = [v for s in pn['serie'] for _, v in s['dati']] + [r['valore'] for r in pn.get('riferimenti', [])]
    lo, hi = min(valori), max(valori)
    if pn.get('zero'):
        lo, hi = min(lo, 0), max(hi, 0)
    marg = (hi - lo) * 0.12 or 1
    lo, hi = lo - marg, hi + marg
    x = lambda d: X0 + (X1 - X0) * idx[d] / max(len(date) - 1, 1)
    y = lambda v: Y0 + (Y1 - Y0) * (hi - v) / (hi - lo)
    dec = pn.get('decimali', 1)
    g = []
    import math
    base = 10 ** math.floor(math.log10((hi - lo) / 6))    # passo "tondo" (1, 2, 2,5 o 5 × potenza di 10) per qualsiasi scala
    passo = [base * k for k in (1, 2, 2.5, 5, 10) if (hi - lo) / (base * k) <= 6][0]
    passo = float(f'{passo:.6g}')
    dec_tick = 0 if passo >= 1 and passo == int(passo) else len(f'{passo:g}'.split('.')[1])
    t = (int(lo / passo) - 1) * passo
    while t <= hi:
        if t >= lo:
            g.append(f'<line x1="{X0}" x2="{X1}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#dfe3ec" stroke-width="1.5"/>')
            g.append(f'<text x="{X1 + 12}" y="{y(t) + 8:.1f}" font-size="21" fill="#5b6472">{num(t, dec_tick)}</text>')
        t = round(t + passo, 6)
    if pn.get('zero') and lo < 0 < hi:
        g.append(f'<rect x="{X0}" y="{y(0):.1f}" width="{X1 - X0}" height="{Y1 - y(0):.1f}" fill="#fbeeee"/>')
        g.append(f'<line x1="{X0}" x2="{X1}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#11151c" stroke-width="2"/>')
    for rif in pn.get('riferimenti', []):     # linee orizzontali di riferimento, es. soglia di correzione
        yr = y(rif['valore'])
        g.append(f'<line x1="{X0}" x2="{X1}" y1="{yr:.1f}" y2="{yr:.1f}" stroke="#5b6472" stroke-width="2" stroke-dasharray="8 7"/>')
        xt = X0 + 6 + (X1 - X0) * rif.get('x', 0)     # 'x': posizione del testo da 0 (sinistra) a 1
        g.append(f'<text x="{xt:.1f}" y="{yr - 10:.1f}" font-size="20" fill="#3a4250">{html.escape(rif["testo"])}</text>')
    visti, ultimo_x = set(), -1e9
    for d in date:
        chiave = d[:4] if pn.get('etichette', 'anno') == 'anno' else d[:7]
        if chiave not in visti and (pn.get('etichette', 'anno') == 'anno' or int(d[5:7]) in ((1, 4, 7, 10) if pn.get('etichette') == 'mese' else range(1, 13))):
            visti.add(chiave)
            testo = d[:4] if pn.get('etichette', 'anno') == 'anno' else etichetta(d[:7])
            larghezza = 12 * len(testo)        # stima della larghezza del testo: le etichette troppo vicine si saltano
            if idx[d] > 0 and x(d) - larghezza / 2 >= X0 - 8 and x(d) - larghezza / 2 > ultimo_x + 18 and x(d) + larghezza / 2 < X1 + 40:
                g.append(f'<text x="{x(d):.1f}" y="{Y1 + 34}" font-size="21" fill="#5b6472" text-anchor="middle">{testo}</text>')
                ultimo_x = x(d) + larghezza / 2
    for s in pn['serie']:
        pezzi, prec = [[]], None
        for d, v in s['dati']:             # dati mensili: la linea si interrompe dove manca un mese
            if prec and len(d) == 7 and (int(d[:4]) * 12 + int(d[5:7])) - (int(prec[:4]) * 12 + int(prec[5:7])) > 1:
                pezzi.append([])
            pezzi[-1].append(f"{x(d):.1f},{y(v):.1f}"); prec = d
        for pz in pezzi:
            g.append(f'<polyline points="{" ".join(pz)}" fill="none" stroke="{s["colore"]}" stroke-width="4" stroke-linejoin="round"/>')
        d, v = s['dati'][-1]
        g.append(f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="7" fill="{s["colore"]}"/>')
    leg = ''.join(f'<span class="k"><i style="background:{s["colore"]}"></i>{html.escape(s["nome"])}: '
                  f'<b>{num(s["dati"][-1][1], dec)}{html.escape(pn.get("unita", ""))}</b> '
                  f'<small>({etichetta(s["dati"][-1][0])})</small></span>' for s in pn['serie'])
    return (f'<div class="pt">{html.escape(pn.get("titolo", ""))}</div><div class="leg">{leg}</div>'
            f'<svg viewBox="0 0 {larg} {alt}" width="{larg}" height="{alt}" font-family="Inter">{"".join(g)}</svg>')


def main():
    spec = json.load(open(sys.argv[1]))
    n = len(spec['pannelli'])
    alt = {1: 720, 2: 300}[n]
    corpo = ''.join(pannello(p, 952, alt) for p in spec['pannelli'])
    pagina = f'''<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap" rel="stylesheet">
<style>*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;font-family:Inter,sans-serif;color:#11151c;display:flex;flex-direction:column}}
header{{background:#1240e0;color:#fff;height:96px;padding:0 64px;display:flex;align-items:center;justify-content:space-between;font-family:'Space Grotesk';font-weight:600}}
header .b{{font-size:32px}}header .d{{font-size:24px}}main{{flex:1;padding:48px 64px 0}}
h1{{font-family:'Space Grotesk';font-weight:600;font-size:56px;line-height:1.1;letter-spacing:-.5px}}
.sub{{color:#5b6472;font-size:25px;margin-top:16px;line-height:1.35}}.pt{{font-weight:600;font-size:25px;margin-top:26px;color:#3a4250}}
.leg{{display:flex;gap:34px;margin:10px 0 4px;font-size:24px}}.k i{{display:inline-block;width:30px;height:7px;border-radius:4px;vertical-align:middle;margin-right:10px}}
.k small{{color:#5b6472;font-size:20px}}
footer{{background:#eef1fb;height:130px;padding:0 64px;display:flex;align-items:center;justify-content:space-between;gap:24px}}
footer .f{{font-size:20px;color:#5b6472;line-height:1.45;max-width:690px}}footer .h{{font-family:'Space Grotesk';font-weight:600;font-size:30px;color:#1240e0}}</style></head><body>
<header><span class="b">{html.escape(spec["testata"])}</span><span class="d">{html.escape(spec["data"])}</span></header>
<main><h1>{html.escape(spec["titolo"])}</h1><div class="sub">{html.escape(spec.get("sottotitolo", ""))}</div>{corpo}</main>
<footer><div class="f">Fonti: {html.escape(spec["fonti"])}. Dati ufficiali verificati. Non è consulenza finanziaria.</div><div class="h">@greghoweinforma</div></footer></body></html>'''
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False) as f:
        f.write(pagina)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage({viewport:{width:1080,height:1350}});"
          f"await p.goto('file://{f.name}');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(500);"
          f"await p.screenshot({{path:{json.dumps(os.path.abspath(sys.argv[2]))}}});await b.close()}})()")
    subprocess.run(['node', '-e', js], check=True)
    os.unlink(f.name)


if __name__ == '__main__':
    main()
