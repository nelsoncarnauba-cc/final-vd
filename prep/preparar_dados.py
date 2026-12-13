"""Gera os arquivos de docs/data/ usados pelo notebook.

Uso (na raiz do repositório):
    python prep/preparar_dados.py                # gera docs/data/
    python prep/preparar_dados.py --baixar-brent # atualiza a série diária do Brent antes

Fontes de entrada, em ordem de preferência:
  1. prep/anp/  -> CSVs oficiais do Anuário Estatístico ANP 2026 (dados abertos),
                   com os nomes originais, por exemplo
                   anuario-2026-dados_abertos-tabela1-2.csv. Baixe-os de
                   https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/anuario/anuario-estatistico-2026-dados-abertos
  2. prep/transcrito/ -> transcrição das mesmas tabelas (formato largo), feita por
                   leitura automatizada em 22/10/2026 e 24/11/2026; serve até os
                   oficiais serem colocados em prep/anp/.
  Tabelas da Seção 2 usadas só no capítulo Brasil (2.43, 2.59, 2.60, 2.64) vêm de
  prep/transcrito/brasil_series.csv e tabela2-59_diesel_2025.csv.
  prep/fontes/ -> Brent diário (EIA, via github.com/datasets/oil-prices),
                  geometrias Natural Earth 1:110m (pacote world-atlas) e pontos de
                  rótulo dos países (Natural Earth).
  prep/eventos.csv -> linha do tempo de ações (protocolo de codificação no README).

Unidades: petróleo em mil barris/dia (inclui LGN); gás natural em bilhões de m³/ano;
reservas em bilhões de barris; refino em mil barris/dia; exportação de petróleo do
Brasil (Tab. 2.57) em mil barris/ano; diesel em mil m³/ano.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PREP = RAIZ / "prep"
SAIDA = RAIZ / "docs" / "data"
ANOS = list(range(2016, 2026))
BRENT_URL = "https://raw.githubusercontent.com/datasets/oil-prices/main/data/brent-daily.csv"
M3_PARA_BARRIL = 6.28981

# --------------------------------------------------------------------------- nomes
ISO3 = {
    "Canadá": "CAN", "Estados Unidos": "USA", "México": "MEX",
    "Argentina": "ARG", "Bolívia": "BOL", "Brasil": "BRA", "Chile": "CHL", "Colômbia": "COL",
    "Equador": "ECU", "Guiana": "GUY", "Peru": "PER", "Trinidad e Tobago": "TTO",
    "Venezuela": "VEN", "Curaçao": "CUW", "Uruguai": "URY", "Panamá": "PAN", "Jamaica": "JAM",
    "Bahamas": "BHS", "Aruba": "ABW", "Santa Lúcia": "LCA",
    "Bonaire, Saint Eustatius e Saba": "BES", "Ilhas Virgens Americanas": "VIR",
    "Alemanha": "DEU", "Áustria": "AUT", "Bélgica": "BEL", "Bulgária": "BGR", "Chipre": "CYP",
    "Croácia": "HRV", "Dinamarca": "DNK", "Eslováquia": "SVK", "Eslovênia": "SVN",
    "Espanha": "ESP", "Estônia": "EST", "Estonia": "EST", "Finlândia": "FIN", "França": "FRA",
    "Grécia": "GRC", "Hungria": "HUN", "Irlanda": "IRL", "Islândia": "ISL", "Itália": "ITA",
    "Letônia": "LVA", "Lituânia": "LTU", "Luxemburgo": "LUX", "Macedônia do Norte": "MKD",
    "Noruega": "NOR", "Países Baixos (Holanda)": "NLD", "Países Baixos": "NLD",
    "Polônia": "POL", "Portugal": "PRT", "Reino Unido": "GBR", "República Tcheca": "CZE",
    "Romênia": "ROU", "Suécia": "SWE", "Suíça": "CHE", "Turquia": "TUR", "Ucrânia": "UKR",
    "Gibraltar": "GIB",
    "Azerbaijão": "AZE", "Belarus": "BLR", "Cazaquistão": "KAZ", "Rússia": "RUS",
    "Turcomenistão": "TKM", "Uzbequistão": "UZB", "Quirguistão": "KGZ",
    "Arábia Saudita": "SAU", "Bahrein": "BHR", "Catar": "QAT", "Coveite": "KWT",
    "Emirados Árabes Unidos": "ARE", "Iêmen": "YEM", "Irã": "IRN", "Iraque": "IRQ",
    "Israel": "ISR", "srael": "ISR", "Omã": "OMN", "Síria": "SYR",
    "Angola": "AGO", "Argélia": "DZA", "Chade": "TCD", "Congo": "COG", "Egito": "EGY",
    "Gabão": "GAB", "Gana": "GHA", "Guiné Equatorial": "GNQ", "Líbia": "LBY",
    "Marrocos": "MAR", "Nigéria": "NGA", "Serra Leoa": "SLE", "Sudão": "SDN",
    "Sudão do Sul": "SSD", "Tunísia": "TUN", "África do Sul": "ZAF", "Libéria": "LBR",
    "Austrália": "AUS", "Bangladesh": "BGD", "Brunei": "BRN", "China": "CHN",
    "Coreia do Sul": "KOR", "Filipinas": "PHL", "Hong Kong": "HKG", "Índia": "IND",
    "Indonésia": "IDN", "Japão": "JPN", "Malásia": "MYS", "Mianmar": "MMR",
    "Mongólia": "MNG", "Nova Zelândia": "NZL", "Paquistão": "PAK", "Singapura": "SGP",
    "Sri Lanka": "LKA", "Tailândia": "THA", "Taiwan": "TWN", "Taiwan (Formosa)": "TWN",
    "Vietnã": "VNM", "Ilhas Marshall": "MHL",
}
AGREGADOS = {
    "Outros", "América Central", "Outros América do Sul", "Outros Caribe", "África Central",
    "África Ocidental", "África Oriental", "Outros Norte da África", "Outros Sul da África",
    "Outros (Europa)",
}
# nome de exibição (padronizado) e rótulo curto para os gráficos
NOME = {"KWT": "Kuwait", "NLD": "Países Baixos", "ARE": "Emirados Árabes Unidos",
        "BES": "Bonaire", "TWN": "Taiwan", "ISR": "Israel", "EST": "Estônia"}
CURTO = {"USA": "EUA", "ARE": "Emirados", "SAU": "Arábia Saudita", "GBR": "Reino Unido",
         "KOR": "Coreia do Sul", "TTO": "Trinidad e T.", "GNQ": "Guiné Equat.",
         "SSD": "Sudão do Sul", "MKD": "Macedônia N.", "CZE": "Tchéquia", "NLD": "Países Baixos"}
SANCIONADOS = {"RUS", "IRN", "VEN"}
# países fora do Natural Earth 1:110m: ponto de rótulo manual (lon, lat)
PONTOS_EXTRA = {
    "SGP": (103.82, 1.35), "HKG": (114.17, 22.32), "BHR": (50.56, 26.07),
    "GIB": (-5.35, 36.14), "ABW": (-69.97, 12.52), "LCA": (-60.98, 13.91),
    "BES": (-68.26, 12.15), "VIR": (-64.90, 18.34), "MHL": (171.18, 7.13),
    "CUW": (-68.99, 12.17), "MLT": (14.44, 35.90), "SSD": (31.30, 7.00),
}


def numero(x) -> float | None:
    """Converte '1.234,5', '1234,5', '1234.5', '7,14751E-06' e vazio."""
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return None if pd.isna(x) else float(x)
    s = str(x).strip()
    if s in ("", "-", "N/A", "nan"):
        return None
    # Os CSV da ANP usam vírgula decimal e nenhum separador de milhar.
    return float(s.replace(",", "."))


# --------------------------------------------------------------------------- leitura
def ler_oficial(caminho: Path) -> pd.DataFrame:
    """CSV oficial (longo): [BLOCO;]REGIÃO GEOGRÁFICA;PAÍS;<VALOR>;ANO -> largo."""
    df = pd.read_csv(caminho, sep=";", encoding="utf-8-sig", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    fixas = {"BLOCO", "REGIÃO GEOGRÁFICA", "PAÍS", "ANO"}
    valor = [c for c in df.columns if c not in fixas]
    if len(valor) != 1:
        raise ValueError(f"{caminho.name}: não achei a coluna de valor em {list(df.columns)}")
    df["valor"] = df[valor[0]].map(numero)
    df["ANO"] = df["ANO"].astype(int)
    if "BLOCO" not in df.columns:
        df["BLOCO"] = ""
    largo = df.pivot_table(index=["REGIÃO GEOGRÁFICA", "BLOCO", "PAÍS"], columns="ANO",
                           values="valor", aggfunc="first").reset_index()
    largo.columns = ["REGIAO", "BLOCO", "PAIS"] + [int(c) for c in largo.columns[3:]]
    return largo


def ler_transcrito(caminho: Path) -> pd.DataFrame:
    df = pd.read_csv(caminho, sep=";", encoding="utf-8", dtype=str, keep_default_na=False)
    for c in df.columns[3:]:
        df[c] = df[c].map(numero)
    df.columns = list(df.columns[:3]) + [int(c) for c in df.columns[3:]]
    return df


def tabela(n: str) -> tuple[pd.DataFrame, str]:
    oficial = PREP / "anp" / f"anuario-2026-dados_abertos-tabela{n}.csv"
    if oficial.exists():
        return ler_oficial(oficial), "oficial"
    return ler_transcrito(PREP / "transcrito" / f"tabela{n}.csv"), "transcrito"


def por_pais(df: pd.DataFrame) -> dict[str, dict]:
    """{iso3: {'regiao','bloco','nome_anp', ano: valor}} sem agregados."""
    out = {}
    for _, r in df.iterrows():
        nome = str(r["PAIS"]).strip()
        if nome in AGREGADOS:
            continue
        iso = ISO3.get(nome)
        if iso is None:
            raise KeyError(f"País sem código ISO: {nome!r} — inclua em ISO3")
        reg = {"regiao": r["REGIAO"], "bloco": (r["BLOCO"] or "").strip(), "nome_anp": nome}
        reg.update({a: (None if pd.isna(r.get(a)) else float(r.get(a))) for a in ANOS})
        out[iso] = reg
    return out


def total_mundo(df: pd.DataFrame) -> dict[int, float]:
    return {a: float(pd.to_numeric(df[a], errors="coerce").sum()) for a in ANOS}


# --------------------------------------------------------------------------- etapas
def pontos_rotulo() -> dict[str, dict]:
    pontos = {}
    arq = PREP / "fontes" / "ne_110m_pontos.csv"
    with open(arq, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pontos[r["iso3"]] = {"iso_n3": r["iso_n3"], "lon": float(r["lon"]),
                                 "lat": float(r["lat"]), "nome_ne": r["nome_pt"]}
    for iso, (lon, lat) in PONTOS_EXTRA.items():
        pontos.setdefault(iso, {"iso_n3": "", "lon": lon, "lat": lat, "nome_ne": ""})
    return pontos


def atualizar_pontos_ne(geojson: Path) -> None:
    """Extrai do GeoJSON do Natural Earth o ponto de rótulo de cada país."""
    g = json.loads(geojson.read_text(encoding="utf-8"))
    with open(PREP / "fontes" / "ne_110m_pontos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["iso3", "iso_n3", "nome_pt", "lon", "lat"])
        for ft in g["features"]:
            p = ft["properties"]
            n3 = p["ISO_N3"] if p["ISO_N3"] not in ("-99", -99) else p.get("ISO_N3_EH", "")
            w.writerow([p["ADM0_A3"], str(n3).zfill(3) if str(n3) not in ("-99", "") else "",
                        p["NAME_PT"], p["LABEL_X"], p["LABEL_Y"]])


def baixar_brent() -> None:
    destino = PREP / "fontes" / "brent-daily.csv"
    with urllib.request.urlopen(BRENT_URL, timeout=60) as r:
        destino.write_bytes(r.read())
    print("Brent atualizado:", destino)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baixar-brent", action="store_true")
    ap.add_argument("--ne-geojson", type=Path, help="GeoJSON Natural Earth 110m para regenerar pontos")
    args = ap.parse_args()
    if args.baixar_brent:
        baixar_brent()
    if args.ne_geojson:
        atualizar_pontos_ne(args.ne_geojson)
    SAIDA.mkdir(parents=True, exist_ok=True)

    fontes = {}
    t = {}
    for n in ("1-1", "1-2", "1-3", "1-4", "1-7", "1-8"):
        t[n], fontes[f"tabela{n}"] = tabela(n)
    prod_p, cons_p = por_pais(t["1-2"]), por_pais(t["1-3"])
    prod_g, cons_g = por_pais(t["1-7"]), por_pais(t["1-8"])
    reservas, refino = por_pais(t["1-1"]), por_pais(t["1-4"])
    pontos = pontos_rotulo()

    # ---- países
    isos = sorted(set(prod_p) | set(cons_p) | set(prod_g) | set(cons_g))
    paises, sem_ponto = [], []
    for iso in isos:
        base = next(d[iso] for d in (prod_p, cons_p, prod_g, cons_g, reservas, refino) if iso in d)
        bloco = next((d[iso]["bloco"] for d in (prod_p, prod_g, reservas) if iso in d and d[iso]["bloco"]), "NÃO-OPEP")
        pt = pontos.get(iso)
        if pt is None:
            sem_ponto.append(iso)
        nome = NOME.get(iso, base["nome_anp"])
        paises.append({
            "iso3": iso, "nome": nome, "curto": CURTO.get(iso, nome), "nome_anp": base["nome_anp"],
            "regiao": base["regiao"], "bloco": bloco, "sancionado": iso in SANCIONADOS,
            "iso_n3": pt["iso_n3"] if pt else "", "lon": pt["lon"] if pt else None,
            "lat": pt["lat"] if pt else None,
        })
    if sem_ponto:
        print("AVISO: sem ponto de rótulo:", sem_ponto, file=sys.stderr)

    # ---- energia (formato tidy)
    linhas = []
    for iso in isos:
        for en, P, C in (("petroleo", prod_p, cons_p), ("gas", prod_g, cons_g)):
            if iso not in P and iso not in C:
                continue
            for a in ANOS:
                p = P[iso][a] if iso in P else None
                c = C[iso][a] if iso in C else None
                if p is None and c is None:
                    continue
                # Sem produção discriminada: produção nula ou pequena, somada em "Outros".
                prod_na = iso not in P
                # Sem consumo discriminado: consumo está num agregado regional; saldo indefinido.
                cons_na = iso not in C or c is None
                pv = 0.0 if (prod_na or p is None) else p
                linha = {"iso3": iso, "ano": a, "en": en, "prod": round(pv, 3),
                         "cons": None if cons_na else round(c, 3),
                         "saldo": None if cons_na else round(pv - c, 3)}
                if prod_na:
                    linha["prod_na"] = True
                if en == "petroleo":
                    if iso in reservas and reservas[iso][a] is not None:
                        linha["res"] = round(reservas[iso][a], 3)
                    if iso in refino and refino[iso][a] is not None:
                        linha["ref"] = round(refino[iso][a], 3)
                linhas.append(linha)

    mundo = {"petroleo": {"prod": total_mundo(t["1-2"]), "cons": total_mundo(t["1-3"])},
             "gas": {"prod": total_mundo(t["1-7"]), "cons": total_mundo(t["1-8"])}}

    # ---- preços anuais (Tab. 1.5)
    precos = pd.read_csv(PREP / "transcrito" / "tabela1-5_precos.csv", sep=";")
    precos_l = [{"ano": int(r.ANO), "brent": round(float(r.BRENT), 3), "wti": round(float(r.WTI), 3)}
                for r in precos.itertuples()]

    # ---- Brent diário
    b = pd.read_csv(PREP / "fontes" / "brent-daily.csv", parse_dates=["Date"])
    b = b[b["Date"] >= "2016-01-01"].dropna()
    b.to_csv(SAIDA / "brent.csv", index=False, date_format="%Y-%m-%d")
    media_diaria = b.groupby(b["Date"].dt.year)["Price"].mean().round(2).to_dict()

    # ---- Brasil
    s = pd.read_csv(PREP / "transcrito" / "brasil_series.csv", sep=";")
    serie = []
    for r in s.itertuples():
        prod_diesel = r.DIESEL_PROD_M3 / 1000  # mil m³
        serie.append({
            "ano": int(r.ANO),
            "export_liq_petroleo": round(r.EXPORT_LIQ_PETROLEO_MIL_M3_DIA, 3),
            "import_liq_derivados": round(r.IMPORT_LIQ_DERIVADOS_MIL_M3_DIA, 3),
            "diesel_import": round(r.DIESEL_IMPORT_MIL_M3, 3),
            "diesel_prod": round(prod_diesel, 3),
            "diesel_dependencia": round(r.DIESEL_IMPORT_MIL_M3 / (prod_diesel + r.DIESEL_IMPORT_MIL_M3), 4),
        })
    d = pd.read_csv(PREP / "transcrito" / "tabela2-59_diesel_2025.csv", sep=";")
    tot_d = d["DIESEL_2025_MIL_M3"].sum()
    diesel = [{"pais": r.PAIS, "iso3": ISO3.get(r.PAIS, ""), "mil_m3": float(r.DIESEL_2025_MIL_M3),
               "mil_bd": round(r.DIESEL_2025_MIL_M3 * M3_PARA_BARRIL / 365, 2),
               "parcela": round(r.DIESEL_2025_MIL_M3 / tot_d, 4)} for r in d.itertuples()]
    ex, fontes["tabela2-57"] = ler_exportacoes()
    cru = []
    for r in ex.itertuples():
        nome = str(r.PAIS).strip()
        v21 = 0.0 if r.v2021 is None or pd.isna(r.v2021) else float(r.v2021)
        v25 = 0.0 if r.v2025 is None or pd.isna(r.v2025) else float(r.v2025)
        if v21 == 0 and v25 == 0:
            continue
        cru.append({"pais": NOME.get(ISO3.get(nome, ""), nome), "iso3": ISO3.get(nome, ""),
                    "mil_barris_2021": round(v21, 3), "mil_barris_2025": round(v25, 3),
                    "mil_bd_2021": round(v21 / 365, 2), "mil_bd_2025": round(v25 / 365, 2)})
    cru.sort(key=lambda x: -x["mil_barris_2025"])
    brasil = {"serie": serie, "diesel_origem_2025": diesel, "cru_destino": cru,
              "unidades": {"export_liq_petroleo": "mil m³/dia", "import_liq_derivados": "mil m³/dia",
                           "diesel_import": "mil m³/ano", "diesel_prod": "mil m³/ano",
                           "mil_bd": "mil barris/dia", "mil_barris": "mil barris/ano"}}

    # ---- eventos
    ev = pd.read_csv(PREP / "eventos.csv", dtype=str, keep_default_na=False)
    obrig = {"id", "data", "evento", "ator", "eua", "conflito", "instrumento", "tipo", "fonte", "status"}
    falta = obrig - set(ev.columns)
    if falta:
        raise ValueError(f"eventos.csv sem colunas {falta}")
    tipos = {"unilateral", "bilateral", "multilateral"}
    ruins = ev[~ev["tipo"].isin(tipos)]
    if len(ruins):
        raise ValueError(f"tipo inválido em eventos.csv: {ruins[['id', 'tipo']].values.tolist()}")
    pd.to_datetime(ev["data"], format="%Y-%m-%d")  # valida datas
    shutil.copyfile(PREP / "eventos.csv", SAIDA / "eventos.csv")

    # ---- mapa
    shutil.copyfile(PREP / "fontes" / "countries-110m.json", SAIDA / "mundo-110m.json")

    # ---- gravação
    def grava(nome, obj):
        texto = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        (SAIDA / nome).write_text(texto, encoding="utf-8")

    grava("paises.json", paises)
    grava("energia.json", linhas)
    grava("precos.json", precos_l)
    grava("brasil.json", brasil)
    meta = {
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "fontes_anp": fontes,
        "brent_ultimo_pregao": b["Date"].max().strftime("%Y-%m-%d"),
        "brent_pregoes": int(len(b)),
        "brent_media_anual_diaria": {int(k): v for k, v in media_diaria.items()},
        "mundo": mundo,
        "eventos": int(len(ev)),
        "eventos_rascunho": int((ev["status"] == "rascunho").sum()),
    }
    grava("metadados.json", meta)
    print(json.dumps({k: v for k, v in meta.items() if k != "mundo"}, ensure_ascii=False, indent=1))
    print(f"{len(paises)} países, {len(linhas)} linhas de energia, {len(cru)} destinos do cru")


def ler_exportacoes() -> tuple[pd.DataFrame, str]:
    oficial = PREP / "anp" / "anuario-2026-dados_abertos-tabela2-57.csv"
    if oficial.exists():
        df = ler_oficial(oficial)
        df = df.rename(columns={2021: "v2021", 2025: "v2025"})[["PAIS", "v2021", "v2025"]]
        return df, "oficial"
    df = pd.read_csv(PREP / "transcrito" / "tabela2-57.csv", sep=";", dtype=str)
    df["v2021"] = df["2021"].map(numero)
    df["v2025"] = df["2025"].map(numero)
    return df[["PAIS", "v2021", "v2025"]], "transcrito"


if __name__ == "__main__":
    main()
