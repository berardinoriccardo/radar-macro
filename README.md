# Radar macro: 4 agenti per la divulgazione finanziaria

Pipeline che scarica dati ufficiali delle banche centrali e delle istituzioni internazionali,
li verifica, ne ricava la fase del ciclo e gli scenari, e li impagina in una dashboard
con pulsante di condivisione per i social.

```
Agente 1 Raccolta  ->  Agente 2 Verifica  ->  Agente 3 Analisi  ->  Agente 4 Dashboard
 (API ufficiali)       (anti-allucinazione)    (regole esplicite)     (HTML + post social)
```

## Avvio

```bash
pip install requests
```

```bash
python3 esegui_pipeline.py
```

Il risultato è `output/dashboard.html`: un file unico, apribile nel browser o pubblicabile su
qualunque hosting statico (GitHub Pages, Netlify...). `python3 esegui_pipeline.py --offline`
rigenera analisi e pagina senza riscaricare i dati.

## Le fonti

| Fonte | Cosa fornisce |
|---|---|
| BCE (data-api.ecb.europa.eu) | tasso sui depositi, inflazione core, disoccupazione, curva AAA, bilancio Eurosistema, PIL, M3, EUR/USD |
| FRED, Federal Reserve di St. Louis | Fed Funds, CPI, Core PCE, disoccupazione, curva, bilancio Fed, PIL, spread HY, VIX, S&P 500, bilancio BoJ, inflazione Eurostat |
| OCSE (sdmx.oecd.org) | indicatori anticipatori (CLI) di USA, Germania, Cina, Giappone, UK e G20; tassi e rendimenti di Cina, Giappone, UK; inflazione di Cina e UK |
| FMI (World Economic Outlook) | crescita, inflazione, disoccupazione con previsioni |
| Banca Mondiale | solo come seconda fonte per i controlli incrociati |

La Banca Popolare Cinese non pubblica un'API aperta: per la Cina si usano i dati OCSE e FMI.

## Cosa controlla l'agente verificatore

1. **Provenienza**: solo host ufficiali in whitelist (`config.HOST_UFFICIALI`).
2. **Integrità**: dati presenti, numerici, date in ordine.
3. **Plausibilità**: valori entro intervalli sensati per categoria.
4. **Freschezza**: dato oltre il limite = avviso; oltre 3 volte il limite = serie interrotta e **respinta**.
5. **Salti anomali**: ultima variazione oltre 6 deviazioni standard.
6. **Doppia fonte**: 10 confronti tra fonti indipendenti (es. tasso BCE da BCE e da FRED,
   inflazione USA da BLS e da FMI, inflazione cinese da OCSE e Banca Mondiale).

Le serie respinte non arrivano all'analisi. Nella prima esecuzione sono state respinte
l'inflazione giapponese (l'OCSE la aggiorna solo fino al 2021) e l'inflazione core
dell'Eurozona (la serie BCE è ferma a dicembre 2025).

## Come ragiona l'agente di analisi

Solo regole esplicite, ognuna legata alla serie, al valore e alla data che l'hanno attivata:
orologio del ciclo OCSE, regola di Sahm, inversione della curva, direzione dei tassi a 6 mesi,
tasso reale, QE/QT dal bilancio della banca centrale, inflazione rispetto al target.
I punteggi degli scenari (espansione, atterraggio morbido, rallentamento, recessione,
stagflazione, ripresa) pesano gli indizi: **non sono probabilità**. Le regole sono in
`agenti/agente3_analisi.py` e si possono modificare.

## Personalizzare

- `config.py`: serie, paesi, controlli incrociati, `FIRMA_SOCIAL` (es. `@iltuoprofilo`) e
  `LINK_PUBBLICO` (l'indirizzo della dashboard da mettere nei post).
- `agenti/modello_dashboard.html`: aspetto della pagina e delle immagini social.
- `guida_stile_immagini.md`: lo stile delle immagini dei post (titolo che spiega, verde/rosso, fumetti, "In parole semplici"); `strumenti/card_linee.py` e `strumenti/card_numeri.py` le generano.

## Condivisione

Ogni sezione ha un pulsante "Condividi" che prepara:
- un'**immagine** in 4 formati (4:5 Instagram/Facebook, 1:1, 16:9 X/LinkedIn, 9:16 Storie);
- un **testo** modificabile, con i dati, una domanda per stimolare i commenti, le fonti,
  l'avviso "non è consulenza finanziaria" e gli hashtag;
- link diretti a X, LinkedIn, Threads, WhatsApp, Telegram (e Facebook/Reddit se si indica un link).

Instagram e TikTok non accettano testo tramite link: si copia il testo e si carica l'immagine dall'app.

## Aggiornamento del mattino

- `richieste_in_sospeso.md`: richieste extra per un giorno preciso (es. una bozza su un tema).
- `lezioni_lampo.md`: calendario delle lezioni lampo educative, una per mattina, in ordine. Puoi aggiungere o riordinare gli argomenti.
- `output/bozze/AAAA-MM-GG/`: bozze del giorno (`bozze.md`, con le fonti) e, dopo l'approvazione, `approvati.md` (testo pulito).
