# API 接入设备模板骨架

本目录是标准化 API 接入设备的模板骨架。复制为 `templates/devices/<设备目录>/api-device/` 后按下面的清单填写。

## 文件

| 文件 | 作用 |
| --- | --- |
| `device.yaml` | 设备类型、分类、适配器类型、能力清单与实例 |
| `capabilities.py` | 能力声明（`@capability`）与执行器（`@local_executor`） |

## 填写步骤

1. **替换占位符**：全局搜索 `<…>`，替换为设备 ID、厂商标识、设备分类、连接地址等实际值。
2. **对齐能力键**：`device.yaml` 的 `capabilities` 与 `capabilities.py` 中的 `capability_key` 必须一致，格式 `{vendor}.{action}`。
3. **补全参数与结果 schema**：`parameter_schema` 来自设备 `task_types[].params_schema`，`result_schema` 来自 `result_schema`；平台据此生成表单并校验。
4. **实现执行器**：`capabilities.py` 中的 `_call_device()` 是调用设备侧 HTTP 服务的统一入口，按设备实际认证方式与地址实现；执行器函数本身只负责组装请求与整理响应。
5. **不写敏感信息**：Token 通过平台配置或环境变量注入；`endpoints` 中使用占位地址。
6. **自检**：对照 [SLS-PR-01 第 6 章](../../../protocols/device-access-api-standard.md#6-厂商接入自检清单) 完成自检，并在上级目录 `README.md` 的联调记录中登记结果。

## 目录约定

详见 [SLS-TL-01 第 4 章](../../README.md#4-api-接入设备模板)。
