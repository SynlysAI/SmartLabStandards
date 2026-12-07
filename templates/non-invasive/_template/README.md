# 非侵入式接入模板骨架

本目录是非侵入式接入设备的模板骨架。复制为 `templates/devices/<设备目录>/non-invasive/` 后按下面的清单填写。

## 文件

| 文件 | 作用 | 规范 |
| --- | --- | --- |
| `anchors.yaml` | 锚点集：窗口签名、动作区域、观测区域 | [SLS-PR-02 第 3 章](../../../protocols/non-invasive-access-standard.md#3-锚点模型anchors) |
| `instrument_capability.yaml` | 能力描述：仪器是什么、能做什么、参数与数据产物 | [SLS-PR-02 第 4 章](../../../protocols/non-invasive-access-standard.md#4-能力描述instrument_capability) |
| `workflow.yaml` | 工作流：线性步骤与观测预期，发布到平台时作为模板内容 | [SLS-PR-02 第 5 章](../../../protocols/non-invasive-access-standard.md#5-工作流模型workflow) |

## 填写步骤

1. **替换占位符**：全局搜索 `<…>`，替换为设备 ID、锚点 ID、步骤 ID 等实际值。三个文件的设备 ID 必须相同（`profile_id` = `instrument_id` = `anchor_profile`）。
2. **校准锚点**：在执行端的设备接入页选择目标窗口并截图，为每个可点击或输入位置创建动作锚点；需要 OCR 校验的动作锚点勾选"OCR 观测"生成观测区域。保存后 `anchors.yaml` 会同时写入像素与归一化坐标。
3. **标注风险级**：按 SLS-OV-04 第 5 章为每个锚点与动作标注 `risk_class`；`R2` 动作及其步骤必须 `requires_confirmation: true`；不得出现 `R3`。
4. **编写能力描述**：按 `kind`（`parameter` / `command` / `query`）声明动作，`anchor_id` 必须存在于锚点集；`lifecycle` 在人工确认并跑通回归后才改为 `active`。
5. **编写工作流**：动作步骤不携带 `expected_text`；需要判断界面状态时在动作之后插入独立的 `ocr` 步骤；需要平台用户填写的值用 `{input}` 占位，步骤 `id` 即运行请求 `runtime_inputs` 的键。
6. **标准化检查与试运行**：在执行端运行标准化检查，通过后本地连续运行 3 次。
7. **发布**：填写 `template_id` 与 `template_version` 后发布到平台，完成 SLS-PR-02 第 11 章与 SLS-PR-03 第 9 章的自检，并在上级目录 `README.md` 登记联调记录。

## 目录约定

详见 [SLS-TL-01 第 3 章](../../README.md#3-非侵入式接入模板)。
