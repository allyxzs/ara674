# Changelog

## 1.0.0 — 2026-12-15

- Primeira versão do ARA 674 · API para Planilhas: CSV local
  (delimitadores `,` `;` e tab detectados) vira API JSON consultável
  com esquema inferido (int/float/bool/data/texto, nulos, distintos,
  min/max), filtros (`=` `!=` `>` `>=` `<` `<=` `~`), busca textual,
  ordenação, paginação, seleção de colunas e documentação gerada
  (OpenAPI simplificado + Markdown).
- Colunas sensíveis (senha/token e afins) mascaradas na saída (`***`)
  e fora da busca textual.
- Interface web em 127.0.0.1:6740: guichê de atendimento com sino de
  balcão clicável, senha de atendimento, balcão de madeira e azulejos.
- Demo e testes 100% offline, só biblioteca padrão do Python.
