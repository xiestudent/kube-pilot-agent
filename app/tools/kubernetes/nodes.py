from typing import Any


def get_nodes(provider: Any):
    """工具：通过当前 Provider 查询 Kubernetes 节点列表。"""
    return provider.list_nodes()


def get_node_detail(provider: Any, node_name: str):
    """工具：查询指定 Kubernetes 节点详情。"""
    return provider.get_node_detail(node_name)


def get_node_events(provider: Any, node_name: str):
    """工具：查询指定 Kubernetes 节点的事件。"""
    return provider.list_node_events(node_name)
