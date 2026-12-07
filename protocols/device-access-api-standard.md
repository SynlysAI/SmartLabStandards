# 实验室设备接入 API 标准（v1.0）

| 项目 | 说明 |
| --- | --- |
| 文档版本 | v1.0 |
| 发布日期 | 2026-11-12 |
| 适用对象 | 设备厂商 / 设备软件集成商 |
| 接口方向 | SpecLabOS 平台（客户端）→ 设备侧服务（服务端） |
| 规范状态 | 正式发布 |

---

## 1. 概述

### 1.1 目标

SpecLabOS 需要接入实验室各类分析仪器与自动化设备（NMR、GPC、IR、LC-MS、Raman、树脂工作站等）。为避免每个厂商各自定义接口形态，本标准规定一套**统一的设备侧 HTTP API 规范**：厂商按照本标准在设备侧暴露服务，平台即可通过统一的适配层接入，显著降低接入与维护成本。

### 1.2 角色与调用方向

```
┌──────────────┐   HTTP/HTTPS（请求/响应）    ┌──────────────────────┐
│  SpecLabOS   │ ─────────────────────────▶ │ 设备侧 API 服务        │
│   平台        │ ◀───────────────────────── │ （设备本体/工控机/网关）│
└──────────────┘   可选：事件回调（webhook）   └──────────────────────┘
```

- **平台为客户端**：所有核心能力（下发任务、控制任务、查状态、取结果）由平台主动调用设备侧 API 完成。
- **设备侧为服务端**：API 可承载于设备本体软件、随机工控机程序或厂商网关，只要在平台可访问的网络内提供一个 HTTP 服务即可。
- **事件回调为可选增强**：设备可主动向平台推送状态变更（见第 5 章），用于替代/补充轮询。

### 1.3 接口分级

本标准使用三级实现要求，厂商按能力范围实现：

| 级别 | 含义 | 接口 |
| --- | --- | --- |
| **L0 必须** | 最小可用集，不实现则无法接入 | 设备信息、设备状态、下发任务、任务详情、停止任务、任务结果、文件列表、文件下载 |
| **L1 推荐** | 增强任务控制与运维能力 | 启动、暂停、继续、方法模板、任务列表、删除任务 |
| **L2 可选** | 高级能力 | 事件回调、回调签名、断点续传（Range 下载）、任务优先级 |

> 说明：物理上不支持"暂停/继续"的设备无须实现对应接口，但必须在设备信息的能力列表中如实声明（见 2.7 能力协商）。

---

## 2. 通用约定

### 2.1 基础信息

| 项目 | 约定 |
| --- | --- |
| 协议 | HTTP/1.1 及以上，生产环境推荐 HTTPS |
| 基础路径 | `/api/v1`（所有接口均以此为前缀；破坏性变更时升级为 `/api/v2` 并保持 v1 兼容期 ≥ 6 个月） |
| 数据格式 | 请求与响应均为 `application/json; charset=utf-8`（文件下载接口除外，返回二进制流） |
| 时间格式 | ISO 8601 带时区，如 `2026-11-12T08:30:00+08:00` |
| 字段命名 | JSON 字段统一 `snake_case` |
| 枚举命名 | 枚举值统一大写英文，如 `RUNNING` |
| 字符集 | UTF-8（中文实验名称等须正确编码） |

### 2.2 认证

设备侧须至少实现以下认证方式之一：

| 方式 | 请求头 | 说明 |
| --- | --- | --- |
| Bearer Token（推荐） | `Authorization: Bearer {token}` | 设备侧提供配置界面生成/更换 Token |
| API Key | `X-API-Key: {key}` | 同上 |

约定：

- Token 为 ≥ 32 位随机字符串，支持在设备侧更换，更换后旧 Token 立即失效；
- Token 不得出现在 URL 查询参数中；
- 认证失败统一返回业务码 `40101`（HTTP 401）；
- 建议设备侧同时支持 IP 白名单限制。

### 2.3 统一响应结构

所有 JSON 接口（含错误）使用统一包络：

```json
{
  "code": 0,
  "message": "ok",
  "data": { },
  "timestamp": "2026-11-12T08:30:00+08:00"
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| code | int | 业务码。`0` 表示成功，非 `0` 表示失败（见 2.4） |
| message | string | 提示信息。成功时为 `"ok"`；失败时为**人类可读的中文描述** |
| data | object \| null | 业务数据。失败时可为 `null` 或携带错误详情 |
| timestamp | string | 设备侧生成响应的时间 |

HTTP 状态码与业务码并用：HTTP 表达传输层语义（200/201/4xx/5xx），业务码表达业务语义。成功返回 HTTP 200（创建类可返回 201），失败返回对应 4xx/5xx 并携带非 0 业务码。

### 2.4 业务错误码

| 业务码 | HTTP | 含义 | 典型场景 |
| --- | --- | --- | --- |
| 0 | 200 | 成功 | — |
| 40001 | 400 | 参数校验失败 | 必填参数缺失、类型错误、超出取值范围 |
| 40101 | 401 | 认证失败 | Token 缺失、无效或已过期 |
| 40301 | 403 | 无权限 | Token 有效但无该接口权限 |
| 40401 | 404 | 资源不存在 | task_id / file_id / method_id 不存在 |
| 40901 | 409 | 状态冲突 | 当前任务状态不允许该操作（如未启动就暂停） |
| 41001 | 405 | 设备不支持该能力 | 设备未实现该动作（如物理不支持暂停） |
| 41002 | 409 | 设备忙 | 设备正在执行其他任务且不支持排队 |
| 42001 | 422 | 设备硬件/工艺异常 | 缺试剂、部件故障、超温等设备侧异常 |
| 50001 | 500 | 设备内部错误 | 未分类的设备软件错误 |

厂商可在此表基础上扩展自定义业务码（建议 50xxx 段），但**不得复用或改变上表已有业务码的含义**。

### 2.5 幂等

- `POST /tasks` 支持 `client_task_id` 幂等键：同一 `client_task_id` 重复提交时，设备不创建新任务，而是**返回已存在任务的完整信息**（HTTP 200）；
- 任务控制接口（start/pause/resume/stop）天然幂等：重复调用同一控制动作应返回成功且不产生副作用（例如对已暂停任务再次 pause，直接返回当前任务状态）。

### 2.6 分页

列表类接口统一使用分页参数：

| 参数 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| page | int | 1 | 页码，从 1 开始 |
| page_size | int | 20 | 每页条数，最大 100 |

分页响应统一为：

```json
{
  "items": [ ],
  "page": 1,
  "page_size": 20,
  "total": 135
}
```

### 2.7 能力协商

设备能力差异较大（有的无法暂停、有的无方法模板）。设备通过 `GET /device/info` 的两个字段如实声明自身能力：

- **capabilities**：声明的动作（action）集合，取值见下表。未声明的动作被调用时应返回 `41001`；
- **task_types**：支持的 任务类型 及其参数/结果 schema。

标准动作（action）取值：

| action | 对应接口 | 级别 |
| --- | --- | --- |
| task.create | POST /tasks | L0 |
| task.stop | POST /tasks/{task_id}/stop | L0 |
| task.start | POST /tasks/{task_id}/start | L1 |
| task.pause | POST /tasks/{task_id}/pause | L1 |
| task.resume | POST /tasks/{task_id}/resume | L1 |
| task.list | GET /tasks | L1 |
| task.delete | DELETE /tasks/{task_id} | L1 |
| method.list | GET /methods | L1 |
| callback.push | 事件回调 | L2 |

`GET /device/info`、`GET /device/status`、`GET /tasks/{task_id}`、`GET /tasks/{task_id}/results`、`GET /tasks/{task_id}/files`、文件下载属于基本能力，无需在 capabilities 中声明（默认必须支持）。

---

## 3. 状态定义

### 3.1 设备状态（device status）

设备状态表示设备的**工作状态**；"在线/离线"由平台侧探测连通性判定，设备无须提供 `OFFLINE` 状态。

| 状态 | 含义 | 可接受新任务 |
| --- | --- | --- |
| IDLE | 空闲，待机 | 是 |
| BUSY | 正在执行任务 | 视是否支持排队 |
| MAINTENANCE | 维护/校准模式 | 否 |
| ERROR | 设备异常（硬件故障、缺试剂等） | 否 |

设备状态对象：

```json
{
  "device_id": "nmr-400-001",
  "status": "BUSY",
  "current_task_id": "T-20261112-000123",
  "error": { "code": "E-TEMP-01", "message": "探头温度超限" },
  "components": [
    { "name": "检测器", "status": "OK", "message": "" },
    { "name": "进样器", "status": "ERROR", "message": "样品瓶缺失" }
  ],
  "updated_at": "2026-11-12T08:30:00+08:00"
}
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| device_id | string | 是 | 设备唯一标识，与设备信息一致 |
| status | string | 是 | `IDLE` / `BUSY` / `MAINTENANCE` / `ERROR` |
| current_task_id | string \| null | 是 | 当前正在执行的任务 ID，空闲时为 `null` |
| error | object \| null | 否 | 设备级异常信息，`status=ERROR` 时建议提供 |
| components | array | 否 | 关键子组件状态，用于面板展示与诊断 |
| updated_at | string | 是 | 状态更新时间 |

### 3.2 任务状态（task status）

| 状态 | 含义 | 是否终态 |
| --- | --- | --- |
| CREATED | 任务已创建，等待启动 | 否 |
| QUEUED | 已接受，在设备内排队（支持排队的设备可选实现） | 否 |
| RUNNING | 正在执行 | 否 |
| PAUSED | 已暂停，可恢复 | 否 |
| COMPLETED | 正常完成 | 是 |
| FAILED | 异常终止 | 是 |
| CANCELED | 被停止（人工/平台终止） | 是 |

任务状态机：

```mermaid
stateDiagram-v2
    [*] --> CREATED: POST /tasks
    CREATED --> RUNNING: start（或 auto_start=true）
    CREATED --> QUEUED: 设备内排队（可选）
    QUEUED --> RUNNING: 排队轮到
    RUNNING --> PAUSED: pause
    PAUSED --> RUNNING: resume
    CREATED --> CANCELED: stop
    QUEUED --> CANCELED: stop
    RUNNING --> CANCELED: stop
    PAUSED --> CANCELED: stop
    RUNNING --> COMPLETED: 正常完成
    RUNNING --> FAILED: 设备异常
    CREATED --> FAILED: 启动/校验失败
    COMPLETED --> [*]
    FAILED --> [*]
    CANCELED --> [*]
```

流转约束：

- **终态不可再流转**：对终态任务调用任何控制接口返回 `40901`；
- **stop 语义**：设备应尽力中止当前动作并释放资源；已完成部分是否保留中间数据由设备决定，但须在任务详情 `error`/`message` 中说明；
- **FAILED 必须携带错误信息**：`error.code`（设备侧错误码）与 `error.message`。

---

## 4. 接口定义

约定：以下所有接口路径均省略基础路径 `/api/v1`；请求头须携带认证信息；所有响应均为第 2.3 节统一包络（示例中仅展示 `data` 部分时不再重复包络）。

### 4.1 设备信息 `GET /device/info`【L0 必须】

返回设备静态信息与能力声明。平台首次接入及日常巡检时调用。

**响应 data 字段：**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| device_id | string | 是 | 设备唯一标识（厂商分配，全局唯一，建议含型号/序号） |
| vendor | string | 是 | 厂商名称 |
| model | string | 是 | 设备型号 |
| serial_number | string | 是 | 出厂序列号 |
| firmware_version | string | 是 | 固件/软件版本 |
| api_version | string | 是 | 本标准实现版本，如 `"1.0"` |
| capabilities | string[] | 是 | 支持的标准动作集合（见 2.7） |
| task_types | array | 是 | 支持的任务类型列表 |
| support_callback | boolean | 是 | 是否支持事件回调（L2） |
| support_queue | boolean | 否 | 是否支持设备内排队（QUEUED），默认 false |
| description | string | 否 | 设备补充描述 |

**task_types[] 字段：**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| task_type | string | 是 | 任务类型标识，如 `carbon_nmr`（创建任务时引用） |
| name | string | 是 | 任务类型显示名，如"碳谱检测" |
| params_schema | object | 是 | 创建任务时 `params` 的 JSON Schema（必填项、类型、取值范围、单位） |
| result_schema | object | 否 | 任务结果 `data` 部分的 JSON Schema |

**响应示例：**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "device_id": "nmr-400-001",
    "vendor": "示例仪器",
    "model": "NMR-400",
    "serial_number": "SN2026N001",
    "firmware_version": "2.3.1",
    "api_version": "1.0",
    "capabilities": [
      "task.create", "task.stop", "task.start", "task.pause", "task.resume",
      "task.list", "method.list"
    ],
    "task_types": [
      {
        "task_type": "carbon_nmr",
        "name": "碳谱检测",
        "params_schema": {
          "type": "object",
          "properties": {
            "sample_name": { "type": "string", "description": "样品名称" },
            "scans": { "type": "integer", "minimum": 1, "maximum": 1024, "default": 64, "description": "扫描次数" },
            "solvent": { "type": "string", "enum": ["CDCl3", "DMSO", "D2O"], "description": "氘代溶剂" }
          },
          "required": ["sample_name", "solvent"]
        },
        "result_schema": { "type": "object" }
      }
    ],
    "support_callback": false,
    "support_queue": true,
    "description": "400 MHz 核磁共振波谱仪"
  },
  "timestamp": "2026-11-12T08:30:00+08:00"
}
```

### 4.2 设备状态 `GET /device/status`【L0 必须】

返回设备实时工作状态，结构见 3.1。平台以可配置间隔轮询（默认 ≥ 2 秒），接口应在 1 秒内响应。

### 4.3 下发任务 `POST /tasks`【L0 必须】

创建一个带参数的任务。设备校验参数后接受任务，返回 `task_id`。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| client_task_id | string | 否 | 平台侧幂等键（推荐必传）。重复提交返回已存在任务 |
| task_type | string | 是 | 任务类型，取值须在 `device/info` 的 `task_types` 中 |
| method_id | string | 否 | 引用设备端方法模板（见 4.13），其默认参数作为基础参数 |
| params | object | 否 | 内联任务参数，须符合对应 `params_schema`；与 `method_id` 叠加时以内联参数覆盖模板默认值。`method_id` 与 `params` 至少提供其一 |
| auto_start | boolean | 否 | 默认 `false`；`true` 时创建成功后立即启动（L0 设备仅支持 `true`，收到 `false` 时可返回 `40001` 并说明） |
| priority | int | 否 | 优先级，0 为默认，数值越大越优先（L2） |
| callback_url | string | 否 | 事件回调地址（仅支持回调的设备有效，见第 5 章） |
| remark | string | 否 | 备注信息，如实验名称、样品编号 |

**请求示例：**

```json
{
  "client_task_id": "wf-20261112-0001",
  "task_type": "carbon_nmr",
  "params": {
    "sample_name": "未知样品A-03",
    "solvent": "CDCl3",
    "scans": 128
  },
  "auto_start": true,
  "remark": "合成路线筛选 第3批"
}
```

**响应 data：** 任务对象（见 4.8），其中 `task_id` 为设备侧生成的唯一任务 ID（如 `T-20261112-000123`），全局唯一且创建后不变。

**错误场景：** 参数缺失/非法 → `40001`；不支持该 task_type → `40001`；设备忙且不支持排队 → `41002`；设备处于 ERROR/MAINTENANCE → `42001`。

### 4.4 任务控制接口【L1 推荐，stop 为 L0 必须】

四个控制动作统一为无请求体（或空对象）的 POST 接口，响应 data 均为控制后的任务对象：

| 接口 | 路径 | 动作 | 级别 |
| --- | --- | --- | --- |
| 启动任务 | `POST /tasks/{task_id}/start` | 启动处于 CREATED 状态的任务 | L1 |
| 暂停任务 | `POST /tasks/{task_id}/pause` | 暂停 RUNNING 任务 → PAUSED | L1 |
| 继续任务 | `POST /tasks/{task_id}/resume` | 恢复 PAUSED 任务 → RUNNING | L1 |
| 停止任务 | `POST /tasks/{task_id}/stop` | 终止任务 → CANCELED（CREATED/QUEUED/RUNNING/PAUSED 均可停止） | **L0** |

**统一规则：**

- 成功返回控制后的任务对象（HTTP 200）；
- 幂等：对已处于目标状态的任务重复调用，直接返回当前任务对象（成功）；
- 状态不合法（如对 COMPLETED 任务 start）→ `40901`；
- 设备物理不支持（如 pause）→ `41001`（且不应出现在 capabilities 中）；
- `stop` 必须尽快返回：设备收到后应先登记停止指令再异步执行中止，不应等待工艺完全停止才响应（建议 3 秒内响应，中止过程通过任务状态查询跟进）。

### 4.5 任务详情（查看任务状态） `GET /tasks/{task_id}`【L0 必须】

**响应 data（任务对象）：**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| task_id | string | 是 | 任务 ID |
| client_task_id | string \| null | 是 | 平台幂等键（创建时传入） |
| task_type | string | 是 | 任务类型 |
| status | string | 是 | 任务状态（见 3.2） |
| progress | int | 否 | 进度百分比 0–100 |
| step | string | 否 | 当前步骤描述，如"升温平衡" |
| eta | string | 否 | 预计剩余时长，ISO 8601 duration，如 `PT12M` |
| params | object | 是 | 任务实际生效的完整参数（模板默认值 + 内联覆盖后的合并结果） |
| error | object \| null | 是 | 失败/终止信息：`{code, message}`；无则为 null |
| created_at | string | 是 | 创建时间 |
| started_at | string \| null | 是 | 启动时间 |
| ended_at | string \| null | 是 | 结束时间（终态时） |
| result_ready | boolean | 是 | 结果/文件是否已就绪可获取 |

**响应示例：**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "task_id": "T-20261112-000123",
    "client_task_id": "wf-20261112-0001",
    "task_type": "carbon_nmr",
    "status": "RUNNING",
    "progress": 45,
    "step": "采样累积",
    "eta": "PT8M",
    "params": { "sample_name": "未知样品A-03", "solvent": "CDCl3", "scans": 128 },
    "error": null,
    "created_at": "2026-11-12T08:20:11+08:00",
    "started_at": "2026-11-12T08:20:12+08:00",
    "ended_at": null,
    "result_ready": false
  },
  "timestamp": "2026-11-12T08:30:00+08:00"
}
```

### 4.6 任务结果 `GET /tasks/{task_id}/results`【L0 必须】

返回任务的结构化结果。**仅当任务为终态且 `result_ready=true` 时可获取**；未就绪时返回 `40901`。

**响应 data：**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| task_id | string | 是 | 任务 ID |
| status | string | 是 | 任务终态 |
| metrics | array | 否 | 通用指标列表，便于平台表格化展示 |
| metrics[].key | string | 是 | 指标键，`snake_case` |
| metrics[].name | string | 是 | 指标显示名 |
| metrics[].value | number \| string \| boolean | 是 | 指标值 |
| metrics[].unit | string | 否 | 单位 |
| data | object | 是 | 设备自定义结构化结果，结构应与 `result_schema` 一致 |
| file_ids | string[] | 否 | 关联的结果文件 ID 列表 |

**响应示例：**

```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "task_id": "T-20261112-000123",
    "status": "COMPLETED",
    "metrics": [
      { "key": "scans_completed", "name": "已完成扫描次数", "value": 128, "unit": "次" },
      { "key": "snr", "name": "信噪比", "value": 156.3, "unit": "" }
    ],
    "data": {
      "peak_list": [
        { "shift_ppm": 7.26, "height": 100.0, "assignment": "溶剂峰" }
      ]
    },
    "file_ids": ["F-0001", "F-0002"]
  },
  "timestamp": "2026-11-12T08:41:02+08:00"
}
```

> FAILED/CANCELED 的任务允许返回 `results`（如已生成的部分数据），此时 `data` 可为空对象但接口不应返回 404。

### 4.7 任务文件

#### 4.7.1 文件列表 `GET /tasks/{task_id}/files`【L0 必须】

**响应 data：** 分页结构（见 2.6），`items` 为文件对象：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| file_id | string | 是 | 文件 ID，任务内唯一 |
| name | string | 是 | 文件名（含扩展名） |
| format | string | 是 | 文件格式/扩展名，如 `jdx`、`pdf`、`csv` |
| size | int | 是 | 字节数 |
| category | string | 否 | `raw`（原始数据）/ `report`（报告）/ `image`（图谱图片）/ `log`（日志）/ `other` |
| checksum | string | 否 | 校验和，格式 `sha256:{hex}`，推荐提供 |
| created_at | string | 是 | 文件生成时间 |

#### 4.7.2 文件下载 `GET /tasks/{task_id}/files/{file_id}/download`【L0 必须】

- 返回二进制流（非 JSON 包络）；
- 响应头必须包含：`Content-Type`（按文件类型）、`Content-Disposition: attachment; filename="..."`、`Content-Length`；
- 推荐支持 `Range` 请求（L2），用于大文件断点续传；
- 文件应在任务终态后保留至少 **72 小时**（推荐 7 天），期间可重复下载。

### 4.8 任务列表 `GET /tasks`【L1 推荐】

分页查询设备侧任务，支持过滤参数：

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| status | string | 按任务状态过滤 |
| task_type | string | 按任务类型过滤 |
| created_after | string | 创建时间下界（ISO 8601） |
| created_before | string | 创建时间下界（ISO 8601） |

响应 data 为分页结构，`items` 为任务对象（同 4.5）。

### 4.9 删除任务 `DELETE /tasks/{task_id}`【L1 推荐】

删除设备侧任务记录及其结果文件（磁盘空间有限的分析设备建议实现）。仅终态任务可删除，非终态返回 `40901`。成功返回空 data。

### 4.10 方法模板【L1 推荐】

部分设备在本地维护"方法/工作组"（如色谱方法、成像序列）。通过方法模板，平台可在下发任务时直接引用设备端预置参数，避免内联全部参数。

#### 4.10.1 方法列表 `GET /methods`

响应 data 为分页结构，`items` 为方法对象：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| method_id | string | 是 | 方法 ID |
| name | string | 是 | 方法名 |
| task_type | string | 是 | 适用的任务类型 |
| description | string | 否 | 方法说明 |
| params_default | object | 是 | 该方法的默认参数 |
| updated_at | string | 是 | 最后更新时间 |

#### 4.10.2 方法详情 `GET /methods/{method_id}`

响应 data 为单个方法对象（同上）。

---

## 5. 事件回调（L2 可选）

### 5.1 机制

- 平台在 `POST /tasks` 时传入 `callback_url`（也可在设备侧静态配置平台回调地址）；
- 设备在发生事件时向该地址发送 `POST` 请求，JSON 体，超时 5 秒；
- 平台返回 2xx 视为送达；否则设备按 **1s / 5s / 30s** 间隔重试最多 3 次；
- 每个回调带全局唯一 `event_id`，平台侧按其去重，设备不依赖回调顺序（以平台主动查询为准）；
- **回调是轮询的补充而非替代**：即使支持回调，任务/设备查询接口仍须完整可用。

### 5.2 事件类型与载荷

统一载荷结构：

```json
{
  "event_id": "E-20261112-000001",
  "event": "task.status_changed",
  "occurred_at": "2026-11-12T08:41:02+08:00",
  "data": { }
}
```

| event | 触发时机 | data 内容 |
| --- | --- | --- |
| task.status_changed | 任务状态发生迁移 | 任务对象（同 4.5） |
| device.status_changed | 设备状态变化（IDLE↔BUSY、进入 ERROR 等） | 设备状态对象（同 3.1） |
| device.alarm | 设备告警（不必然改变 status） | `{level: "info"|"warning"|"critical", code, message, occurred_at}` |
| task.progress | 进度变化（建议节流：≥ 5% 或 ≥ 10s 一次） | `{task_id, progress, step}` |

### 5.3 回调签名（可选）

启用后，设备在回调请求头中携带：

| Header | 说明 |
| --- | --- |
| X-Timestamp | 签名时间戳（Unix 秒） |
| X-Signature | `hex(HMAC-SHA256(secret, timestamp + "." + raw_body))` |

平台校验时间戳偏移 ≤ 5 分钟且签名一致，否则拒绝。

---

## 6. 厂商接入自检清单

联调验收前，厂商按本清单自检：

**基础（L0）**

- [ ] `GET /device/info` 返回完整设备信息，capabilities 与实际实现一致，task_types 含 params_schema
- [ ] `GET /device/status` 1 秒内响应，状态枚举符合 3.1
- [ ] `POST /tasks` 创建任务成功，返回全局唯一 task_id；非法参数返回 40001 且 message 可读
- [ ] 同一 client_task_id 重复提交返回同一任务（幂等）
- [ ] `auto_start=true` 下发后任务进入 RUNNING
- [ ] `GET /tasks/{task_id}` 可查询到全部 6 种状态的正确流转；FAILED 时 error 非空
- [ ] `POST /tasks/{task_id}/stop` 对 RUNNING 任务 3 秒内响应，任务转为 CANCELED
- [ ] 任务完成后 `GET /tasks/{task_id}/results` 返回 metrics/data，结构与 result_schema 一致
- [ ] `GET /tasks/{task_id}/files` 与文件下载正确，中英文文件名均正常
- [ ] 所有接口统一包络，错误码符合 2.4

**增强（L1/L2，按实现范围）**

- [ ] start/pause/resume 状态流转正确；非法流转返回 40901；重复调用幂等
- [ ] 未声明能力被调用时返回 41001
- [ ] `GET /methods` 与方法引用（method_id + params 覆盖）生效
- [ ] `DELETE /tasks/{task_id}` 仅终态可删
- [ ] 回调事件载荷正确、重试机制生效、（启用时）签名校验通过

**工程要求**

- [ ] 认证：无 Token 请求返回 40101；Token 可更换
- [ ] 服务断电/重启后已创建任务状态不丢失（持久化或如实标记 FAILED）
- [ ] 提供接口文档（与本标准差异点的说明）与联调环境
- [ ] 接口变更提前通知平台方，遵循 /api/v1 版本策略

---

## 7. 附录

### 7.1 与 SpecLabOS 平台的能力映射

设备标准动作与平台侧 `DeviceCapability`（capability_key）映射约定：

| 标准动作 | 建议 capability_key | 说明 |
| --- | --- | --- |
| POST /tasks | `{vendor}.task_create` | 平台工作流步骤"下发任务" |
| POST /tasks/{id}/start | `{vendor}.task_start` | — |
| POST /tasks/{id}/pause | `{vendor}.task_pause` | — |
| POST /tasks/{id}/resume | `{vendor}.task_resume` | — |
| POST /tasks/{id}/stop | `{vendor}.task_stop` | — |
| GET /tasks/{id} | `{vendor}.task_status` | 平台状态轮询 |
| GET /tasks/{id}/results | `{vendor}.task_results` | — |
| GET /tasks/{id}/files | `{vendor}.task_files` | — |
| GET /device/status | `{vendor}.device_status` | 设备健康巡检 |

其中 `task_types[].params_schema / result_schema` 直接对应平台 `DeviceCapability.parameter_schema / result_schema`，平台据此自动生成工作流步骤的参数表单与结果校验。

### 7.2 典型调用时序

```
平台                                设备侧
 │── GET /device/info ─────────────▶│  接入注册：能力与任务类型
 │── GET /device/status ───────────▶│  空闲检查
 │── POST /tasks (auto_start=true)▶│  下发并启动任务
 │◀──────────── task_id ────────────│
 │── GET /tasks/{id}（轮询/回调）───▶│  RUNNING → COMPLETED
 │── GET /tasks/{id}/results ──────▶│  结构化结果
 │── GET /tasks/{id}/files ────────▶│  文件元数据
 │── GET .../download ─────────────▶│  拉取文件
 │── DELETE /tasks/{id}（可选）────▶│  清理
```

### 7.3 变更记录

| 版本 | 日期 | 变更内容 |
| --- | --- | --- |
| v1.0 | 2026-11-12 | 首次发布 |
