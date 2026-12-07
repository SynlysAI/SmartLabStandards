# 数据回传与数据资产规范（SLS-OV-03）

| 项目 | 说明 |
| --- | --- |
| 文档编号 | SLS-OV-03 |
| 文档版本 | v1.0.0 |
| 发布日期 | 2026-12-07 |
| 适用对象 | 集成商、平台开发者、执行端开发者 |
| 规范状态 | 正式发布 |
| 关联标准 | SLS-OV-02、SLS-PR-01、SLS-PR-02、SLS-PR-03 |

---

## 1. 目的与范围

设备实验完成后产出的谱图、报告、日志、记录表是最终的数据资产。本文档规定这些文件如何从设备侧**可靠地**进入平台数据中心，以及平台如何对它们分类、存储、标识、关联到运行记录。

本文档覆盖两条回传路径：

| 路径 | 适用 | 产出 |
| --- | --- | --- |
| **任务结果接口** | 标准化 API 接入的设备 | 结构化结果（`results`）与结果文件（`files` + 下载），由 SLS-PR-01 第 4.6、4.7 节规定 |
| **文件采集回传** | 所有设备，尤其是不提供结果接口的非侵入式接入设备 | 设备侧文件经采集器上传到平台数据中心，入账为数据资产 |

两条路径可以并存：API 接入设备通过结果接口返回结构化指标，同时用采集器把原始数据目录完整归档。

## 2. 数据分类

数据类型（`data_type`）为固定分类，采集器监听器必须为每个监听目录指定一种：

| `data_type` | 中文名 | 含义 | 典型文件 |
| --- | --- | --- | --- |
| `device_log` | 日志类 | 设备运行日志、错误日志、通讯记录 | `.log`、`.txt` |
| `sample_record` | 样品类 | 样品登记、前处理记录、链条记录 | `.xlsx`、`.csv`、`.json` |
| `report` | 报告类 | 仪器生成的分析报告、图谱报告 | `.pdf`、`.docx` |
| `result_data` | 数据结果类 | 原始谱图、峰表、测量数据 | `.jdx`、`.spc`、`.csv`、`.d` 目录 |
| `other` | 其它 | 无法归入以上四类的文件 | — |

历史配置中的 `raw_file` 取值视为 `other`。

## 3. 采集器模型

### 3.1 组成

采集器（Collector）部署在能访问设备数据目录的电脑上（通常与执行端同机），由四部分组成：

```text
监听目录 ──► 监听器（Watcher） ──► 本地可靠队列（SQLite） ──► 上传器 ──► 平台 /api/data/ingest/files
```

| 部分 | 职责 |
| --- | --- |
| 采集器身份 | `collector_id`、`device_id`、`site`，决定上传文件的归属 |
| 监听器 | 监视一个目录，按文件模式筛选，给文件打上 `data_type` |
| 本地队列 | 文件进入队列后持久化，网络中断或平台不可用时保留，恢复后续传 |
| 上传器 | 按重试策略上传，记录每个文件的上传状态 |

### 3.2 采集配置

采集配置使用 YAML，与 SmartDataHub 的 `collector.config.yaml` 兼容：

```yaml
collector:
  collector_id: 储能-01实验室-电池测试柜-01_collector
  device_id: 储能-01实验室-电池测试柜-01
  site: 储能-01实验室-电池测试柜-01

server:
  base_url: http://speclabos.lab.local
  api_token: "<平台统一 API Token>"
  timeout_seconds: 30

queue:
  sqlite_path: ./collector_queue.db
  retry_interval_seconds: 30
  max_retry_count: 3

watchers:
  - name: 结果目录
    type: directory          # file：按文件模式上传；directory：按顶层结果目录逐文件上传
    path: D:/DemoSpec/Data
    patterns: ["*"]
    recursive: true
    data_type: result_data
    settle_seconds: 5        # 文件大小在此时长内不再变化才视为稳定
    watch_updates: false     # 是否监听修改事件
    site: 储能-01实验室-电池测试柜-01
  - name: 运行日志
    type: file
    path: D:/DemoSpec/Logs
    patterns: ["*.log"]
    recursive: false
    data_type: device_log
    settle_seconds: 5
    site: 储能-01实验室-电池测试柜-01
```

| 字段 | 必填 | 默认 | 说明 |
| --- | --- | --- | --- |
| `collector.collector_id` | 是 | — | 采集器唯一标识，推荐 `{device_id}_collector` |
| `collector.device_id` | 是 | — | 文件归属的设备 ID（四段式，见 SLS-OV-02） |
| `collector.site` | 否 | `""` | 采集站点 |
| `server.base_url` | 是 | — | 平台地址，`http://` 或 `https://` 开头 |
| `server.api_token` | 是 | — | 平台统一 API Token（见 SLS-OV-04） |
| `server.timeout_seconds` | 否 | `30` | 单次上传超时 |
| `queue.sqlite_path` | 否 | `./collector_queue.db` | 本地队列数据库路径 |
| `queue.retry_interval_seconds` | 否 | `30` | 失败重试间隔 |
| `queue.max_retry_count` | 否 | `3` | 最大自动重试次数，超过后进入"失败待重试"，可人工重试 |
| `watchers[].name` | 是 | — | 监听器名称，配置内唯一 |
| `watchers[].type` | 是 | — | `file` 或 `directory` |
| `watchers[].path` | 是 | — | 监听目录 |
| `watchers[].patterns` | 否 | `["*"]` | 文件匹配模式列表，至少一个 |
| `watchers[].recursive` | 否 | `true` | 是否递归子目录 |
| `watchers[].data_type` | 是 | — | 五种固定分类之一 |
| `watchers[].settle_seconds` | 否 | `5` | 文件稳定等待秒数，≥ 0 |
| `watchers[].watch_updates` | 否 | `false` | 是否监听修改事件 |
| `watchers[].update_debounce_seconds` | 否 | `null` | 修改事件防抖秒数 |
| `watchers[].site` | 是 | — | 监听器所属站点 / 设备 |

### 3.3 采集器实现要求

- **稳定判定**：文件创建或移动后，须等待 `settle_seconds` 内大小不再变化才入队，避免上传仪器仍在写入的半成品文件。
- **持久化队列**：入队即落盘；进程重启后队列不丢失。
- **顺序与幂等**：同一文件重复扫描不得产生重复资产（平台按内容哈希与路径生成确定性 ID，见第 5 章）。
- **失败隔离**：单个文件上传失败不得阻塞队列中的其它文件。
- **状态可见**：须能查看待上传、已上传、失败待重试、终止失败四类数量，并支持人工重试。
- **运行上下文**：远程任务运行期间采集的文件，应携带平台的运行 ID（`device_run_id`），以便平台自动绑定到运行记录。

## 4. 上传接口

### 4.1 文件上传 `POST /api/data/ingest/files`

- 请求类型：`multipart/form-data`
- 认证：`Authorization: Bearer <token>`，接受平台统一 API Token、数据中心专用 Token 或用户 Token

| 表单字段 | 类型 | 说明 |
| --- | --- | --- |
| `file` | 二进制 | 文件内容 |
| `metadata` | string（JSON） | 文件元数据，结构见下表 |

**metadata 字段：**

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `collector_id` | 是 | 采集器 ID |
| `device_id` | 是 | 设备 ID |
| `data_type` | 是 | 五种固定分类之一 |
| `asset_kind` | 否 | `file`（默认，单文件资产）或 `directory`（结果目录中的一个文件） |
| `asset_group_id` | 是 | 资产组 ID：结果目录名或单文件名，如 `sample_005` |
| `root_name` | 是 | 结果目录名；单文件资产时为文件名 |
| `relative_path` | 是 | 文件在结果目录内的相对路径，使用 `/`；单文件资产时为文件名 |
| `file_hash` | 是 | 文件内容 SHA-256 十六进制 |
| `filename` | 否 | 文件名，缺省取上传文件名 |
| `content_type` | 否 | MIME 类型，缺省取上传文件类型 |
| `file_size` | 否 | 字节数 |
| `created_at` | 否 | 文件创建时间，ISO 8601；缺省取平台接收时间 |
| `watcher_name` / `watcher_type` | 否 | 来源监听器 |
| `source_type` | 否 | 来源类型，采集器上传固定为 `collector` |
| `device_run_id` | 否 | 平台运行 ID；存在时平台自动把文件绑定到该运行 |
| `operator` | 否 | 采集时的操作人，平台记录为数据资产操作人 |
| `metadata` | 否 | 采集器附加信息 |

**响应：**

```json
{
  "asset_id": "…",
  "file_id": "…",
  "storage_bucket": "speclabos",
  "storage_key": "data-assets/…",
  "storage_uri": "minio://speclabos/data-assets/…",
  "upload_status": "uploaded"
}
```

任一必填元数据缺失返回 HTTP 400；`metadata` 不是合法 JSON 对象返回 400。

### 4.2 查询、下载与删除

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/data/overview` | GET | 数据资产概览统计 |
| `/api/data/assets` | GET | 资产列表，支持设备、类型、时间等过滤 |
| `/api/data/assets/{asset_id}/files` | GET | 资产下文件列表 |
| `/api/data/files/{file_id}/download` | GET | 下载单个文件 |
| `/api/data/assets/{asset_id}/download` | GET | 下载整个资产；仅一个文件时返回原文件，多个文件打包 zip |
| `/api/data/files/{file_id}` | DELETE | 物理删除文件 |
| `/api/data/assets/{asset_id}` | DELETE | 物理删除资产及其文件 |

- **下载**：登录用户均可。
- **删除**：管理员或对所属设备有控制权限的用户；为物理删除，不可恢复；列表接口返回 `can_delete` 标记。
- 权限模型详见 [SLS-OV-04](security-and-permissions.md)。

### 4.3 与运行记录的绑定

| 方式 | 说明 |
| --- | --- |
| 自动绑定 | 上传元数据携带 `device_run_id` 时，平台把文件绑定到对应运行 |
| 人工绑定 | `POST /api/smartaccess/runs/{run_id}/data-bindings`，请求体 `{"file_id": "…"}` |
| 解除绑定 | `DELETE /api/smartaccess/runs/{run_id}/data-bindings/{file_id}` |

平台还会按时间窗与设备为运行推荐可能关联的文件（`data_suggestions`），由人工确认后绑定。

## 5. 标识规则

资产与文件主键使用**确定性 UUID**，避免同名目录冲突：

```text
asset_key = device_id:data_type:asset_group_id
asset_id  = uuid5(namespace, asset_key)

file_key  = asset_key:relative_path
file_id   = uuid5(namespace, file_key)
```

- `asset_group_id`：业务上的结果目录名或文件名；
- `relative_path`：文件在结果目录内的相对路径，例如 `pdata/1/1r`。

确定性 ID 的结果是：同一路径同一内容重复上传幂等；同一目录下内容不同的文件是不同的 `file_id`。

## 6. 存储结构

### 6.1 对象存储

目录型资产按原目录结构上传，不做 zip 压缩。对象 key 形如：

```text
# 目录型资产（asset_kind = directory）
data-assets/{device_id}/{data_type}/{yyyy}/{mm}/{dd}/{root_name}/{relative_path}

# 单文件资产（asset_kind = file）
data-assets/{device_id}/{data_type}/{yyyy}/{mm}/{dd}/{relative_path}
```

日期取 `created_at` 的 UTC 日期。

### 6.2 元数据集合

| 集合 | 含义 | 主要字段 |
| --- | --- | --- |
| `data_assets` | 资产主记录：一个结果目录或一个单文件 | `asset_id`、`device_id`、`data_type`、`asset_group_id`、`file_count`、`total_size`、`storage_prefix`、`upload_status` |
| `data_asset_files` | 资产下每个文件的明细 | `file_id`、`asset_id`、`relative_path`、`file_hash`、`storage_key`、`storage_uri`、`ingested_at` |

对于目录型结果，`data_assets` 代表整个结果目录，`data_asset_files` 代表目录中的每个文件。

## 7. 接入自检清单

- [ ] 每个监听器都指定了正确的 `data_type` 与 `site`
- [ ] 结果目录监听器使用 `directory` 类型并开启递归，保证子目录（如 `pdata/1/`）逐文件上传
- [ ] `settle_seconds` 与仪器写文件的速度匹配，未出现上传半成品文件
- [ ] 断网后重启采集器，队列中的文件能续传
- [ ] 同一目录重复扫描不产生重复资产
- [ ] 远程任务运行期间采集的文件携带 `device_run_id`，运行详情页能看到绑定的数据文件
- [ ] 中英文文件名、含空格路径均能正确上传与下载

## 8. 变更记录

| 版本 | 日期 | 变更内容 |
| --- | --- | --- |
| v1.0.0 | 2026-12-07 | 首次发布 |
