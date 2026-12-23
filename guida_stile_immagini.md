# Stile delle immagini · @greghoweinforma

Scelto dall'utente il 23/12/2026, partendo dal prototipo output/bozze/2026-12-23/1-bce-tassi-v2.png.
Obiettivo: chi scorre deve capire in 3 secondi COSA SIGNIFICA il dato, non solo leggere numeri e percentuali.

Regole per ogni immagine (notizie, lezioni lampo, recap):
1. **Titolo che spiega, non che elenca.** Dice la conseguenza per chi legge.
   Sì: "La BCE alza i tassi, ma i risparmi perdono ancora". No: "BCE al 2,75%".
2. **Sottotitolo = la domanda o la chiave di lettura** in una riga ("chi vince decide se i soldi sul conto crescono davvero").
3. **Colori che parlano:** verde = buono per i risparmi/l'economia, rosso = cattivo. Nei grafici a due linee si colora
   lo spazio tra le linee ("riempi_tra") con la legenda in parole ("i risparmi guadagnano" / "i risparmi perdono").
4. **2-3 fumetti sul grafico** ("annotazioni") sui momenti chiave: una riga in grassetto con la data, una con i numeri,
   una con il significato ("La perdita più grande", "Oggi: ancora in perdita"). Sempre un fumetto su "Oggi".
5. **Riquadro "In parole semplici"** ("spiegazione") in fondo: 1-2 frasi da bar, con un esempio concreto in euro
   quando possibile (es. 1.000 € che comprano quanto 992 €).
6. **Recap e card a numeri** (strumenti/card_numeri.py): ogni riquadro ha "tono" (buono/cattivo/neutro) e una "nota"
   che dice cosa significa il numero, non solo da dove viene. Più il riquadro "In parole semplici".
7. Solo numeri dei dati verificati, con data o mese. Fumetti e riquadri non devono contenere cifre nuove
   che non siano anche nel testo del post.
8. Rileggere sempre l'immagine: nessun fumetto deve coprire il punto che indica o le linee importanti
   (si sposta con "pos": [x, y] da 0 a 1), nessun testo tagliato.

Strumenti:
- strumenti/card_linee.py: grafici a linee con "riempi_tra", "annotazioni" e "spiegazione" (vedi la docstring).
- strumenti/card_numeri.py: card a riquadri con "tono" e "spiegazione".
- strumenti/render_immagini.js: viste della dashboard. Usarla solo se poi la card resta chiara; altrimenti card dedicata.
