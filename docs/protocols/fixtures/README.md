# Fixtures de contrato

Dados **sintéticos**, compartilhados por API, Android e painel.

- `capture-metadata.json`: um envio válido, variações válidas e variações que o contrato recusa. Cada variação altera o caso válido por `set` (caminho com pontos) ou `unset`.

Os mesmos casos são conferidos contra o `openapi.yaml` e contra os modelos da API. O app Android deve usar o mesmo arquivo no T02.
