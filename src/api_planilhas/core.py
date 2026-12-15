"""ARA 674 · API para Planilhas — núcleo local e privado.

Qualquer CSV local (delimitadores , ; ou tab) vira uma API JSON
consultável: esquema inferido, filtros, busca textual, ordenação,
paginação, seleção de colunas e documentação gerada. Colunas
sensíveis (senha/token e afins) saem mascaradas. Só biblioteca
padrão, zero rede.
"""
import csv
import io
import re
import unicodedata
from datetime import date, datetime

VERSAO = "1.0.0"
PORTA = 6740
MASCARA = "***"
DATA_REF = "2026-12-15"

_NULOS = {"", "null", "none", "na", "n/a", "nil"}
_BOOL = {
    "true": True, "false": False, "sim": True, "nao": False,
    "yes": True, "no": False, "verdadeiro": True, "falso": False,
}
_SENSIVEIS = ("senha", "password", "passwd", "token", "segredo",
              "secret", "api_key", "apikey", "chave_privada")
_RE_INT = re.compile(r"^[+-]?\d+$")
_RE_FLOAT = re.compile(
    r"^[+-]?(?:\d{1,3}(?:\.\d{3})+,\d+|\d+,\d+|\d+\.\d+|\d+[eE][+-]?\d+"
    r"|\d+\.\d*[eE][+-]?\d+)$")
_RE_FILTRO = re.compile(r"^\s*(.+?)\s*(>=|<=|!=|=|>|<|~)\s*(.*?)\s*$")


class ErroPlanilha(ValueError):
    """Erro de entrada do usuário (CSV, filtro, paginação...)."""


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto)
                   if not unicodedata.combining(c))


def eh_sensivel(nome_coluna):
    nome = _sem_acento(str(nome_coluna)).casefold()
    return any(p in nome for p in _SENSIVEIS)


def detectar_delimitador(texto):
    """Detecta , ; ou tab pela linha de cabeçalho (fora de aspas)."""
    for linha in texto.splitlines():
        if linha.strip():
            contagens = {}
            for delim in (";", ",", "\t"):
                dentro, n = False, 0
                for ch in linha:
                    if ch == '"':
                        dentro = not dentro
                    elif ch == delim and not dentro:
                        n += 1
                contagens[delim] = n
            melhor = max(contagens, key=lambda d: contagens[d])
            return melhor if contagens[melhor] > 0 else ","
    return ","


def _eh_data(valor):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S",
                "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(valor, fmt).date()
        except ValueError:
            continue
    return None


def _tipo_celula(valor):
    v = valor.strip()
    if v.casefold() in _NULOS:
        return "nulo"
    if _sem_acento(v).casefold() in _BOOL:
        return "bool"
    if _RE_INT.match(v):
        return "int"
    if _RE_FLOAT.match(v):
        return "float"
    if _eh_data(v) is not None:
        return "data"
    return "texto"


def _converter(valor, tipo):
    v = valor.strip()
    if v.casefold() in _NULOS:
        return None
    if tipo == "int":
        return int(v)
    if tipo == "float":
        if "," in v:  # 1.234,56 ou 24,90
            v = v.replace(".", "").replace(",", ".")
        return float(v)
    if tipo == "bool":
        return _BOOL[_sem_acento(v).casefold()]
    if tipo == "data":
        return _eh_data(v).isoformat()
    return v


def parse_csv(texto):
    """Lê o CSV e devolve tabela tipada: colunas, tipos e linhas (dicts)."""
    if texto is None or not str(texto).strip():
        raise ErroPlanilha("planilha vazia: cole ou indique um CSV com cabeçalho")
    texto = str(texto).lstrip("\ufeff")
    delim = detectar_delimitador(texto)
    leitor = csv.reader(io.StringIO(texto), delimiter=delim)
    registros = [r for r in leitor if any(c.strip() for c in r)]
    if not registros:
        raise ErroPlanilha("planilha vazia: nenhum registro encontrado")
    cabecalho = [c.strip() or f"coluna_{i + 1}"
                 for i, c in enumerate(registros[0])]
    if len(set(cabecalho)) != len(cabecalho):
        raise ErroPlanilha("cabeçalho com nomes de coluna repetidos: "
                           + ", ".join(cabecalho))
    brutas = []
    for num, reg in enumerate(registros[1:], start=2):
        if len(reg) > len(cabecalho):
            raise ErroPlanilha(
                f"linha {num} tem {len(reg)} campos, cabeçalho tem "
                f"{len(cabecalho)}")
        brutas.append(reg + [""] * (len(cabecalho) - len(reg)))
    tipos = {}
    for i, nome in enumerate(cabecalho):
        vistos = {_tipo_celula(r[i]) for r in brutas} - {"nulo"}
        if not vistos:
            tipos[nome] = "texto"
        elif len(vistos) == 1:
            tipos[nome] = vistos.pop()
        elif vistos == {"int", "float"}:
            tipos[nome] = "float"
        else:
            tipos[nome] = "texto"
    linhas = [{nome: _converter(reg[i], tipos[nome])
               for i, nome in enumerate(cabecalho)} for reg in brutas]
    return {"delimitador": delim, "colunas": cabecalho,
            "tipos": tipos, "linhas": linhas}


def esquema(tabela):
    """Esquema inferido: tipo, nulos, distintos, min/max por coluna."""
    resultado = []
    for nome in tabela["colunas"]:
        valores = [l[nome] for l in tabela["linhas"]]
        presentes = [v for v in valores if v is not None]
        sensivel = eh_sensivel(nome)
        distintos = sorted({str(v) for v in presentes})
        resultado.append({
            "nome": nome,
            "tipo": tabela["tipos"][nome],
            "sensivel": sensivel,
            "nulos": len(valores) - len(presentes),
            "distintos": len(distintos),
            "min": MASCARA if sensivel and presentes else
                   (min(presentes) if presentes else None),
            "max": MASCARA if sensivel and presentes else
                   (max(presentes) if presentes else None),
            "exemplos": [MASCARA] * min(3, len(distintos)) if sensivel
                        else distintos[:3],
        })
    return resultado


def _mascarar_linha(linha, colunas):
    return {c: (MASCARA if eh_sensivel(c) and linha[c] is not None
                else linha[c]) for c in colunas}


def _coagir(valor, tipo, coluna):
    """Converte o valor de um filtro para o tipo inferido da coluna."""
    if not isinstance(valor, str):
        return valor
    v = valor.strip()
    try:
        if tipo == "int":
            return int(v)
        if tipo == "float":
            return float(v.replace(".", "").replace(",", ".")
                         if "," in v else v)
        if tipo == "bool":
            chave = _sem_acento(v).casefold()
            if chave not in _BOOL:
                raise ValueError
            return _BOOL[chave]
        if tipo == "data":
            d = _eh_data(v)
            if d is None:
                raise ValueError
            return d.isoformat()
    except ValueError:
        raise ErroPlanilha(
            f"valor {valor!r} não combina com a coluna {coluna!r} "
            f"(tipo {tipo})") from None
    return v


def parse_filtro(filtro):
    """'preco>=20' -> (coluna, op, valor); dict passa direto validado."""
    if isinstance(filtro, dict):
        try:
            return (str(filtro["coluna"]), str(filtro["op"]),
                    filtro.get("valor", ""))
        except KeyError:
            raise ErroPlanilha(
                "filtro precisa de coluna, op e valor") from None
    m = _RE_FILTRO.match(str(filtro))
    if not m:
        raise ErroPlanilha(
            f"filtro inválido: {filtro!r} (use coluna op valor, "
            "op em = != > >= < <= ~)")
    return m.group(1).strip(), m.group(2), m.group(3)


def _passa(linha, coluna, op, valor, tipo):
    atual = linha[coluna]
    if op == "~":
        return atual is not None and str(valor).casefold() in str(atual).casefold()
    if atual is None:
        return op == "!=" and valor is not None
    alvo = _coagir(valor, tipo, coluna)
    if tipo == "texto" and isinstance(alvo, str):
        a, b = atual.casefold(), alvo.casefold()
    else:
        a, b = atual, alvo
    return {"=": a == b, "!=": a != b, ">": a > b, ">=": a >= b,
            "<": a < b, "<=": a <= b}[op]


def consultar(texto_csv, filtros=None, busca="", ordenar=None, pagina=1,
              por_pagina=20, colunas=None):
    """Consulta a planilha e devolve página JSON-pronta (mascarada)."""
    tabela = parse_csv(texto_csv)
    todas = tabela["colunas"]
    if isinstance(colunas, str):
        colunas = [c.strip() for c in colunas.split(",") if c.strip()]
    selecionadas = list(colunas) if colunas else list(todas)
    for c in selecionadas:
        if c not in todas:
            raise ErroPlanilha(f"coluna desconhecida: {c!r} "
                               f"(existem: {', '.join(todas)})")
    try:
        pagina, por_pagina = int(pagina), int(por_pagina)
    except (TypeError, ValueError):
        raise ErroPlanilha("pagina e por_pagina devem ser inteiros") from None
    if pagina < 1:
        raise ErroPlanilha("pagina deve ser >= 1")
    if not 1 <= por_pagina <= 500:
        raise ErroPlanilha("por_pagina deve ficar entre 1 e 500")

    linhas = list(tabela["linhas"])
    for filtro in filtros or []:
        coluna, op, valor = parse_filtro(filtro)
        if coluna not in todas:
            raise ErroPlanilha(f"filtro em coluna desconhecida: {coluna!r} "
                               f"(existem: {', '.join(todas)})")
        if op not in ("=", "!=", ">", ">=", "<", "<=", "~"):
            raise ErroPlanilha(f"operador inválido: {op!r}")
        linhas = [l for l in linhas
                  if _passa(l, coluna, op, valor, tabela["tipos"][coluna])]
    if busca:
        termo = str(busca).casefold()
        linhas = [l for l in linhas if any(
            not eh_sensivel(c) and l[c] is not None
            and termo in str(l[c]).casefold() for c in todas)]
    if ordenar:
        coluna, desc = _parse_ordenar(ordenar)
        if coluna not in todas:
            raise ErroPlanilha(f"ordenar por coluna desconhecida: {coluna!r}")
        linhas.sort(key=lambda l: (l[coluna] is None, l[coluna]),
                    reverse=desc)
        if desc:  # nulos sempre no fim, mesmo descendo
            linhas.sort(key=lambda l: l[coluna] is None)
    total = len(linhas)
    paginas = max(1, -(-total // por_pagina))
    inicio = (pagina - 1) * por_pagina
    pagina_linhas = linhas[inicio:inicio + por_pagina]
    return {
        "total": total, "pagina": pagina, "por_pagina": por_pagina,
        "paginas": paginas, "colunas": selecionadas,
        "linhas": [_mascarar_linha(l, selecionadas) for l in pagina_linhas],
    }


def _parse_ordenar(ordenar):
    if isinstance(ordenar, dict):
        return (str(ordenar.get("coluna", "")),
                str(ordenar.get("direcao", "asc")).casefold()
                in ("desc", "descendente", "-"))
    texto = str(ordenar).strip()
    if texto.startswith("-"):
        return texto[1:].strip(), True
    if ":" in texto:
        coluna, direcao = texto.rsplit(":", 1)
        return coluna.strip(), direcao.strip().casefold() in ("desc", "-")
    if texto.casefold().endswith(" desc"):
        return texto[:-5].strip(), True
    if texto.casefold().endswith(" asc"):
        return texto[:-4].strip(), False
    return texto, False


_TIPOS_OPENAPI = {"int": "integer", "float": "number", "bool": "boolean",
                  "data": "string", "texto": "string"}


def gerar_docs(texto_csv, nome="planilha"):
    """Documentação gerada: JSON tipo OpenAPI simplificado + Markdown."""
    tabela = parse_csv(texto_csv)
    esc = esquema(tabela)
    propriedades = {}
    for col in esc:
        prop = {"type": _TIPOS_OPENAPI[col["tipo"]],
                "description": f"tipo inferido {col['tipo']}, "
                               f"{col['distintos']} distinto(s), "
                               f"{col['nulos']} nulo(s)"}
        if col["tipo"] == "data":
            prop["format"] = "date"
        if col["sensivel"]:
            prop["description"] += "; sensível — sai mascarada (***)"
        propriedades[col["nome"]] = prop
    openapi = {
        "openapi": "3.0.0-simplificado",
        "info": {"title": f"API da planilha {nome}", "version": VERSAO},
        "paths": {"/api/consultar": {"post": {
            "summary": f"Consulta {nome} ({len(tabela['linhas'])} linhas)",
            "requestBody": {"filtros": ["coluna op valor"],
                            "busca": "texto", "ordenar": "-coluna",
                            "pagina": 1, "por_pagina": 20,
                            "colunas": tabela["colunas"]},
            "responses": {"200": {"schema": {
                "type": "object", "properties": propriedades}}}}}},
    }
    linhas_md = [
        f"# API da planilha `{nome}`", "",
        f"{len(tabela['linhas'])} linha(s) · delimitador "
        f"`{tabela['delimitador']}` · gerado localmente pelo ARA 674.", "",
        "| coluna | tipo | distintos | nulos | min | max |",
        "|---|---|---|---|---|---|",
    ]
    for col in esc:
        linhas_md.append(
            f"| {col['nome']} | {col['tipo']}"
            f"{' (sensível, mascarada)' if col['sensivel'] else ''} "
            f"| {col['distintos']} | {col['nulos']} "
            f"| {col['min']} | {col['max']} |")
    linhas_md += [
        "", "## Como consultar", "",
        "```bash",
        f"./bin/ara674 consultar {nome}.csv --filtro \"coluna=valor\" "
        "--ordenar -coluna --pagina 1 --por-pagina 20",
        "```", "",
        "Operadores de filtro: `=` `!=` `>` `>=` `<` `<=` `~` (contém). "
        "Busca textual com `--busca`, seleção com `--colunas a,b,c`.",
        "Colunas sensíveis (senha/token) sempre saem como `***`.", "",
    ]
    return {"openapi": openapi, "markdown": "\n".join(linhas_md),
            "esquema": esc}


CSV_DEMO = """id;produto;categoria;preco;estoque;ativo;atualizado_em;token_interno
1;Caderno pautado;papelaria;24,90;120;sim;2026-12-01;tok-aaa111
2;Caneta azul;papelaria;4,50;850;sim;2026-12-02;tok-bbb222
3;Mochila urbana;bolsas;189,90;35;sim;2026-11-20;tok-ccc333
4;Garrafa térmica;cozinha;59,90;0;não;2026-10-05;tok-ddd444
5;Lápis grafite;papelaria;2,90;2000;sim;2026-12-03;tok-eee555
6;Panela de ferro;cozinha;249,00;12;sim;2026-11-28;tok-fff666
7;Agenda 2027;papelaria;39,90;64;sim;2026-12-04;tok-ggg777
8;Bolsa transversal;bolsas;129,90;;sim;2026-12-05;tok-hhh888
"""


def demo():
    """Demonstração determinística offline (dados fictícios fixos)."""
    tabela = parse_csv(CSV_DEMO)
    consulta = consultar(CSV_DEMO, filtros=["categoria=papelaria",
                                            "preco>=10"],
                         ordenar="-preco", pagina=1, por_pagina=2)
    docs = gerar_docs(CSV_DEMO, nome="produtos")
    return {
        "agente": "ara674", "data_referencia": DATA_REF,
        "simulacao_local": True,
        "delimitador": tabela["delimitador"],
        "total_linhas": len(tabela["linhas"]),
        "esquema": esquema(tabela),
        "consulta_exemplo": {
            "filtros": ["categoria=papelaria", "preco>=10"],
            "ordenar": "-preco", "pagina": 1, "por_pagina": 2,
            **consulta,
        },
        "busca_exemplo": consultar(CSV_DEMO, busca="bolsa"),
        "docs_titulo": docs["openapi"]["info"]["title"],
    }


def grafico_svg():
    """Gráfico determinístico: valores distintos por coluna da demo."""
    d = demo()
    esc = d["esquema"]
    cores = ["#2e7d6b", "#c9932b", "#b5533c", "#3f6d8e",
             "#7a8b3d", "#a05c7a", "#4e7f8c", "#8a5a33"]
    maior = max(c["distintos"] for c in esc) or 1
    altura = 150 + 44 * len(esc)
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="720" '
        f'height="{altura}" viewBox="0 0 720 {altura}" '
        'font-family="Georgia, serif">',
        f'<rect width="720" height="{altura}" fill="#f7efda"/>',
        '<text x="40" y="46" font-size="24" fill="#26343b">'
        'ARA 674 · API para Planilhas</text>',
        '<text x="40" y="72" font-size="15" fill="#5a6a72">'
        f"demo local: {d['total_linhas']} produtos · "
        f"{len(esc)} colunas · consulta de exemplo devolve "
        f"{d['consulta_exemplo']['total']} linhas</text>",
        '<text x="40" y="96" font-size="14" fill="#5a6a72">'
        'valores distintos por coluna (token_interno mascarado)</text>',
    ]
    for i, col in enumerate(esc):
        y = 128 + 44 * i
        largura = round(340 * col["distintos"] / maior, 1)
        partes.append(
            f'<text x="40" y="{y + 16}" font-size="15" fill="#26343b">'
            f'{col["nome"]} ({col["tipo"]})</text>'
            f'<rect x="300" y="{y}" width="{largura}" height="24" rx="4" '
            f'fill="{cores[i % len(cores)]}"/>'
            f'<text x="{308 + largura}" y="{y + 16}" font-size="15" '
            f'fill="#26343b">{col["distintos"]} distintos · '
            f'{col["nulos"]} nulo(s)</text>')
    partes.append(
        f'<text x="40" y="{altura - 18}" font-size="13" fill="#5a6a72">'
        'gerado pelo próprio ara674 · 127.0.0.1:6740 · nada sai da máquina'
        '</text></svg>')
    return "\n".join(partes) + "\n"
