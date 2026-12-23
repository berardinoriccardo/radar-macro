"""AGENTE 2 — Verifica delle fonti (anti-allucinazione).

Si mette tra la raccolta e l'analisi. Nessun numero arriva all'analista o alla
dashboard senza essere passato da qui. Per ogni serie controlla:

  1. Provenienza   — l'URL è di un host ufficiale in whitelist ed è registrato.
  2. Integrità     — ci sono dati, sono numeri finiti, le date sono in ordine.
  3. Plausibilità  — i valori stanno in un intervallo sensato per la categoria.
  4. Freschezza    — l'ultimo dato non è più vecchio del previsto per la frequenza.
  5. Salti anomali — l'ultima variazione non è un outlier estremo rispetto alla storia.
  6. Doppia fonte  — dove possibile, confronta il dato con una seconda fonte ufficiale.

Esito per serie: OK, ATTENZIONE (usabile, con avviso) o RESPINTO (scartato).
"""
from __future__ import annotations

import math
import statistics
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from agenti.comune import GREZZI, VERIFICATI, adesso_iso, carica_json, salva_json  # noqa: E402

# Intervalli plausibili (min, max) per categoria: fuori da qui il dato è sospetto.
PLAUSIBILE = {
    "tasso_policy": (-1.5, 25), "inflazione": (-10, 30), "inflazione_core": (-5, 20),
    "disoccupazione": (0.5, 30), "curva": (-5, 5), "curva_3m": (-6, 6), "pil": (-15, 20),
    "attivita": (-25, 25), "credito": (1, 25), "rischio": (5, 90), "cli": (85, 115),
    "rendimento_10a": (-1.5, 20), "moneta": (-10, 30), "cambio": (0.5, 10), "mercato": (500, 20000),
    "bilancio_bc": (1e5, 1e8),
}
# Giorni massimi tra la data di riferimento dell'ultimo dato e oggi.
FRESCHEZZA = {"D": 10, "W": 21, "M": 110, "Q": 200}


def _eta_giorni(d: str) -> int:
    return (date.today() - date.fromisoformat(d[:10] if len(d) > 7 else d + "-01")).days


def controlla_serie(r: dict) -> list[dict]:
    esiti = []

    def esito(nome, ok, dettaglio, grave=False):
        esiti.append({"controllo": nome, "esito": "ok" if ok else ("respinto" if grave else "attenzione"),
                      "dettaglio": dettaglio})

    host = urlparse(r.get("api_url", "")).hostname
    esito("Provenienza", host in config.HOST_UFFICIALI,
          f"host {host}" + ("" if host in config.HOST_UFFICIALI else " non in whitelist"), grave=True)

    if r.get("copia_precedente"):
        cp = r["copia_precedente"]
        esito("Aggiornamento", False, f"fonte non raggiungibile oggi ({cp['motivo'][:80]}): "
              f"dati del download del {cp['scaricato_il'][:10]}")

    oss = r.get("osservazioni") or []
    if r.get("errore") or not oss:
        esito("Integrità", False, r.get("errore") or "nessun dato", grave=True)
        return esiti
    valori = [v for _, v in oss]
    finiti = all(isinstance(v, (int, float)) and math.isfinite(v) for v in valori)
    ordinati = all(oss[i][0] < oss[i + 1][0] for i in range(len(oss) - 1))
    esito("Integrità", finiti and ordinati, f"{len(oss)} osservazioni mensili, dal {oss[0][0]} al {oss[-1][0]}",
          grave=not finiti)

    # mesi mancanti negli ultimi 3 anni: i buchi falsano variazioni e medie
    def _succ(m):
        a, mm = int(m[:4]), int(m[5:7]) + 1
        return f"{a + (mm > 12):04d}-{(mm - 1) % 12 + 1:02d}"
    passo = 3 if r["freq_nativa"] == "Q" else 1
    mesi = [m for m, _ in oss[-36 // passo:]]
    buchi = []
    for x, y in zip(mesi, mesi[1:]):
        atteso = x
        for _ in range(passo):
            atteso = _succ(atteso)
        while atteso < y:
            buchi.append(atteso)
            for _ in range(passo):
                atteso = _succ(atteso)
    esito("Continuità", not buchi, "nessun periodo mancante negli ultimi 3 anni" if not buchi
          else f"periodi senza dato: {', '.join(buchi)} (mancanti nella fonte, o variazione annua non calcolabile perché manca il mese di confronto)")

    lo, hi = PLAUSIBILE.get(r["categoria"], (-1e12, 1e12))
    fuori = [(m, v) for m, v in oss[-36:] if not lo <= v <= hi]
    esito("Plausibilità", not fuori,
          f"ultimi 36 mesi entro [{lo}, {hi}]" if not fuori else f"{len(fuori)} valori fuori intervallo, es. {fuori[-1]}",
          grave=bool(fuori))

    ultimo = r["ultimo_nativo"]["data"]
    eta = _eta_giorni(ultimo)
    limite = FRESCHEZZA[r["freq_nativa"]]
    # per serie trasformate in a/a la data di riferimento è il mese, conta l'ultimo mese pubblicato
    # oltre 3 volte il limite la serie è considerata interrotta: respinta, non solo segnalata
    esito("Freschezza", eta <= limite,
          f"ultimo dato {ultimo} ({eta} giorni fa, limite {limite})" + (" — serie interrotta" if eta > 3 * limite else ""),
          grave=eta > 3 * limite)

    if len(valori) > 30:
        diffs = [valori[i + 1] - valori[i] for i in range(len(valori) - 1)]
        sd = statistics.pstdev(diffs[:-1]) or 1e-9
        z = abs(diffs[-1] - statistics.fmean(diffs[:-1])) / sd
        esito("Salti anomali", z < 6, f"ultima variazione a {z:.1f} deviazioni standard dalla media storica")
    return esiti


def _media_anno(oss, anno):
    vals = [v for m, v in oss if m.startswith(str(anno))]
    return sum(vals) / len(vals) if len(vals) == 12 else None


def controlli_incrociati(serie: dict, controlli: dict, fmi: dict) -> dict[str, dict]:
    out = {}
    for c in config.CONTROLLI_INCROCIATI:
        chiave = c.get("id", c["serie"])  # una serie può avere più controlli: ognuno ha la sua chiave
        r = serie.get(c["serie"])
        alt = controlli.get(chiave, {})
        base = {"controllo": "Doppia fonte", "descrizione": c["descr"]}
        if not r or not r.get("osservazioni"):
            continue
        try:
            if c["tipo"] in ("ultimo", "ultimo_rel"):
                a, b = r["ultimo_nativo"], alt["ultimo_nativo"]
                diff = abs(a["valore"] - b["valore"])
                if c["tipo"] == "ultimo_rel":
                    diff = diff / abs(a["valore"]) * 100
                dett = f"{a['valore']:,.2f} ({a['data']}) vs {b['valore']:,.2f} ({b['data']}), scarto {diff:.2f}"
                if a["data"][:10] != b["data"][:10] and diff > c["tolleranza"]:
                    dett += " — date diverse, confronto indicativo"
                    ok = diff <= c["tolleranza"] * 3
                else:
                    ok = diff <= c["tolleranza"]
            elif c["tipo"] == "sovrapposizione":
                d2 = dict(alt["osservazioni"])
                comuni = [(m, v, d2[m]) for m, v in r["osservazioni"] if m in d2][-24:]
                if not comuni:
                    raise ValueError("nessun mese in comune")
                diff = max(abs(v - w) for _, v, w in comuni)
                ok = diff <= c["tolleranza"]
                dett = f"{len(comuni)} mesi in comune fino al {comuni[-1][0]}, scarto massimo {diff:.2f} p.p."
            elif c["tipo"] == "direzione":
                # stessa direzione mese per mese negli ultimi 6 mesi in comune; variazioni sotto la tolleranza contano come "ferma"
                d2 = dict(alt["osservazioni"])
                comuni = [(m, v, d2[m]) for m, v in r["osservazioni"] if m in d2][-7:]
                if len(comuni) < 4:
                    raise ValueError("troppo pochi mesi in comune")
                def segno(x):
                    return 0 if abs(x) < c["tolleranza"] else (1 if x > 0 else -1)
                coppie = [(segno(comuni[i][1] - comuni[i - 1][1]), segno(comuni[i][2] - comuni[i - 1][2])) for i in range(1, len(comuni))]
                accordi = sum(1 for a, b in coppie if a == b or 0 in (a, b))
                ultimo_ok = coppie[-1][0] == coppie[-1][1] or 0 in coppie[-1]
                ok = ultimo_ok and accordi >= len(coppie) - 1
                (m0, v0, w0), (m1, v1, w1) = comuni[-2], comuni[-1]
                dett = (f"{m1}: Eurozona {v0:.2f} → {v1:.2f}, Germania {w0:.2f} → {w1:.2f}; "
                        f"stessa direzione in {accordi} mesi su {len(coppie)}")
            else:  # media_annua: confronto con dato annuale FMI o Banca Mondiale
                anno = date.today().year - 1
                media = _media_anno(r["osservazioni"], anno)
                if media is None:
                    anno -= 1
                    media = _media_anno(r["osservazioni"], anno)
                if c["fonte"] == "FMI":
                    ind, paese = c["chiave"].split("/")
                    rif = fmi[ind]["paesi"][paese].get(str(anno))
                    fonte_alt = fmi[ind]["pagina"]
                else:
                    rif = alt["annuali"].get(str(anno))
                    fonte_alt = alt["pagina"]
                if media is None or rif is None:
                    raise ValueError(f"dato annuale {anno} non disponibile")
                diff = abs(media - rif)
                ok = diff <= c["tolleranza"]
                dett = f"media {anno}: {media:.2f} vs {rif:.2f} della seconda fonte, scarto {diff:.2f}"
                alt = {"pagina": fonte_alt}
            out[chiave] = {**base, "serie": c["serie"], "esito": "ok" if ok else "attenzione", "dettaglio": dett,
                           "seconda_fonte": alt.get("pagina")}
        except Exception as e:  # noqa: BLE001
            out[chiave] = {**base, "serie": c["serie"], "esito": "attenzione", "dettaglio": f"confronto non eseguibile: {e}"}
    return out


def esegui() -> dict:
    print("[Agente 2 · Verifica] avvio")
    grezzi = carica_json(GREZZI / "serie.json")
    fmi = carica_json(GREZZI / "fmi.json")
    controlli = carica_json(GREZZI / "controlli.json")
    per_id = {r["id"]: r for r in grezzi}
    incrociati = controlli_incrociati(per_id, controlli, fmi)

    verificate, rapporto = [], []
    for r in grezzi:
        esiti = controlla_serie(r)
        esiti += [{k: v for k, v in x.items() if k != "serie"} for x in incrociati.values() if x["serie"] == r["id"]]
        stato = "RESPINTO" if any(e["esito"] == "respinto" for e in esiti) else \
            "ATTENZIONE" if any(e["esito"] == "attenzione" for e in esiti) else "OK"
        r["verifica"] = {"stato": stato, "controlli": esiti, "verificato_il": adesso_iso()}
        rapporto.append({"id": r["id"], "nome": r["nome"], "economia": r["economia"], "stato": stato})
        if stato != "RESPINTO":
            verificate.append(r)
        print(f"  · {r['id']:<13} {stato:<10} " + "; ".join(f"{e['controllo']}:{e['esito']}" for e in esiti if e["esito"] != "ok"))

    fmi_ok = "errore" not in fmi
    sintesi = {
        "verificato_il": adesso_iso(),
        "totale": len(grezzi),
        "ok": sum(1 for x in rapporto if x["stato"] == "OK"),
        "attenzione": sum(1 for x in rapporto if x["stato"] == "ATTENZIONE"),
        "respinte": [x for x in rapporto if x["stato"] == "RESPINTO"],
        "controlli_incrociati": len(incrociati),
        "incrociati_ok": sum(1 for v in incrociati.values() if v["esito"] == "ok"),
        "fmi": "ok" if fmi_ok else "respinto",
    }
    salva_json(VERIFICATI / "serie.json", verificate)
    salva_json(VERIFICATI / "fmi.json", fmi if fmi_ok else {})
    salva_json(VERIFICATI / "rapporto_verifica.json", {"sintesi": sintesi, "serie": grezzi_senza_dati(grezzi)})
    print(f"[Agente 2 · Verifica] OK {sintesi['ok']}, attenzione {sintesi['attenzione']}, respinte {len(sintesi['respinte'])}; "
          f"doppia fonte {sintesi['incrociati_ok']}/{sintesi['controlli_incrociati']} concordanti")
    return sintesi


def grezzi_senza_dati(grezzi):
    return [{k: v for k, v in r.items() if k != "osservazioni"} for r in grezzi]


if __name__ == "__main__":
    esegui()
