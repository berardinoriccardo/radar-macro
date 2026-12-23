"""AGENTE 1 — Raccolta.

Scarica le serie dichiarate in config.SERIE dalle API ufficiali (BCE, FRED/Fed,
OCSE, FMI, Banca Mondiale), le porta a frequenza mensile e salva ogni serie con
la sua provenienza completa (URL dell'API, pagina pubblica, editore, ora).
Non interpreta nulla: il suo unico compito è portare i numeri così come sono.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from agenti.comune import (GREZZI, a_data, adesso_iso, http_get, leggi_csv,  # noqa: E402
                           mensile, salva_json, var_annua)

INIZIO = f"{config.ANNO_INIZIO - 1}-01-01"  # un anno in più per le variazioni a/a


# ---------------- connettori per fonte ----------------
def fred(chiave: str):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={chiave}&cosd={INIZIO}"
    righe = leggi_csv(http_get(url))
    oss = [(a_data(r["observation_date"]), float(r[chiave])) for r in righe if r.get(chiave) not in ("", ".", None)]
    return oss, url, f"https://fred.stlouisfed.org/series/{chiave}"


def bce(chiave: str):
    flusso, k = chiave.split("/", 1)
    url = f"https://data-api.ecb.europa.eu/service/data/{chiave}?format=csvdata&detail=dataonly&startPeriod={INIZIO[:7]}"
    righe = leggi_csv(http_get(url))
    oss = [(a_data(r["TIME_PERIOD"]), float(r["OBS_VALUE"])) for r in righe if r.get("OBS_VALUE") not in ("", None)]
    return oss, url, f"https://data.ecb.europa.eu/data/datasets/{flusso}/{flusso}.{k}"


def ocse(chiave: str):
    url = f"https://sdmx.oecd.org/public/rest/data/{chiave}?startPeriod={INIZIO[:7]}&format=csvfile"
    righe = leggi_csv(http_get(url))
    oss = [(a_data(r["TIME_PERIOD"]), float(r["OBS_VALUE"])) for r in righe if r.get("OBS_VALUE") not in ("", None)]
    return oss, url, "https://data-explorer.oecd.org/"


CONNETTORI = {"FRED": fred, "BCE": bce, "OCSE": ocse}


def fmi_tutti():
    """FMI World Economic Outlook: crescita, inflazione, disoccupazione (annuali, con previsioni)."""
    out = {}
    for ind in config.FMI_INDICATORI:
        url = f"https://www.imf.org/external/datamapper/api/v1/{ind}"
        valori = json.loads(http_get(url))["values"][ind]
        out[ind] = {"api_url": url, "pagina": f"https://www.imf.org/external/datamapper/{ind}",
                    "paesi": {p: valori.get(p, {}) for p in config.FMI_PAESI}}
    return out


def banca_mondiale(indicatore: str, paese: str):
    url = f"https://api.worldbank.org/v2/country/{paese}/indicator/{indicatore}?format=json&per_page=40"
    dati = json.loads(http_get(url))[1] or []
    return {d["date"]: d["value"] for d in dati if d["value"] is not None}, url


# ---------------- logica dell'agente ----------------
def raccogli_serie(spec: dict) -> dict:
    rec = {k: spec[k] for k in ("id", "economia", "categoria", "nome", "unita", "fonte", "editore",
                                "trasformazione", "aggregazione", "freq_nativa")}
    rec["raccolto_il"] = adesso_iso()
    try:
        oss, url, pagina = CONNETTORI[spec["fonte"]](spec["chiave"])
        rec.update(api_url=url, pagina=pagina)
        if spec.get("chiave2"):  # spread tra due serie (es. 10a - 2a)
            oss2, url2, _ = CONNETTORI[spec["fonte"]](spec["chiave2"])
            rec["api_url_2"] = url2
            d2 = dict(oss2)
            oss = [(d, v - d2[d]) for d, v in oss if d in d2]
        rec["ultimo_nativo"] = {"data": max(oss)[0].isoformat(), "valore": max(oss)[1]} if oss else None
        serie = mensile(oss, spec["aggregazione"]) if spec["freq_nativa"] != "Q" else \
            [(f"{d.year:04d}-{d.month:02d}", v) for d, v in sorted(oss)]
        if spec["trasformazione"] == "yoy":
            serie = var_annua(serie, 12)
        elif spec["trasformazione"] == "yoy4":
            serie = var_annua(serie, 4)
        serie = [(m, round(v, 4)) for m, v in serie if m >= f"{config.ANNO_INIZIO}-01"]
        rec["osservazioni"] = serie
        rec["errore"] = None
    except Exception as e:  # noqa: BLE001 — l'errore viene registrato e giudicato dal verificatore
        rec.update(osservazioni=[], errore=f"{type(e).__name__}: {e}"[:300])
    return rec


def raccogli_controlli() -> dict:
    """Scarica le seconde fonti usate dal verificatore."""
    out = {}
    for c in config.CONTROLLI_INCROCIATI:
        try:
            if c["fonte"] in CONNETTORI:
                oss, url, pagina = CONNETTORI[c["fonte"]](c["chiave"])
                out[c.get("id", c["serie"])] = {"api_url": url, "pagina": pagina,
                                   "osservazioni": mensile(oss, "ultimo" if c["tipo"].startswith("ultimo") else "media"),
                                   "ultimo_nativo": {"data": max(oss)[0].isoformat(), "valore": max(oss)[1]}}
            elif c["fonte"] == "BM":
                ind, paese = c["chiave"].split("/")
                valori, url = banca_mondiale(ind, paese)
                out[c.get("id", c["serie"])] = {"api_url": url, "pagina": f"https://data.worldbank.org/indicator/{ind}?locations={paese[:2]}",
                                   "annuali": valori}
            # per FMI il verificatore usa il file fmi.json già scaricato
        except Exception as e:  # noqa: BLE001
            out[c.get("id", c["serie"])] = {"errore": f"{type(e).__name__}: {e}"[:300]}
    try:  # come per le serie: se una seconda fonte non risponde, si tiene l'ultimo download riuscito
        prima = json.loads((GREZZI / "controlli.json").read_text())
        for k, v in out.items():
            if "errore" in v and k in prima and "errore" not in prima[k]:
                out[k] = dict(prima[k], copia_precedente={"motivo": v["errore"]})
    except Exception:  # noqa: BLE001
        pass
    return out


def _ripiega_su_copia(risultati: list[dict]) -> list[dict]:
    """Se una fonte oggi non risponde, si tiene l'ultimo download riuscito (non si inventa nulla):
    i numeri restano quelli ufficiali già scaricati, con la data del download originale,
    e il verificatore lo segnala. Il controllo di freschezza giudica comunque la data dei dati."""
    try:
        prima = {r["id"]: r for r in json.loads((GREZZI / "serie.json").read_text()) if r.get("osservazioni")}
    except Exception:  # noqa: BLE001
        return risultati
    out = []
    for r in risultati:
        vecchio = prima.get(r["id"])
        if r.get("errore") and vecchio:
            vecchio = dict(vecchio)
            vecchio["copia_precedente"] = {"motivo": r["errore"], "tentato_il": r["raccolto_il"],
                                           "scaricato_il": vecchio.get("copia_precedente", {}).get("scaricato_il") or vecchio["raccolto_il"]}
            out.append(vecchio)
        else:
            out.append(r)
    return out


def esegui() -> dict:
    print("[Agente 1 · Raccolta] avvio:", len(config.SERIE), "serie")
    with ThreadPoolExecutor(max_workers=6) as ex:
        risultati = list(ex.map(raccogli_serie, config.SERIE))
    risultati = _ripiega_su_copia(risultati)
    for r in risultati:
        stato = f"{len(r['osservazioni'])} mesi, ultimo {r['ultimo_nativo']['data']}" if r["osservazioni"] else f"ERRORE {r['errore']}"
        if r.get("copia_precedente"):
            stato += f"  (fonte non raggiungibile: copia del {r['copia_precedente']['scaricato_il'][:10]})"
        print(f"  · {r['id']:<13} {stato}")
    salva_json(GREZZI / "serie.json", risultati)
    try:
        fmi = fmi_tutti()
        fmi["raccolto_il"] = adesso_iso()
    except Exception as e:  # noqa: BLE001
        fmi = {"errore": str(e)[:300]}
    salva_json(GREZZI / "fmi.json", fmi)
    salva_json(GREZZI / "controlli.json", raccogli_controlli())
    print("[Agente 1 · Raccolta] completato:", sum(1 for r in risultati if r["osservazioni"]), "serie con dati")
    return {"serie": risultati, "fmi": fmi}


if __name__ == "__main__":
    esegui()
