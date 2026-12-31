"""Storia Instagram a scene (1080x1920): il grafico si disegna un pezzo alla volta e la risposta arriva alla fine.

Uso: python3 strumenti/storia.py spec.json cartella_uscita

Produce nella cartella: storia.mp4 (video unico, da caricare come una storia) e scena-01.png, scena-02.png, ...
(le stesse scene come immagini, se preferisci più storie in sequenza).

spec.json:
{"marchio": "Lezione lampo", "fonti": "...",
 "grafico": {"da": "2021-01", "a": "2026-12", "ymin": -1, "ymax": 6, "unita": "%", "passo": 2 (righe orizzontali), "decimali": 0 (sull'asse), "passo_anni": 1 (anni sull'asse), "riferimenti": [{"valore", "testo", "x" (0-1, posizione del testo)}] (linee tratteggiate),
             "serie": [{"nome", "colore", "dati": [[mese, valore], ...]}]},
 "scene": [{"durata": secondi, "kicker", "titolo", "testo",
            "fino": "AAAA-MM" (fin dove si vede il grafico; assente = niente grafico),
            "fumetti": [{"data", "valore", "testo" (righe con \\n), "colore", "dx", "dy"}],
            "riquadro": {"etichetta", "valore", "nota", "colore", "conta_da": numero (il valore sale contando fino a "valore_num"), "suffisso": testo dopo il numero (predefinito " € al mese")},
            "catena": ["BCE", "Euribor", "Mutuo"] (facoltativo, al posto del grafico),
            "grande": testo gigante al centro, es. "587 €\n↓\n? €" (facoltativo, al posto del grafico)}]}
Passando da una scena all'altra il grafico si allunga in 1,2 secondi, così chi guarda vede la storia succedere.
I numeri vanno presi dai dati verificati o dalle stesse fonti ufficiali: lo script impagina e basta.
"""
import json, sys, os, subprocess, tempfile, shutil

FPS = 30
ANIM = 1.2

PAGINA = r'''<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">
<style>*{box-sizing:border-box;margin:0}
body{width:1080px;height:1920px;font-family:Inter,sans-serif;color:#11151c;background:linear-gradient(#f4f6fd,#ffffff 40%);overflow:hidden;position:relative}
.top{position:absolute;top:230px;left:64px;right:64px;display:flex;justify-content:space-between;align-items:center}
.pill{background:#1240e0;color:#fff;font-family:'Space Grotesk';font-weight:600;font-size:30px;padding:10px 24px;border-radius:40px}
.han{font-family:'Space Grotesk';font-weight:600;font-size:30px;color:#1240e0}
.txt{position:absolute;top:320px;left:64px;right:64px}
.k{font-family:'Space Grotesk';font-weight:600;font-size:30px;color:#d98e04;text-transform:uppercase;letter-spacing:1px}
h1{font-family:'Space Grotesk';font-weight:700;font-size:66px;line-height:1.08;margin-top:12px;letter-spacing:-.5px}
.t{font-size:36px;line-height:1.38;color:#3a4250;margin-top:20px;white-space:pre-line}
#g{position:absolute;left:40px;top:830px}
.leg{position:absolute;left:64px;top:770px;display:flex;gap:30px;font-size:27px;color:#3a4250}
.leg i{display:inline-block;width:30px;height:8px;border-radius:4px;vertical-align:middle;margin-right:10px}
.box{position:absolute;left:64px;right:64px;top:1400px;background:#fff;border-radius:24px;border-left:12px solid #1240e0;
     box-shadow:0 8px 30px rgba(17,21,28,.10);padding:26px 34px}
.box .e{font-size:30px;color:#5b6472}.box .v{font-family:'Space Grotesk';font-weight:700;font-size:92px;line-height:1.05}
.box .n{font-size:29px;color:#3a4250;margin-top:6px;line-height:1.3}
.cat{position:absolute;left:64px;right:64px;top:900px;display:flex;flex-direction:column;align-items:center;gap:20px}
.cat div{width:640px;text-align:center;font-family:'Space Grotesk';font-weight:700;font-size:54px;padding:30px;border-radius:24px;color:#fff}
.cat span{font-size:56px;color:#8a93a3}
.gr{position:absolute;left:64px;right:64px;top:820px;text-align:center;font-family:'Space Grotesk';font-weight:700;font-size:120px;line-height:1.25;white-space:pre-line;color:#1240e0}
.f{position:absolute;left:64px;right:64px;top:1660px;font-size:21px;color:#8a93a3;line-height:1.4}
</style></head><body>
<div class="top"><span class="pill" id="marchio"></span><span class="han">@greghoweinforma</span></div>
<div class="txt"><div class="k" id="k"></div><h1 id="h"></h1><div class="t" id="t"></div></div>
<div class="leg" id="leg"></div><svg id="g" width="1000" height="540"></svg><div class="gr" id="gr"></div><div class="cat" id="cat"></div>
<div class="box" id="box"><div class="e" id="be"></div><div class="v" id="bv"></div><div class="n" id="bn"></div></div>
<div class="f" id="f"></div>
<script>
const S = __SPEC__;
const G = S.grafico, W = 1000, H = 540, X0 = 24, X1 = 900, Y0 = 20, Y1 = 500;
const mesi = []; {let [a,b]=G.da.split('-').map(Number); const [c,d]=G.a.split('-').map(Number);
  while (a<c || (a==c && b<=d)) { mesi.push(`${a}-${String(b).padStart(2,'0')}`); b++; if (b>12){b=1;a++;} } }
const ix = m => mesi.indexOf(m);
const x = i => X0 + (X1-X0)*i/(mesi.length-1), y = v => Y0 + (Y1-Y0)*(G.ymax-v)/(G.ymax-G.ymin);
const fmt = v => v.toFixed(2).replace('.',',').replace('-','−');
const esc = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;');
document.getElementById('marchio').textContent = S.marchio;
document.getElementById('f').textContent = 'Fonti: ' + S.fonti + '. Dati ufficiali verificati. Non è consulenza finanziaria.';
function disegna(scena, fino, valoreBox) {
  document.getElementById('k').textContent = scena.kicker || '';
  document.getElementById('h').textContent = scena.titolo || '';
  document.getElementById('t').textContent = scena.testo || '';
  document.getElementById('gr').textContent = scena.grande || '';
  const gr = document.getElementById('gr'); gr.style.top = (scena.grande_top || 820) + 'px'; gr.style.fontSize = (scena.grande_dim || 120) + 'px';
  const g = document.getElementById('g'), leg = document.getElementById('leg'), cat = document.getElementById('cat');
  cat.innerHTML = (scena.catena || []).map((c,i)=>`<div style="background:${['#1f4fe0','#d98e04','#d1323b'][i%3]}">${esc(c)}</div>`).join('<span>↓</span>');
  if (fino == null) { g.innerHTML=''; leg.innerHTML=''; }
  else {
    let s = '';
    const P = G.passo || 2;
    for (let v = Math.ceil(G.ymin/P - 1e-9)*P; v <= G.ymax + 1e-9; v = Math.round((v + P)*1e6)/1e6)
      s += `<line x1="${X0}" x2="${X1}" y1="${y(v)}" y2="${y(v)}" stroke="${v==0?'#11151c':'#e5e7eb'}" stroke-width="${v==0?2:1.5}"/>`
         + `<text x="${X1+14}" y="${y(v)+9}" font-size="26" fill="#5b6472">${v.toFixed(G.decimali||0).replace('.',',')}${G.unita}</text>`;
    for (const r of (G.riferimenti||[])) s += `<line x1="${X0}" x2="${X1}" y1="${y(r.valore)}" y2="${y(r.valore)}" stroke="#5b6472" stroke-width="2.5" stroke-dasharray="10 8"/><text x="${X0+8+(X1-X0)*(r.x||0)}" y="${y(r.valore)-12}" font-size="26" fill="#3a4250">${r.testo}</text>`;
    for (const m of mesi) if (m.endsWith('-01') && (+m.slice(0,4) - +mesi[0].slice(0,4)) % (G.passo_anni || 1) == 0) s += `<text x="${x(ix(m))}" y="${H-4}" font-size="26" fill="#5b6472" text-anchor="${ix(m)==0?'start':'middle'}">${m.slice(0,4)}</text>`;
    let legenda = '';
    for (const se of G.serie) {
      const pts = se.dati.filter(d => ix(d[0]) >= 0 && ix(d[0]) <= fino);
      if (!pts.length) continue;
      s += `<polyline fill="none" stroke="${se.colore}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" points="${pts.map(d=>x(ix(d[0]))+','+y(d[1])).join(' ')}"/>`;
      const u = pts[pts.length-1]; s += `<circle cx="${x(ix(u[0]))}" cy="${y(u[1])}" r="10" fill="${se.colore}"/>`;
      legenda += `<span><i style="background:${se.colore}"></i>${esc(se.nome)}</span>`;
    }
    for (const fu of (scena.fumetti || [])) {
      const px = x(ix(fu.data)), py = y(fu.valore), righe = fu.testo.split('\n');
      const bw = Math.max(...righe.map(r => r.length)) * 15.5 + 40, bh = righe.length * 38 + 26;
      let bx = Math.min(Math.max(px + (fu.dx||0) - bw/2, 4), X1 - bw), by = py + (fu.dy||-150);
      s += `<line x1="${px}" y1="${py}" x2="${bx+bw/2}" y2="${by + (by<py?bh:0)}" stroke="${fu.colore}" stroke-width="3"/>`
         + `<circle cx="${px}" cy="${py}" r="13" fill="#fff" stroke="${fu.colore}" stroke-width="5"/>`
         + `<rect x="${bx}" y="${by}" width="${bw}" height="${bh}" rx="14" fill="#fff" stroke="${fu.colore}" stroke-width="3"/>`;
      righe.forEach((r,i) => s += `<text x="${bx+20}" y="${by+46+i*38}" font-size="29" font-weight="${i?400:700}" fill="${i?'#11151c':fu.colore}">${esc(r)}</text>`);
    }
    g.innerHTML = s; leg.innerHTML = legenda;
  }
  const b = scena.riquadro, box = document.getElementById('box');
  box.style.display = b ? 'block' : 'none';
  if (b) {
    box.style.borderLeftColor = b.colore || '#1240e0';
    document.getElementById('be').textContent = b.etichetta || '';
    document.getElementById('bv').textContent = valoreBox != null ? Math.round(valoreBox).toLocaleString('it-IT') + (b.suffisso ?? ' € al mese') : b.valore;
    document.getElementById('bv').style.color = b.colore || '#11151c';
    document.getElementById('bn').textContent = b.nota || '';
  }
}
window.disegna = disegna; window.ixm = ix;
</script></body></html>'''


def main():
    spec = json.load(open(sys.argv[1]))
    out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp()
    html_path = os.path.join(tmp, 'storia.html')
    open(html_path, 'w').write(PAGINA.replace('__SPEC__', json.dumps(spec, ensure_ascii=False)))
    # elenco dei fotogrammi: (scena, fino come indice o None, valore riquadro o None, durata)
    mesi_idx = {}
    piano, prec = [], None
    js = ["const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();",
          "const p=await b.newPage({viewport:{width:1080,height:1920}});",
          f"await p.goto('file://{html_path}');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(600);",
          "const shot=async(i,s,f,v,path)=>{await p.evaluate(([s,f,v])=>disegna(window.S_SC[s],f,v),[s,f,v]);await p.screenshot({path});};",
          f"await p.evaluate((sc)=>{{window.S_SC=sc}}, {json.dumps(spec['scene'], ensure_ascii=False)});",
          "const ix=async m=>m==null?null:await p.evaluate(m=>window.ixm(m),m);"]
    n = 0
    concat = []
    for k, sc in enumerate(spec['scene']):
        fino = sc.get('fino')
        js.append(f"var f{k}=await ix({json.dumps(fino)});")
        b = sc.get('riquadro') or {}
        anim_grafico = fino is not None and prec is not None and prec != fino
        anim_numero = 'conta_da' in b
        if anim_grafico or anim_numero:
            passi = int(ANIM * FPS)
            for j in range(1, passi + 1):
                t = j / passi
                fexpr = f"Math.round(fp+(f{k}-fp)*{t:.4f})" if anim_grafico else f"f{k}"
                vexpr = f"{b['conta_da'] + (b['valore_num'] - b['conta_da']) * t:.2f}" if anim_numero else "null"
                path = os.path.join(tmp, f'a{n:05d}.png')
                js.append(f"await shot(0,{k},{fexpr},{vexpr},{json.dumps(path)});")
                concat.append((path, 1 / FPS)); n += 1
        path = os.path.join(out, f'scena-{k + 1:02d}.png')
        js.append(f"await shot(0,{k},f{k},null,{json.dumps(path)});")
        concat.append((path, sc['durata'] - (ANIM if (anim_grafico or anim_numero) else 0)))
        js.append(f"var fp=f{k}==null?fp:f{k};" if k else f"var fp=f{k};")
        prec = fino if fino is not None else prec
    js.append("await b.close()})()")
    subprocess.run(['node', '-e', '\n'.join(js)], check=True)
    lista = os.path.join(tmp, 'lista.txt')
    with open(lista, 'w') as fh:
        for p, d in concat:
            fh.write(f"file '{p}'\nduration {d:.4f}\n")
        fh.write(f"file '{concat[-1][0]}'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lista,
                    '-vf', f'fps={FPS},format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                    '-movflags', '+faststart', os.path.join(out, 'storia.mp4')], check=True)
    shutil.rmtree(tmp)
    print(f"{len(spec['scene'])} scene, {sum(s['durata'] for s in spec['scene']):.1f} secondi")


if __name__ == '__main__':
    main()
