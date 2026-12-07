# SmartLabStandards — 智慧实验室标准

| 项目 | 说明 |
| --- | --- |
| 仓库定位 | 智慧实验室标准化设计文档集 |
| 仓库版本 | v1.0.0 |
| 发布日期 | 2026-12-07 |
| 维护方 | SynlysAI |
| 许可证 | MIT |

SmartLabStandards 收录智慧实验室方向的**标准与规范**：实验室设备接入、平台与执行端通讯、工作流模板、数据回传、标识命名、安全权限等。它是智储高分子项目结题开源成果的一部分——项目的核心任务之一是把大量异构实验设备接入"实验设备、流程编排与运行监控一体化工作台"，本仓库把接入过程中沉淀的协议、模型和约定整理为可复用、可交付的标准，供设备厂商、集成商、平台开发者与后续项目使用。

本仓库只放标准与模板，不放实现代码。对应的开源实现：

| 仓库 | 角色 | 在标准体系中的位置 |
| --- | --- | --- |
| [SpecLabOS](https://github.com/SynlysAI/SpecLabOS) | 实验室平台：设备管理、工作流编排、任务运行监控、数据中心 | 通讯协议的**平台侧**；模板的发布与运行方 |
| [SmartAccess](https://github.com/SynlysAI/SmartAccess) | 非侵入式执行端：UI 自动化 + OCR 观测 + 数据采集 | 非侵入式接入标准的**参考实现**；通讯协议的**执行端侧** |

## 标准体系

```mermaid
flowchart LR
    subgraph 设备侧
        V[分析仪器 / 自动化设备<br/>厂商提供 HTTP API]
        S[仪器上位机软件<br/>仅有图形界面]
    end

    P[SpecLabOS 平台<br/>设备 · 编排 · 监控 · 数据中心]
    E[执行端节点<br/>UI 自动化 + OCR 观测 + 采集器]

    V -- "标准化 API 接入<br/>SLS-PR-01" --> P
    S -- "非侵入式操作<br/>SLS-PR-02" --> E
    E -- "模板 / 任务 / 事件<br/>SLS-PR-03" --> P
    E -- "文件采集回传<br/>SLS-OV-03" --> P

    T[工作流与接入模板<br/>SLS-TL-01] -. "发布 / 运行" .-> P
```

设备接入分为两类，各自对应一份通讯协议：

| 接入方式 | 一句话定义 | 协议文档 | 适用场景 |
| --- | --- | --- | --- |
| **标准化 API 接入** | 厂商在设备侧按统一规范暴露 HTTP 服务，平台作为客户端直接调用 | [SLS-PR-01 实验室设备接入 API 标准](protocols/device-access-api-standard.md) | 厂商愿意配合开发或已提供网络接口 |
| **非侵入式接入** | 不改动上位机软件、不依赖 SDK，由执行端通过界面自动化与 OCR 观测完成操作 | [SLS-PR-02 非侵入式接入抽象规范](protocols/non-invasive-access-standard.md) | 只有图形界面的 legacy 上位机、厂商不开放接口 |

两类接入在平台侧归一为同一组概念（设备、能力、任务、结果），详见 [SLS-OV-01 设备接入体系总览](overview/device-access-landscape.md)。

## 文档索引

| 编号 | 文档 | 版本 | 状态 | 主要读者 |
| --- | --- | --- | --- | --- |
| — | [README](README.md) | v1.0.0 | 正式 | 所有人 |
| SLS-OV-01 | [设备接入体系总览](overview/device-access-landscape.md) | v1.0.0 | 正式 | 项目负责人、集成商、平台开发者 |
| SLS-OV-02 | [设备标识与命名规范](overview/naming-conventions.md) | v1.0.0 | 正式 | 集成商、平台开发者、设备厂商 |
| SLS-OV-03 | [数据回传与数据资产规范](overview/data-assets.md) | v1.0.0 | 正式 | 集成商、平台开发者 |
| SLS-OV-04 | [安全与权限规范](overview/security-and-permissions.md) | v1.0.0 | 正式 | 平台开发者、执行端开发者、实验室管理员 |
| SLS-OV-05 | [术语表与标准版本管理](overview/glossary.md) | v1.0.0 | 正式 | 所有人 |
| SLS-PR-01 | [实验室设备接入 API 标准](protocols/device-access-api-standard.md) | v1.0 | 正式 | 设备厂商、设备软件集成商 |
| SLS-PR-02 | [非侵入式接入抽象规范](protocols/non-invasive-access-standard.md) | v1.0.0 | 正式 | 执行端开发者、接入工程师 |
| SLS-PR-03 | [平台与执行端通讯协议](protocols/platform-executor-protocol.md) | v1.0.0 | 正式 | 执行端开发者、平台开发者 |
| SLS-TL-01 | [工作流与接入模板规范](templates/README.md) | v1.0.0 | 正式 | 接入工程师、平台开发者 |

> 标准编号规则、版本号规则与变更流程见 [SLS-OV-05](overview/glossary.md)。

## 阅读指引

**设备厂商 / 设备软件集成商**

1. [SLS-OV-01 设备接入体系总览](overview/device-access-landscape.md) — 了解平台对接入方式的划分
2. [SLS-PR-01 实验室设备接入 API 标准](protocols/device-access-api-standard.md) — 按此实现设备侧服务，并完成第 6 章自检清单
3. [SLS-OV-02 设备标识与命名规范](overview/naming-conventions.md) — 分配设备 ID 与任务类型标识

**执行端开发者 / 非侵入式接入工程师**

1. [SLS-PR-02 非侵入式接入抽象规范](protocols/non-invasive-access-standard.md) — 锚点、工作流、观测、运行轨迹的模型
2. [SLS-PR-03 平台与执行端通讯协议](protocols/platform-executor-protocol.md) — 注册、心跳、模板发布、任务消费、事件回传
3. [SLS-TL-01 工作流与接入模板规范](templates/README.md) — 用模板骨架为具体设备建接入模板

**平台开发者**

1. [SLS-PR-01](protocols/device-access-api-standard.md) 与 [SLS-PR-02](protocols/non-invasive-access-standard.md) — 两类接入的能力与结果模型
2. [SLS-PR-03 平台与执行端通讯协议](protocols/platform-executor-protocol.md) — 平台侧接口与消息通道
3. [SLS-OV-03 数据回传与数据资产规范](overview/data-assets.md)、[SLS-OV-04 安全与权限规范](overview/security-and-permissions.md)

**项目验收 / 评审**

建议从本文档的"标准体系"图开始，再按 [SLS-OV-01](overview/device-access-landscape.md) 的接入流程逐项核对实际设备的接入模板（[templates/devices/](templates/devices/)）。

## 目录结构

```text
.
├── README.md
├── CHANGELOG.md
├── LICENSE
├── overview/                         # 总览类标准
│   ├── device-access-landscape.md    # SLS-OV-01 设备接入体系总览
│   ├── naming-conventions.md         # SLS-OV-02 设备标识与命名规范
│   ├── data-assets.md                # SLS-OV-03 数据回传与数据资产规范
│   ├── security-and-permissions.md   # SLS-OV-04 安全与权限规范
│   └── glossary.md                   # SLS-OV-05 术语表与标准版本管理
├── protocols/                        # 通讯协议
│   ├── device-access-api-standard.md # SLS-PR-01 标准化 API 接入
│   ├── non-invasive-access-standard.md      # SLS-PR-02 非侵入式接入抽象规范
│   └── platform-executor-protocol.md        # SLS-PR-03 平台与执行端通讯协议
└── templates/                        # 工作流与接入模板
    ├── README.md                     # SLS-TL-01 模板规范
    ├── api-device/_template/         # API 接入设备模板骨架
    ├── non-invasive/_template/       # 非侵入式接入模板骨架
    └── devices/                      # 实际接入设备的模板，一台设备一个目录
```

## 版本与变更

- 仓库整体使用语义化版本 `主版本.次版本.补丁号`；单份文档另有独立版本，写在各文档头部表格中。
- 破坏性变更（字段删除、语义变更、路径变更）升主版本；新增向下兼容的内容升次版本；勘误与措辞调整升补丁号。
- 每次发布在 [CHANGELOG.md](CHANGELOG.md) 追加记录，并在对应文档末尾的"变更记录"表中登记。
- 详细规则见 [SLS-OV-05 第 2 章](overview/glossary.md#2-标准版本管理)。

## 贡献

1. 新增或修改标准文档请通过 Pull Request 提交，说明变更动机与影响范围。
2. 新增文档须分配标准编号（见 [SLS-OV-05](overview/glossary.md)），并在本文档"文档索引"中登记。
3. 新增实际设备接入模板请放在 `templates/devices/<设备目录>/`，并遵循 [SLS-TL-01](templates/README.md) 的目录与命名约定。
4. 文档统一使用中文与 Markdown 格式；示例中的设备、实验室、人员一律使用通用化名称，不得出现真实 IP、Token、账号等敏感信息。

## 许可证

[MIT](LICENSE) © 2026 SynlysAI
