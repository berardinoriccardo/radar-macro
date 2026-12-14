"""Card social "tasso reale" (tasso ufficiale - inflazione) per Fed e BCE, dai dati verificati.
Uso: python3 strumenti/card_tasso_reale.py <file_html_uscita> <data_testata>"""
import json, sys, html
d = {x['id']: x for x in json.load(open('dati/verificati/serie.json'))}
def reale(t, i, da='2019-01'):
    T, I = dict(d[t]['osservazioni']), dict(d[i]['osservazioni'])
    return [(m, T[m] - I[m]) for m in sorted(T) if m in I and m >= da]
serie = [('Fed (USA)', '#1f4fe0', reale('us_tasso', 'us_cpi')), ('BCE (Eurozona)', '#d98e04', reale('ea_tasso', 'ea_hicp'))]
mesi = sorted({m for _, _, s in serie for m, _ in s})
idx = {m: k for k, m in enumerate(mesi)}
X0, X1, Y0, Y1 = 64, 900, 30, 720            # area del grafico nell'SVG (960 x 780)
lo, hi = -11.5, 3.0
x = lambda m: X0 + (X1 - X0) * idx[m] / (len(mesi) - 1)
y = lambda v: Y0 + (Y1 - Y0) * (hi - v) / (hi - lo)
it = lambda v: f"{v:+.1f}".replace('.', ',').replace('+0,0', '0,0').replace('-', '−')
mesi_it = 'gen feb mar apr mag giu lug ago set ott nov dic'.split()
lab = lambda m: f"{mesi_it[int(m[5:]) - 1]} {m[:4]}"
g = [f'<rect x="{X0}" y="{y(0)}" width="{X1-X0}" height="{Y1-y(0)}" fill="#fbeeee"/>']
for v in (3, 0, -3, -6, -9):
    g.append(f'<line x1="{X0}" x2="{X1}" y1="{y(v)}" y2="{y(v)}" stroke="{"#11151c" if v==0 else "#dfe3ec"}" stroke-width="{2 if v==0 else 1.5}"/>')
    g.append(f'<text x="{X1+12}" y="{y(v)+8}" font-size="22" fill="{"#11151c" if v==0 else "#5b6472"}">{"0" if v==0 else it(v)}</text>')
g.append(f'<text x="{X1-14}" y="{Y1-18}" font-size="22" fill="#a3343a" text-anchor="end">sotto 0: tasso reale negativo</text>')
for anno in ('2019', '2020', '2021', '2022', '2023', '2024', '2025', '2026'):
    m = anno + '-01'
    if m in idx:
        g.append(f'<text x="{x(m)}" y="{Y1+36}" font-size="21" fill="#5b6472" text-anchor="middle">{anno}</text>')
for nome, col, s in serie:
    pezzi, cur, prec = [], [], None
    for m, v in s:                                  # interrompe la linea dove manca un mese
        if prec is not None and idx[m] != idx[prec] + 1:
            pezzi.append(cur); cur = []
        cur.append(f"{x(m):.1f},{y(v):.1f}"); prec = m
    pezzi.append(cur)
    for p in pezzi:
        g.append(f'<polyline points="{" ".join(p)}" fill="none" stroke="{col}" stroke-width="4" stroke-linejoin="round"/>')
    m, v = s[-1]
    g.append(f'<circle cx="{x(m)}" cy="{y(v)}" r="7" fill="{col}"/>')
    mn = min(s, key=lambda t: t[1])
    g.append(f'<circle cx="{x(mn[0])}" cy="{y(mn[1])}" r="6" fill="#fff" stroke="{col}" stroke-width="3"/>')
    dx = 12 if nome.startswith('BCE') else -12
    g.append(f'<text x="{x(mn[0])+dx}" y="{y(mn[1])+30}" font-size="21" fill="{col}" font-weight="600" text-anchor="{"start" if dx>0 else "end"}">minimo {it(mn[1])} ({lab(mn[0])})</text>')
ult = {nome: s[-1] for nome, _, s in serie}
it2 = lambda v: f"{v:+.2f}".replace('.', ',').replace('-', '−')
leg = ''.join(f'<span class="k"><i style="background:{c}"></i>{n}: <b>{it2(ult[n][1])}</b> <small>({lab(ult[n][0])})</small></span>' for n, c, _ in serie)
svg = f'<svg viewBox="0 0 960 780" width="960" height="780" font-family="Inter">{"".join(g)}</svg>'
pagina = f'''<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap" rel="stylesheet">
<style>*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;font-family:Inter,sans-serif;color:#11151c;display:flex;flex-direction:column}}
header{{background:#1240e0;color:#fff;height:96px;padding:0 64px;display:flex;align-items:center;justify-content:space-between;font-family:'Space Grotesk';font-weight:600}}
header .b{{font-size:32px}}header .d{{font-size:24px}}main{{flex:1;padding:52px 64px 0}}
h1{{font-family:'Space Grotesk';font-weight:600;font-size:58px;line-height:1.1;letter-spacing:-.5px}}
.sub{{color:#5b6472;font-size:26px;margin-top:18px;line-height:1.35}}.leg{{display:flex;gap:36px;margin:30px 0 6px;font-size:25px}}
.k i{{display:inline-block;width:30px;height:7px;border-radius:4px;vertical-align:middle;margin-right:10px}}.k small{{color:#5b6472;font-size:21px}}
footer{{background:#eef1fb;height:130px;padding:0 64px;display:flex;align-items:center;justify-content:space-between;gap:24px}}
footer .f{{font-size:20px;color:#5b6472;line-height:1.45;max-width:690px}}footer .h{{font-family:'Space Grotesk';font-weight:600;font-size:30px;color:#1240e0}}</style></head><body>
<header><span class="b">Radar macro · Lezione lampo</span><span class="d">{html.escape(sys.argv[2])}</span></header>
<main><h1>Il tasso reale: perché conta per i tuoi risparmi</h1>
<div class="sub">Tasso ufficiale della banca centrale meno inflazione annua, in punti percentuali, medie mensili</div>
<div class="leg">{leg}</div>{svg}</main>
<footer><div class="f">Fonti: Federal Reserve, U.S. BLS, BCE, Eurostat. Dati ufficiali verificati. Non è consulenza finanziaria.</div><div class="h">@greghoweinforma</div></footer></body></html>'''
open(sys.argv[1], 'w').write(pagina)
print({n: (m, round(v, 2)) for n, (m, v) in ult.items()})
