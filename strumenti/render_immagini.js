// Genera le immagini delle bozze usando lo stesso disegno del pulsante "Condividi" della dashboard.
// Uso: node strumenti/render_immagini.js <cartella_output> '<json con elenco viste>'
// Vista (titolo facoltativo): {"nome":"globale","ctx":"globale","fmt":"1080x1350"} | {"ctx":"paese","eco":"US"} | {"ctx":"grafico","cat":"inflazione","range":60}
const {chromium} = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [out, json] = process.argv.slice(2);
  const viste = JSON.parse(json);
  const pagina = 'file://' + path.resolve(__dirname, '../output/dashboard.html');
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1280, height: 900}});
  const errori = []; p.on('pageerror', e => errori.push(e.message));
  await p.goto(pagina); await p.waitForTimeout(1500);
  fs.mkdirSync(out, {recursive: true});
  for (const v of viste) {
    if (v.eco) await p.click(`#tabs button[data-c="${v.eco}"]`);
    if (v.cat) await p.selectOption('#cat', v.cat);
    if (v.range) await p.click(`#range button[data-n="${v.range}"]`);
    await p.evaluate(t => { window.TITOLO_CARD = t || ''; }, v.titolo || '');
    await p.click(`[data-share="${v.ctx}"] >> nth=0`);
    await p.selectOption('#m-fmt', v.fmt || '1080x1350');
    await p.waitForTimeout(400);
    const src = await p.$eval('#m-img', i => i.src);
    fs.writeFileSync(path.join(out, v.nome + '.png'), Buffer.from(src.split(',')[1], 'base64'));
    await p.click('#m-close');
  }
  await b.close();
  if (errori.length) { console.error(errori); process.exit(1); }
  console.log('immagini:', viste.map(v => v.nome).join(', '));
})();
