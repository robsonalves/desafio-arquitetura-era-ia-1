"""Mede o acoplamento de um pacote Python pela regua do requisito 3 do desafio.

Uso:
    python metrics/measure.py <pasta_do_codigo> <nome>

Ex.:
    python metrics/measure.py app/helpdesk v1-coupled

Grava metrics/results/<nome>.csv (cabecalho component,ca,ce,i,a,d) e
metrics/results/<nome>.png (grafico A x I com a Main Sequence).

Regua (fixa, igual para as tres medicoes, para serem comparaveis):
- componente = cada arquivo .py da pasta (inclui subpastas), identificado pelo
  caminho com pontos relativo a pasta medida (ex.: adapters.gateway), menos os
  __init__.py, que nao contam como componente.
- dependencia = um import (relativo ou absoluto) que resolve para OUTRO
  componente da mesma base. Libs externas e stdlib nao contam.
- Ca = quantos componentes importam este; Ce = quantos este importa.
- I = Ce / (Ce + Ca), ou 0 quando ambos 0.
- A = classes abstratas (herdam de typing.Protocol ou abc.ABC) / total de
  classes do modulo, ou 0 quando nao ha classes.
- D = |A + I - 1|. Valores arredondados para 2 casas.
"""

from __future__ import annotations

import ast
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS_DIR = Path(__file__).resolve().parent / "results"

_BASES_ABSTRATAS = {"Protocol", "ABC"}


def _componentes(pasta: Path) -> dict[str, Path]:
    """component (caminho com pontos relativo a pasta) -> arquivo, menos __init__."""
    mapa: dict[str, Path] = {}
    for arquivo in sorted(pasta.rglob("*.py")):
        if arquivo.name == "__init__.py":
            continue
        rel = arquivo.relative_to(pasta).with_suffix("")
        mapa[".".join(rel.parts)] = arquivo
    return mapa


def _nome_base_abstrata(base: ast.expr) -> str | None:
    if isinstance(base, ast.Name):
        return base.id
    if isinstance(base, ast.Attribute):
        return base.attr
    return None


def _abstratividade(arvore: ast.Module) -> float:
    classes = [n for n in ast.walk(arvore) if isinstance(n, ast.ClassDef)]
    if not classes:
        return 0.0
    abstratas = 0
    for classe in classes:
        if any(_nome_base_abstrata(b) in _BASES_ABSTRATAS for b in classe.bases):
            abstratas += 1
    return abstratas / len(classes)


def _candidatos_import(
    no: ast.AST, fqn_atual: str, raiz: str
) -> set[str]:
    """FQNs candidatos de um import. Interseccao com os componentes conhecidos
    decide o que e dependencia interna. Para `from X import a`, considera tanto
    X (modulo) quanto X.a (submodulo), cobrindo os dois estilos."""
    candidatos: set[str] = set()
    if isinstance(no, ast.ImportFrom):
        if no.level and no.level > 0:  # import relativo
            partes_pacote = fqn_atual.split(".")[:-1]  # pacote do modulo atual
            subir = no.level - 1
            base_partes = partes_pacote[: len(partes_pacote) - subir] if subir <= len(partes_pacote) else []
            if no.module:
                base_partes = base_partes + no.module.split(".")
            base = ".".join(base_partes)
        else:  # import absoluto
            base = no.module or ""
        if base:
            candidatos.add(base)
        for alias in no.names:
            candidatos.add(f"{base}.{alias.name}" if base else alias.name)
    elif isinstance(no, ast.Import):
        for alias in no.names:
            candidatos.add(alias.name)
    # so FQNs sob o pacote raiz interessam
    return {c for c in candidatos if c == raiz or c.startswith(raiz + ".")}


def medir(pasta: Path) -> list[dict]:
    raiz = pasta.name  # pacote raiz (ex.: helpdesk)
    componentes = _componentes(pasta)
    fqn_de = {comp: f"{raiz}.{comp}" for comp in componentes}
    fqns = set(fqn_de.values())

    ce: dict[str, set[str]] = {c: set() for c in componentes}
    abst: dict[str, float] = {}
    for comp, arquivo in componentes.items():
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        abst[comp] = round(_abstratividade(arvore), 2)
        for no in ast.walk(arvore):
            if isinstance(no, (ast.Import, ast.ImportFrom)):
                for cand in _candidatos_import(no, fqn_de[comp], raiz):
                    if cand in fqns and cand != fqn_de[comp]:
                        # mapeia FQN de volta para o componente
                        alvo = cand[len(raiz) + 1:]
                        ce[comp].add(alvo)

    ca: dict[str, int] = {c: 0 for c in componentes}
    for comp, deps in ce.items():
        for alvo in deps:
            ca[alvo] += 1

    linhas = []
    for comp in sorted(componentes):
        ce_n = len(ce[comp])
        ca_n = ca[comp]
        i = round(ce_n / (ce_n + ca_n), 2) if (ce_n + ca_n) else 0.0
        a = abst[comp]
        d = round(abs(a + i - 1), 2)
        linhas.append({"component": comp, "ca": ca_n, "ce": ce_n, "i": i, "a": a, "d": d})
    return linhas


def gravar_csv(linhas: list[dict], destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=["component", "ca", "ce", "i", "a", "d"])
        escritor.writeheader()
        escritor.writerows(linhas)


def gravar_grafico(linhas: list[dict], destino: Path, titulo: str) -> None:
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.plot([0, 1], [1, 0], "--", color="#888", label="Main Sequence (A + I = 1)")
    # zona de dor (canto inferior esquerdo) e zona do inutil (canto superior direito)
    ax.add_patch(plt.Polygon([(0, 0), (0.5, 0), (0, 0.5)], color="#e74c3c", alpha=0.08))
    ax.add_patch(plt.Polygon([(1, 1), (0.5, 1), (1, 0.5)], color="#95a5a6", alpha=0.08))
    ax.text(0.02, 0.02, "zona de dor", color="#c0392b", fontsize=9)
    for linha in linhas:
        ax.scatter(linha["i"], linha["a"], color="#2c7fb8", zorder=3)
        ax.annotate(linha["component"], (linha["i"], linha["a"]),
                    textcoords="offset points", xytext=(5, 4), fontsize=8)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_xlabel("I (instabilidade)")
    ax.set_ylabel("A (abstratividade)")
    ax.set_title(f"Main Sequence — {titulo}")
    ax.legend(loc="upper center")
    ax.grid(True, alpha=0.2)
    fig.tight_layout()
    fig.savefig(destino, dpi=120)
    plt.close(fig)


def main() -> None:
    if len(sys.argv) != 3:
        print("uso: python metrics/measure.py <pasta_do_codigo> <nome>", file=sys.stderr)
        raise SystemExit(2)
    pasta = Path(sys.argv[1]).resolve()
    nome = sys.argv[2]
    if not pasta.is_dir():
        print(f"pasta inexistente: {pasta}", file=sys.stderr)
        raise SystemExit(2)
    linhas = medir(pasta)
    gravar_csv(linhas, RESULTS_DIR / f"{nome}.csv")
    gravar_grafico(linhas, RESULTS_DIR / f"{nome}.png", nome)
    print(f"ok: metrics/results/{nome}.csv e {nome}.png ({len(linhas)} componentes)")


if __name__ == "__main__":
    main()
