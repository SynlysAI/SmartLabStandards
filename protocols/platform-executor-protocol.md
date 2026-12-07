# 平台与执行端通讯协议（SLS-PR-03）

| 项目 | 说明 |
| --- | --- |
| 文档编号 | SLS-PR-03 |
| 文档版本 | v1.0.0 |
| 发布日期 | 2026-12-07 |
| 适用对象 | 执行端开发者、平台开发者 |
| 接口方向 | 执行端 → 平台（HTTP）；平台 → 执行端（消息队列） |
| 规范状态 | 正式发布 |
| 参考实现 | 平台侧 [SpecLabOS](https://github.com/SynlysAI/SpecLabOS)、执行端侧 [SmartAccess](https://github.com/SynlysAI/SmartAccess) |
| 关联标准 | SLS-OV-02、SLS-OV-04、SLS-PR-02、SLS-TL-01 |

---

## 1. 概述

### 1.1 目标

非侵入式执行端部署在实验室工控机上，通常位于内网甚至隔离网络中。本协议规定平台与执行端之间如何互相发现、如何同步模板、如何下发任务、如何回传运行事件，使执行端**只需能主动访问平台**即可完成全部通讯。

### 1.2 通讯通道

| 方向 | 通道 | 用途 | 发起方 |
| --- | --- | --- | --- |
| 执行端 → 平台 | HTTP/HTTPS（请求/响应） | 注册、心跳、设备档案同步、模板发布 / 拉取 / 删除、运行事件回传、数据绑定 | 执行端 |
| 平台 → 执行端 | AMQP（RabbitMQ，topic exchange） | 远程运行任务下发 | 平台 |

执行端不开放任何入站端口。

### 1.3 角色标识

| 标识 | 含义 |
| --- | --- |
| `smartaccess_node_id` | 执行端节点（工控机）ID，决定哪个执行端消费任务 |
| `target_device_id` | 任务控制的目标设备或软件 |
| `source_device_id` | 模板的归属执行端；模板按执行端隔离 |
| `device_id` | 目标设备 ID（四段式） |

命名规则见 [SLS-OV-02](../overview/naming-conventions.md)。

## 2. 通用约定

| 项目 | 约定 |
| --- | --- |
| 基础路径 | `/api/smartaccess` |
| 数据格式 | `application/json; charset=utf-8`（设备图片上传为 `multipart/form-data`） |
| 认证 | `Authorization: Bearer <token>`；接受 SmartAccess 专属令牌或平台统一 API 令牌（推荐后者，执行端只维护一个静态令牌）；用户令牌也可用于查询与发起运行 |
| 时间格式 | ISO 8601 带时区 |
| 字段命名 | `snake_case` |
| 错误响应 | HTTP 4xx/5xx，响应体 `{"detail": "人类可读的中文描述"}` |
| 请求超时 | 建议执行端对平台请求设置 20–30 秒超时；内网请求应绕过系统代理 |

## 3. 执行端生命周期

```mermaid
sequenceDiagram
    participant E as 执行端
    participant P as 平台
    E->>P: POST /nodes/register（node_id + 机器指纹）
    P-->>E: 200 注册结果 / 409 冲突
    loop 每 30 秒
        E->>P: POST /nodes/heartbeat
        P-->>E: 节点状态
    end
    E->>P: POST /devices/sync（仪器档案）
    E->>P: POST /device-images（设备图片）
    E->>P: POST /templates/publish（工作流模板）
```

### 3.1 节点注册 `POST /nodes/register`

执行端首次启动时注册身份。平台按机器指纹校验同一 `node_id` 只对应一台电脑。

**请求体：**

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `node_id` | string | 是 | 执行端 ID |
| `machine_fingerprint` | string | 是 | 机器指纹（由主机名、系统信息、硬件标识经 SHA-256 得到的稳定值） |
| `device_info` | object | 否 | 执行端元信息，推荐字段：`hostname`、`username`、`platform`、`app_version`、`automation_provider`、`vision_provider` |

**响应：**

| 字段 | 说明 |
| --- | --- |
| `ok` | 是否成功 |
| `conflict` | 是否冲突 |
| `node_id` | 节点 ID |
| `status` | 节点状态 |
| `existing_machine_fingerprint` / `existing_device_info` | 冲突时返回已注册的指纹与信息 |

同一 `node_id` 被不同机器指纹注册时返回 **HTTP 409**。换电脑须先由管理员注销旧节点。

### 3.2 心跳 `POST /nodes/heartbeat`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `node_id` | string | 是 | 执行端 ID |
| `device_info` | object | 否 | 元信息（同注册） |
| `heartbeat_interval_seconds` | int | 否 | 上报周期，默认 `30` |

- 执行端必须周期上报，建议间隔 30 秒，最小 5 秒；
- 平台超过离线阈值（默认 60 秒，可配置）未收到心跳即判定离线；
- 响应：`{"status": "ok", "node_id": "…", "node_status": "online"}`。

### 3.3 节点列表 `GET /nodes`

返回 `{items: [...]}`，每项含 `node_id`、`status`（`online` / `offline`）、`last_heartbeat_at`、`first_seen_at`、`seconds_since_heartbeat`、`heartbeat_interval_seconds`、`machine_fingerprint`、`device_info`。

### 3.4 仪器档案同步 `POST /devices/sync`

把执行端控制的仪器登记到平台设备台账。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `device_id` | string | 是 | 仪器 ID（四段式） |
| `node_id` | string | 是 | 所属执行端 ID |
| `name` | string | 否 | 显示名 |
| `window_title` | string | 否 | 上位机窗口标题 |
| `published_by` | string | 否 | 发布人 |

同一台执行端可以同步多台设备；设备的在线状态跟随执行端心跳。

### 3.5 设备图片上传 `POST /device-images`

- 请求类型 `multipart/form-data`：`file`（图片文件）+ `source_device_id`（执行端 ID）；
- 响应：`{source_device_id, image_url, updated_at, sha256}`；
- 图片用于平台设备监控页的展示。

## 4. 模板管理

执行端把固化的工作流发布为模板，平台保存版本并在发起运行时引用。

### 4.1 发布模板 `POST /templates/publish`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | string | 是 | 模板 ID |
| `template_version` | string | 是 | 语义化版本 |
| `workflow_id` | string | 否 | 工作流 ID，缺省取 `workflow.metadata.workflow_id` |
| `name` | string | 否 | 显示名 |
| `description` | string | 否 | 说明 |
| `anchor_profile` | string | 否 | 锚点集 ID（等于设备 ID） |
| `source_device_id` | string | 否 | 归属执行端 ID；**同名模板按此字段隔离** |
| `published_by` | string | 否 | 发布人 |
| `workflow` | object | 是 | 工作流契约全文（SLS-PR-02 第 5 章），`metadata.template_id` / `template_version` 应与外层一致 |

响应为模板详情对象（同 4.3）。普通用户首次为某台设备发布时，平台自动授予其该设备的控制权限（见 SLS-OV-04）。

### 4.2 模板列表 `GET /templates`

| 查询参数 | 说明 |
| --- | --- |
| `keyword` | 模糊匹配 |
| `device_id` | 按设备过滤 |
| `source_device_id` | 按执行端过滤 |
| `status` | 按状态过滤 |

响应 `{items: [...]}`，每项含 `template_id`、`template_version`、`workflow_id`、`name`、`anchor_profile`、`source_device_id`、`status`（缺省 `published`）、`step_count`、`published_by`、`published_at`、`updated_at`。

### 4.3 模板详情 `GET /templates/{template_id}/versions/{template_version}`

可选查询参数 `source_device_id` 以精确定位同名模板。响应在列表项基础上增加 `description` 与 `workflow` 全文。不存在时返回 404。

### 4.4 删除模板 `DELETE /templates/{template_id}/versions/{template_version}`

可选查询参数 `source_device_id`。成功返回 `{"detail": "模板已删除"}`。删除模板版本需要对应设备的控制权限。

## 5. 远程运行

### 5.1 创建运行 `POST /runs`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `template_id` | string | 是 | 模板 ID |
| `template_version` | string | 是 | 模板版本 |
| `smartaccess_node_id` | string | 是 | 执行任务的执行端 ID |
| `target_device_id` | string | 是 | 目标设备 ID |
| `runtime_inputs` | map[string]string | 否 | 运行时输入，**以步骤 ID 为键**，用于替换工作流中的 `{input}` 占位符 |
| `requested_by` | string | 否 | 发起人，缺省 `system` |

- 平台先解析占位符：`{input}` 替换为对应步骤的输入值，`{date}` 替换为本次运行的时间标识；
- 存在未提供值的 `{input}` 时返回 **HTTP 400**，不创建运行；
- 用户令牌发起时须对 `target_device_id` 对应的设备拥有控制权限；
- 响应：`{run_id, status: "queued"}`。

### 5.2 运行列表与详情

| 接口 | 说明 |
| --- | --- |
| `GET /runs?keyword=&status=` | 运行列表；每项含 `run_id`、`workflow_name`、`device_key`、`smartaccess_node_id`、`target_device_id`、`status`、`current_step_index`、`total_steps`、`started_at`、`source` |
| `GET /runs/{run_id}` | 运行详情，含事件流、步骤状态与已绑定的数据文件 |

### 5.3 运行状态

| 状态 | 含义 | 是否终态 |
| --- | --- | --- |
| `queued` | 平台已创建并投递，等待执行端接受 | 否 |
| `accepted` | 执行端已接受 | 否 |
| `running` | 正在执行 | 否 |
| `blocked` | 等待人工介入 | 否 |
| `rejected` | 执行端拒绝（节点不匹配、工作流非法、仪器占用等） | 是 |
| `success` | 正常完成 | 是 |
| `failed` | 执行失败或平台判定超时 | 是 |
| `cancelled` | 被取消 | 是 |

平台后台定期扫描超时运行：`queued` 超过阈值（默认 1800 秒）无消费、`running` 单步超过阈值无事件更新，均判定失败。

### 5.4 数据绑定

| 接口 | 说明 |
| --- | --- |
| `POST /runs/{run_id}/data-bindings` | 人工确认把数据文件绑定到运行，请求体 `{"file_id": "…"}` |
| `DELETE /runs/{run_id}/data-bindings/{file_id}` | 解除绑定 |

上传元数据携带 `device_run_id` 时平台自动绑定，详见 [SLS-OV-03 第 4.3 节](../overview/data-assets.md)。

## 6. 任务下发（消息队列）

### 6.1 拓扑

| 项 | 值 |
| --- | --- |
| Exchange | `smartaccess.commands`（topic，durable） |
| Routing key | `device.{smartaccess_node_id}.run.requested` |
| Queue | `smartaccess.device.{smartaccess_node_id}.commands`（durable） |
| 消息属性 | `content_type=application/json`，`delivery_mode=2`（持久化） |

每个执行端拥有自己的队列，平台按 routing key 精确投递。执行端应以 `prefetch_count=1` 消费，保证同一时刻只处理一个任务。

### 6.2 消息体 `run.requested`

```json
{
  "message_id": "msg_run-20261207-0001",
  "type": "run.requested",
  "run_id": "run-20261207-0001",
  "template_id": "tpl_demospec_acquire",
  "template_version": "1.0.0",
  "device_id": "lab01-pc-01",
  "smartaccess_node_id": "lab01-pc-01",
  "target_device_id": "通用-演示实验室-示例光谱仪-01",
  "workflow": {
    "metadata": {
      "workflow_id": "wf_demospec_acquire",
      "anchor_profile": "通用-演示实验室-示例光谱仪-01",
      "author": "speclabos",
      "lifecycle_state": "remote",
      "template_id": "tpl_demospec_acquire",
      "template_version": "1.0.0"
    },
    "steps": [ { "id": "input_sample_name", "action": "type", "value": "样品A-03", "…" : "…" } ]
  },
  "requested_by": "zhangsan",
  "requested_at": "2026-12-07T09:30:00+08:00"
}
```

| 字段 | 说明 |
| --- | --- |
| `message_id` | 消息标识，建议 `msg_{run_id}` |
| `type` | 固定 `run.requested` |
| `run_id` | 平台运行 ID，执行端在事件回传中原样使用 |
| `template_id` / `template_version` | 引用的模板 |
| `device_id` | 兼容字段，等于 `smartaccess_node_id` |
| `smartaccess_node_id` | 目标执行端 |
| `target_device_id` | 目标设备 |
| `workflow` | **已解析占位符的工作流快照**（SLS-PR-02 第 5 章）；`lifecycle_state` 为 `remote`，`author` 缺省为 `speclabos` |
| `requested_by` / `requested_at` | 发起人与时间 |

### 6.3 消费约定

| 情形 | 处理 |
| --- | --- |
| 消息不是合法 JSON | 丢弃（`nack`，不重入队），记录日志 |
| `smartaccess_node_id` 与自身不符 | 回传 `run.rejected` 后 `ack` |
| `workflow` 未通过契约校验 | 回传 `run.rejected`（含错误信息）后 `ack` |
| 本地启动失败（仪器占用、窗口未找到等） | 回传 `run.rejected` 后 `ack` |
| 启动成功 | 回传 `run.accepted` 后 `ack` |
| 处理过程中发生未预期异常 | `nack`，不重入队，避免毒消息阻塞队列 |

执行端**不得**依赖消息重投来恢复运行；可靠性由事件回传与平台的超时扫描共同保证。

## 7. 事件回传 `POST /runs/{run_id}/events`

### 7.1 请求体

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `event_id` | string | 是 | 事件唯一标识，平台按其去重 |
| `event_type` | string | 是 | 见 7.2 |
| `status` | string | 否 | 事件对应的运行状态 |
| `step_id` | string | 否 | 关联步骤 |
| `step_index` | int | 否 | 步骤序号（从 0 开始） |
| `payload` | object | 否 | 事件详情 |

### 7.2 事件类型

| `event_type` | `status` | 触发时机 | `payload` 要点 |
| --- | --- | --- | --- |
| `run.accepted` | `accepted` | 执行端接受任务并启动本地运行 | `local_session_id`、`workflow_id` |
| `run.rejected` | `rejected` | 执行端拒绝任务 | `error`、`error_type`、`workflow_id` |
| `run.started` | `running` | 运行开始 | — |
| `step.started` | `running` | 步骤开始执行 | `step_id`、`step_index` |
| `step.updated` | `running` | 步骤观测更新（OCR 读取） | `expected_text`、`actual_text`、`matched`、`confidence` |
| `step.completed` | `success` | 步骤成功 | `step_id`、`step_index`、`elapsed_seconds` |
| `run.blocked` | `blocked` | 等待人工确认或异常弹窗 | `detail` |
| `run.recovered` | `running` | 人工介入后恢复 | — |
| `run.completed` | `success` | 全部步骤成功 | 轨迹摘要 |
| `run.failed` | `failed` | 运行失败 | `error` |
| `run.cancelled` | `cancelled` | 运行被取消 | — |

规则：

- `payload` 通用字段：`step_id`、`step_index`、`detail`、`error`、`trace`（本地运行事件的原始载荷）；
- 终态事件为 `run.completed` / `run.failed` / `run.cancelled`；
- 事件**不保证顺序**，平台以主动查询为准；执行端应为每个事件生成唯一 `event_id`；
- 事件上传失败不得阻断本地运行，执行端应记录并择机补传。

### 7.3 时序

```mermaid
sequenceDiagram
    participant U as 平台用户
    participant P as 平台
    participant Q as 消息队列
    participant E as 执行端

    U->>P: POST /runs（template + runtime_inputs）
    P->>P: 解析 {input}/{date} 占位符，创建运行
    P->>Q: publish run.requested
    Q->>E: deliver（prefetch=1）
    E->>P: POST /runs/{id}/events run.accepted
    E->>P: run.started
    loop 每个步骤
        E->>P: step.started / step.updated / step.completed
    end
    E->>P: run.completed
    E->>P: 采集器上传数据文件（含 device_run_id）
    P->>P: 自动绑定数据文件到运行
    E->>Q: ack
```

## 8. 错误处理与重试

| 情形 | 建议 |
| --- | --- |
| 平台 HTTP 接口返回 5xx 或网络不可达 | 执行端指数退避重试（建议最多 3 次，间隔 5 秒起）；模板发布失败时保留本地副本，标记待补传 |
| 事件回传失败 | 本地缓存，运行结束后批量补传 |
| 消息队列不可达 | 执行端持续重连；平台侧消息持久化，恢复后继续投递 |
| 执行端离线期间被投递任务 | 平台在 `queued` 超时后判定失败；执行端恢复后若仍收到过期消息，应回传 `run.rejected` 并说明原因 |
| 占位符缺失 | 平台拒绝创建运行（400），不下发消息 |

## 9. 自检清单

**身份与在线**

- [ ] 注册成功；换电脑后注册返回 409
- [ ] 心跳周期 ≤ 30 秒；停止执行端 60 秒内平台显示离线
- [ ] 仪器档案与设备图片已同步，设备监控页可见

**模板**

- [ ] 模板发布的 `workflow` 通过 SLS-PR-02 标准化检查
- [ ] 同名模板在不同执行端下互不干扰
- [ ] 列表、详情、删除接口工作正常

**运行**

- [ ] 含 `{input}` 的模板在缺少输入时创建运行返回 400
- [ ] 运行创建后执行端在 1 个心跳周期内接受并回传 `run.accepted`
- [ ] 步骤事件与终态事件完整回传，平台运行详情与本地一致
- [ ] 节点不匹配、工作流非法、仪器占用三种场景回传 `run.rejected`
- [ ] 消息处理异常不导致队列阻塞（无消息无限重入）
- [ ] 运行产出的数据文件自动绑定到运行记录

## 10. 变更记录

| 版本 | 日期 | 变更内容 |
| --- | --- | --- |
| v1.0.0 | 2026-12-07 | 首次发布 |
