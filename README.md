<p align="center"><img src="assets/demo.gif" alt="ARA 674 em ação: sino do guichê balançando e a consulta devolvendo linhas" width="820"></p>

<p align="center"><img src="assets/logo.svg" alt="Logo do ARA 674: guichê com sino de balcão" width="96"></p>

# ARA 674 · API para Planilhas

> **Toque o sino: qualquer planilha vira uma API consultável — sem sair da sua máquina.**

Família **ARA 6xx · Automação & Integrações**. Um agente local e privado, em
Python só com biblioteca padrão, que transforma um CSV qualquer numa API JSON
consultável: esquema inferido, filtros, busca textual, ordenação, paginação,
seleção de colunas e documentação gerada. A interface é um **guichê de
atendimento**: parede de azulejos, janela de madeira, balcão, senha de
atendimento e um sino de latão que você toca (ele balança, faz "ding!" e a
senha avança) para ser atendido.

## O que ele faz

- **Lê CSV local** com delimitador `,`, `;` ou tab **detectado sozinho**
  (respeita aspas, BOM e decimal brasileiro `24,90` / `1.234,56`).
- **Infere o esquema** de cada coluna: tipo (`int`, `float`, `bool`, `data`
  ou `texto`), nulos, valores distintos, mínimo e máximo e exemplos.
- **Consulta de verdade**: filtros repetíveis `coluna op valor` com
  `=` `!=` `>` `>=` `<` `<=` e `~` (contém), busca textual em todas as
  colunas, ordenação crescente/decrescente (nulos sempre no fim),
  paginação e seleção de colunas — tudo devolvendo JSON tipado.
- **Gera a documentação da API** da sua planilha: JSON tipo OpenAPI
  simplificado e/ou Markdown com a tabela do esquema.
- **Protege o que é sensível**: colunas com `senha`, `token`, `segredo`,
  `secret`, `api_key` (e afins) no nome saem sempre mascaradas como `***`,
  inclusive no esquema e nas docs, e ficam fora da busca textual.
- **Guichê web** em `127.0.0.1:6740`: cole a planilha, monte a consulta e
  toque o sino.

## Exemplo conferido (demo determinística)

A demo usa dados fictícios fixos (8 produtos, data de referência
2026-12-15) e roda 100% offline. O esquema inferido reconhece `id` e
`estoque` como `int` (estoque com 1 nulo), `preco` como `float`
(de 2.9 a 249.0), `ativo` como `bool`, `atualizado_em` como `data`
(2026-10-05 a 2026-12-05) e `token_interno` como coluna sensível mascarada.

Consulta de exemplo — `categoria=papelaria` **e** `preco>=10`, ordenada por
`-preco`, página 1 com 2 por página — devolve **2 linhas**:

```json
{
  "total": 2,
  "pagina": 1,
  "por_pagina": 2,
  "paginas": 1,
  "linhas": [
    {"id": 7, "produto": "Agenda 2027", "categoria": "papelaria",
     "preco": 39.9, "estoque": 64, "ativo": true,
     "atualizado_em": "2026-12-04", "token_interno": "***"},
    {"id": 1, "produto": "Caderno pautado", "categoria": "papelaria",
     "preco": 24.9, "estoque": 120, "ativo": true,
     "atualizado_em": "2026-12-01", "token_interno": "***"}
  ]
}
```

E a busca textual por `bolsa` encontra 2 linhas (Mochila urbana, da
categoria bolsas, e Bolsa transversal). Rode `./bin/ara674 demo` para ver a
saída completa, byte a byte igual a cada execução.

<p align="center"><img src="assets/print.png" alt="Print do guichê de atendimento do ARA 674" width="820"></p>

<p align="center"><img src="assets/grafico.svg" alt="Gráfico de valores distintos por coluna da demo" width="720"></p>

## Como rodar

Pré-requisito: Python 3.10+ (zero dependências).

```bash
./bin/ara674 demo                                   # demonstração offline
./bin/ara674 consultar exemplo/produtos.csv \
    --filtro "categoria=papelaria" --filtro "preco>=10" \
    --ordenar -preco --pagina 1 --por-pagina 2 \
    --colunas id,produto,preco,token_interno
./bin/ara674 consultar exemplo/produtos.csv --busca bolsa
./bin/ara674 esquema exemplo/produtos.csv           # esquema inferido
./bin/ara674 docs exemplo/produtos.csv              # docs em Markdown
./bin/ara674 docs exemplo/produtos.csv --formato json   # OpenAPI simplificado
./bin/ara674 grafico                                # regenera assets/grafico.svg
./bin/ara674 serve                                  # guichê em 127.0.0.1:6740
./bin/ara674 --version
```

Com `make`: `make test`, `make demo`, `make grafico`, `make serve`,
`make assets` (print + GIF via PIL), `make check`, `make clean`.

## API JSON (local)

| Rota | O que faz |
|---|---|
| `GET /api/health` | `{"ok": true, "agente": "ara674", "porta": 6740}` |
| `GET /api/demo` | a demonstração determinística completa |
| `POST /api/consultar` | corpo `{"csv": "...", "filtros": ["preco>=10"], "busca": "", "ordenar": "-preco", "pagina": 1, "por_pagina": 20, "colunas": ["id","produto"]}` → página de resultados mascarada |

Erros de entrada (CSV vazio, coluna desconhecida, filtro inválido,
paginação fora do intervalo) voltam como `400 {"erro": "..."}` com a
explicação em português. Um corpo de exemplo está em
`exemplo/consulta-exemplo.json`.

## Testes

```bash
make check   # unittest + demo + consulta no exemplo + diff do gráfico
```

Os testes cobrem o núcleo (detecção de delimitador, inferência de tipos,
conversões brasileiras, todos os operadores de filtro, busca, ordenação
com nulos, paginação, seleção de colunas, máscara de sensíveis e erros),
a documentação gerada, a demo e o gráfico determinísticos e o servidor
(health, demo, POST de consulta, erro 400 e a página do guichê) numa
porta efêmera.

## Privacidade

Tudo roda na sua máquina: o servidor escuta só em `127.0.0.1:6740`, não há
CDN, telemetria nem nenhuma chamada de rede. Sua planilha nunca sai do
computador — e, mesmo na saída local, colunas de senha/token aparecem
mascaradas.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
