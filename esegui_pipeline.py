"""Orchestratore: esegue i quattro agenti in ordine.

    python3 esegui_pipeline.py            # tutto: raccolta -> verifica -> analisi -> dashboard
    python3 esegui_pipeline.py --offline  # salta la raccolta e riusa i dati già scaricati
"""
import sys

from agenti import agente1_raccolta, agente2_verifica, agente3_analisi, agente4_dashboard

if __name__ == "__main__":
    if "--offline" not in sys.argv:
        agente1_raccolta.esegui()
    sintesi = agente2_verifica.esegui()
    if sintesi["ok"] + sintesi["attenzione"] == 0:
        sys.exit("Nessuna serie ha superato la verifica: la dashboard non viene aggiornata.")
    agente3_analisi.esegui()
    pagina = agente4_dashboard.esegui()
    print("\nFatto. Apri:", pagina)
