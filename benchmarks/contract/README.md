# Casos de contrato do avaliador

`threshold-cases.json` complementa os dez casos de `benchmarks/reference/contract-cases.json`. É sintético, próprio do projeto e sem imagem.

Os dez casos originais não testam os limiares. Os oito daqui cobrem IoU de 0,49, 0,50 e 0,51, score de 0,399 e 0,40, classe errada, ordem de pareamento e imagem negativa com previsão abaixo do limiar.

Totais esperados: TP 4, FP 3, FN 3, TN por imagem 1. Os dois limiares são inclusivos.

Conferência em 2026-12-22, com script descartável fora do repositório: o avaliador correto passa nos 18 casos. Em dez avaliadores com defeito proposital, os casos originais não detectaram nenhum e os novos detectaram nove. O que escapa é um limiar de IoU de 0,495, porque não há caso entre 0,49 e 0,50.

O T01 deve transformar os dois arquivos em teste automatizado.
