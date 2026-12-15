import argparse
import json
import sys
from pathlib import Path

from . import core
from .server import servir

AJUDA = """ARA 674 · API para Planilhas — qualquer planilha virando API consultável.

Uso: ara674 <comando> [opções]

Comandos:
  demo                          demonstração offline (dados fictícios fixos)
  consultar ARQ.csv [--filtro "coluna op valor"]... [--busca TEXTO]
                    [--ordenar [-]coluna] [--pagina N] [--por-pagina N]
                    [--colunas a,b,c]
                                consulta a planilha e devolve JSON
                                (op: = != > >= < <= ~ contém)
  esquema ARQ.csv               esquema inferido (tipos, nulos, min/max)
  docs ARQ.csv [--formato md|json]
                                documentação gerada da API da planilha
  grafico [ARQUIVO]             gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]             guichê web em 127.0.0.1:6740
  --version / --help

CSV local com delimitador , ; ou tab. Colunas de senha/token saem
mascaradas (***). Nada sai da máquina.
"""


def _ler(caminho):
    return Path(caminho).read_text(encoding="utf-8-sig", errors="replace")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "version"):
        print(f"ara674 {core.VERSAO}")
        return 0
    comando, resto = argv[0], argv[1:]
    # aceita `--ordenar -preco` (argparse leria -preco como opção)
    resto = [f"--ordenar={resto[i + 1]}" if tok == "--ordenar"
             and i + 1 < len(resto) and resto[i + 1].startswith("-")
             else tok for i, tok in enumerate(resto)
             if not (i > 0 and resto[i - 1] == "--ordenar"
                     and tok.startswith("-"))]
    p = argparse.ArgumentParser(prog=f"ara674 {comando}")
    try:
        if comando == "demo":
            print(json.dumps(core.demo(), ensure_ascii=False, indent=2))
        elif comando == "consultar":
            p.add_argument("arquivo")
            p.add_argument("--filtro", action="append", default=[],
                           dest="filtros")
            p.add_argument("--busca", default="")
            p.add_argument("--ordenar")
            p.add_argument("--pagina", type=int, default=1)
            p.add_argument("--por-pagina", type=int, default=20)
            p.add_argument("--colunas")
            a = p.parse_args(resto)
            resultado = core.consultar(
                _ler(a.arquivo), filtros=a.filtros, busca=a.busca,
                ordenar=a.ordenar, pagina=a.pagina,
                por_pagina=a.por_pagina, colunas=a.colunas)
            print(json.dumps(resultado, ensure_ascii=False, indent=2))
        elif comando == "esquema":
            p.add_argument("arquivo")
            a = p.parse_args(resto)
            tabela = core.parse_csv(_ler(a.arquivo))
            print(json.dumps({
                "delimitador": tabela["delimitador"],
                "total_linhas": len(tabela["linhas"]),
                "esquema": core.esquema(tabela),
            }, ensure_ascii=False, indent=2))
        elif comando == "docs":
            p.add_argument("arquivo")
            p.add_argument("--formato", choices=("md", "json"), default="md")
            a = p.parse_args(resto)
            docs = core.gerar_docs(_ler(a.arquivo),
                                   nome=Path(a.arquivo).stem)
            if a.formato == "json":
                print(json.dumps(docs["openapi"], ensure_ascii=False,
                                 indent=2))
            else:
                sys.stdout.write(docs["markdown"])
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            destino = Path(a.arquivo)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(core.grafico_svg(), encoding="utf-8")
            print(f"gráfico em {destino}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=6740)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"comando desconhecido: {comando}\n\n{AJUDA}",
                  file=sys.stderr)
            return 2
    except (core.ErroPlanilha, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0
