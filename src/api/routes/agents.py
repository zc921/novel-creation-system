from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from src.agents import AGENT_REGISTRY
from src.models.schemas import AgentExecuteRequest, BaseResponse

router = APIRouter(prefix="/agents", tags=["Agent管理"])


@router.get("", response_model=BaseResponse)
async def list_agents():
    agents_info = []
    for agent_id, agent_class in AGENT_REGISTRY.items():
        agents_info.append({
            "agent_id": agent_id,
            "agent_name": agent_class.agent_name,
            "status": "available",
        })
    return BaseResponse(
        code=200, message="success",
        data=agents_info,
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/{agent_id}/execute", response_model=BaseResponse)
async def execute_agent(agent_id: str, data: AgentExecuteRequest):
    agent_class = AGENT_REGISTRY.get(agent_id)
    if not agent_class:
        raise HTTPException(status_code=404, detail=f"Agent {agent_id} 不存在")

    agent = agent_class()
    context = {
        "project_id": data.project_id,
        "user_instruction": data.parameters.get("user_instruction", "") if data.parameters else "",
        "custom_prompt": data.custom_prompt,
        **(data.parameters or {}),
    }

    try:
        result = await agent.execute(context)
        return BaseResponse(
            code=200, message=f"{agent.agent_name}执行完成",
            data={
                "agent_id": result.agent_id,
                "status": result.status,
                "data": result.data,
                "execution_time_ms": result.execution_time_ms,
            },
            timestamp=datetime.now(timezone.utc),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent执行失败: {str(e)}")
