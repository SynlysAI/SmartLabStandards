# 实际设备接入模板

本目录存放**已实际接入**设备的标准化的接入模板，一台设备一个目录。抽象骨架见 [`../api-device/_template/`](../api-device/_template/) 与 [`../non-invasive/_template/`](../non-invasive/_template/)，规范见 [SLS-TL-01](../README.md)。

## 目录结构

```text
devices/
└── <设备目录>/                  # ASCII 小写 slug，如 demo-spectrometer
    ├── README.md               # 设备概况、接入方式、标识、联调记录、注意事项
    ├── api-device/             # API 接入时存在
    │   ├── device.yaml
    │   └── capabilities.py
    ├── non-invasive/           # 非侵入式接入时存在
    │   ├── anchors.yaml
    │   ├── instrument_capability.yaml
    │   └── workflow.yaml
    └── workflows/              # 可选：平台编排工作流模板（JSON）
        └── <workflow_name>.json
```

## 新增设备

按 [SLS-TL-01 第 8 章](../README.md#8-新增一台设备的步骤) 操作；完成后在下表登记。

## 设备索引

| 设备目录 | 设备名称 | 设备 ID | 接入方式 | 执行端 ID | 模板数 | 状态 | 维护人 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| _（暂无，等待首批设备接入后登记）_ | | | | | | | |
