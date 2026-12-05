import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    model: str
    max_rounds: int
    request_timeout: float


def load_settings() -> Settings:
    """从环境变量加载并校验应用配置。"""
    load_dotenv()

    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("没有找到 DEEPSEEK_API_KEY，请检查项目根目录的 .env 文件")

    try:
        max_rounds = int(os.getenv("AGENT_MAX_ROUNDS", "5"))
        request_timeout = float(os.getenv("LLM_REQUEST_TIMEOUT", "60"))
    except ValueError as exc:
        raise RuntimeError("AGENT_MAX_ROUNDS 必须是整数，LLM_REQUEST_TIMEOUT 必须是数字") from exc

    if max_rounds < 1:
        raise RuntimeError("AGENT_MAX_ROUNDS 必须大于或等于 1")
    if request_timeout <= 0:
        raise RuntimeError("LLM_REQUEST_TIMEOUT 必须大于 0")

    return Settings(
        api_key=api_key,
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"),
        max_rounds=max_rounds,
        request_timeout=request_timeout,
    )
