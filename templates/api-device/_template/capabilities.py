"""设备集成能力模板。

复制本目录到 ``templates/devices/<设备目录>/api-device/`` 后：

1. 全局替换 ``<…>`` 占位符（设备 ID、厂商标识、设备分类）。
2. 在 ``_call_device()`` 中实现设备侧 HTTP 调用（认证、超时、错误码转换）。
3. 按 ``device.yaml`` 的 ``capabilities`` 补齐能力声明与执行器。

能力键遵循 ``{vendor}.{action}`` 命名；标准动作与接口的对应关系见 SLS-PR-01 附录 7.1。
"""

from typing import Any

from app.devices.registry import capability, local_executor
from app.domain.capability import DeviceCapability

VENDOR = "<vendor>"
DEVICE_CATEGORY = "<设备分类>"

_CREATE_PARAMS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "task_type": {"type": "string", "description": "任务类型，取值见设备 device/info 的 task_types"},
        "params": {"type": "object", "description": "任务参数，须符合该任务类型的 params_schema"},
        "method_id": {"type": "string", "description": "可选，设备端方法模板 ID"},
        "auto_start": {"type": "boolean", "default": True, "description": "创建后是否立即启动"},
        "remark": {"type": "string", "description": "备注，如实验名称、样品编号"},
    },
    "required": ["task_type"],
}

_TASK_REF_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "task_id": {"type": "string", "description": "设备侧任务 ID"},
    },
    "required": ["task_id"],
}


def _call_device(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """调用设备侧标准 API 的统一入口。

    Args:
        method: HTTP 方法。
        path: 相对 ``base_url`` 的路径，如 ``/tasks``。
        payload: 请求体；GET 请求为 None。

    Returns:
        设备侧响应包络中的 ``data`` 部分。

    Raises:
        RuntimeError: 设备侧返回非 0 业务码或网络异常时抛出，message 中保留业务码与描述。
    """
    # TODO: 读取 device.yaml 中配置的 base_url 与环境变量中的 Token，
    #  携带 Authorization 头发起请求，并把 SLS-PR-01 第 2.4 节定义的业务码转换为异常。
    raise NotImplementedError("请在接入模板中实现设备侧 HTTP 调用")


@local_executor("<体系-实验室-产品型号-设备编号>", f"{VENDOR}.task_create")
def task_create_executor(
    params: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    """下发任务（对应 ``POST /tasks``）。

    Args:
        params: 任务类型、参数与启动方式。
        context: 运行上下文，含 run_id 与设备配置。

    Returns:
        设备侧任务对象，至少包含 task_id 与 status。
    """
    payload = {
        "client_task_id": context.get("run_id"),
        "task_type": params["task_type"],
        "params": params.get("params") or {},
        "auto_start": bool(params.get("auto_start", True)),
    }
    if params.get("method_id"):
        payload["method_id"] = params["method_id"]
    if params.get("remark"):
        payload["remark"] = params["remark"]
    return _call_device("POST", "/tasks", payload)


@local_executor("<体系-实验室-产品型号-设备编号>", f"{VENDOR}.task_status")
def task_status_executor(
    params: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    """查询任务状态（对应 ``GET /tasks/{task_id}``）。

    Args:
        params: 任务 ID。
        context: 运行上下文。

    Returns:
        设备侧任务对象，含 status、progress、error 等字段。
    """
    return _call_device("GET", f"/tasks/{params['task_id']}")


@local_executor("<体系-实验室-产品型号-设备编号>", f"{VENDOR}.task_results")
def task_results_executor(
    params: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    """获取任务结果（对应 ``GET /tasks/{task_id}/results``）。

    Args:
        params: 任务 ID。
        context: 运行上下文。

    Returns:
        任务结果，含 metrics、data 与 file_ids。
    """
    return _call_device("GET", f"/tasks/{params['task_id']}/results")


@local_executor("<体系-实验室-产品型号-设备编号>", f"{VENDOR}.task_stop")
def task_stop_executor(
    params: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    """停止任务（对应 ``POST /tasks/{task_id}/stop``）。

    Args:
        params: 任务 ID。
        context: 运行上下文。

    Returns:
        停止后的任务对象，status 应为 CANCELED。
    """
    return _call_device("POST", f"/tasks/{params['task_id']}/stop", {})


@capability(DEVICE_CATEGORY)
def task_create() -> DeviceCapability:
    """声明"下发任务"能力。"""
    return DeviceCapability(
        capability_key=f"{VENDOR}.task_create",
        device_category=DEVICE_CATEGORY,
        name="下发任务",
        description="创建并启动一个设备侧任务",
        step_mode="auto",
        parameter_schema=_CREATE_PARAMS_SCHEMA,
        result_schema={"type": "object"},
    )


@capability(DEVICE_CATEGORY)
def task_status() -> DeviceCapability:
    """声明"查询任务状态"能力。"""
    return DeviceCapability(
        capability_key=f"{VENDOR}.task_status",
        device_category=DEVICE_CATEGORY,
        name="查询任务状态",
        description="查询设备侧任务的当前状态与进度",
        step_mode="auto",
        parameter_schema=_TASK_REF_SCHEMA,
        result_schema={"type": "object"},
    )


@capability(DEVICE_CATEGORY)
def task_results() -> DeviceCapability:
    """声明"获取任务结果"能力。"""
    return DeviceCapability(
        capability_key=f"{VENDOR}.task_results",
        device_category=DEVICE_CATEGORY,
        name="获取任务结果",
        description="获取已完成任务的结构化结果与文件列表",
        step_mode="auto",
        parameter_schema=_TASK_REF_SCHEMA,
        result_schema={"type": "object"},
    )


@capability(DEVICE_CATEGORY)
def task_stop() -> DeviceCapability:
    """声明"停止任务"能力。"""
    return DeviceCapability(
        capability_key=f"{VENDOR}.task_stop",
        device_category=DEVICE_CATEGORY,
        name="停止任务",
        description="终止设备侧正在执行的任务",
        step_mode="manual",
        parameter_schema=_TASK_REF_SCHEMA,
        result_schema={"type": "object"},
    )
