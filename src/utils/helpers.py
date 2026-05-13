import time
import uuid
from collections.abc import Callable
from functools import wraps
from typing import Any

import tiktoken


def generate_request_id() -> str:
    return str(uuid.uuid4())


def count_tokens(text: str, model: str = "gpt-4o") -> int:
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))


def truncate_to_tokens(text: str, max_tokens: int, model: str = "gpt-4o") -> str:
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    tokens = encoding.encode(text)
    if len(tokens) <= max_tokens:
        return text
    return encoding.decode(tokens[:max_tokens])


def count_chinese_chars(text: str) -> int:
    return sum(1 for char in text if "\u4e00" <= char <= "\u9fff")


def format_character_states(states: dict[str, Any]) -> str:
    if not states:
        return "暂无角色状态历史"

    parts = []
    for name, state in states.items():
        lines = [f"【{name}】"]
        if isinstance(state, dict):
            for field, label in [
                ("location", "位置"),
                ("emotional_state", "情绪"),
                ("physical_state", "身体"),
                ("ability_status", "能力"),
            ]:
                if state.get(field):
                    lines.append(f"  {label}: {state[field]}")
            if state.get("unresolved_conflicts"):
                lines.append(f"  未解冲突: {', '.join(state['unresolved_conflicts'])}")
        parts.append("\n".join(lines))

    return "\n".join(parts)


def timer(func: Callable) -> Callable:
    @wraps(func)
    async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        elapsed = (time.perf_counter() - start) * 1000
        if hasattr(result, "execution_time_ms"):
            result.execution_time_ms = elapsed
        return result

    @wraps(func)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = (time.perf_counter() - start) * 1000
        if hasattr(result, "execution_time_ms"):
            result.execution_time_ms = elapsed
        return result

    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper
