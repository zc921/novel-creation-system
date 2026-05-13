from src.agents.base import BaseAgent
from src.agents.planner import PlannerAgent
from src.agents.architect import ArchitectAgent
from src.agents.writer import WriterAgent
from src.agents.humanizer import HumanizerAgent
from src.agents.reviewer import ReviewerAgent
from src.agents.adapter import AdapterAgent
from src.agents.editor import EditorAgent
from src.agents.memory import MemoryAgent
from src.agents.quality import QualityAgent
from src.agents.candidate_scorer import CandidateScorerAgent
from src.agents.consistency_checker import ConsistencyCheckerAgent

AGENT_REGISTRY: dict[str, type[BaseAgent]] = {
    "planner": PlannerAgent,
    "architect": ArchitectAgent,
    "writer": WriterAgent,
    "humanizer": HumanizerAgent,
    "reviewer": ReviewerAgent,
    "adapter": AdapterAgent,
    "editor": EditorAgent,
    "memory": MemoryAgent,
    "quality": QualityAgent,
    "candidate_scorer": CandidateScorerAgent,
    "consistency_checker": ConsistencyCheckerAgent,
}

__all__ = [
    "AGENT_REGISTRY",
    "BaseAgent",
    "PlannerAgent",
    "ArchitectAgent",
    "WriterAgent",
    "HumanizerAgent",
    "ReviewerAgent",
    "AdapterAgent",
    "EditorAgent",
    "MemoryAgent",
    "QualityAgent",
    "CandidateScorerAgent",
    "ConsistencyCheckerAgent",
]
