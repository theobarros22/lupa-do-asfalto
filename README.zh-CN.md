<div align="center">

<img src="docs/assets/branding/lupa-do-asfalto-logo.jpg" alt="Lupa do Asfalto Logo" width="220" />

# Lupa do Asfalto

**智慧城市道路养护平台 • 原生隐私保护的计算机视觉路面巡检系统**

[![Português](https://img.shields.io/badge/Idioma-Português%20(BR)-F59E0B?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/Language-English-0EA5E9?style=for-the-badge)](README.en.md)
[![简体中文](https://img.shields.io/badge/语言-简体中文-10B981?style=for-the-badge)](README.zh-CN.md)

[![Status](https://img.shields.io/badge/当前阶段-工程规划整合%20R1–R1.2-F59E0B?style=flat-square)](docs/superpowers/plans/lupa-do-asfalto-r1.md)
[![Privacy](https://img.shields.io/badge/隐私保护-EgoBlur%20原生脱敏-10B981?style=flat-square)](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md)
[![Interactive Architecture](https://img.shields.io/badge/交互式架构-Archify%20在线浏览-06B6D4?style=flat-square)](https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html)
[![Interactive Telemetry](https://img.shields.io/badge/动态遥测-AffectUI%20在线面板-8B5CF6?style=flat-square)](https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html)

</div>

---

<p align="center">
  <img src="docs/assets/showcase/zh/hero-zh.png" alt="Lupa do Asfalto — 主视觉横幅" width="100%" />
</p>

> **Lupa do Asfalto** 是一个智慧市政道路养护平台，可将市政车辆的地理定位巡检影像自动转化为优先级养护事件——原生内置**采集端隐私保护**（强制人脸与车牌模糊脱敏）、路面病害与违规倾倒视觉识别、**人机协同复核**、工单派发及**修复前后对比验收**。

---

## 🎬 项目动态演示

<p align="center">
  <img src="docs/assets/showcase/lupa-presentation.gif" alt="Lupa do Asfalto — 动态演示" width="92%" />
</p>

---

## 🧭 交互式系统架构与引导式游览 (Archify)

探索端到端系统架构——从车载相机与 GPS 轨迹采集，到人工复核与修复验收闭环：

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html">
    <img src="docs/interactive/story.svg" alt="Lupa do Asfalto — 动态架构图" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/architecture.html"><strong>🚀 打开交互式架构图与引导游览 (GitHub Pages)</strong></a> ·
  <a href="docs/interactive/architecture.html">本地 HTML 文件</a>
</p>

---

## 🧩 六大工程支柱

<p align="center">
  <img src="docs/assets/showcase/zh/features-zh.png" alt="Lupa do Asfalto — 六大工程支柱" width="100%" />
</p>

---

## ⚙️ 五阶段业务流水线

<p align="center">
  <img src="docs/assets/showcase/zh/workflow-zh.png" alt="Lupa do Asfalto — 五阶段业务流水线" width="100%" />
</p>

| 阶段 | 核心组件 | 主要职责 |
| :--- | :--- | :--- |
| **01. 采集** | 车载相机 + GPS | 在日常市政巡检路线中持续采集带地理坐标的道路画面（参考 KartaView）。 |
| **02. 脱敏** | 边缘隐私保护 | 入库分析前强制对人脸和车牌进行模糊匿名化处理（参考 Meta EgoBlur）。 |
| **03. 视觉识别** | 计算机视觉模型 | 自动识别路面坑槽、纵向/横向/龟裂及违规倾倒垃圾（RDD2022 / YOLO）。 |
| **04. 复核派单** | 人工审核与工单 | 运维人员核验病害、空间去重并签发带 SLA 时限的优先级维修工单。 |
| **05. 验收闭环** | 修复前后审计 | 巡检车辆复拍对比确认路面修复结果，关闭工单并更新市政指标。 |

---

## 📊 R1.2 参考评估基准与动态遥测

<p align="center">
  <img src="docs/assets/showcase/zh/benchmarks-zh.png" alt="Lupa do Asfalto — R1.2 参考评估基准" width="100%" />
</p>

### 参考遥测动态面板 (AffectUI)

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html">
    <img src="docs/assets/showcase/lupa-telemetry.gif" alt="Lupa do Asfalto — AffectUI 动态遥测" width="92%" />
  </a>
</p>

<p align="center">
  <a href="https://theobarros22.github.io/lupa-do-asfalto/interactive/telemetry.html"><strong>📈 打开交互式遥测面板 (GitHub Pages)</strong></a> ·
  <a href="docs/assets/showcase/lupa-telemetry-x.mp4">社交平台 MP4 视频</a> ·
  <a href="benchmarks/reference/README.md">完整 R1.2 基准报告</a>
</p>

> [!NOTE]
> **方法论透明度声明：** R1.2 参考评估基准中的数据（`116` 个已编目制品、`44` 个 SHA-256 校验文件、`5` 份 CSV 共 `206` 个训练轮次、`39` 张公开评估图表、`18` 组可视化对比样本以及 `10` 个 T01 合成契约用例）均来自**外部原作者公开运行指标**，用于校准 `T01`/`T04` 评估契约。不同数据集之间不做直接排名对比，且模型尚未在本地训练或执行。

---

## 📚 工程文档索引

- [工程规划 R1](docs/superpowers/plans/lupa-do-asfalto-r1.md) — 项目范围、架构、接口契约、安全性、排期与质量闸门。
- [参考项目整合 R1.1](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) — RoadDamageDetector、Road-infrastructure-detection、KartaView、EgoBlur 及两个 Hugging Face 模型的整合决策与测试台。
- [智能体交接文档 R1](docs/superpowers/plans/lupa-do-asfalto-handoff-r1.md) — 工程启动检查点与提示词。
- [参考评估基准 R1.2](benchmarks/reference/README.md) — 原始公开指标、图表、可视化对比样本及 T01/T04 合成测试集。

---

## 🛡️ 当前状态与隐私治理

工程规划已整合完成（**R1、R1.1、R1.2**）。应用端、API、模型与管理面板的开发仍处于规划阶段，R1 文档详述了各阶段验证与验收标准。

本仓库用于存放工程文档及未来的产品代码。**实地采集数据、未脱敏的人脸与车牌影像、凭据以及来源或开源协议待确认的制品必须严格保留在受控环境中。**
