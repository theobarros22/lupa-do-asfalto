# ADR-0001: referências externas e política de reuso

- **Tarefa:** T00 (ADR de referências pedido no R1.1 §6)
- **Agente:** integrador
- **Status:** PROPOSTA. Decisões de licença dependem de parecer jurídico e da matriz do A3. **Gate 0 PENDENTE.**
- **Data:** 2026-12-22
- **Commit base:** bad80f6

## Contexto

O [R1.1](../superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) examinou quatro repositórios e dois modelos do Hugging Face por documentação e metadados. Nenhum código foi incorporado, nenhum peso foi baixado e nenhum modelo foi executado. Este ADR propõe como cada referência pode ser usada daqui em diante. O detalhe por artefato (código, pesos, dados) fica na [matriz de licenças do A3](../protocols/t00/a3-taxonomia-licencas-benchmark.md).

## Decisões

### D1. Implementação própria; referências servem de padrão, não de base de código

Nenhum dos repositórios vira fork nem dependência direta nesta fase. Os módulos do produto são escritos na stack do R1. Importar código de terceiro exige revisão individual e novo ADR.

Motivo: nenhuma referência cobre o sistema inteiro com licença confirmada para produto fechado, e o [Road-infrastructure-detection](https://github.com/kshamaakumar/Road-infrastructure-detection) não tem licença abrangente na raiz.

### D2. EgoBlur é o candidato principal de anonimização, sujeito à bancada

O [EgoBlur](https://github.com/facebookresearch/EgoBlur) entra na bancada do T04 comparado a pelo menos um redator alternativo. A escolha depende de medição em imagens da nossa câmera, com placas brasileiras. A licença do artefato exato escolhido deve ser conferida antes do uso.

### D3. RDD2022 só depois de resolvida a divergência de licença

O README do [RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector) indica CC BY-SA 4.0 para as imagens, e o R1.1 registra CC BY 4.0 no Figshare. Na consulta do A3 em 2026-12-22, a página e a API do Figshare não exibiram licença, então a divergência segue sem confirmação e o conjunto deve ser tratado como CC BY-SA. Até a confirmação da licença e das obrigações sobre modelos derivados, o projeto usa apenas fixtures próprias. O conjunto não contém a classe de descarte irregular e o README lista seis países de origem (Japão, Índia, República Tcheca, Noruega, Estados Unidos e China), sem o Brasil.

### D4. Modelos do Hugging Face: só bancada, nunca produto, até decisão sobre a Ultralytics

Os dois candidatos são da família YOLO da Ultralytics. A [página de licenças da Ultralytics](https://www.ultralytics.com/license), consultada em 2026-12-22, informa que o uso sem abrir o projeto inteiro sob AGPL-3.0 exige licença Enterprise, e que isso vale para modelos ajustados. A licença declarada nos cards (Apache-2.0 e MIT) não altera a licença do runtime e do pré-treino. Converter para ONNX não resolve a obrigação.

Consequência: esses modelos podem servir de linha de base na bancada, se a matriz do A3 os considerar elegíveis para uso interno, e não entram no produto sem licença comercial ou parecer que o permita. A alternativa de licença permissiva do R1 (RF-DETR, RT-DETR ou YOLOX, conforme a variante) permanece obrigatória na comparação.

### D5. Pesos de terceiros são artefatos potencialmente executáveis

Checkpoints PyTorch e TorchScript são carregados apenas em ambiente isolado, com dependências fixadas, hash conferido e limites de recursos. Preferir formato de inferência verificado. Scripts, notebooks e ambientes dos repositórios de terceiros não são executados.

### D6. Resultados publicados são linha de base histórica

Métricas de cards e CSVs de terceiros são "reportadas pelo autor". Só viram número do projeto quando o conjunto de avaliação e o modelo puderem ser reproduzidos por nós. O [inventário do A3](../reports/t00/a3-inventario-artefatos-publicados.md) classifica o que é reaproveitável como regressão numérica e o que é evidência apenas qualitativa.

### D7. KartaView: padrões de captura, sem dependência da plataforma

Os padrões de persistência por sequência, associação de posição ao quadro e retomada de envio do [KartaView Android](https://github.com/kartaview/android) orientam o desenho em Kotlin, CameraX, Room e WorkManager. O produto não depende de contas, uploads públicos ou serviços do KartaView.

## Alternativas consideradas

- **Fazer fork do Road-infrastructure-detection:** é a mesma ideia, em caminhão de coleta, mas usa Raspberry Pi, R-CNN com VGG16 e não tem licença na raiz. Rejeitado.
- **Adotar YOLO da Ultralytics desde já, por ser o mais documentado:** rejeitado enquanto a licença para produto fechado não estiver resolvida (D4).
- **Treinar direto no RDD2022:** rejeitado enquanto a divergência de licença persistir (D3).

## Consequências

- A bancada do T04 precisa de dados próprios autorizados desde o início, o que depende do Gate 0 ou de coleta legitimamente autorizada.
- O parecer jurídico do T00 ganha duas perguntas: obrigação sobre modelo treinado em dados CC BY-SA e condições de uso da família Ultralytics.
- O custo de uma eventual licença comercial de modelo entra no [modelo de custo unitário](../reports/t00/integrador-modelo-de-custo-unitario.md).

## Pendências

| Pendência | Responsável | Destrava |
| --- | --- | --- |
| Confirmar a licença do RDD2022 e as obrigações sobre derivados | A3 e jurídico | Uso como pré-treino |
| Decidir entre licença comercial Ultralytics e detector de licença permissiva | Theo, com a bancada do A3 | Escolha do detector |
| Conferir a licença do artefato EgoBlur escolhido (Gen1 ou Gen2) | A3 | Uso no worker de privacidade |
| Definir o redator alternativo da comparação | A3 | Bancada de privacidade |
