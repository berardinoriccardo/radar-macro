"""Catalogo delle serie: cosa raccoglie l'agente 1 e da dove.

Ogni voce dichiara la fonte ufficiale, l'editore originale e la trasformazione
applicata, così ogni numero della dashboard è tracciabile fino all'API.
"""

ANNO_INIZIO = 2005

ECONOMIE = {
    "US": {"nome": "Stati Uniti", "banca": "Federal Reserve", "target_inflazione": 2.0},
    "EA": {"nome": "Eurozona", "banca": "BCE", "target_inflazione": 2.0},
    "CN": {"nome": "Cina", "banca": "PBoC", "target_inflazione": 3.0},
    "JP": {"nome": "Giappone", "banca": "Bank of Japan", "target_inflazione": 2.0},
    "UK": {"nome": "Regno Unito", "banca": "Bank of England", "target_inflazione": 2.0},
}

# Host ammessi: l'agente verificatore respinge qualunque dato venga da altrove.
HOST_UFFICIALI = {
    "fred.stlouisfed.org", "data-api.ecb.europa.eu", "sdmx.oecd.org",
    "www.imf.org", "api.worldbank.org",
}

OCSE_CLI = "OECD.SDD.STES,DSD_STES@DF_CLI/{a}.M.LI...AA...H"
OCSE_FIN = "OECD.SDD.STES,DSD_STES@DF_FINMARK,4.0/{a}.M.{m}.PA....."
OCSE_CPI = "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/{a}.M.N.CPI.PA._T.N.GY"


def s(id, economia, categoria, nome, unita, fonte, chiave, editore,
      trasf=None, agg="media", freq="M", chiave2=None):
    return dict(id=id, economia=economia, categoria=categoria, nome=nome, unita=unita,
                fonte=fonte, chiave=chiave, chiave2=chiave2, editore=editore,
                trasformazione=trasf, aggregazione=agg, freq_nativa=freq)


SERIE = [
    # ---------------- Stati Uniti ----------------
    s("us_tasso", "US", "tasso_policy", "Fed Funds effettivo", "%", "FRED", "FEDFUNDS", "Federal Reserve"),
    s("us_cpi", "US", "inflazione", "Inflazione CPI (a/a)", "%", "FRED", "CPIAUCSL", "U.S. BLS", trasf="yoy"),
    s("us_core_pce", "US", "inflazione_core", "Core PCE (a/a)", "%", "FRED", "PCEPILFE", "U.S. BEA", trasf="yoy"),
    s("us_disocc", "US", "disoccupazione", "Tasso di disoccupazione", "%", "FRED", "UNRATE", "U.S. BLS"),
    s("us_curva", "US", "curva", "Curva 10a-2a", "p.p.", "FRED", "T10Y2Y", "Federal Reserve", freq="D"),
    s("us_curva3m", "US", "curva_3m", "Curva 10a-3m", "p.p.", "FRED", "T10Y3M", "Federal Reserve", freq="D"),
    s("us_bilancio", "US", "bilancio_bc", "Bilancio Fed (attivo totale)", "mln USD", "FRED", "WALCL", "Federal Reserve", agg="ultimo", freq="W"),
    s("us_prodind", "US", "attivita", "Produzione industriale (a/a)", "%", "FRED", "INDPRO", "Federal Reserve", trasf="yoy"),
    s("us_pil", "US", "pil", "PIL reale (a/a)", "%", "FRED", "GDPC1", "U.S. BEA", trasf="yoy4", freq="Q"),
    s("us_hy", "US", "credito", "Spread High Yield", "p.p.", "FRED", "BAMLH0A0HYM2", "ICE BofA", freq="D"),
    s("us_vix", "US", "rischio", "VIX", "indice", "FRED", "VIXCLS", "CBOE", freq="D"),
    s("us_sp500", "US", "mercato", "S&P 500", "punti", "FRED", "SP500", "S&P Dow Jones Indices", agg="ultimo", freq="D"),
    s("us_cli", "US", "cli", "Indicatore anticipatore OCSE", "indice", "OCSE", OCSE_CLI.format(a="USA"), "OCSE"),
    # ---------------- Eurozona ----------------
    s("ea_tasso", "EA", "tasso_policy", "Tasso sui depositi BCE", "%", "BCE", "FM/D.U2.EUR.4F.KR.DFR.LEV", "BCE", agg="ultimo", freq="D"),
    s("ea_hicp", "EA", "inflazione", "Inflazione HICP (a/a)", "%", "FRED", "CP0000EZ19M086NEST", "Eurostat", trasf="yoy"),
    s("ea_core", "EA", "inflazione_core", "HICP core (a/a)", "%", "BCE", "ICP/M.U2.N.XEF000.4.ANR", "BCE/Eurostat"),
    s("ea_disocc", "EA", "disoccupazione", "Tasso di disoccupazione", "%", "BCE", "LFSI/M.I9.S.UNEHRT.TOTAL0.15_74.T", "Eurostat"),
    s("ea_curva", "EA", "curva", "Curva 10a-2a (AAA)", "p.p.", "BCE", "YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_10Y", "BCE", freq="D",
      chiave2="YC/B.U2.EUR.4F.G_N_A.SV_C_YM.SR_2Y"),
    s("ea_bilancio", "EA", "bilancio_bc", "Bilancio Eurosistema", "mln EUR", "BCE", "ILM/W.U2.C.T000000.Z5.Z01", "BCE", agg="ultimo", freq="W"),
    s("ea_pil", "EA", "pil", "PIL reale (a/a)", "%", "BCE", "MNA/Q.Y.I9.W2.S1.S1.B.B1GQ._Z._Z._Z.EUR.LR.GY", "Eurostat", freq="Q"),
    s("ea_m3", "EA", "moneta", "Aggregato M3 (a/a)", "%", "BCE", "BSI/M.U2.Y.V.M30.X.I.U2.2300.Z01.A", "BCE"),
    s("ea_eurusd", "EA", "cambio", "Cambio EUR/USD", "USD", "BCE", "EXR/D.USD.EUR.SP00.A", "BCE", freq="D"),
    s("ea_cli", "EA", "cli", "Indicatore anticipatore OCSE (Germania)", "indice", "OCSE", OCSE_CLI.format(a="DEU"), "OCSE"),
    # ---------------- Cina ----------------
    s("cn_tasso", "CN", "tasso_policy", "Tasso interbancario 3 mesi", "%", "OCSE", OCSE_FIN.format(a="CHN", m="IR3TIB"), "OCSE / PBoC"),
    s("cn_10a", "CN", "rendimento_10a", "Rendimento decennale", "%", "OCSE", OCSE_FIN.format(a="CHN", m="IRLT"), "OCSE"),
    s("cn_cpi", "CN", "inflazione", "Inflazione CPI (a/a)", "%", "OCSE", OCSE_CPI.format(a="CHN"), "OCSE / NBS"),
    s("cn_cli", "CN", "cli", "Indicatore anticipatore OCSE", "indice", "OCSE", OCSE_CLI.format(a="CHN"), "OCSE"),
    s("cn_usdcny", "CN", "cambio", "Cambio USD/CNY", "CNY", "FRED", "DEXCHUS", "Federal Reserve", freq="D"),
    # ---------------- Giappone ----------------
    s("jp_tasso", "JP", "tasso_policy", "Tasso call overnight", "%", "FRED", "IRSTCI01JPM156N", "OCSE / BoJ"),
    s("jp_10a", "JP", "rendimento_10a", "Rendimento decennale", "%", "OCSE", OCSE_FIN.format(a="JPN", m="IRLT"), "OCSE"),
    s("jp_cpi", "JP", "inflazione", "Inflazione CPI (a/a)", "%", "OCSE", OCSE_CPI.format(a="JPN"), "OCSE"),
    s("jp_disocc", "JP", "disoccupazione", "Tasso di disoccupazione", "%", "FRED", "LRHUTTTTJPM156S", "OCSE"),
    s("jp_bilancio", "JP", "bilancio_bc", "Bilancio Bank of Japan", "100 mln JPY", "FRED", "JPNASSETS", "Bank of Japan", agg="ultimo"),
    s("jp_cli", "JP", "cli", "Indicatore anticipatore OCSE", "indice", "OCSE", OCSE_CLI.format(a="JPN"), "OCSE"),
    # ---------------- Regno Unito ----------------
    s("uk_tasso", "UK", "tasso_policy", "Tasso overnight", "%", "OCSE", OCSE_FIN.format(a="GBR", m="IRSTCI"), "OCSE / BoE"),
    s("uk_10a", "UK", "rendimento_10a", "Rendimento decennale", "%", "OCSE", OCSE_FIN.format(a="GBR", m="IRLT"), "OCSE"),
    s("uk_cpi", "UK", "inflazione", "Inflazione CPI (a/a)", "%", "OCSE", OCSE_CPI.format(a="GBR"), "OCSE / ONS"),
    s("uk_disocc", "UK", "disoccupazione", "Tasso di disoccupazione", "%", "FRED", "LRHUTTTTGBM156S", "OCSE"),
    s("uk_cli", "UK", "cli", "Indicatore anticipatore OCSE", "indice", "OCSE", OCSE_CLI.format(a="GBR"), "OCSE"),
    # ---------------- Mondo ----------------
    s("g20_cli", "G20", "cli", "Indicatore anticipatore OCSE G20", "indice", "OCSE", OCSE_CLI.format(a="G20"), "OCSE"),
]

# Previsioni FMI (World Economic Outlook) per la vista d'insieme.
FMI_INDICATORI = {"NGDP_RPCH": "Crescita PIL reale %", "PCPIPCH": "Inflazione media %", "LUR": "Disoccupazione %"}
FMI_PAESI = {"WEOWORLD": "Mondo", "USA": "Stati Uniti", "EURO": "Eurozona", "CHN": "Cina", "JPN": "Giappone",
             "GBR": "Regno Unito", "DEU": "Germania", "ITA": "Italia", "FRA": "Francia", "IND": "India", "BRA": "Brasile"}

# Seconde fonti usate SOLO dall'agente verificatore per il controllo incrociato.
CONTROLLI_INCROCIATI = [
    # serie, fonte alternativa, come confrontare, tolleranza
    dict(serie="ea_tasso", fonte="FRED", chiave="ECBDFR", tipo="ultimo", tolleranza=0.01,
         descr="Tasso BCE: API BCE vs FRED"),
    dict(serie="ea_hicp", fonte="BCE", chiave="ICP/M.U2.N.000000.4.ANR", tipo="sovrapposizione", tolleranza=0.25,
         descr="Inflazione Eurozona: Eurostat (via FRED) vs BCE, mesi in comune"),
    dict(serie="ea_bilancio", fonte="FRED", chiave="ECBASSETSW", tipo="ultimo_rel", tolleranza=0.5,
         descr="Bilancio Eurosistema: API BCE vs FRED (scarto %)"),
    dict(serie="uk_tasso", fonte="FRED", chiave="IRSTCI01GBM156N", tipo="sovrapposizione", tolleranza=0.05,
         descr="Tasso UK: OCSE diretto vs FRED"),
    dict(serie="us_cpi", fonte="FMI", chiave="PCPIPCH/USA", tipo="media_annua", tolleranza=0.3,
         descr="Inflazione USA media annua: BLS vs FMI"),
    dict(serie="cn_cpi", fonte="BM", chiave="FP.CPI.TOTL.ZG/CHN", tipo="media_annua", tolleranza=0.4,
         descr="Inflazione Cina media annua: OCSE vs Banca Mondiale"),
    dict(serie="jp_cpi", fonte="FMI", chiave="PCPIPCH/JPN", tipo="media_annua", tolleranza=0.4,
         descr="Inflazione Giappone media annua: OCSE vs FMI"),
    dict(serie="us_disocc", fonte="FMI", chiave="LUR/USA", tipo="media_annua", tolleranza=0.3,
         descr="Disoccupazione USA media annua: BLS vs FMI"),
    dict(serie="ea_disocc", fonte="FMI", chiave="LUR/EURO", tipo="media_annua", tolleranza=0.4,
         descr="Disoccupazione Eurozona media annua: Eurostat vs FMI"),
    # La BCE non pubblica ancora il 2026 per l'HICP: per i mesi recenti l'inflazione dell'Eurozona ha una sola fonte.
    # Controllo fisso: la Germania (circa un quarto dell'Eurozona) deve muoversi nella stessa direzione.
    # Non si confrontano i livelli, che sono diversi per natura, ma il segno delle variazioni mensili.
    dict(id="ea_hicp_deu", serie="ea_hicp", fonte="OCSE", chiave=OCSE_CPI.format(a="DEU"), tipo="direzione", tolleranza=0.1,
         descr="Inflazione Eurozona: direzione confermata dal CPI Germania (OCSE)"),
]

# Personalizzazione per i social (modificabili anche dalla dashboard).
FIRMA_SOCIAL = "@greghoweinforma"
LINK_PUBBLICO = ""     # es. l'indirizzo dove pubblichi la dashboard
