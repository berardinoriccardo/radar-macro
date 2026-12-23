# Lezioni lampo · @greghoweinforma

Ogni mattina, oltre alle bozze sulle notizie, l'aggiornamento automatico prepara UNA lezione lampo:
un post educativo breve, come "Cos'è l'inversione della curva dei tassi" dell'11/12/2026.

Regole:
- Si prende il primo argomento di "Da fare". Si può anticipare un argomento più in basso solo se il dato del giorno
  lo rende attuale (es. esce l'inflazione → "Effetto base"), e va detto nel resoconto.
- Formato: definizione semplice in 2 righe, 3 punti chiave, un esempio con i numeri attuali o storici dei dati
  verificati (con mese di riferimento), un collegamento ai 4 pilastri della finanza personale quando ha senso,
  domanda finale per i commenti, "non è consulenza finanziaria", firma. Versione lunga + versione X sotto i 270 caratteri.
- Immagine: il grafico indicato, generato con strumenti/render_immagini.js e riletto prima di proporlo.
  Se il grafico standard non mostra il concetto, si può fare una card dedicata nello stesso stile
  (strumenti/card_tasso_reale.py per il tasso reale; strumenti/card_linee.py per qualsiasi grafico a linee da una specifica JSON).
- Solo numeri presenti nei dati verificati. Le spiegazioni di concetto non devono inventare cifre.
- Dopo l'uso, l'argomento passa in "Fatte" con la data. L'utente può aggiungere, togliere o riordinare gli argomenti.

## Da fare

1. **Soft landing e hard landing: come "atterra" l'economia quando la banca centrale alza i tassi.** Esempi USA 2022-2025 (morbido) e 2008-2009 (duro). Immagine: paese US.
2. **Lo spread high yield: il termometro della paura sul credito.** Grafico: credito.
3. **Il VIX, "indice della paura": cosa misura e cosa no.** Grafico: rischio.
4. **Come i tassi della banca centrale arrivano al tuo mutuo.** Grafico: tasso_policy. Pilastro: debiti.
5. **Il PIL: cosa misura e come si legge la crescita.** Grafico: pil.
6. **Euro/dollaro: cosa muove il cambio e cosa cambia per chi investe in USA.** Grafico: cambio. Pilastro: investimenti.
7. **Perché la Cina ha un'inflazione così bassa.** Deflazione e i suoi rischi. Grafico: inflazione.
8. **La massa monetaria M3: quanta moneta gira nell'Eurozona.** Grafico: moneta.
9. **Curva a 10 anni meno 3 mesi: la "sorella" della curva 10-2.** Grafico: curva_3m.
10. **Inflazione e potere d'acquisto: quanto vale 1.000 € tra 10 anni.** Pilastro: pianificazione. Grafico: inflazione.
11. **Disoccupazione e salari: perché il lavoro decide i tassi.** Grafico: disoccupazione.

## Fatte

- 11/12/2026 · **Cos'è l'inversione della curva dei tassi** (output/bozze/2026-12-11, bozza 3).
- 14/12/2026 · **Il tasso reale: perché conta per i tuoi risparmi** (output/bozze/2026-12-14, bozza 1).
- 15/12/2026 · **Inflazione "headline" e "core": perché la Fed guarda la seconda** (output/bozze/2026-12-15, bozza 2).
- 16/12/2026 · **Effetto base e variazione annua** (output/bozze/2026-12-16, bozza 2).
- 17/12/2026 · **La regola di Sahm: l'allarme recessione dal mercato del lavoro** (output/bozze/2026-12-17, bozza 2).
- 18/12/2026 · **QE e QT: quando la banca centrale stampa o ritira moneta** (output/bozze/2026-12-18, bozza 2).
- 21/12/2026 · **Le 4 fasi del ciclo economico** (output/bozze/2026-12-21, bozza 1; card con strumenti/card_linee.py, CLI USA dal 2019).
- 22/12/2026 · **L'indicatore anticipatore OCSE (CLI)** (output/bozze/2026-12-22, bozza 2; card a due pannelli CLI e produzione industriale USA 2006-2010).
- 23/12/2026 · **Stagflazione, spiegata semplice, e come si innesta nello scenario attuale** (output/bozze/2026-12-23, bozza 2; su richiesta dell'utente, al posto del confronto soft/hard landing; card con strumenti/card_numeri.py). Soft e hard landing restano da trattare: vedi "Da fare".
