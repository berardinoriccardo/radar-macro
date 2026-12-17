"""AGENTE 3 — Analisi: cicli economici e scenari.

Lavora SOLO sui dati approvati dall'agente verificatore. Non inventa testo:
ogni conclusione è prodotta da una regola esplicita e porta con sé la serie,
il valore e la data che l'hanno fatta scattare.

Strumenti usati:
  · Orologio del ciclo OCSE: livello dell'indicatore anticipatore (CLI) rispetto a 100
    e sua direzione -> Espansione / Rallentamento / Contrazione / Ripresa.
  · Regola di Sahm (disoccupazione): media 3 mesi meno il minimo dei 12 mesi precedenti.
  · Curva dei rendimenti: inversione attuale o recente (segnale storico di recessione).
  · Politica monetaria: variazione del tasso a 6 e 12 mesi, tasso reale.
  · Bilancio della banca centrale: QE (espansione) o QT (riduzione).
  · Inflazione rispetto al target e sua tendenza.

Gli scenari ricevono un punteggio dalla somma dei segnali: è un PESO RELATIVO
degli indizi, non una probabilità statistica.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402
from agenti.comune import OUTPUT, VERIFICATI, adesso_iso, carica_json, salva_json  # noqa: E402

SCENARI = ["Espansione", "Atterraggio morbido", "Rallentamento", "Recessione", "Stagflazione", "Ripresa"]


def val(rec, mesi_fa=0):
    """Ultimo valore, o quello di 'mesi_fa' mesi di calendario prima (cercato per data, non per posizione)."""
    if not rec or not rec["osservazioni"]:
        return None, None
    m0, v0 = rec["osservazioni"][-1]
    if mesi_fa == 0:
        return v0, m0
    t = int(m0[:4]) * 12 + int(m0[5:7]) - 1 - mesi_fa
    m = f"{t // 12:04d}-{t % 12 + 1:02d}"
    v = dict(rec["osservazioni"]).get(m)
    return (v, m) if v is not None else (None, None)


def fase_cli(rec):
    """Orologio del ciclo: livello vs 100 e direzione (media variazione ultimi 3 mesi)."""
    if not rec or len(rec["osservazioni"]) < 15:
        return None
    oss = rec["osservazioni"]
    livello = oss[-1][1]
    mom = (oss[-1][1] - oss[-4][1]) / 3
    if livello >= 100:
        fase = "Espansione" if mom >= 0 else "Rallentamento"
    else:
        fase = "Ripresa" if mom >= 0 else "Contrazione"
    percorso = [{"m": oss[i][0], "x": round((oss[i][1] - oss[i - 3][1]) / 3, 3), "y": round(oss[i][1] - 100, 3)}
                for i in range(len(oss) - 12, len(oss))]
    return {"fase": fase, "livello": round(livello, 2), "momentum": round(mom, 3), "data": oss[-1][0],
            "percorso": percorso, "serie": rec["id"]}


def sahm(rec):
    if not rec or len(rec["osservazioni"]) < 16:
        return None
    # Per data, non per posizione: se manca un mese (es. ottobre 2025 USA), le medie che lo includono non si calcolano.
    u = dict(rec["osservazioni"])

    def mese(m, n):
        t = int(m[:4]) * 12 + int(m[5:7]) - 1 - n
        return f"{t // 12:04d}-{t % 12 + 1:02d}"

    def media3(m):
        w = [mese(m, i) for i in range(3)]
        return sum(u[x] for x in w) / 3 if all(x in u for x in w) else None

    ultimo = max(u)
    ora = media3(ultimo)
    prima = [p for p in (media3(mese(ultimo, i)) for i in range(1, 13)) if p is not None]
    if ora is None or len(prima) < 9:
        return None
    return round(ora - min(prima), 2)


FMI_CODICE = {"US": "USA", "EA": "EURO", "CN": "CHN", "JP": "JPN", "UK": "GBR"}


def stima_fmi(fmi, ind, cod):
    """Valore FMI per l'anno in corso (stima): usato solo dove manca la serie mensile."""
    anno = adesso_iso()[:4]
    v = fmi.get(ind, {}).get("paesi", {}).get(FMI_CODICE[cod], {}).get(anno)
    return (v, anno) if v is not None else (None, None)


def analizza_economia(cod, serie, fmi):
    info = config.ECONOMIE[cod]
    g = lambda cat: serie.get((cod, cat))  # noqa: E731
    segnali, punti = [], {s: 0.0 for s in SCENARI}
    motivi = {s: [] for s in SCENARI}

    def segnale(testo, rec, valore, data, scenari_pesi, tono):
        testo = re.sub(r"(\d)\.(\d)", r"\1,\2", testo)  # decimali all'italiana
        segnali.append({"testo": testo, "serie": rec["id"] if rec else None, "valore": valore, "data": data, "tono": tono})
        for sc, p in scenari_pesi.items():
            punti[sc] += p
            motivi[sc].append(testo)

    # --- Ciclo (CLI OCSE) ---
    ciclo = fase_cli(g("cli"))
    if ciclo:
        f = ciclo["fase"]
        pesi = {"Espansione": {"Espansione": 2, "Atterraggio morbido": 0.5},
                "Rallentamento": {"Rallentamento": 2, "Atterraggio morbido": 1},
                "Contrazione": {"Recessione": 2, "Rallentamento": 1},
                "Ripresa": {"Ripresa": 2, "Atterraggio morbido": 0.5}}[f]
        segnale(f"Indicatore anticipatore OCSE a {ciclo['livello']:.1f} ({'sopra' if ciclo['livello'] >= 100 else 'sotto'} 100) "
                f"e {'in salita' if ciclo['momentum'] >= 0 else 'in discesa'}: fase di {f.lower()}",
                g("cli"), ciclo["livello"], ciclo["data"], pesi, "pos" if f in ("Espansione", "Ripresa") else "neg")

    # --- Inflazione ---
    infl, m_inf = val(g("inflazione"))
    infl6, _ = val(g("inflazione"), 6)
    target = info["target_inflazione"]
    if infl is None:
        infl, anno = stima_fmi(fmi, "PCPIPCH", cod)
        if infl is not None:
            sopra = infl > target + 0.7
            segnale(f"Inflazione media stimata dall'FMI per il {anno}: {infl:.1f}% (manca un dato mensile verificato)",
                    {"id": "fmi_PCPIPCH"}, infl, anno,
                    {"Stagflazione": 0.5} if sopra else {"Atterraggio morbido": 0.5}, "neg" if sopra else "pos")
            infl = None  # una stima annuale non alimenta tasso reale né tendenze
    elif infl is not None and infl < target - 1:
        trend = infl - infl6 if infl6 is not None else 0
        segnale(f"Inflazione al {infl:.1f}%, ben sotto l'obiettivo del {target:.0f}% ({'in calo' if trend < -0.3 else 'in aumento' if trend > 0.3 else 'stabile'}): domanda debole",
                g("inflazione"), infl, m_inf, {"Rallentamento": 1, "Recessione": 0.5 if infl < 0.5 else 0}, "neg")
    if infl is not None and not (infl < target - 1):
        trend = infl - infl6 if infl6 is not None else 0
        dir_ = "in aumento" if trend > 0.3 else "in calo" if trend < -0.3 else "stabile"
        if infl > target + 1.5 and trend > 0:
            segnale(f"Inflazione al {infl:.1f}%, sopra il target del {target:.0f}% e {dir_}", g("inflazione"), infl, m_inf,
                    {"Stagflazione": 2, "Espansione": 0.5}, "neg")
        elif infl > target + 0.7:
            segnale(f"Inflazione al {infl:.1f}%, ancora sopra il target del {target:.0f}% ({dir_})", g("inflazione"), infl, m_inf,
                    {"Stagflazione": 0.5 if trend > 0 else 0, "Atterraggio morbido": 0.5 if trend < 0 else 0}, "neg")
        else:
            segnale(f"Inflazione al {infl:.1f}%, vicina al target del {target:.0f}% ({dir_})", g("inflazione"), infl, m_inf,
                    {"Atterraggio morbido": 1.5, "Espansione": 1}, "pos")

    # --- Lavoro (regola di Sahm) ---
    s = sahm(g("disoccupazione"))
    u, m_u = val(g("disoccupazione"))
    if s is not None:
        if s >= 0.5:
            segnale(f"Regola di Sahm scattata: disoccupazione +{s:.2f} p.p. sopra il minimo annuo (ora {u:.1f}%)",
                    g("disoccupazione"), u, m_u, {"Recessione": 3, "Stagflazione": 1}, "neg")
        elif s >= 0.3:
            segnale(f"Disoccupazione in salita (+{s:.2f} p.p. sul minimo annuo, ora {u:.1f}%): mercato del lavoro che si raffredda",
                    g("disoccupazione"), u, m_u, {"Rallentamento": 1.5, "Atterraggio morbido": 0.5}, "neg")
        else:
            segnale(f"Disoccupazione al {u:.1f}%, stabile ({s:+.2f} p.p. sul minimo annuo)", g("disoccupazione"), u, m_u,
                    {"Espansione": 1, "Atterraggio morbido": 1}, "pos")

    # --- Curva dei rendimenti ---
    cur = g("curva")
    if cur:
        c, m_c = val(cur)
        min24 = min(v for _, v in cur["osservazioni"][-24:])
        if c < 0:
            segnale(f"Curva invertita ({c:+.2f} p.p.): storicamente anticipa le recessioni", cur, c, m_c, {"Recessione": 1.5, "Rallentamento": 1}, "neg")
        elif min24 < 0:
            segnale(f"Curva tornata positiva ({c:+.2f} p.p.) dopo un'inversione nei 24 mesi precedenti: fase storicamente delicata",
                    cur, c, m_c, {"Recessione": 1, "Atterraggio morbido": 0.5}, "neg")
        else:
            segnale(f"Curva positiva ({c:+.2f} p.p.), nessuna inversione recente", cur, c, m_c, {"Espansione": 1, "Ripresa": 0.5}, "pos")

    # --- PIL ---
    pil, m_p = val(g("pil"))
    if pil is not None:
        if pil < 0:
            segnale(f"PIL in calo del {abs(pil):.1f}% su base annua", g("pil"), pil, m_p, {"Recessione": 2}, "neg")
        elif pil < 1:
            segnale(f"Crescita debole: PIL +{pil:.1f}% a/a", g("pil"), pil, m_p, {"Rallentamento": 1, "Stagflazione": 0.5 if (infl or 0) > target + 1 else 0}, "neg")
        else:
            segnale(f"PIL in crescita del {pil:.1f}% a/a", g("pil"), pil, m_p, {"Espansione": 1, "Atterraggio morbido": 0.5}, "pos")

    if pil is None:
        cr, anno = stima_fmi(fmi, "NGDP_RPCH", cod)
        if cr is not None:
            segnale(f"Crescita del PIL stimata dall'FMI per il {anno}: {cr:+.1f}%", {"id": "fmi_NGDP_RPCH"}, cr, anno,
                    {"Recessione": 1.5} if cr < 0 else {"Rallentamento": 0.5} if cr < 1 else {"Espansione": 1, "Atterraggio morbido": 0.5},
                    "neg" if cr < 1 else "pos")

    # --- Credito e rischio (dove disponibili) ---
    hy, m_h = val(g("credito"))
    if hy is not None:
        if hy > 5.5:
            segnale(f"Spread high yield a {hy:.2f} p.p.: stress sul credito", g("credito"), hy, m_h, {"Recessione": 1.5}, "neg")
        else:
            segnale(f"Spread high yield a {hy:.2f} p.p.: credito senza stress", g("credito"), hy, m_h, {"Espansione": 0.5, "Atterraggio morbido": 0.5}, "pos")

    # --- Politica monetaria ---
    tasso_rec = g("tasso_policy")
    politica = None
    if tasso_rec:
        t, m_t = val(tasso_rec)
        t6, _ = val(tasso_rec, 6)
        t12, _ = val(tasso_rec, 12)
        d6 = t - t6 if t6 is not None else 0
        stato = "Allentamento (tagli)" if d6 <= -0.2 else "Restrizione (rialzi)" if d6 >= 0.2 else "Pausa"
        reale = round(t - infl, 2) if infl is not None else None
        politica = {"stato": stato, "tasso": round(t, 2), "data": m_t, "var6m": round(d6, 2),
                    "var12m": round(t - t12, 2) if t12 is not None else None, "tasso_reale": reale, "serie": tasso_rec["id"]}
        if stato.startswith("Allentamento"):
            segnale(f"{info['banca']}: tassi giù di {abs(d6):.2f} p.p. in 6 mesi (ora {t:.2f}%)", tasso_rec, t, m_t,
                    {"Atterraggio morbido": 1, "Ripresa": 1}, "pos")
        elif stato.startswith("Restrizione"):
            segnale(f"{info['banca']}: tassi su di {d6:.2f} p.p. in 6 mesi (ora {t:.2f}%)", tasso_rec, t, m_t,
                    {"Rallentamento": 1, "Stagflazione": 0.5 if (infl or 0) > target + 1 else 0}, "neg")
        else:
            segnale(f"{info['banca']}: tassi fermi al {t:.2f}% negli ultimi 6 mesi", tasso_rec, t, m_t, {}, "neu")

    # --- Bilancio della banca centrale: QE / QT ---
    bil = g("bilancio_bc")
    bilancio = None
    if bil and len(bil["osservazioni"]) > 13:
        b, m_b = val(bil)
        b6, _ = val(bil, 6)
        b12, _ = val(bil, 12)
        v6, v12 = (b / b6 - 1) * 100, (b / b12 - 1) * 100
        stato = "QE · bilancio in espansione" if v6 > 2 else "QT · bilancio in riduzione" if v6 < -2 else "Bilancio stabile"
        bilancio = {"stato": stato, "var6m_pct": round(v6, 2), "var12m_pct": round(v12, 2), "data": m_b, "serie": bil["id"],
                    "valore": b}
        segnale(f"Bilancio {info['banca']}: {v12:+.1f}% in 12 mesi ({stato.split(' · ')[0]})", bil, round(v12, 2), m_b,
                {"Ripresa": 0.5} if v6 > 2 else {}, "neu")

    tot = sum(punti.values()) or 1
    scenari = sorted([{"nome": sc, "punteggio": round(p, 2), "peso": round(p / tot * 100), "motivi": motivi[sc]}
                      for sc, p in punti.items()], key=lambda x: -x["punteggio"])
    return {"codice": cod, **info, "ciclo": ciclo, "politica": politica, "bilancio": bilancio,
            "sahm": s, "segnali": segnali, "scenari": scenari, "prevalente": scenari[0]["nome"]}


def esegui() -> dict:
    print("[Agente 3 · Analisi] avvio")
    verificate = carica_json(VERIFICATI / "serie.json")
    fmi = carica_json(VERIFICATI / "fmi.json")
    per_cat = {(r["economia"], r["categoria"]): r for r in verificate}
    economie = {cod: analizza_economia(cod, per_cat, fmi) for cod in config.ECONOMIE}
    g20 = fase_cli(per_cat.get(("G20", "cli")))

    anno = int(adesso_iso()[:4])
    tabella_fmi = []
    for p, nome in config.FMI_PAESI.items():
        riga = {"codice": p, "paese": nome}
        for ind in config.FMI_INDICATORI:
            vals = fmi.get(ind, {}).get("paesi", {}).get(p, {})
            for a in (anno - 1, anno, anno + 1):
                riga[f"{ind}_{a}"] = vals.get(str(a))
        tabella_fmi.append(riga)

    conteggio = {}
    for e in economie.values():
        conteggio[e["prevalente"]] = conteggio.get(e["prevalente"], 0) + 1
    in_espansione = [e["nome"] for e in economie.values() if e["ciclo"] and e["ciclo"]["fase"] == "Espansione"]
    analisi = {
        "generato_il": adesso_iso(),
        "economie": economie,
        "g20": g20,
        "fmi": {"anni": [anno - 1, anno, anno + 1], "righe": tabella_fmi,
                "fonte": "FMI, World Economic Outlook (DataMapper)", "pagina": "https://www.imf.org/external/datamapper/"},
        "sintesi": {"scenari_prevalenti": conteggio, "economie_in_espansione": in_espansione,
                    "inflazione_alta": [{"nome": e["nome"], "valore": s["valore"], "data": s["data"]} for e in economie.values()
                                        for s in e["segnali"] if s["serie"] and s["serie"].endswith(("_cpi", "_hicp"))
                                        and s["valore"] > e["target_inflazione"] + 1.5]},
        "metodo": __doc__,
    }
    salva_json(OUTPUT / "analisi.json", analisi)
    salva_json(OUTPUT / "storico" / f"analisi_{analisi['generato_il'][:10]}.json", analisi)  # per i confronti giorno su giorno
    for e in economie.values():
        fase = e["ciclo"]["fase"] if e["ciclo"] else "n.d."
        print(f"  · {e['nome']:<13} ciclo {fase:<13} scenario prevalente: {e['prevalente']} ({e['scenari'][0]['peso']}%)")
    if g20:
        print(f"  · G20 ciclo: {g20['fase']} (CLI {g20['livello']})")
    return analisi


if __name__ == "__main__":
    esegui()
