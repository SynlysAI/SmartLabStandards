# 工作流与接入模板规范（SLS-TL-01）

| 项目 | 说明 |
| --- | --- |
| 文档编号 | SLS-TL-01 |
| 文档版本 | v1.0.0 |
| 发布日期 | 2026-12-07 |
| 适用对象 | 接入工程师、平台开发者 |
| 规范状态 | 正式发布 |
| 关联标准 | SLS-PR-01、SLS-PR-02、SLS-PR-03、SLS-OV-02 |

---

## 1. 目的与范围

标准描述"应该长什么样"，模板给出"可以直接复制填写的骨架"，实际接入模板记录"这台设备就是这样接进来的"。本规范定义三类模板的结构、目录约定、命名与版本规则：

| 模板类型 | 层级 | 形态 | 适用 |
| --- | --- | --- | --- |
| **平台编排工作流模板** | 平台层 | JSON，由按顺序执行的步骤组成，每步引用一个设备能力 | 所有接入方式 |
| **API 接入设备模板** | 设备层 | `device.yaml` + `capabilities.py` | 标准化 API 接入 |
| **非侵入式接入模板** | 设备层 | `anchors.yaml` + `workflow.yaml` + `instrument_capability.yaml` | 非侵入式接入 |

抽象骨架位于本目录的 `_template/` 子目录；实际设备的模板位于 [`devices/`](devices/)，一台设备一个目录。

## 2. 平台编排工作流模板

### 2.1 结构

平台工作流是**线性**的步骤序列，每个步骤引用一个设备的某个能力：

```json
{
  "name": "示例光谱仪-标准采集",
  "device_key": "通用-演示实验室-示例光谱仪-01",
  "description": "下发标准采集任务并等待完成",
  "created_by": "system",
  "source": "manual",
  "steps": [
    {
      "step_id": "step-1",
      "device_key": "通用-演示实验室-示例光谱仪-01",
      "action_key": "example.task_create",
      "display_name": "下发任务",
      "params": {
        "task_type": "standard_acquire",
        "params": { "sample_name": "样品A-03", "scans": 64 },
        "auto_start": true
      },
      "confirm_params": {}
    },
    {
      "step_id": "step-2",
      "device_key": "通用-演示实验室-示例光谱仪-01",
      "action_key": "example.task_results",
      "display_name": "获取结果",
      "params": { "task_ref": "${step-1.task_id}" },
      "confirm_params": {}
    }
  ]
}
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `name` | string | 是 | 工作流名称 |
| `device_key` | string | 是 | 主设备；步骤默认引用该设备 |
| `description` | string | 否 | 说明 |
| `created_by` | string | 否 | 创建人 |
| `source` | string | 否 | 来源，`manual` / `template` |
| `steps[]` | array | 是 | 步骤列表，按数组顺序执行 |
| `steps[].step_id` | string | 是 | 步骤标识，工作流内唯一 |
| `steps[].device_key` | string | 是 | 执行该步骤的设备 |
| `steps[].action_key` | string | 是 | 引用的能力键（`capability_key`） |
| `steps[].display_name` | string | 是 | 步骤显示名 |
| `steps[].params` | object | 否 | 步骤参数，结构须符合能力的 `parameter_schema` |
| `steps[].confirm_params` | object | 否 | 人工确认环节需要核对的参数（仅 `step_mode: manual` 的能力使用） |

### 2.2 参数来源

步骤 `params` 的字段名与类型来自能力的 `parameter_schema`：

- API 接入设备：`parameter_schema` 由设备 `task_types[].params_schema` 映射而来（SLS-PR-01 附录 7.1）；
- 非侵入式设备：由 `instrument_capability.yaml` 的 `parameters[]` 映射而来。

平台依据 schema 自动生成步骤参数表单，并在运行前校验。

### 2.3 人工确认步骤

能力的 `step_mode` 为 `manual` 时，运行到该步骤会暂停等待确认；`confirm_params` 承载需要人工核对后才能继续的参数（如目标温度、加载电压）。API 接入与非侵入式接入在平台侧的确认机制一致，详见 [SLS-OV-04 第 6 章](../overview/security-and-permissions.md)。

### 2.4 运行状态

| 层级 | 状态 |
| --- | --- |
| 工作流运行 | `pending` → `queued` → `running` → `success` / `failed` / `cancelled` |
| 步骤运行 | `pending` → `waiting_device`（等待设备锁）→ `running` → `success` / `failed` / `cancelled` |

同一设备同一时刻只执行一个步骤；步骤按顺序串行，前一步失败则运行失败。

## 3. 非侵入式接入模板

### 3.1 文件组成

| 文件 | 作用 | 规范 |
| --- | --- | --- |
| `anchors.yaml` | 锚点集：窗口签名、动作区域、观测区域 | [SLS-PR-02 第 3 章](../protocols/non-invasive-access-standard.md#3-锚点模型anchors) |
| `instrument_capability.yaml` | 能力描述：仪器是什么、能做什么、参数与数据产物 | [SLS-PR-02 第 4 章](../protocols/non-invasive-access-standard.md#4-能力描述instrument_capability) |
| `workflow.yaml` | 工作流：线性步骤与观测预期，同时作为发布到平台的模板内容 | [SLS-PR-02 第 5 章](../protocols/non-invasive-access-standard.md#5-工作流模型workflow) |
| `README.md` | 设备概况、接入方式、注意事项 | 见 6.2 |

### 3.2 模板身份

`workflow.yaml` 的 `metadata` 承载模板身份：

| 字段 | 说明 |
| --- | --- |
| `template_id` | 发布后不变 |
| `template_version` | 语义化版本，每次发布递增 |
| `lifecycle_state` | `Draft`（草稿）→ `Standardized`（通过标准化检查）→ `Published`（已发布到平台） |
| `revision` | 内容哈希，由工具计算 |

### 3.3 运行时输入

工作流中以 `{input}` 占位、需要平台用户在发起运行时填写的步骤，应满足：

- 步骤 `id` 即运行请求 `runtime_inputs` 的键；
- 一个工作流内的输入步骤数量尽量少，能用固定值的用固定值；
- 同一步骤不要同时含 `{input}` 与递增输入规则。

### 3.4 生命周期

```mermaid
flowchart LR
    D[Draft<br/>本地草稿] -- 标准化检查通过 --> S[Standardized]
    S -- 发布到平台 --> P[Published]
    P -- 修改后升版本 --> D
```

## 4. API 接入设备模板

### 4.1 文件组成

| 文件 | 作用 |
| --- | --- |
| `device.yaml` | 设备类型、分类、适配器类型、能力清单、实例列表与连接信息 |
| `capabilities.py` | 能力声明（`@capability`）与执行器注册（`@local_executor`） |
| `README.md` | 厂商、接口版本、联调记录、与标准的差异点 |

### 4.2 `device.yaml`

```yaml
device_type: ExampleSpectrometer        # 设备类型标识
category: 光谱仪                         # 设备分类（能力声明中的 device_category）
adapter_type: local                      # 适配器类型：local（平台进程内执行器）/ smartaccess
capabilities:                            # 该类型设备声明的能力键
  - example.task_create
  - example.task_status
  - example.task_results
  - example.task_stop

instances:                               # 设备实例，键为设备 ID（四段式）
  通用-演示实验室-示例光谱仪-01:
    name: 示例光谱仪-01
    location: A-101
    enabled: true
    image: demo-spectrometer-01.png      # 设备图片
    endpoints:                           # 连接信息（地址放在平台配置或环境变量，不写 Token）
      base_url: http://<device-host>/api/v1
    status_endpoints:                    # 状态巡检路径
      - /device/status
    status_timeout_seconds: 5
    health_path: /device/info            # 健康检查路径
```

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `device_type` | 是 | 设备类型标识，PascalCase |
| `category` | 是 | 设备分类 |
| `adapter_type` | 否 | 适配器类型；缺省由平台按能力键自动选择 |
| `capabilities` | 是 | 能力键列表，须与 `capabilities.py` 中的声明一致 |
| `instances.<device_id>.name` | 是 | 实例显示名 |
| `instances.<device_id>.location` | 否 | 位置 |
| `instances.<device_id>.enabled` | 否 | 是否启用 |
| `instances.<device_id>.image` | 否 | 设备图片文件名 |
| `instances.<device_id>.endpoints` | 否 | 连接信息键值对 |
| `instances.<device_id>.status_endpoints` | 否 | 状态巡检路径列表 |
| `instances.<device_id>.status_timeout_seconds` | 否 | 状态查询超时 |
| `instances.<device_id>.health_path` | 否 | 健康检查路径 |

### 4.3 `capabilities.py`

每个能力由两部分组成：

| 装饰器 | 作用 | 注册内容 |
| --- | --- | --- |
| `@capability("<设备分类>")` | 声明能力 | 返回 `DeviceCapability`：`capability_key`、`device_category`、`name`、`description`、`step_mode`（`auto` / `manual`）、`parameter_schema`、`result_schema` |
| `@local_executor("<device_id>", "<capability_key>")` | 注册执行器 | 函数签名 `(params, context) -> dict`，`params` 已通过 `parameter_schema` 校验 |

按 SLS-PR-01 接入的设备，至少应声明 L0 对应的能力：`task_create`、`task_status`、`task_stop`、`task_results`、`task_files`、`device_status`。

## 5. 目录与命名约定

```text
templates/
├── README.md                       # 本文档
├── api-device/_template/           # API 接入骨架
├── non-invasive/_template/         # 非侵入式接入骨架
└── devices/
    └── <设备目录>/                  # 一台设备一个目录，建议用设备 ID 的 ASCII 转写或英文 slug
        ├── README.md               # 设备概况、接入方式、联调记录
        ├── api-device/             # API 接入时存在
        │   ├── device.yaml
        │   └── capabilities.py
        ├── non-invasive/           # 非侵入式接入时存在
        │   ├── anchors.yaml
        │   ├── instrument_capability.yaml
        │   └── workflow.yaml
        └── workflows/              # 平台编排工作流模板（JSON），可选
            └── <workflow_name>.json
```

| 约定 | 说明 |
| --- | --- |
| 设备目录名 | ASCII 小写，单词间用 `-`；同一设备只建一个目录，即使同时存在两类接入 |
| 文件命名 | 固定为上表中的名称，不得自定义 |
| 字符集 | 文件 UTF-8；YAML 中的中文不转义 |
| 敏感信息 | 不得出现 Token、账号、真实 IP；连接地址使用占位值并在 README 说明配置位置 |
| 图片 | 设备图片放 `devices/<设备目录>/` 下，文件名与 `device.yaml` 的 `image` 一致 |

## 6. 模板内容要求

### 6.1 质量门槛

一份实际接入模板进入 `devices/` 前应满足：

- [ ] 设备 ID、执行端 ID、能力键符合 [SLS-OV-02](../overview/naming-conventions.md)
- [ ] 非侵入式模板通过标准化检查；`instrument_capability.yaml` 的 `lifecycle` 为 `active`
- [ ] API 接入模板的能力键与 `device.yaml`、`capabilities.py` 三处一致，`parameter_schema` 可生成表单
- [ ] 模板已在真实设备上完成至少 3 次成功运行，并有运行记录链接或编号
- [ ] `R2` 动作均要求人工确认
- [ ] README 已填写完整

### 6.2 设备 README 内容

每台设备的 `README.md` 至少包含：

| 章节 | 内容 |
| --- | --- |
| 设备概况 | 厂商、型号、上位机软件与版本、所在实验室 |
| 接入方式 | API 接入 / 非侵入式接入 / 混合；选型理由 |
| 标识 | 设备 ID、执行端 ID、能力键或动作列表 |
| 使用说明 | 模板列表与各自用途；运行时输入说明 |
| 联调记录 | 联调日期、参与人、自检清单结果、已知问题 |
| 注意事项 | 分辨率与窗口要求、需要人工确认的步骤、数据文件位置 |

## 7. 版本规则

| 对象 | 规则 |
| --- | --- |
| 非侵入式工作流模板 | `template_version` 语义化：步骤增删或参数语义变化升主版本；新增可选步骤或观测升次版本；修正等待时间或文案升补丁号 |
| API 接入模板 | 以目录下 `README.md` 中记录的"接口版本"为准，与设备侧 `api_version` 对齐；设备侧接口破坏性变更时同步更新能力声明 |
| 平台编排工作流 | 文件名稳定，内容变更在 README 联调记录中登记日期与原因 |

同一模板的旧版本在平台中保留，运行记录引用其具体版本，保证可追溯。

## 8. 新增一台设备的步骤

1. 按 [SLS-OV-01 第 4 章](../overview/device-access-landscape.md#4-选型决策) 确定接入方式；
2. 按 [SLS-OV-02](../overview/naming-conventions.md) 分配设备 ID、执行端 ID、能力键或动作 ID、模板 ID；
3. 复制对应骨架到 `devices/<设备目录>/`：
   - API 接入：复制 `api-device/_template/` 为 `api-device/`
   - 非侵入式接入：复制 `non-invasive/_template/` 为 `non-invasive/`
4. 填写并校准：
   - API 接入：实现设备侧服务与 `capabilities.py`，完成 SLS-PR-01 第 6 章自检
   - 非侵入式接入：在真实界面校准锚点、编写工作流与能力描述，完成 SLS-PR-02 第 11 章自检
5. 发布模板并在平台发起远程运行，核对事件与数据回传（SLS-PR-03 第 9 章）；
6. 填写设备 `README.md`，在 `devices/README.md` 索引表登记。

## 9. 变更记录

| 版本 | 日期 | 变更内容 |
| --- | --- | --- |
| v1.0.0 | 2026-12-07 | 首次发布 |
