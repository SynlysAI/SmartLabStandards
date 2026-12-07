# 非侵入式接入抽象规范（SLS-PR-02）

| 项目 | 说明 |
| --- | --- |
| 文档编号 | SLS-PR-02 |
| 文档版本 | v1.0.0 |
| 发布日期 | 2026-12-07 |
| 适用对象 | 执行端开发者、接入工程师 |
| 接口方向 | 执行端 → 上位机软件（界面自动化与观测） |
| 规范状态 | 正式发布 |
| 参考实现 | [SmartAccess](https://github.com/SynlysAI/SmartAccess) |
| 关联标准 | SLS-OV-01、SLS-OV-02、SLS-OV-04、SLS-PR-03、SLS-TL-01 |

---

## 1. 概述

### 1.1 目标

大量科学仪器的上位机软件只提供图形界面，没有 SDK、串口协议或 API。非侵入式接入在不改动这些软件、不改变实验人员既有习惯的前提下，为仪器增加一层"可观察、可执行、可回放、可接入平台"的执行层。

本标准定义这层执行端的**抽象模型**：如何描述一台仪器的界面（锚点）、如何描述它能做什么（能力描述）、如何描述一次操作（工作流）、如何记录执行事实（运行轨迹）。它规定契约文件的字段、取值与校验规则，不规定具体实现代码。

### 1.2 模型收敛

主模型只有一条链路：

```text
锚点（anchor）──► 工作流（workflow）──► 执行（run）
```

- **锚点是可操作区域**，每个锚点最多绑定一个可选的 OCR 观测区域；
- **工作流只描述线性步骤**，步骤引用锚点并声明动作与观测预期；
- **执行后要么轮询 OCR 预期，要么等待固定秒数**，每一步的事实自动写入运行轨迹。

### 1.3 与参考实现的关系

SmartAccess 是本标准的参考实现：其 `anchors.yaml`、`workflow.yaml`、`instrument_capability.yaml`、`run_trace.jsonl` 四类契约与本标准第 3–8 章一一对应。其它执行端实现只要产出符合本标准的契约与轨迹，即可被平台同等对待。

### 1.4 术语

术语定义见 [SLS-OV-05 术语表](../overview/glossary.md)。本文档中"必须 / 应该 / 可以 / 不得"的含义见 SLS-OV-05 第 2.5 节。

## 2. 核心模型

```mermaid
classDiagram
    class InstrumentProfile {
        +profile_id : str
        +window_signature : object
        +views : list
        +anchors : list
        +exception_rules : list
    }
    class View {
        +view_id : str
        +window_signature : object
        +anchors : list
    }
    class Anchor {
        +id : str
        +action_region : Region
        +observe_region : Region
        +supported_actions : list
        +risk_class : str
    }
    class Capability {
        +instrument_id : str
        +actions : list
        +data_products : list
        +constraints : list
        +excluded_actions : list
    }
    class Action {
        +id : str
        +kind : str
        +anchor_id : str
        +parameters : list
        +risk_class : str
    }
    class Workflow {
        +metadata : Metadata
        +steps : list
    }
    class Step {
        +id : str
        +anchor_id : str
        +action : str
        +value : any
        +expected_text : str
        +match_mode : str
        +timeout_seconds : float
    }
    class RunTrace {
        +session_id : str
        +step_id : str
        +status : str
        +matched : boolean
        +revisions : object
    }

    InstrumentProfile "1" --> "0..*" View
    View "1" *--> "0..*" Anchor
    Capability "1" --> "1" InstrumentProfile : instrument_id = profile_id
    Action --> Anchor : anchor_id
    Workflow "1" --> "1" InstrumentProfile : anchor_profile = profile_id
    Step --> Anchor : anchor_id
    Workflow "1" --> "0..*" RunTrace : 每步一条
```

| 契约 | 回答的问题 | 生产者 | 文件 |
| --- | --- | --- | --- |
| 锚点集 | 界面上哪里可以操作、哪里可以读取 | 接入工程师（在真实界面上校准） | `anchors.yaml` |
| 能力描述 | 这台仪器是什么、能做哪些动作、参数是什么、产出什么 | 接入工程师 | `instrument_capability.yaml` |
| 工作流 | 一次任务按什么顺序执行哪些动作、如何判断每步是否生效 | 接入工程师 / AI 辅助生成 | `workflow.yaml` |
| 运行轨迹 | 每一步实际发生了什么 | 执行端 | `run_trace.jsonl` |

四类契约的文件均使用 UTF-8 编码的 YAML / JSON Lines；字段命名统一 `snake_case`。

## 3. 锚点模型（anchors）

### 3.1 用途

描述一个上位机窗口中的可执行锚点集合。锚点是**动作入口**，不是自由的感兴趣区域库：每个锚点必须包含一个动作区域，可选包含一个动作后的 OCR 观测区域。

### 3.2 顶层字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `profile_id` | string | 是 | 锚点集唯一标识，**必须等于设备 ID**（四段式，见 SLS-OV-02） |
| `window_signature` | object | 是 | 定位主窗口所需的线索，见 3.3 |
| `anchors` | array | 是 | 锚点列表，见 3.4；ID 不得重复 |
| `views` | array | 否 | 同一软件的多个窗口或页面，见 3.5；缺省只含 `main` 视图 |
| `exception_rules` | array | 否 | 设备级异常弹窗识别规则，见 3.6 |

### 3.3 窗口签名

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `title_contains` | string | 否 | 窗口标题包含的文本 |
| `process_name` | string | 否 | 进程名，如 `demospec.exe` |
| `screenshot_size` | object | 否 | 校准截图的基准尺寸 `{width, height}` |
| `match_mode` | string | 否 | 标题匹配方式 `equals`（默认）或 `contains` |
| `capture_mode` | string | 否 | 截图方式 `window`（默认）或 `screen_canvas` |

窗口签名至少应提供 `title_contains` 与 `process_name` 中的一项。

### 3.4 锚点字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 是 | 锚点唯一标识，`snake_case` |
| `label` | string | 应该 | 面向用户的显示名 |
| `action_region` | object | 是 | 动作区域，必须同时包含 `pixel` 与 `normalized` 两组坐标 |
| `observe_region` | object | 否 | OCR 观测区域，同样包含两组坐标；一个锚点最多一个 |
| `supported_actions` | string[] | 应该 | 允许在该锚点执行的动作集合，取值见 5.3 |
| `default_wait_seconds` | number | 否 | 无 OCR 预期时的默认等待秒数 |
| `precheck` | object | 否 | 执行前校验配置，见 3.4.1 |
| `grounding` | object | 否 | 锚点定位方式 `{method, confidence}`；`method` 取 `sdk` / `uia` / `vision` / `ocr_normalized`，缺省 `ocr_normalized` |
| `risk_class` | string | 否 | 风险级 `R0`–`R3`，缺省 `R1`，见 SLS-OV-04 第 5 章 |
| `validation` | object | 否 | 验证证据 `{count, last_at, window_sizes[]}`，不参与内容哈希 |
| `notes` | string | 否 | 人工维护与交接说明 |

区域坐标结构：

| 字段 | 类型 | 取值 | 说明 |
| --- | --- | --- | --- |
| `pixel.x` / `pixel.y` | number | ≥ 0 | 校准截图上的像素左上角 |
| `pixel.width` / `pixel.height` | number | > 0 | 像素宽高 |
| `normalized.x` / `normalized.y` | number | `[0, 1]` | 相对截图尺寸的左上角 |
| `normalized.width` / `normalized.height` | number | `[0, 1]` | 相对宽高 |

**坐标规则**：

- 两组坐标必须同时保存；运行时优先按当前窗口尺寸用 `normalized` 重映射；
- `action_region` 用于点击、聚焦、输入；`observe_region` 只用于动作后的 OCR 读取；两者可以重合，也可以分开；
- 锚点集不保存运行结果、视觉基准图或识别阈值。

#### 3.4.1 执行前校验（`precheck`）

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `mode` | string | 是 | `image`（图像相似）/ `text`（OCR 文本）/ `image_text`（两者） |
| `region` | object | 是 | 校验区域，含 `pixel` 与 `normalized` |
| `image_threshold` | number | 否 | 图像相似阈值，默认 `0.8` |

执行前校验用于在界面对不上（窗口未打开、页面切换失败）时**阻止点击**，而不是盲目执行。

### 3.5 视图

同一被控软件有多个可校准窗口或页面时，用 `views[]` 分别描述：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `view_id` | string | 是 | 视图标识，`main` 为主视图 |
| `window_signature` | object | 否 | 该视图的窗口签名 |
| `screenshot_size` | object | 否 | 该视图的基准截图尺寸 |
| `anchors` | array | 否 | 该视图下的锚点 |
| `capture_asset_path` | string | 否 | 校准截图文件名 |
| `notes` | string | 否 | 说明 |

工作流步骤通过 `view_id`（缺省 `main`）引用视图；步骤引用的锚点必须存在于该视图中。全局 `anchors[]` 中的锚点属于 `main` 视图。

### 3.6 异常规则

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 是 | 规则标识 |
| `view_id` | string | 是 | 所在视图 |
| `anchor_id` | string | 是 | 用于识别异常的锚点（须有 `observe_region`） |
| `expected_text` | string \| string[] | 否 | 异常弹窗文本 |
| `match_mode` | string | 否 | 缺省 `contains` |
| `blocking` | boolean | 否 | 缺省 `true`：命中后阻塞等待人工处理；`false` 仅记录 |
| `message` | string | 否 | 面向操作员的提示 |

执行端在每一步开始前先检查异常规则；命中阻塞型规则时运行进入 `blocked`，并回传平台。

### 3.7 示例

```yaml
profile_id: 通用-演示实验室-示例光谱仪-01
window_signature:
  title_contains: "DemoSpec Console"
  process_name: demospec.exe
  screenshot_size:
    width: 1280
    height: 900
anchors:
  - id: method_button
    label: 方法
    action_region:
      pixel: { x: 88, y: 742, width: 160, height: 44 }
      normalized: { x: 0.0688, y: 0.8244, width: 0.125, height: 0.0489 }
    supported_actions: [click]
    default_wait_seconds: 1.0
    risk_class: R1
    notes: 打开方法配置面板
  - id: sample_name_input
    label: 样品名称输入框
    action_region:
      pixel: { x: 402, y: 214, width: 180, height: 36 }
      normalized: { x: 0.3141, y: 0.2378, width: 0.1406, height: 0.04 }
    supported_actions: [click, type, hotkey, press_enter]
    default_wait_seconds: 0.5
  - id: start_button
    label: 开始采集
    action_region:
      pixel: { x: 1010, y: 742, width: 132, height: 44 }
      normalized: { x: 0.7891, y: 0.8244, width: 0.1031, height: 0.0489 }
    observe_region:
      pixel: { x: 930, y: 96, width: 230, height: 44 }
      normalized: { x: 0.7266, y: 0.1067, width: 0.1797, height: 0.0489 }
    supported_actions: [click]
    default_wait_seconds: 2.0
    risk_class: R2
    notes: 观测区域读取启动后的状态横幅
exception_rules:
  - id: error_dialog
    view_id: main
    anchor_id: start_button
    expected_text: ["Error", "错误"]
    match_mode: contains
    blocking: true
    message: 仪器报错，请检查设备状态后重试
```

## 4. 能力描述（instrument_capability）

### 4.1 用途

回答四个问题：这台仪器是什么、能做哪些动作、每个动作接受什么参数、会产生什么数据。它是平台与上层系统规划任务时**唯一可信的设备视图**，也是工作流校验的依据。能力描述只描述"允许做什么"，不描述"怎么做"——坐标仍然只在锚点集中。

能力描述与锚点集同目录存放，`instrument_id` 必须等于锚点集的 `profile_id`。

### 4.2 顶层字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `schema_version` | int | 是 | 当前 `1` |
| `instrument_id` | string | 是 | 等于同目录 `anchors.yaml` 的 `profile_id` |
| `display_name` | string | 否 | 展示名 |
| `lifecycle` | string | 否 | `active`（缺省，可用于运行）/ `draft`（草稿，人工确认后才能运行）/ `deprecated`（只读留档） |
| `revision` | string | 否 | 内容哈希，由工具计算回填；不得手填过期值 |
| `instrument` | object | 否 | `{vendor, model, software{name, version}, window_signature_ref}` |
| `grounding` | object | 否 | `{preferred[], available[]}`，取值同锚点 `grounding.method` |
| `actions` | array | 是 | 动作列表，见 4.3 |
| `data_products` | array | 否 | 数据产物 `{id, format, produced_by, parser, schema_ref}`；`produced_by` 必须是已声明动作 |
| `constraints` | array | 否 | 约束 `{id, rule, on_violation: block \| warn}` |
| `safety.excluded_actions` | string[] | 否 | 明确不做的动作 ID；不得与 `actions` 同时出现 |

### 4.3 动作字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 是 | 动作 ID，文件内唯一，`snake_case` |
| `summary` | string | 应该 | 动作说明 |
| `kind` | string | 是 | `parameter`（对应 `type` 步骤）/ `command`（点击、按键）/ `query`（对应 `ocr` 步骤） |
| `anchor_id` | string | 是 | 绑定的锚点，必须存在于锚点集 |
| `risk_class` | string | 否 | `R0`–`R3`，缺省 `R1`；**`R3` 不得出现** |
| `reversible` | boolean | 否 | 是否可逆 |
| `requires_confirmation` | boolean | 否 | 为 `true` 时，绑定该动作的工作流步骤也必须声明 `requires_confirmation: true` |
| `parameters` | array | 否 | 参数列表，见 4.3.1（仅 `parameter` 类动作） |
| `preconditions` / `postconditions` | array | 否 | 对锚点状态 / 文本的期望，`anchor_id` 必须存在 |
| `evidence` | object | 否 | `{validated_runs, last_validated_at}`，证据，不参与哈希 |

#### 4.3.1 参数

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `name` | string | 是 | 参数名，`snake_case` |
| `type` | string | 是 | `number` / `string` / `boolean` / `choice` |
| `unit` | string | 否 | 单位 |
| `range` | object | number 必填 | `{min, max}` |
| `allowed_values` | array | choice 必填 | 可选值列表 |
| `required` | boolean | 否 | 是否必填 |
| `default` | 任意 | 否 | 默认值 |

### 4.4 校验规则

能力描述加载须通过三道检查，任一失败即拒绝，并一次列出全部问题：

1. **契约形状**：字段与类型正确，ID 唯一，参数形状与类型一致（`number` 用 `range`，`choice` 用 `allowed_values`）；
2. **引用闭合**：动作、前置条件、后置条件引用的锚点存在；`data_products.produced_by` 是已声明动作；`window_signature_ref` 可解析；
3. **自主集边界**：无 `R3`；`safety.excluded_actions` 与 `actions` 不相交。

工作流针对能力描述的校验：每个非等待步骤必须映射到一个已声明动作（按 `anchor_id` + `kind`）；`R3` 拒绝；`requires_confirmation` 两侧一致；`type` 步骤的字面值必须落在参数范围内（运行时占位符除外）。

### 4.5 示例

```yaml
schema_version: 1
instrument_id: 通用-演示实验室-示例光谱仪-01
display_name: 示例光谱仪（演示）
lifecycle: active
instrument:
  vendor: 示例仪器
  model: DemoSpec-2000
  software: { name: DemoSpec Console, version: "3.1" }
  window_signature_ref: anchors.yaml#window_signature
grounding:
  preferred: [uia, ocr_normalized]
  available: [ocr_normalized]
actions:
  - id: open_method
    kind: command
    summary: 打开方法面板
    anchor_id: method_button
    risk_class: R0
  - id: set_sample_name
    kind: parameter
    summary: 输入样品名称
    anchor_id: sample_name_input
    risk_class: R0
    parameters:
      - { name: sample_name, type: string, required: true }
  - id: start_acquisition
    kind: command
    summary: 启动采集
    anchor_id: start_button
    risk_class: R2
    requires_confirmation: true
    postconditions:
      - { anchor_id: start_button, match_mode: contains, expected_text: Running }
  - id: read_status
    kind: query
    summary: 读取状态横幅
    anchor_id: start_button
    risk_class: R0
data_products:
  - id: spectrum_csv
    format: csv
    produced_by: start_acquisition
constraints: []
safety:
  excluded_actions: []
```

## 5. 工作流模型（workflow）

### 5.1 用途

描述一次线性任务如何按锚点执行。工作流引用一个锚点集，步骤只包含动作、输入值、可选 OCR 预期与等待策略。

**OCR 预期只属于 `action: ocr` 步骤。** `click` / `type` / `hotkey` / `press_enter` 等动作步骤不得携带 `expected_text`；需要判断界面状态时，在动作步骤之后插入一个独立的 `ocr` 步骤。

### 5.2 元数据

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `metadata.workflow_id` | string | 是 | 工作流标识，`wf_` 前缀 |
| `metadata.anchor_profile` | string | 是 | 引用的锚点集 `profile_id` |
| `metadata.author` | string | 是 | 作者或发布来源 |
| `metadata.lifecycle_state` | string | 是 | `Draft` / `Standardized` / `Published`（远程下发时为 `remote`） |
| `metadata.experiment_type` | string | 否 | 实验类型标识 |
| `metadata.template_id` | string | 否 | 发布态模板标识 |
| `metadata.template_version` | string | 否 | 发布态模板版本 |
| `metadata.revision` | string | 否 | 规范化内容哈希 `sha256:…`，由工具计算 |
| `metadata.experiment_id` | string | 否 | 绑定的实验 ID |
| `metadata.failure_policy` | string | 否 | 失败恢复策略引用 |

### 5.3 步骤字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 是 | 步骤标识，工作流内唯一，`snake_case` |
| `anchor_id` | string | 动作 / OCR 步骤必填 | 目标锚点；`wait` 步骤为空 |
| `view_id` | string | 否 | 所属视图，缺省 `main` |
| `action` | string | 是 | `click` / `double_click` / `type` / `hotkey` / `press_enter` / `ocr` / `wait` |
| `value` | 任意 | 否 | 输入值：`type` 的文本、`hotkey` 的快捷键、`wait` 的秒数 |
| `input_mode` | string | 否 | `free`（默认）或 `incrementing`；仅 `type` 步骤有效 |
| `increment_rule` | object | 否 | 递增输入规则，见 5.4 |
| `expected_text` | string \| string[] | 否 | OCR 预期文本；列表表示任一命中即可 |
| `expected_candidates` | string[] | 否 | OCR 候选文本，与 `expected_text` 合并 |
| `match_mode` | string | 否 | `contains` / `equals` / `regex` / `not_empty` / `none` |
| `min_confidence` | number | 否 | OCR 置信度下限 `[0, 1]` |
| `timeout_seconds` | number | 否 | OCR 轮询超时，默认 `10.0` |
| `poll_interval_seconds` | number | 否 | OCR 轮询间隔，默认 `0.5`，最小 `0.1` |
| `wait_seconds` | number | 否 | 固定等待秒数，默认 `1.0`；显式 `0` 表示不等待 |
| `requires_confirmation` | boolean | 否 | 高风险步骤执行前需人工确认 |

**动作说明：**

| 动作 | 语义 | 依赖锚点区域 |
| --- | --- | --- |
| `click` | 单击；双击用两个连续 `click` 步骤表达 | `action_region` |
| `double_click` | 双击 | `action_region` |
| `type` | 输入 `value` 文本 | `action_region` |
| `hotkey` | 发送 `value` 快捷键 | `action_region`（先聚焦） |
| `press_enter` | 按回车 | `action_region` |
| `ocr` | 截图、裁剪、识别并按 `expected_text` 判定 | `observe_region` |
| `wait` | 固定等待 `wait_seconds` | 无 |

**标准化规则**（执行端加载工作流时自动归一，不符合语义的写法须拒绝）：

- 非 `type` 步骤的 `input_mode` 与 `increment_rule` 被忽略；`wait` 步骤不引用锚点；
- 非 `ocr` 步骤的 `expected_text`、`match_mode`、`timeout_seconds`、`poll_interval_seconds`、`min_confidence` 被忽略；
- `ocr` 步骤未指定 `match_mode` 时取 `not_empty`；未指定超时与间隔时取默认值；
- `match_mode == none` 时按 `wait_seconds → 锚点 default_wait_seconds → 应用默认 2.0s` 等待。

### 5.4 递增输入

样品编号等需要每次运行递增的输入，用 `input_mode: incrementing` 表达：

| 字段 | 默认 | 说明 |
| --- | --- | --- |
| `pattern` | `{device_id}-{author}-{date}-{counter:03d}` | 编号模板，支持四个占位符 |
| `start` | `1` | 起始值 |
| `width` | `3` | 计数位数 |
| `sequence_key` | `default` | 计数序列名；同一工作流内相同键复用同一计数 |
| `date_format` | `%Y%m%d` | `{date}` 的格式 |
| `min_value` / `max_value` | `null` | 循环上下限；`cycle: true` 时必须提供 `max_value` |
| `cycle` | `false` | 达到上限后是否回到起点 |

规则：

- 同一次运行内相同 `sequence_key` 只生成一次值并复用；
- **只有工作流成功完成后才推进计数**；失败、取消、阻塞不消耗编号；
- 运行时解析出的真实值写入运行轨迹的 `action.value`，不回写工作流；
- 计数状态持久化在执行端本地，按 `workflow_id + sequence_key` 索引。

### 5.5 运行时占位符

平台下发远程任务时，以下占位符会在工作流到达执行端前被替换：

| 占位符 | 替换为 | 适用 |
| --- | --- | --- |
| `{input}` | 平台运行请求中 `runtime_inputs[step_id]` | `type`（`input_mode: free`）步骤的 `value`；`ocr` 步骤的 `expected_text` / `expected_candidates` |
| `{date}` | 本次运行的时间标识 | 同上 |

含 `{input}` 的步骤若未提供输入值，平台必须拒绝创建运行（HTTP 400）。

### 5.6 校验规则

工作流通过标准化检查须满足：

- `metadata.anchor_profile` 能找到对应锚点集；
- `steps` 非空，步骤 ID 不重复；
- 每个 `anchor_id` 存在于锚点集（且属于 `view_id` 对应视图）；
- `action` 包含在锚点的 `supported_actions` 内；
- `ocr` 步骤（或 `match_mode == not_empty`）引用的锚点必须配置 `observe_region`；
- 绑定 `requires_confirmation: true` 能力动作的步骤必须同样声明 `requires_confirmation: true`；
- `type` 步骤的字面值落在能力描述的参数范围内。

### 5.7 责任边界

- 工作流不声明运行结果字段；OCR 事实由执行端自动写入运行轨迹；
- 工作流不声明判断树、流程控制或多模式识别；复杂流程应拆成多个线性工作流；
- 平台若需要旧字段名，由适配层映射，不得污染本契约。

### 5.8 示例

```yaml
metadata:
  workflow_id: wf_demospec_acquire
  anchor_profile: 通用-演示实验室-示例光谱仪-01
  author: smartaccess
  lifecycle_state: Published
  template_id: tpl_demospec_acquire
  template_version: 1.0.0
steps:
  - id: open_method
    anchor_id: method_button
    action: click
    match_mode: none
    wait_seconds: 1.0
  - id: input_sample_name
    anchor_id: sample_name_input
    action: type
    value: "{input}"
    input_mode: free
    match_mode: none
    wait_seconds: 0.5
  - id: start_acquisition
    anchor_id: start_button
    action: click
    match_mode: none
    wait_seconds: 2.0
    requires_confirmation: true
  - id: confirm_running
    anchor_id: start_button
    action: ocr
    expected_text: Running
    match_mode: contains
    timeout_seconds: 10.0
    poll_interval_seconds: 0.5
  - id: wait_acquisition
    action: wait
    wait_seconds: 30.0
  - id: confirm_completed
    anchor_id: start_button
    action: ocr
    expected_text: [Completed, Done]
    match_mode: contains
    timeout_seconds: 600.0
```

## 6. 观测与判定

### 6.1 观测链路

```text
截图（整窗） ──► 裁剪 observe_region ──► OCR 识别 ──► 文本归一化 ──► 按匹配模式比较 ──► 命中 / 未命中
```

### 6.2 匹配模式

| `match_mode` | 语义 | 用法示例 |
| --- | --- | --- |
| `contains` | 识别文本包含预期 | 预期 `Running`，识别 `Status: Running` → 命中 |
| `equals` | 归一化后完全相等 | 预期 `46`，识别 `46` → 命中 |
| `regex` | 正则匹配 | 预期 `^\d+\.\d{2}$` |
| `not_empty` | 识别结果非空 | 只关心"有内容"时 |
| `none` | 不做 OCR 判定 | 动作步骤、固定等待 |

### 6.3 判定规则

- 比较前默认忽略大小写并做 Unicode 归一化；
- `expected_text` 为列表时，任一候选命中即视为命中；
- 设置 `min_confidence` 时，低于置信度的识别结果不参与判定；
- 未命中则按 `poll_interval_seconds` 周期重新截图识别，直至命中或超过 `timeout_seconds`；
- 超时记为步骤失败（`status: timeout`），并把最后一次识别文本写入运行轨迹。

## 7. 执行语义

### 7.1 步骤执行顺序

执行端对每个步骤按固定顺序处理：

```text
异常规则检查 ──► 锚点执行前校验（precheck） ──► 人工确认（requires_confirmation） ──► 动作执行 ──► 后置等待 / OCR 轮询 ──► 写入运行轨迹
```

| 阶段 | 失败 / 阻塞时的行为 |
| --- | --- |
| 异常规则检查 | 命中阻塞型规则 → 运行进入 `blocked`，回传 `run.blocked`；非阻塞型仅记录 |
| 执行前校验 | 校验不通过 → 步骤失败，不执行动作 |
| 人工确认 | 等待操作员确认；拒绝则运行失败或取消 |
| 动作执行 | 自动化提供者报错 → 步骤失败 |
| 后置等待 / OCR 轮询 | OCR 超时 → 步骤失败 |

### 7.2 运行状态

| 状态 | 含义 |
| --- | --- |
| `running` | 正在执行 |
| `blocked` | 等待人工介入（异常弹窗、人工确认） |
| `success` | 全部步骤成功 |
| `failed` | 某步骤失败 |
| `cancelled` | 被操作员或平台取消 |

### 7.3 互斥

同一台仪器（`instrument_id`）在同一时刻最多只有一个运行；执行端须维护运行锁，第二个运行请求应被拒绝。

### 7.4 失败处理

- 默认不自动重试失败步骤；`retry_policy.max_attempts` 可声明重试次数，缺省 `1`（不重试）；
- 失败时保留已完成步骤的轨迹与截图；
- 失败须归因（见 8.3），便于后续修正锚点或工作流。

## 8. 运行轨迹（run_trace）

### 8.1 用途

定义一次运行过程中按时间顺序记录的步骤级事实。它是用户、平台和审计系统读取运行结果的**主来源**：平台不在工作流里声明结果，而是从轨迹中读取每步的 OCR 事实。

### 8.2 记录格式

JSON Lines：每行一条 JSON 记录，对应一个步骤的一次终态。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `timestamp` | string | 事件时间，ISO 8601 |
| `session_id` | string | 运行会话标识 |
| `workflow_id` | string | 工作流标识 |
| `template_id` / `template_version` | string | 关联模板（存在时） |
| `step_id` | string | 步骤标识 |
| `anchor_id` | string | 执行锚点 |
| `action` | object | `{type, value}`；递增输入的 `value` 为运行时解析后的真实值 |
| `wait_strategy` | object | `{type: fixed_wait, wait_seconds}` 或 `{type: ocr_poll, timeout_seconds, poll_interval_seconds}` |
| `expected_text` | string \| string[] \| null | 预期 OCR 文本 |
| `actual_text` | string \| null | 实际 OCR 文本 |
| `match_mode` | string | 匹配方式 |
| `matched` | boolean \| null | 是否命中；无 OCR 判定时为 `null` |
| `attempts` | int | OCR 轮询或执行尝试次数 |
| `elapsed_seconds` | number | 步骤实际耗时 |
| `screenshot_path` | string | 最新截图或裁剪图路径 |
| `status` | string | `success` / `timeout` / `failed` / `cancelled` |
| `error` | object \| null | `{type, message, detail}` |
| `provider_mode` | string | 自动化与 OCR 提供者模式（真实链路 / 演练 / 测试桩） |
| `experiment_id` | string | 关联实验 ID（存在时） |
| `revisions` | object | `{anchors, workflow, parser}` 内容哈希，把运行与产出它的配置版本绑定 |
| `failure_class` | string | 失败归因，见 8.3 |
| `mode` | string | `live` / `shadow_replay` / `shadow_dry_run`；缺省 `live` |

### 8.3 失败归因

| `failure_class` | 含义 |
| --- | --- |
| `ui_drift` | 界面布局与校准时不一致 |
| `anchor_misplacement` | 锚点位置标错 |
| `observation_misread` | OCR 识别错误 |
| `timing` | 等待时间不足或超时设置不合理 |
| `instrument_fault` | 仪器自身故障 |
| `permission_blocked` | 权限或人工确认被拒绝 |
| `parse_error` | 数据产物解析失败 |
| `unknown` | 无法归因 |

成功与主动取消的记录不填 `failure_class`。

### 8.4 示例

```jsonl
{"timestamp":"2026-12-07T09:30:12+08:00","session_id":"run_20261207_001","workflow_id":"wf_demospec_acquire","template_id":"tpl_demospec_acquire","template_version":"1.0.0","step_id":"start_acquisition","anchor_id":"start_button","action":{"type":"click","value":null},"wait_strategy":{"type":"fixed_wait","wait_seconds":2.0},"expected_text":null,"actual_text":null,"match_mode":"none","matched":null,"attempts":1,"elapsed_seconds":2.03,"screenshot_path":"runs/run_20261207_001/screenshots/start_acquisition.png","status":"success","error":null,"provider_mode":"real","revisions":{"anchors":"sha256:…","workflow":"sha256:…"}}
{"timestamp":"2026-12-07T09:30:15+08:00","session_id":"run_20261207_001","workflow_id":"wf_demospec_acquire","template_id":"tpl_demospec_acquire","template_version":"1.0.0","step_id":"confirm_running","anchor_id":"start_button","action":{"type":"ocr","value":null},"wait_strategy":{"type":"ocr_poll","timeout_seconds":10.0,"poll_interval_seconds":0.5},"expected_text":"Running","actual_text":"Status: Running","match_mode":"contains","matched":true,"attempts":3,"elapsed_seconds":1.51,"screenshot_path":"runs/run_20261207_001/screenshots/confirm_running.png","status":"success","error":null,"provider_mode":"real","revisions":{"anchors":"sha256:…","workflow":"sha256:…"}}
```

## 9. 版本与内容哈希

`anchors.yaml`、`workflow.yaml` 与 `instrument_capability.yaml` 使用内容哈希作为稳定的版本标识，格式 `sha256:<64 位十六进制>`。

**哈希对象是规范化后的语义内容，不是文件字节：**

| 变化 | 哈希是否改变 |
| --- | --- |
| 键顺序、缩进、注释、空行 | 否 |
| 显式 `null` 与字段缺省 | 否 |
| 字段值、步骤顺序、锚点几何 | 是 |
| 新增字段 | 是 |

**不参与哈希的字段：**

| 契约 | 排除键 | 原因 |
| --- | --- | --- |
| `anchors.yaml` | `validation` | 验证次数与时间属于证据，不属于配置 |
| `workflow.yaml` | `metadata.revision` | 自引用 |
| `instrument_capability.yaml` | `revision`、`evidence` | 自引用与证据 |

运行轨迹的 `revisions` 应写入上述内容哈希；证据包清单的 `revisions` 同理。

## 10. 数据产物与证据

### 10.1 数据产物

运行产出的文件（谱图、报告、日志）由执行端的采集器监听目录后上传到平台数据中心，入账为数据资产；采集与上传规则见 [SLS-OV-03](../overview/data-assets.md)。能力描述的 `data_products[]` 声明仪器会产出哪些格式的数据及其产出动作。

### 10.2 证据包

一次运行的全部证据应可打包为内容寻址目录，供平台与审计系统取证：

```text
<bundle_hash>/
├── manifest.json     # 清单：schema_version、bundle_hash、session_id、mode、revisions、trace、files[]
├── trace.jsonl       # 运行轨迹副本
├── screenshots/      # 步骤截图
├── ocr/              # 每次识别的原始结果
└── derived/          # 派生数据
```

- `bundle_hash` 由清单核心投影（不含 `created_at` 与统计字段）计算；
- 清单只允许规范的相对路径，禁止绝对路径、`..` 与反斜杠；
- 校验是严格的：清单外多出的文件、缺失文件、摘要不符均视为失败；
- 打包只复制，不修改工作区原始产物。

## 11. 接入自检清单

**锚点与能力**

- [ ] `profile_id` 与 `instrument_id` 符合四段式设备 ID 且相等
- [ ] 窗口签名能在目标工控机上唯一定位窗口
- [ ] 所有锚点同时保存像素与归一化坐标，并在真实窗口尺寸上校准
- [ ] 每个 `ocr` 步骤引用的锚点配置了 `observe_region`
- [ ] 能力描述 `lifecycle` 为 `active`，无 `R3` 动作
- [ ] `R2` 动作及其工作流步骤均声明 `requires_confirmation: true`

**工作流**

- [ ] 工作流通过标准化检查：锚点存在、动作在 `supported_actions` 内、步骤 ID 唯一
- [ ] 动作步骤不携带 `expected_text`；OCR 判定以独立 `ocr` 步骤表达
- [ ] 需要平台填写的输入使用 `{input}` 占位符，且步骤 ID 与平台运行请求的 `runtime_inputs` 键一致
- [ ] 递增输入的 `sequence_key` 与 `cycle` 设置正确，失败不消耗编号

**运行**

- [ ] 本地连续运行 3 次成功，运行轨迹每步一条、`revisions` 正确
- [ ] OCR 超时、界面不对、异常弹窗三种场景下运行按预期失败或阻塞，并正确归因
- [ ] 人工确认步骤在未确认时不执行动作
- [ ] 同一仪器并发运行的第二个请求被拒绝

**平台联动**

- [ ] 执行端已注册并按周期上报心跳，平台显示在线
- [ ] 模板发布到平台，运行时 `runtime_inputs` 正确替换
- [ ] 远程运行的接受、步骤、终态事件完整回传（见 SLS-PR-03）
- [ ] 运行期间产出的文件被采集并归档到数据中心，且绑定到运行记录

## 12. 附录：与标准化 API 接入的概念映射

| 概念 | SLS-PR-01（API 接入） | 本标准（非侵入式接入） |
| --- | --- | --- |
| 设备标识 | `device/info.device_id` | `anchors.yaml.profile_id` |
| 能力声明 | `capabilities[]` + `task_types[].params_schema` | `instrument_capability.yaml.actions[]` |
| 任务描述 | `POST /tasks` 的 `task_type` + `params` | `workflow.yaml` 的线性步骤 |
| 任务实例 | `task_id` | `session_id`（执行端）/ `run_id`（平台） |
| 状态查询 | `GET /tasks/{id}` | 运行事件回传 + `run_trace.jsonl` |
| 结构化结果 | `GET /tasks/{id}/results` | 轨迹中的步骤级 OCR 事实 |
| 结果文件 | `GET /tasks/{id}/files` + 下载 | 采集器上传的数据资产 |
| 能力不支持 | 返回 `41001` | 标准化检查拒绝 / 运行拒绝 |
| 人工介入 | `step_mode: manual` | `requires_confirmation` / 异常规则阻塞 |

## 13. 变更记录

| 版本 | 日期 | 变更内容 |
| --- | --- | --- |
| v1.0.0 | 2026-12-07 | 首次发布 |
