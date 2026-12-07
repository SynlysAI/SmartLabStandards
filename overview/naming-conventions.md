# 设备标识与命名规范（SLS-OV-02）

| 项目 | 说明 |
| --- | --- |
| 文档编号 | SLS-OV-02 |
| 文档版本 | v1.0.0 |
| 发布日期 | 2026-12-07 |
| 适用对象 | 集成商、平台开发者、执行端开发者、设备厂商 |
| 规范状态 | 正式发布 |
| 关联标准 | SLS-OV-01、SLS-PR-01、SLS-PR-02、SLS-PR-03、SLS-TL-01 |

---

## 1. 目的

标识一旦被设备、工作流、任务记录和数据资产引用，再改动代价很高。本文档统一各类标识的格式、字符集与分配责任，保证同一标识在平台、执行端与设备侧三处含义一致。

本文档中的"必须"表示不符合即拒绝接入或拒绝发布；"应该"表示推荐做法，允许在说明理由后偏离。

## 2. 标识体系总览

| 标识 | 含义 | 分配方 | 引用方 | 格式要求 |
| --- | --- | --- | --- | --- |
| `device_id` | 设备（仪器或目标软件）的唯一标识 | 实验室管理员 | 平台设备台账、锚点集、能力描述、采集器、数据资产 | 四段式（第 3 章） |
| `smartaccess_node_id` | 执行端节点的唯一标识 | 实验室管理员 | 心跳、注册、任务路由、模板隔离 | 小写 ASCII 短语（第 4 章） |
| `target_device_id` | 执行端本次任务控制的目标设备 | 平台（取自模板） | 运行记录、事件 | 等于某个 `device_id` 或软件标识 |
| `device_key` | 平台内部设备权限键 | 平台自动生成 | 权限表、工作流步骤 | API 设备等于 `device_id`；非侵入式为 `smartaccess:{device_id}` |
| `capability_key` | 设备能力的稳定键 | 平台开发者 / 厂商 | 工作流步骤 `action_key` | `{vendor}.{action}`，`snake_case` |
| `task_type` | API 接入设备支持的任务类型 | 设备厂商 | 下发任务 `task_type` | `snake_case` 英文 |
| `method_id` | 设备端方法模板 ID | 设备厂商 | 下发任务 `method_id` | 设备内唯一 |
| `template_id` / `template_version` | 工作流模板标识与版本 | 接入工程师 | 模板发布、运行创建 | 稳定 ID + 语义化版本 |
| `workflow_id` | 工作流（草稿或模板）的标识 | 接入工程师 | 工作流元数据、运行轨迹 | `snake_case` |
| `profile_id` | 锚点集标识 | 接入工程师 | 工作流 `anchor_profile` | 必须等于 `device_id` |
| `anchor_id` / `step_id` / `action.id` | 锚点、步骤、能力动作的标识 | 接入工程师 | 工作流、能力描述、运行轨迹 | `snake_case`，文件内唯一 |
| `run_id` / `task_id` | 平台运行 ID / 设备侧任务 ID | 平台 / 设备 | 事件、结果、数据绑定 | 平台生成；设备侧全局唯一且创建后不变 |
| `client_task_id` | 平台下发任务时的幂等键 | 平台 | 设备侧任务对象 | 全局唯一字符串 |
| `event_id` / `message_id` | 事件与消息的标识 | 产生方 | 去重、审计 | 全局唯一 |
| `collector_id` | 采集器标识 | 接入工程师 | 上传元数据 | `{device_id}_collector`（推荐） |
| `asset_id` / `file_id` | 数据资产与文件标识 | 平台生成 | 数据中心接口 | 确定性 UUID（见 SLS-OV-03） |

## 3. 设备 ID

### 3.1 四段式规则

设备 ID 必须使用 **`体系-实验室-产品型号-设备编号`** 四段格式，段间用 ASCII 连字符 `-` 分隔：

```text
储能-01实验室-电池测试柜-01
通用-演示实验室-示例光谱仪-01
```

| 段 | 含义 | 取值要求 |
| --- | --- | --- |
| 第 1 段 体系 | 设备所属的技术体系或产品线 | 中文或 ASCII，不含 `-` |
| 第 2 段 实验室 | 设备所在实验室 | 中文、字母或数字，不含 `-` |
| 第 3 段 产品型号 | 设备或上位机软件的型号名 | 中文、字母、数字，不含 `-` |
| 第 4 段 设备编号 | 同型号设备在实验室内的序号 | 两位起 ASCII 数字，`01`、`02`… |

### 3.2 字符约束

- 段内禁止 Windows 路径非法字符 `/\:*?"<>|`，禁止首尾空白；
- 段内不得出现分隔符 `-`（型号名中的连字符应去掉或改用其它字符，如 `DemoSpec2000`）；
- 设备 ID 在全部平台与执行端中必须唯一；
- ID 一旦创建并发布模板后不应更改；设备搬迁或更换型号时申请新 ID。

### 3.3 与 API 接入设备的关系

SLS-PR-01 要求 `device_id` 由厂商分配、全局唯一、建议含型号与序号。为保证平台内标识一致，**厂商侧 `device_id` 应同样采用四段式**；若厂商已有固定编码无法更改，平台应在设备台账中维护"厂商编码 ↔ 四段式设备 ID"的映射，并以后者作为权限、数据资产与模板的归属键。

## 4. 执行端 ID

执行端 ID 表示**安装并运行执行端软件的那台电脑**，而不是它控制的仪器或软件。

| 规则 | 说明 |
| --- | --- |
| 格式 | 推荐 `{实验室}-{工位}-{序号}`，全小写 ASCII，如 `lab01-pc-01` |
| 唯一性 | 全平台唯一；同一 ID 只允许一台电脑注册（平台按机器指纹校验，冲突返回 409） |
| 禁止事项 | 不得使用目标软件名、VPN 名、聊天工具名等与工控机无关的值 |
| 与设备的关系 | 一台执行端可以控制多台目标设备；一台目标设备只应由一台执行端控制 |

`target_device_id` 表示任务实际控制的仪器或软件，取值等于某个 `device_id`。平台运行列表中"执行端"列展示 `smartaccess_node_id`，"目标设备"列展示 `target_device_id`。

## 5. 能力键（`capability_key`）

格式固定为 `{vendor}.{action}`：

- `vendor`：厂商或接入方的小写标识，如 `example`；
- `action`：动作名，`snake_case`。

API 接入标准动作对应的能力键：

| 标准动作 | 能力键 |
| --- | --- |
| `POST /tasks` | `{vendor}.task_create` |
| `POST /tasks/{id}/start` | `{vendor}.task_start` |
| `POST /tasks/{id}/pause` | `{vendor}.task_pause` |
| `POST /tasks/{id}/resume` | `{vendor}.task_resume` |
| `POST /tasks/{id}/stop` | `{vendor}.task_stop` |
| `GET /tasks/{id}` | `{vendor}.task_status` |
| `GET /tasks/{id}/results` | `{vendor}.task_results` |
| `GET /tasks/{id}/files` | `{vendor}.task_files` |
| `GET /device/status` | `{vendor}.device_status` |

非侵入式接入的能力动作（`instrument_capability.yaml` 的 `actions[].id`）使用不带厂商前缀的 `snake_case`，如 `start_acquisition`、`set_sample_name`；由接入模板 README 记录其与平台 `capability_key` 的对应关系。

## 6. 任务类型与方法 ID

| 标识 | 规则 | 示例 |
| --- | --- | --- |
| `task_type` | `snake_case` 英文，表达实验类型，在 `device/info` 的 `task_types` 中声明后保持稳定 | `carbon_nmr`、`gpc_elution`、`cycle_test` |
| `method_id` | 设备内唯一，厂商自定义 | `method_gpc_std` |

`task_type` 只增不删；若参数结构发生破坏性变化，应新增 `task_type` 而非修改原有定义。

## 7. 模板与工作流标识

| 标识 | 规则 |
| --- | --- |
| `template_id` | `snake_case`，模板发布后不变；建议 `{设备简称}_{流程名}`，如 `tpl_demospec_acquire` |
| `template_version` | 语义化版本 `主.次.补丁`：步骤增删或参数语义变化升主版本；新增可选步骤或观测升次版本；修正文案或等待时间升补丁号 |
| `workflow_id` | 草稿与模板共用，`wf_` 前缀，如 `wf_demospec_acquire` |
| `revision` | `anchors.yaml` / `workflow.yaml` 的内容哈希 `sha256:<64 位十六进制>`，由工具计算，不手工填写 |

同一 `template_id` 在不同执行端（`source_device_id`）下允许各自存在版本序列，平台按执行端隔离同名模板。

## 8. 运行、任务与事件标识

| 标识 | 产生方 | 规则 |
| --- | --- | --- |
| `run_id` | 平台 | 平台运行记录主键，全局唯一 |
| `task_id` | 设备侧 API 服务 | 设备生成、全局唯一、创建后不变，建议 `T-{日期}-{序号}` |
| `client_task_id` | 平台 | 下发任务的幂等键，建议关联 `run_id` |
| `event_id` | 事件产生方（执行端或设备） | 全局唯一，接收方按其去重 |
| `message_id` | 平台 | 消息队列消息标识，建议 `msg_{run_id}` |
| `session_id` | 执行端 | 一次本地运行的会话标识，写入运行轨迹 |

## 9. 文件与路径

- 相对路径 `relative_path` 统一使用正斜杠 `/`，不得包含 `..`、盘符或前导 `/`；
- 文件名保留原始扩展名；格式字段 `format` 使用小写扩展名；
- 内容校验和格式为 `sha256:{十六进制}`；
- 文件在任务终态后的保留时长遵循 SLS-PR-01 的要求（不少于 72 小时，推荐 7 天）。

## 10. 字符集与大小写

| 对象 | 字符集 | 大小写 |
| --- | --- | --- |
| 设备 ID、显示名、步骤说明 | UTF-8，允许中文 | — |
| 能力键、任务类型、锚点 ID、步骤 ID、模板 ID、执行端 ID | ASCII 字母、数字、下划线、连字符、点 | 按 本章示例；枚举值除外 |
| 枚举值（任务状态、设备状态、匹配模式等） | ASCII | 大写英文（如 `RUNNING`）或协议规定的小写值（如 `contains`） |
| JSON 字段名 | ASCII | `snake_case` |

## 11. 自检清单

- [ ] 设备 ID 符合四段式，段内无 `-` 与路径非法字符
- [ ] 执行端 ID 与目标软件名无关，且仅在一台电脑上配置
- [ ] 能力键符合 `{vendor}.{action}`，并与 `device/info` 的 `capabilities` 一致
- [ ] `task_type` 已在 `device/info` 声明且未被复用为其它含义
- [ ] 模板 ID 稳定、版本号符合语义化规则
- [ ] 运行轨迹与上传元数据中记录的 `revisions` / `device_id` 与当前配置一致

## 12. 变更记录

| 版本 | 日期 | 变更内容 |
| --- | --- | --- |
| v1.0.0 | 2026-12-07 | 首次发布 |
