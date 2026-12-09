"""AGENTE 4 — Dashboard.

Impagina SOLO i dati verificati e l'analisi in una pagina HTML autonoma
(output/dashboard.html), con fonte accanto a ogni numero e un pannello
"Condividi" che genera testo e immagine per i social.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from agenti.comune import OUTPUT, VERIFICATI, carica_json  # noqa: E402

MODELLO = Path(__file__).with_name("modello_dashboard.html")
FASI = {"Espansione": "in espansione", "Rallentamento": "in rallentamento", "Contrazione": "in contrazione", "Ripresa": "in ripresa"}


def _elenco(n):
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " e " + n[-1]


def titolo(an: dict) -> tuple[str, str]:
    """Titolo = la notizia, costruito solo da campi dell'analisi."""
    eco, g20 = an["economie"], an.get("g20")
    per_scen: dict[str, list[str]] = {}
    for e in eco.values():
        per_scen.setdefault(e["prevalente"], []).append(e["nome"])
    sc, nomi = max(per_scen.items(), key=lambda kv: len(kv[1]))
    soggetto = f"{_elenco(nomi)} {'restano' if len(nomi) > 1 else 'resta'} in {sc.lower()}" if sc in ("Espansione", "Ripresa", "Rallentamento", "Recessione") \
        else f"{_elenco(nomi)}: {sc.lower()}"
    if g20 and g20["fase"] in ("Contrazione", "Rallentamento") and sc in ("Espansione", "Ripresa"):
        testa = f"Il G20 {'si contrae' if g20['fase'] == 'Contrazione' else 'rallenta'}, ma {soggetto}"
    elif g20:
        testa = f"{soggetto[0].upper() + soggetto[1:]}; il G20 è {FASI[g20['fase']]}"
    else:
        testa = soggetto
    altri = [f"{e['nome']} {e['prevalente'].lower()}" for e in eco.values() if e["prevalente"] != sc]
    sotto = []
    if g20:
        sotto.append(f"Indicatore anticipatore OCSE del G20 a {str(round(g20['livello'], 1)).replace('.', ',')}, {'in calo' if g20['momentum'] < 0 else 'in salita'}.")
    alta = an["sintesi"].get("inflazione_alta", [])
    if alta:
        sotto.append("Inflazione sopra il 3,5% in " + _elenco([f"{x['nome']} ({x['valore']:.1f}%)".replace('.', ',') for x in alta]) + ".")
    if altri:
        sotto.append("Altrove: " + "; ".join(altri) + ".")
    return testa, " ".join(sotto)


def esegui() -> Path:
    print("[Agente 4 · Dashboard] avvio")
    serie = carica_json(VERIFICATI / "serie.json")
    rapporto = carica_json(VERIFICATI / "rapporto_verifica.json")
    an = carica_json(OUTPUT / "analisi.json")
    t, st = titolo(an)
    dati = {
        "titolo": t, "sottotitolo": st,
        "firma": getattr(config, "FIRMA_SOCIAL", ""), "link_pubblico": getattr(config, "LINK_PUBBLICO", ""),
        "verifica": rapporto["sintesi"],
        "economie": an["economie"], "g20": an["g20"], "fmi": an["fmi"],
        "serie": {r["id"]: {"nome": r["nome"], "economia": r["economia"], "categoria": r["categoria"], "unita": r["unita"],
                            "editore": r["editore"], "pagina": r["pagina"], "stato": r["verifica"]["stato"],
                            "oss": r["osservazioni"]} for r in serie},
        "registro": [{"nome": r["nome"], "economia": config.ECONOMIE.get(r["economia"], {}).get("nome", r["economia"]),
                      "editore": r["editore"], "stato": r.get("verifica", {}).get("stato", "RESPINTO"),
                      "ultimo": r["ultimo_nativo"]["data"] if r.get("ultimo_nativo") else None,
                      "pagina": r.get("pagina"), "api_url": r.get("api_url"),
                      "controlli": r.get("verifica", {}).get("controlli", [])} for r in rapporto["serie"]],
    }
    js = json.dumps(dati, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = MODELLO.read_text(encoding="utf-8").replace("/*__DATI__*/null", js)
    out = OUTPUT / "dashboard.html"
    out.write_text(html, encoding="utf-8")
    print(f"[Agente 4 · Dashboard] scritta {out} ({len(html) // 1024} KB)")
    return out


if __name__ == "__main__":
    esegui()
