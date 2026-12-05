from openai import OpenAI

from app.config import Settings


def create_client(settings: Settings) -> OpenAI:
    """创建配置为 DeepSeek 的 OpenAI 兼容客户端。"""
    return OpenAI(
        api_key=settings.api_key,
        base_url=settings.base_url,
        timeout=settings.request_timeout,
    )
