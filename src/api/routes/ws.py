import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.agents import AGENT_REGISTRY
from src.services.llm_service import llm_service
from src.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["WebSocket"])


class ConnectionManager:
    def __init__(self) -> None:
        self._active: dict[str, WebSocket] = {}

    async def connect(self, client_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._active[client_id] = websocket
        logger.info("ws_connected", client_id=client_id)

    def disconnect(self, client_id: str) -> None:
        self._active.pop(client_id, None)
        logger.info("ws_disconnected", client_id=client_id)

    async def send_json(self, client_id: str, data: dict) -> None:
        ws = self._active.get(client_id)
        if ws:
            await ws.send_json(data)

    async def send_text(self, client_id: str, text: str) -> None:
        ws = self._active.get(client_id)
        if ws:
            await ws.send_text(text)

    async def broadcast(self, data: dict) -> None:
        for ws in self._active.values():
            try:
                await ws.send_json(data)
            except Exception:
                pass


manager = ConnectionManager()


@router.websocket("/ws/stream/{client_id}")
async def websocket_stream(websocket: WebSocket, client_id: str):
    await manager.connect(client_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await _handle_stream_request(client_id, data)
    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error("ws_error", client_id=client_id, error=str(e))
        await manager.send_json(client_id, {
            "type": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        manager.disconnect(client_id)


async def _handle_stream_request(client_id: str, data: dict) -> None:
    request_type = data.get("type", "")

    if request_type == "generate":
        await _stream_generate(client_id, data)
    elif request_type == "agent_execute":
        await _stream_agent_execute(client_id, data)
    elif request_type == "ping":
        await manager.send_json(client_id, {"type": "pong", "timestamp": datetime.now(timezone.utc).isoformat()})
    else:
        await manager.send_json(client_id, {"type": "error", "error": f"未知请求类型: {request_type}"})


async def _stream_generate(client_id: str, data: dict) -> None:
    messages = data.get("messages", [])
    temperature = data.get("temperature", 0.7)
    max_tokens = data.get("max_tokens", 4096)

    if not messages:
        await manager.send_json(client_id, {"type": "error", "error": "消息列表不能为空"})
        return

    await manager.send_json(client_id, {"type": "stream_start"})

    try:
        full_content = ""
        async for chunk in llm_service.generate_stream(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            full_content += chunk
            await manager.send_json(client_id, {
                "type": "stream_chunk",
                "content": chunk,
            })

        await manager.send_json(client_id, {
            "type": "stream_end",
            "full_content": full_content,
            "char_count": len(full_content),
        })
    except Exception as e:
        await manager.send_json(client_id, {
            "type": "stream_error",
            "error": str(e),
        })


async def _stream_agent_execute(client_id: str, data: dict) -> None:
    agent_id = data.get("agent_id", "")
    context = data.get("context", {})

    agent_class = AGENT_REGISTRY.get(agent_id)
    if not agent_class:
        await manager.send_json(client_id, {"type": "error", "error": f"Agent {agent_id} 不存在"})
        return

    await manager.send_json(client_id, {
        "type": "agent_start",
        "agent_id": agent_id,
        "agent_name": agent_class.agent_name,
    })

    try:
        agent = agent_class()
        result = await agent.execute(context)

        await manager.send_json(client_id, {
            "type": "agent_result",
            "agent_id": agent_id,
            "status": result.status,
            "data": result.data,
            "execution_time_ms": result.execution_time_ms,
        })
    except Exception as e:
        await manager.send_json(client_id, {
            "type": "agent_error",
            "agent_id": agent_id,
            "error": str(e),
        })
