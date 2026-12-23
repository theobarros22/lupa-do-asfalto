# ADR-0003 — Alinhamento entre app e servidor (T02 e T03)

- **Status:** ACEITA pelo integrador
- **Data:** 2026-12-23
- **Contrato:** `openapi.yaml` 1.0.0, sem alteração. Este ADR só fecha o que o contrato deixa a cargo de cada lado.

| ID | Decisão |
| --- | --- |
| J-01 | **Captura comum.** `docs/protocols/fixtures/captura-sintetica.jpg` e `.json` são a mesma captura para os dois lados: turno, metadados, bytes, encerramento e respostas esperadas. A imagem é desenhada por código e não vem de câmera. |
| J-02 | **Ordem.** O app registra o turno antes de enviar fotos dele. O encerramento pode chegar antes das fotos. Foto de turno desconhecido recebe 404. |
| J-03 | **Quando repetir.** Repetir com espera crescente: falha de rede, tempo esgotado, 429, 5xx, respeitando `Retry-After`. Com `token_expired`, renovar o token e repetir. Com `device_revoked` ou `credential_invalid` na renovação, parar envio e captura e pedir novo cadastro. 404, 409, 413 e 422 são finais para o item: ele fica retido, com o motivo visível, e não bloqueia os demais. |
| J-04 | **Confirmação.** O app só apaga o JPEG depois de 202 ou 200 com o mesmo `photo_id`. Uma repetição usa os mesmos `photo_id`, `seq`, metadados e bytes, sem recodificar a imagem. |
| J-05 | **O que é duplicata.** Mesmo `photo_id` e mesmo `sha256`, do mesmo dispositivo: 200, mesmo que outro metadado difira; vale o que foi gravado primeiro. Mesmo `photo_id` com outro `sha256`, ou mesmo turno e `seq` com outro `photo_id`: 409. |
| J-06 | **Ordem no servidor.** Validar, conferir turno e duplicata, gravar o objeto na quarentena, e só então gravar foto e job na mesma transação. O 202 sai depois do commit. Falha depois do objeto deixa um órfão, nunca uma foto sem objeto. |
| J-07 | **Chave do objeto:** `{tenant_id}/{32 hex aleatórios}`, nova a cada tentativa. Sem data, coordenada, `photo_id` ou sequência. |
| J-08 | **Órfãos.** Só o janitor lista e apaga na quarentena. Remove objeto com mais de 1 h sem foto que o referencie, e todo original vencido. A API não lê, lista nem apaga. |
| J-09 | **Relógio.** Aceita `captured_at` até 5 min no futuro e até 30 dias no passado em relação ao servidor, configurável. Fora disso, 422. |
| J-10 | **Storage de desenvolvimento e CI:** VersityGW, compatível com S3, Apache-2.0. Código usa só a API S3 comum, sem recurso exclusivo. Uma credencial por papel. |
| J-11 | **Transporte.** Só HTTPS. HTTP é aceito apenas na variante debug do app, para `10.0.2.2` e `localhost`. |
| J-12 | **Aceite do T02 sem campo.** A autorização atual cobre teste em emulador com câmera e GPS simulados. Aparelho físico em rota, 10 km e medidas de bateria seguem bloqueados; sem eles o T02 não fecha. |
