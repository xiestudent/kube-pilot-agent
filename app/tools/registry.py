from functools import partial
from typing import Any

from app.tools.kubernetes.nodes import get_node_detail, get_node_events, get_nodes


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_nodes",
            "description": "查询 Kubernetes 集群所有节点及其运行状态。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_node_detail",
            "description": "查询指定 Kubernetes 节点的详细状态，包括 Conditions、CPU 和内存容量。发现 NotReady 节点后，应调用该工具进一步分析。",
            "parameters": {
                "type": "object",
                "properties": {
                    "node_name": {
                        "type": "string",
                        "description": "Kubernetes 节点名称",
                    }
                },
                "required": ["node_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_node_events",
            "description": "查询指定 Kubernetes 节点的相关事件，帮助分析节点异常原因。",
            "parameters": {
                "type": "object",
                "properties": {
                    "node_name": {
                        "type": "string",
                        "description": "Kubernetes 节点名称",
                    }
                },
                "required": ["node_name"],
            },
        },
    },
]


def build_tool_registry(provider: Any):
    """将工具函数绑定到数据 Provider，返回 Schema 和执行白名单。"""
    registry = {
        "get_nodes": partial(get_nodes, provider),
        "get_node_detail": partial(get_node_detail, provider),
        "get_node_events": partial(get_node_events, provider),
    }
    return TOOL_SCHEMAS, registry
