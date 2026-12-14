"""Confiabilidade da codificação da linha do tempo (kappa de Cohen) e indicador de H2.

Lê prep/codificacao_kappa.csv, que traz, para os 41 eventos, a codificação cega do autor,
a codificação independente do revisor (Claude Opus) e a codificação final, com a decisão
de cada divergência. Uso: python3 prep/kappa.py
"""
import csv
import math
from pathlib import Path

ARQ = Path(__file__).with_name("codificacao_kappa.csv")
linhas = list(csv.DictReader(open(ARQ, encoding="utf-8")))


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    cats = sorted(set(a) | set(b))
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    k = (po - pe) / (1 - pe)
    ep = math.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))  # erro-padrão aproximado
    return po, k, k - 1.96 * ep, k + 1.96 * ep


def fisher(a, b, c, d):
    """Teste exato de Fisher bicaudal para a tabela [[a, b], [c, d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    p = lambda x: math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, r1 - (n - c1)), min(r1, c1) + 1) if p(x) <= p0 * (1 + 1e-9))


print(f"{len(linhas)} eventos codificados por autor e revisor\n")
for campo, nome in [("tipo", "Tipo de ação"), ("eua", "Participação dos EUA")]:
    a = [l[f"{campo}_autor"] for l in linhas]
    b = [l[f"{campo}_revisor"] for l in linhas]
    po, k, lo, hi = kappa(a, b)
    acordos = sum(x == y for x, y in zip(a, b))
    print(f"{nome}: {acordos} de {len(a)} iguais ({po:.1%}); kappa = {k:.2f} (IC 95% ~ {lo:.2f} a {hi:.2f})")

div = [l for l in linhas if l["divergencia"] == "sim"]
print(f"\n{len(div)} eventos com divergência, resolvidos pelas definições do protocolo:")
for l in div:
    print(f"  {l['n_planilha']:>2}. {l['evento']}: {l['tipo_final']}, EUA={l['eua_final']}. {l['decisao']}")

print("\nH2: parcela multilateral nas ações com participação dos EUA (antes e desde jan/2025)")
for versao in ["autor", "revisor", "final"]:
    base = [l for l in linhas if l[f"eua_{versao}"] == "1"]
    antes = [l for l in base if l["data"] < "2025-01-01"]
    depois = [l for l in base if l["data"] >= "2025-01-01"]
    ma = sum(l[f"tipo_{versao}"] == "multilateral" for l in antes)
    md = sum(l[f"tipo_{versao}"] == "multilateral" for l in depois)
    p = fisher(ma, len(antes) - ma, md, len(depois) - md)
    print(f"  {versao:8}: {ma}/{len(antes)} = {ma/len(antes):.0%} -> {md}/{len(depois)} = {md/len(depois):.0%}  (Fisher, p = {p:.3f})")

print("\nH2 por recorte da linha do tempo (codificação final, prep/eventos.csv)")
eventos = list(csv.DictReader(open(Path(__file__).with_name("eventos.csv"), encoding="utf-8-sig")))
recortes = [
    ("todos os eventos", lambda e: True),
    ("só os ligados aos dois conflitos", lambda e: e["conflito"] in ("Rússia × Ucrânia", "EUA × Irã", "Ambos")),
    ("sem as ações militares", lambda e: e["instrumento"] != "militar"),
    ("só sanções, tarifas, isenções e estoques", lambda e: e["instrumento"] in ("sanção", "tarifa", "isenção", "estoques")),
]
for nome, filtro in recortes:
    base = [e for e in eventos if filtro(e) and e["eua"] == "1"]
    antes = [e for e in base if e["data"] < "2025-01-01"]
    depois = [e for e in base if e["data"] >= "2025-01-01"]
    ma = sum(e["tipo"] == "multilateral" for e in antes)
    md = sum(e["tipo"] == "multilateral" for e in depois)
    p = fisher(ma, len(antes) - ma, md, len(depois) - md)
    print(f"  {nome:42}: {ma}/{len(antes)} = {ma/len(antes):.0%} -> {md}/{len(depois)} = {md/len(depois):.0%}  (Fisher, p = {p:.3f})")
