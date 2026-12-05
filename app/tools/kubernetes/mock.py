class MockKubernetesProvider:
    """在尚未连接集群时使用的内存模拟数据源。"""

    def list_nodes(self) -> list[dict]:
        return [
            {"name": "master", "status": "Ready", "cpu": "8", "memory": "16Gi"},
            {"name": "node01", "status": "Ready", "cpu": "16", "memory": "32Gi"},
            {"name": "node02", "status": "NotReady", "cpu": "16", "memory": "32Gi"},
        ]

    def get_node_detail(self, node_name: str) -> dict:
        if node_name == "node02":
            return {
                "name": "node02",
                "status": "NotReady",
                "conditions": [
                    {
                        "type": "Ready",
                        "status": "False",
                        "reason": "KubeletNotReady",
                        "message": "Kubelet stopped posting node status.",
                    },
                    {"type": "MemoryPressure", "status": "False"},
                    {"type": "DiskPressure", "status": "False"},
                    {"type": "PIDPressure", "status": "False"},
                ],
                "capacity": {"cpu": "16", "memory": "32Gi"},
            }

        return {
            "name": node_name,
            "status": "Ready",
            "conditions": [{"type": "Ready", "status": "True"}],
        }

    def list_node_events(self, node_name: str) -> list[dict]:
        if node_name == "node02":
            return [
                {
                    "type": "Warning",
                    "reason": "NodeNotReady",
                    "message": "Node node02 status is now: NodeNotReady",
                },
                {
                    "type": "Warning",
                    "reason": "NodeStatusUnknown",
                    "message": "Kubelet stopped posting node status.",
                },
            ]
        return []
