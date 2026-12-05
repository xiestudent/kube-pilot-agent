from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentState:
    """在 Agent 执行期间共享的运行状态。"""

    messages: list[dict[str, Any]] = field(default_factory=list)
    round_index: int = 0
    max_rounds: int = 5
    # 包含最终总结请求在内的实际 LLM API 请求次数。
    llm_request_count: int = 0
    # pending / running / completed / completed_after_limit / failed
    status: str = "pending"
    tool_history: list[dict[str, Any]] = field(default_factory=list)
    final_answer: str = ""
