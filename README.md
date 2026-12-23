<div align="center">

<img src="docs/assets/branding/lupa-do-asfalto-logo.jpg" alt="Lupa do Asfalto Logo" width="220" />

# Lupa do Asfalto

**Plataforma de Zeladoria Urbana Inteligente • Visão Computacional com Privacidade desde a Captura**

[![Português](https://img.shields.io/badge/Idioma-Português%20(BR)-F59E0B?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/Language-English-0EA5E9?style=for-the-badge)](README.en.md)
[![简体中文](https://img.shields.io/badge/语言-简体中文-10B981?style=for-the-badge)](README.zh-CN.md)

[![Status](https://img.shields.io/badge/Fase-Planejamento%20R1%20%2F%20R1.1%20%2F%20R1.2-F59E0B?style=flat-square)](docs/superpowers/plans/lupa-do-asfalto-r1.md)
[![Privacy](https://img.shields.io/badge/Privacidade-EgoBlur%20by%20Design-10B981?style=flat-square)](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md)
[![Interactive Architecture](https://img.shields.io/badge/Arquitetura%20Interativa-Archify%20Live-06B6D4?style=flat-square)](https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html)
[![Interactive Telemetry](https://img.shields.io/badge/Telemetria%20Animada-AffectUI%20Live-8B5CF6?style=flat-square)](https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html)

</div>

---

<p align="center">
  <img src="docs/assets/showcase/pt/hero-pt.png" alt="Lupa do Asfalto — Banner Principal" width="100%" />
</p>

> **Lupa do Asfalto** transforma imagens georreferenciadas de rotas de veículos em ocorrências priorizadas de manutenção urbana — com **privacidade desde a captura** (desfoque obrigatório de rostos e placas), detecção de problemas de pavimento e descarte irregular, **revisão humana**, ordens de serviço (OS) e **comprovação de reparo antes/depois**.

---

## 🎬 Apresentação Animada do Projeto

<p align="center">
  <img src="docs/assets/showcase/lupa-presentation.gif" alt="Lupa do Asfalto — Apresentação Animada" width="92%" />
</p>

---

## 🧭 Arquitetura Interativa & Tour Guiado (Archify)

Explore o fluxo completo da plataforma — da câmera veicular com GPS até o fechamento de SLA após a verificação do reparo:

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html">
    <img src="docs/interactive/story.svg" alt="Lupa do Asfalto — Arquitetura Animada" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html"><strong>🚀 Abrir Diagrama Interativo & Tour Guiado (GitHub Pages)</strong></a> ·
  <a href="docs/interactive/architecture.html">Arquivo HTML local</a>
</p>

---

## 🧩 6 Pilares de Engenharia

<p align="center">
  <img src="docs/assets/showcase/pt/features-pt.png" alt="Lupa do Asfalto — 6 Pilares de Engenharia" width="100%" />
</p>

---

## ⚙️ Pipeline Operacional (5 Estágios)

<p align="center">
  <img src="docs/assets/showcase/pt/workflow-pt.png" alt="Lupa do Asfalto — Pipeline Operacional" width="100%" />
</p>

| Estágio | Componente | Responsabilidade Principal |
| :--- | :--- | :--- |
| **01. Captura** | Câmera Veicular + GPS | Ingestão contínua de quadros georreferenciados durante rotas urbanas (ref. KartaView). |
| **02. Privacidade** | Desfoque na Borda | Anonimização obrigatória de rostos e placas (ref. Meta EgoBlur) antes da camada analítica. |
| **03. Detecção IA** | Visão Computacional | Detecção de buracos, trincas (longitudinais, transversais, pele de jacaré) e descarte irregular (RDD2022 / YOLO). |
| **04. Triagem & OS** | Revisão Humana | Validação por operador, deduplicação espacial e emissão de Ordem de Serviço priorizada com SLA. |
| **05. Verificação** | Prova Antes/Depois | Nova passagem do veículo comprova o reparo executado e atualiza o painel público de qualidade. |

---

## 📊 Base de Avaliação R1.2 & Telemetria Animada

<p align="center">
  <img src="docs/assets/showcase/pt/benchmarks-pt.png" alt="Lupa do Asfalto — Base de Avaliação R1.2" width="100%" />
</p>

### Painel de Telemetria da Base de Referência (AffectUI)

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html">
    <img src="docs/assets/showcase/lupa-telemetry.gif" alt="Lupa do Asfalto — Telemetria Animada AffectUI" width="92%" />
  </a>
</p>

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html"><strong>📈 Abrir Painel de Telemetria Interativo (GitHub Pages)</strong></a> ·
  <a href="docs/assets/showcase/lupa-telemetry-x.mp4">Vídeo MP4 para X/Social</a> ·
  <a href="benchmarks/reference/README.md">Relatório Completo R1.2</a>
</p>

> [!NOTE]
> **Transparência Metodológica:** Os números da Base de Avaliação R1.2 (`116` artefatos catalogados, `44` arquivos com SHA-256 verificado, `206` épocas em `5` CSVs, `39` gráficos publicados, `18` pares visuais e `10` casos sintéticos T01) são **métricas originais externas dos autores** organizadas para calibrar nossos contratos de avaliação (`T01`/`T04`). Datasets distintos não são ranqueados entre si e os modelos ainda não foram executados localmente.

---

## 📚 Documentação de Engenharia

- [Plano de engenharia R1](docs/superpowers/plans/lupa-do-asfalto-r1.md) — escopo, arquitetura, contratos, segurança, cronograma e quality gates.
- [Integração das referências R1.1](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) — RoadDamageDetector, Road-infrastructure-detection, KartaView, EgoBlur e dois modelos Hugging Face, decisões de integração e bancada.
- [Handoff dos agentes R1](docs/superpowers/plans/lupa-do-asfalto-handoff-r1.md) — checkpoint e prompts para começar a engenharia.
- [Base de avaliação R1.2](benchmarks/reference/README.md) — métricas originais, gráficos, pares visuais e fixtures sintéticas para T01/T04.
- [Contrato da API](docs/protocols/openapi.yaml) — OpenAPI v1; as rotas congeladas estão marcadas.
- [Decisões](docs/adr/) e [checkpoints](docs/checkpoints/) — o que foi decidido, provado e o que está pendente.

---

## Estado atual

Prova técnica com dados sintéticos, autorizada pelo Theo em 2026-12-22. A aprovação comercial (Gate 0) está pendente. Não há aplicativo, detector, painel nem dado de rua.

Existe hoje a fundação do T01:

- `api/`: banco com isolamento por município e as rotas de saúde, sessão, secretarias e gestão de aparelhos.
- `pipeline/evaluation/`: contagem de acertos do detector, validada com casos sintéticos.
- `docs/protocols/`: contrato e fixtures compartilhadas.

Dados de campo, imagens de pessoas e placas, credenciais e artefatos de origem ou licença pendente ficam fora do repositório.

## Rodar localmente

Requisitos: [uv](https://docs.astral.sh/uv/) e Docker. Comandos na raiz do repositório.

1. Copie `.env.example` para `.env` e preencha as senhas. Senha com caractere especial precisa ser codificada nas URLs.
2. Suba o banco e o storage: `docker compose up -d --wait`. Crie os quatro usuários do storage, uma vez, trocando `NOME` por `lupa-api`, `lupa-sanitizer`, `lupa-detector` e `lupa-janitor`:
   `docker compose exec storage sh -c 'versitygw admin --access $ROOT_ACCESS_KEY --secret $ROOT_SECRET_KEY --endpoint-url http://127.0.0.1:7070 create-user --role user --access NOME --secret SENHA'`
3. Instale as dependências: `uv sync --project api --locked`
4. Rode os testes: `uv run --project api --env-file .env pytest`

Sem Docker, o `moto` em modo servidor serve para tudo, menos para as permissões: acrescente `--ignore=api/tests/test_storage_permissions.py`. No CI roda a suíte inteira, com VersityGW.

A suíte cria e apaga bancos `lupa_test_*` e redefine as senhas dos papéis `lupa_*` do servidor. Use só servidor de teste. Depois dela, repita o `lupa.bootstrap` se for subir a API no mesmo servidor.

Para subir a API, em ordem, dentro de `api/`:

```
uv run --env-file ../.env python -m lupa.bootstrap
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python -m lupa.provision municipio.json
LUPA_STORAGE_ACCESS_KEY=lupa-admin LUPA_STORAGE_SECRET_KEY=... uv run --env-file ../.env python -m lupa.bootstrap_storage
uv run --env-file ../.env uvicorn lupa.main:app
```

`python -m lupa.janitor`, com a chave `lupa-janitor`, apaga originais tratados ou vencidos e órfãos. Precisa ser agendado, no máximo a cada 30 min: o prazo gravado é de 23 h e o limite é de 24 h.
