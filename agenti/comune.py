"""Funzioni condivise dagli agenti: HTTP, date, serie mensili, salvataggio."""
from __future__ import annotations

import csv
import io
import json
import threading
import time
from urllib.parse import urlparse
from datetime import date, datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATI = ROOT / "dati"
GREZZI = DATI / "grezzi"
VERIFICATI = DATI / "verificati"
OUTPUT = ROOT / "output"

# Una sola richiesta alla volta per sito: le API pubbliche limitano le connessioni parallele.
_LOCK_HOST: dict[str, threading.Lock] = {}
_LOCK_GLOBALE = threading.Lock()


def _lock(url: str) -> threading.Lock:
    host = urlparse(url).hostname or ""
    with _LOCK_GLOBALE:
        return _LOCK_HOST.setdefault(host, threading.Lock())


def adesso_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def http_get(url: str, tentativi: int = 4, timeout: int = 90) -> str:
    """GET con retry e backoff esponenziale. Solleva l'ultima eccezione."""
    ultimo = None
    for i in range(tentativi):
        try:
            with _lock(url):
                r = requests.get(url, timeout=timeout)
            r.raise_for_status()
            return r.text
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(2 ** i)
    raise ultimo  # type: ignore[misc]


def leggi_csv(testo: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(testo)))


def a_data(s: str) -> date:
    """Converte '2026-10', '2026-10-01', '2026-Q3', '2026-W49', '2026' in data (primo giorno)."""
    s = s.strip()
    if "-Q" in s:
        a, q = s.split("-Q")
        return date(int(a), (int(q) - 1) * 3 + 1, 1)
    if "-W" in s:
        a, w = s.split("-W")
        return date.fromisocalendar(int(a), int(w), 5)  # venerdì della settimana
    if len(s) == 4:
        return date(int(s), 1, 1)
    if len(s) == 7:
        return date(int(s[:4]), int(s[5:7]), 1)
    return date.fromisoformat(s[:10])


def mensile(osservazioni: list[tuple[date, float]], metodo: str) -> list[tuple[str, float]]:
    """Porta una serie a frequenza mensile ('media' o 'ultimo')."""
    gruppi: dict[str, list[float]] = {}
    for d, v in sorted(osservazioni):
        gruppi.setdefault(f"{d.year:04d}-{d.month:02d}", []).append(v)
    out = []
    for m, vals in sorted(gruppi.items()):
        out.append((m, sum(vals) / len(vals) if metodo == "media" else vals[-1]))
    return out


def var_annua(serie: list[tuple[str, float]], passi: int) -> list[tuple[str, float]]:
    """Variazione % rispetto a 'passi' osservazioni prima (12 mesi, 4 trimestri)."""
    out = []
    for i in range(passi, len(serie)):
        prec = serie[i - passi][1]
        if prec:
            out.append((serie[i][0], (serie[i][1] / prec - 1) * 100))
    return out


def salva_json(percorso: Path, dati) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    percorso.write_text(json.dumps(dati, ensure_ascii=False, indent=1), encoding="utf-8")


def carica_json(percorso: Path):
    return json.loads(percorso.read_text(encoding="utf-8"))
