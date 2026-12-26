"""Card social "la settimana in N numeri" (fino a 6 riquadri), nello stile del Radar macro.

Uso: python3 strumenti/card_numeri.py spec.json uscita.png

spec.json: {"testata", "data", "titolo", "sottotitolo", "fonti",
            "riquadri": [{"etichetta", "valore", "nota", "tono"}, ...], "spiegazione": {"titolo", "testo"}, "decorazioni"}
"tono" (facoltativo): "buono" (verde), "cattivo" (rosso) o "neutro": colora il riquadro, così si capisce subito
se il numero è una buona o una cattiva notizia. La "nota" deve dire cosa significa il numero, non solo da dove viene.
"spiegazione" (facoltativo): riquadro "In parole semplici" in fondo.
I numeri vanno presi dai dati verificati: lo script impagina e basta.
"""
import json, sys, html, subprocess, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from card_linee import DECORAZIONI   # "decorazioni": "natale" = cappello e alberello, come nelle card a linee


def main():
    s = json.load(open(sys.argv[1]))
    e = html.escape
    sp = s.get('spiegazione')
    dec = DECORAZIONI.get(s.get('decorazioni'), {})
    riquadri = ''.join(f'<div class="t {r.get("tono", "")}"><div class="l">{e(r["etichetta"])}</div><div class="v">{e(r["valore"])}</div>'
                       f'<div class="n">{e(r["nota"])}</div></div>' for r in s['riquadri'])
    pagina = f'''<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap" rel="stylesheet">
<style>*{{box-sizing:border-box;margin:0}}body{{width:1080px;height:1350px;font-family:Inter,sans-serif;color:#11151c;display:flex;flex-direction:column}}
header{{background:#1240e0;color:#fff;height:96px;padding:0 64px;display:flex;align-items:center;justify-content:space-between;font-family:'Space Grotesk';font-weight:600}}
header .b{{font-size:32px}}header .d{{font-size:24px}}main{{flex:1;padding:52px 64px 0}}
h1{{font-family:'Space Grotesk';font-weight:600;font-size:58px;line-height:1.1;letter-spacing:-.5px}}
.sub{{color:#5b6472;font-size:25px;margin-top:18px;line-height:1.35}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:40px}}
.t{{border:1.5px solid #dfe3ec;border-radius:16px;padding:24px 28px;height:216px;display:flex;flex-direction:column}}
.l{{font-size:23px;font-weight:600;color:#3a4250}}.v{{font-family:'Space Grotesk';font-weight:600;font-size:62px;color:#1240e0;margin-top:18px;line-height:1}}
.n{{font-size:21px;color:#5b6472;margin-top:auto;line-height:1.35}}
.t.buono{{border-left:8px solid #0f8f7e}}.t.buono .v{{color:#0f8f7e}}.t.cattivo{{border-left:8px solid #d1323b}}.t.cattivo .v{{color:#d1323b}}
.t.neutro{{border-left:8px solid #8a93a6}}
.sp{{background:#fff7e6;border-left:8px solid #d98e04;border-radius:12px;padding:16px 24px;margin-top:22px}}
.spt{{font-family:'Space Grotesk';font-weight:600;font-size:24px;color:#9a6300}}.spx{{font-size:22px;line-height:1.4;margin-top:4px}}
{('.grid{margin-top:26px;gap:16px}.t{height:196px;padding:20px 26px}.v{font-size:52px;margin-top:12px}' if sp else '')}
footer{{background:#eef1fb;height:130px;padding:0 64px;display:flex;align-items:center;justify-content:space-between;gap:24px}}
footer .f{{font-size:20px;color:#5b6472;line-height:1.45;max-width:690px}}footer .h{{font-family:'Space Grotesk';font-weight:600;font-size:30px;color:#1240e0}}{dec.get("css", "")}</style></head><body>
<header><span class="b">{e(s["testata"])}</span><span class="d">{e(s["data"])}</span></header>
<main><h1>{dec.get("h1", "")}{e(s["titolo"])}</h1><div class="sub">{e(s.get("sottotitolo", ""))}</div><div class="grid">{riquadri}</div>{(f'<div class="sp"><div class="spt">{e(sp.get("titolo", "In parole semplici"))}</div><div class="spx">{e(sp["testo"])}</div></div>') if sp else ''}</main>
<footer><div class="f">Fonti: {e(s["fonti"])}. Dati ufficiali verificati. Non è consulenza finanziaria.</div><div class="h">{dec.get("footer", "")}@greghoweinforma</div></footer></body></html>'''
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False) as f:
        f.write(pagina)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage({viewport:{width:1080,height:1350}});"
          f"await p.goto('file://{f.name}');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(500);"
          "const n=await p.evaluate(()=>[...document.querySelectorAll('.n,.l')].filter(e=>e.scrollHeight>e.clientHeight+2||e.getBoundingClientRect().height>60).length);"
          "if(n)console.error('ATTENZIONE: '+n+' testi vanno a capo più del previsto');"
          f"await p.screenshot({{path:{json.dumps(os.path.abspath(sys.argv[2]))}}});await b.close()}})()")
    subprocess.run(['node', '-e', js], check=True)
    os.unlink(f.name)


if __name__ == '__main__':
    main()
