<div align="center">

<img src="docs/assets/branding/lupa-do-asfalto-logo.jpg" alt="Lupa do Asfalto Logo" width="220" />

# Lupa do Asfalto

**Smart Urban Maintenance Platform • Privacy-by-Design Computer Vision for Road Inspection**

[![Português](https://img.shields.io/badge/Idioma-Português%20(BR)-F59E0B?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/Language-English-0EA5E9?style=for-the-badge)](README.en.md)
[![简体中文](https://img.shields.io/badge/语言-简体中文-10B981?style=for-the-badge)](README.zh-CN.md)

[![Status](https://img.shields.io/badge/Phase-Consolidated%20Planning%20R1–R1.2-F59E0B?style=flat-square)](docs/superpowers/plans/lupa-do-asfalto-r1.md)
[![Privacy](https://img.shields.io/badge/Privacy-EgoBlur%20by%20Design-10B981?style=flat-square)](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md)
[![Interactive Architecture](https://img.shields.io/badge/Interactive%20Architecture-Archify%20Live-06B6D4?style=flat-square)](https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html)
[![Interactive Telemetry](https://img.shields.io/badge/Animated%20Telemetry-AffectUI%20Live-8B5CF6?style=flat-square)](https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html)

</div>

---

<p align="center">
  <img src="docs/assets/showcase/en/hero-en.png" alt="Lupa do Asfalto — Hero Banner" width="100%" />
</p>

> **Lupa do Asfalto** is a civic urban-maintenance platform that turns georeferenced vehicle-route imagery into prioritized maintenance incidents — with **privacy from capture** (mandatory face & license-plate blurring), computer vision detection of pavement defects and illegal dumping, **human-in-the-loop review**, work orders, and **before/after repair verification**.

---

## 🎬 Animated Project Overview

<p align="center">
  <img src="docs/assets/showcase/lupa-presentation.gif" alt="Lupa do Asfalto — Animated Presentation" width="92%" />
</p>

---

## 🧭 Interactive Architecture & Guided Story (Archify)

Explore the full end-to-end architecture — from fleet dashcams and GPS tracks to human triage and before/after SLA verification:

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html">
    <img src="docs/interactive/story.svg" alt="Lupa do Asfalto — Animated Architecture" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html"><strong>🚀 Open Interactive Diagram & Guided Tour (GitHub Pages)</strong></a> ·
  <a href="docs/interactive/architecture.html">Local HTML file</a>
</p>

---

## 🧩 6 Engineering Pillars

<p align="center">
  <img src="docs/assets/showcase/en/features-en.png" alt="Lupa do Asfalto — 6 Engineering Pillars" width="100%" />
</p>

---

## ⚙️ 5-Stage Operational Pipeline

<p align="center">
  <img src="docs/assets/showcase/en/workflow-en.png" alt="Lupa do Asfalto — Operational Pipeline" width="100%" />
</p>

| Stage | Component | Core Responsibility |
| :--- | :--- | :--- |
| **01. Capture** | Vehicle Camera + GPS | Continuous georeferenced road-frame ingestion during routine fleet routes (KartaView ref.). |
| **02. Privacy** | Edge Anonymization | Mandatory face and license-plate blurring (Meta EgoBlur ref.) prior to analytical storage. |
| **03. AI Detection** | Computer Vision | Detects potholes, longitudinal/transverse/alligator cracks, and illegal dumping (RDD2022 / YOLO). |
| **04. Triage & WO** | Human Review | Operator validation, spatial deduplication, and prioritized work-order dispatch with SLA tracking. |
| **05. Verification** | Before/After Audit | Subsequent vehicle pass verifies the completed repair and closes the SLA loop. |

---

## 📊 Reference Evaluation Base R1.2 & Animated Telemetry

<p align="center">
  <img src="docs/assets/showcase/en/benchmarks-en.png" alt="Lupa do Asfalto — Reference Evaluation Base R1.2" width="100%" />
</p>

### Reference Telemetry Dashboard (AffectUI)

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html">
    <img src="docs/assets/showcase/lupa-telemetry.gif" alt="Lupa do Asfalto — Animated Telemetry" width="92%" />
  </a>
</p>

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html"><strong>📈 Open Interactive Telemetry Dashboard (GitHub Pages)</strong></a> ·
  <a href="docs/assets/showcase/lupa-telemetry-x.mp4">MP4 Video for X/Social</a> ·
  <a href="benchmarks/reference/README.md">Full R1.2 Report</a>
</p>

> [!NOTE]
> **Methodological Transparency:** The R1.2 Reference Evaluation Base figures (`116` cataloged artifacts, `44` SHA-256 verified files, `206` epochs across `5` CSV runs, `39` published charts, `18` visual pairs, and `10` synthetic T01 contract cases) represent **original external author metrics** curated to anchor our `T01`/`T04` evaluation contracts. Distinct datasets are not ranked against each other, and models have not yet been trained or executed locally.

---

## 📚 Engineering Documentation

- [Engineering Plan R1](docs/superpowers/plans/lupa-do-asfalto-r1.md) — scope, architecture, contracts, security, schedule, and quality gates.
- [Reference Integration R1.1](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) — RoadDamageDetector, Road-infrastructure-detection, KartaView, EgoBlur, and two Hugging Face models, integration decisions, and testbench.
- [Agent Handoff R1](docs/superpowers/plans/lupa-do-asfalto-handoff-r1.md) — checkpoint and prompts to kickstart engineering.
- [Evaluation Base R1.2](benchmarks/reference/README.md) — original metrics, charts, visual pairs, and synthetic fixtures for T01/T04.

---

## 🛡️ Current Status & Privacy Governance

Engineering planning is consolidated (**R1, R1.1, and R1.2**). Development of the mobile/vehicle app, API, models, and operations dashboard is still in the planning phase — R1 defines all validation stages and acceptance criteria.

This repository hosts engineering documentation and future product code. **Field data, unblurred images of people or license plates, credentials, and artifacts with pending provenance or licensing must remain strictly in controlled environments.**
