import pytest
from unittest.mock import AsyncMock, patch

from src.agents.planner import PlannerAgent
from src.agents.architect import ArchitectAgent
from src.agents.writer import WriterAgent
from src.agents.humanizer import HumanizerAgent
from src.agents.memory import MemoryAgent
from src.agents.quality import QualityAgent
from src.agents.candidate_scorer import CandidateScorerAgent
from src.agents.consistency_checker import ConsistencyCheckerAgent
from src.agents import AGENT_REGISTRY


@pytest.fixture
def mock_llm_response():
    return '{"title": "测试小说", "genre": "fantasy", "theme": "成长", "synopsis": "这是一个测试故事"}'


@pytest.mark.asyncio
async def test_planner_agent_basic():
    agent = PlannerAgent()
    with patch.object(agent, "_call_llm", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = '{"title": "测试", "genre": "fantasy", "synopsis": "测试梗概"}'
        result = await agent.execute({
            "user_instruction": "写一部玄幻小说",
            "custom_prompt": "",
            "genre": "fantasy",
        })
        assert result.agent_id == "planner"
        assert result.status in ("success", "error")


@pytest.mark.asyncio
async def test_humanizer_analyze_patterns():
    agent = HumanizerAgent()
    analysis = agent._analyze_ai_patterns("他不禁微微一笑，忽然觉得一股暖流涌上心头")
    assert analysis["total_patterns"] > 0


@pytest.mark.asyncio
async def test_humanizer_quality_score():
    agent = HumanizerAgent()
    score = agent._calculate_quality_score(
        "他不禁微微一笑",
        "他咧嘴笑了",
        {"total_patterns": 1, "patterns_found": {"不禁": 1}, "density": 100},
    )
    assert "overall" in score
    assert 0 <= score["overall"] <= 100


def test_agent_registry_includes_new_agents():
    assert "memory" in AGENT_REGISTRY
    assert "quality" in AGENT_REGISTRY
    assert "candidate_scorer" in AGENT_REGISTRY
    assert "consistency_checker" in AGENT_REGISTRY
    assert len(AGENT_REGISTRY) == 11


@pytest.mark.asyncio
async def test_memory_agent_basic():
    agent = MemoryAgent()
    with patch.object(agent, "_call_llm", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = '''```json
{
    "chapter_summary": "测试摘要",
    "character_states": {"主角": {"location": "客栈", "emotional_state": "平静"}},
    "plot_threads": {"active_foreshadowing": [], "resolved_foreshadowing": []},
    "world_state_changes": [],
    "new_details": [],
    "consistency_warnings": [],
    "next_chapter_notes": {"continuation_points": [], "character_states_to_maintain": [], "tension_level": 5}
}
```'''
        result = await agent.execute({
            "chapter_title": "第一章 测试",
            "refined_content": "测试内容",
            "previous_character_states": {},
            "previous_foreshadowing": {},
            "world_setting": {},
            "character_setting": {},
        })
        assert result.agent_id == "memory"
        assert result.status == "success"
        assert "memory" in result.data
        assert "主角" in result.data["memory"]["character_states"]


@pytest.mark.asyncio
async def test_memory_agent_format_character_states():
    agent = MemoryAgent()
    test_data = {
        "character_states": {
            "林风": {
                "location": "客栈",
                "emotional_state": "焦虑",
                "physical_state": "轻伤",
                "ability_status": "练气初期",
                "unresolved_conflicts": ["师兄失踪"],
            }
        }
    }
    formatted = agent.format_character_states_for_writer(test_data)
    assert "林风" in formatted
    assert "客栈" in formatted
    assert "焦虑" in formatted
    assert "师兄失踪" in formatted


@pytest.mark.asyncio
async def test_memory_agent_format_empty_states():
    agent = MemoryAgent()
    formatted = agent.format_character_states_for_writer({})
    assert formatted == "暂无角色状态历史"


@pytest.mark.asyncio
async def test_memory_agent_format_foreshadowing():
    agent = MemoryAgent()
    test_data = {
        "plot_threads": {
            "active_foreshadowing": [
                {"id": "F001", "description": "神秘玉佩", "expected_payoff": "第三卷揭示"}
            ]
        }
    }
    formatted = agent.format_foreshadowing_for_writer(test_data)
    assert "神秘玉佩" in formatted
    assert "F001" in formatted


@pytest.mark.asyncio
async def test_quality_agent_basic():
    agent = QualityAgent()
    with patch.object(agent, "_call_llm", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = '''```json
{
    "scores": {
        "Q1_fluency": 85, "Q2_vocabulary": 80, "Q3_syntax": 75,
        "Q4_visual": 82, "Q5_dialogue": 78, "Q6_emotion": 80,
        "Q7_pacing": 77, "Q8_hook": 83, "Q9_coherence": 81,
        "Q10_template": 70, "Q11_homogenization": 68, "Q12_mechanical": 72
    },
    "strengths": [],
    "weaknesses": [],
    "ai_trace_analysis": {"detected_patterns": [], "overall_ai_score": 70},
    "improvement_priorities": []
}
```'''
        result = await agent.execute({
            "refined_content": "测试内容",
            "chapter_outline": {"title": "第一章"},
            "character_setting": {},
        })
        assert result.agent_id == "quality"
        assert result.status == "success"
        assert "quality_report" in result.data
        assert "dimension_analysis" in result.data


@pytest.mark.asyncio
async def test_quality_agent_score_recalculation():
    agent = QualityAgent()
    test_data = {
        "scores": {
            "Q1_fluency": 80, "Q2_vocabulary": 80, "Q3_syntax": 80,
            "Q4_visual": 80, "Q5_dialogue": 80, "Q6_emotion": 80,
            "Q7_pacing": 80, "Q8_hook": 80, "Q9_coherence": 80,
            "Q10_template": 80, "Q11_homogenization": 80, "Q12_mechanical": 80,
        }
    }
    result = agent._recalculate_scores(test_data)
    assert result["overall_score"] == 80


@pytest.mark.asyncio
async def test_quality_agent_grade_thresholds():
    agent = QualityAgent()
    assert agent._determine_grade(95) == "S"
    assert agent._determine_grade(85) == "A"
    assert agent._determine_grade(75) == "B"
    assert agent._determine_grade(65) == "C"
    assert agent._determine_grade(50) == "D"


@pytest.mark.asyncio
async def test_quality_agent_should_retry():
    agent = QualityAgent()
    assert agent.should_retry({"overall_score": 60}, threshold=70) is True
    assert agent.should_retry({"overall_score": 80}, threshold=70) is False
    assert agent.should_retry({"overall_score": 80, "ai_trace_analysis": {"overall_ai_score": 50}}, threshold=70) is True


@pytest.mark.asyncio
async def test_quality_agent_dimension_analysis():
    agent = QualityAgent()
    scores = {
        "Q1_fluency": 90, "Q2_vocabulary": 85, "Q3_syntax": 88,
        "Q4_visual": 70, "Q5_dialogue": 65, "Q6_emotion": 68,
        "Q7_pacing": 80, "Q8_hook": 82, "Q9_coherence": 78,
        "Q10_template": 60, "Q11_homogenization": 55, "Q12_mechanical": 58,
    }
    analysis = agent._analyze_dimensions(scores)
    assert "weakest" in analysis
    assert "strongest" in analysis
    assert analysis["weakest"]["name"] == "ai_trace"
    assert analysis["strongest"]["name"] == "language"


@pytest.mark.asyncio
async def test_candidate_scorer_single_candidate():
    agent = CandidateScorerAgent()
    result = await agent.execute({
        "candidates": ["测试内容：他走在街上，风吹过他的脸。"],
        "chapter_outline": {"title": "第一章", "summary": "测试"},
        "character_setting": {},
    })
    assert result.agent_id == "candidate_scorer"
    assert result.status == "success"
    assert result.data["total_candidates"] == 1
    assert result.data["best_index"] == 0


@pytest.mark.asyncio
async def test_candidate_scorer_multi_candidates():
    agent = CandidateScorerAgent()
    candidates = [
        "他走在街上。风吹过来。他觉得有点冷。",
        "街道空荡荡的。他的脚步声在青石板上回响。冷风灌进领口，他缩了缩脖子。",
        "他不禁微微一笑，忽然觉得一股暖流涌上心头，仿佛一切都变得美好了起来。",
    ]
    result = await agent.execute({
        "candidates": candidates,
        "chapter_outline": {"title": "第一章", "summary": "主角走在街上"},
        "character_setting": {},
    })
    assert result.status == "success"
    assert result.data["total_candidates"] == 3
    assert 0 <= result.data["best_index"] < 3
    assert len(result.data["scores"]) == 3


def test_candidate_scorer_writing_quality():
    agent = CandidateScorerAgent()
    good_text = "街道空荡荡的。他的脚步声在青石板上回响。冷风灌进领口，他缩了缩脖子。远处传来狗叫声。"
    bad_text = "他不禁微微一笑，忽然觉得一股暖流涌上心头，仿佛一切都变得美好了起来。"
    good_score = agent._score_writing_quality(good_text)
    bad_score = agent._score_writing_quality(bad_text)
    assert good_score >= bad_score


def test_candidate_scorer_ai_trace_detection():
    agent = CandidateScorerAgent()
    clean_text = "他走在街上，风吹过他的脸。他加快了脚步。"
    dirty_text = "他不禁微微一笑，忽然觉得一股暖流涌上心头。他缓缓地走着，默默地想着。"
    clean_score = agent._score_ai_trace(clean_text)
    dirty_score = agent._score_ai_trace(dirty_text)
    assert clean_score > dirty_score


@pytest.mark.asyncio
async def test_consistency_checker_basic():
    agent = ConsistencyCheckerAgent()
    result = await agent.execute({
        "content": "林风走进客栈，坐在角落里。他想起了师兄失踪的事。",
        "chapter_outline": {"title": "第一章", "summary": "林风回到客栈"},
        "character_setting": {"main_characters": [{"name": "林风", "status": "alive"}]},
        "world_setting": {},
        "previous_summary": "林风从山中归来",
        "foreshadows": [],
    })
    assert result.agent_id == "consistency_checker"
    assert result.status == "success"
    assert "report" in result.data
    assert "total_score" in result.data
    assert "passed" in result.data


def test_consistency_checker_outline_coverage():
    agent = ConsistencyCheckerAgent()
    report = agent._check_outline_coverage(
        "林风走进客栈，坐在角落里。",
        {"summary": "林风回到客栈休息", "key_events": ["林风回到客栈"]},
    )
    assert "score" in report
    assert "passed" in report
    assert report["passed"] is True


def test_consistency_checker_character_dead():
    agent = ConsistencyCheckerAgent()
    report = agent._check_character_consistency(
        "林风走进房间。张三从椅子上站起来，说道：'你好。'",
        {"main_characters": [{"name": "张三", "status": "死亡"}]},
    )
    assert len(report["issues"]) > 0


def test_four_layer_memory_manager():
    from src.agents.memory import FourLayerMemoryManager, ForeshadowRecord, WorldRule
    manager = FourLayerMemoryManager()

    manager.update_l1(chapter_goal="推进主线剧情")
    assert manager.l1_session.chapter_goal == "推进主线剧情"

    manager.add_scene_to_chain("林风走进客栈")
    assert len(manager.l1_session.scene_chain) == 1

    fs = ForeshadowRecord(foreshadow_id="fs_001", content="神秘玉佩发光", planted_in_chapter=1)
    manager.add_foreshadow(fs)
    assert len(manager.get_active_foreshadows()) == 1

    manager.resolve_foreshadow("fs_001", 5)
    assert len(manager.get_active_foreshadows()) == 0

    manager.add_chapter_summary(1, "林风回到客栈")
    context = manager.get_context_for_chapter(2)
    assert "l1_session" in context
    assert "l2_recent_summaries" in context
    assert 1 in context["l2_recent_summaries"]

    rule = WorldRule(rule_id="wr_001", category="修炼", description="练气期不可飞行")
    manager.add_world_rule(rule)
    context = manager.get_context_for_chapter(2)
    assert len(context["l4_constitution"]["world_rules"]) == 1


def test_prompt_engine_compose():
    from src.config.prompt_engine import PromptComposer, PromptPriority
    composer = PromptComposer()
    composer.add(PromptPriority.ANTI_DUPLICATE, "防重复内容")
    composer.add(PromptPriority.KEY_CONSTRAINT, "关键约束内容")
    composer.add(PromptPriority.INSTRUCTION, "执行指令内容")
    result = composer.compose()
    assert "P0-防重复" in result
    assert "P1-关键约束" in result
    assert "P3-执行指令" in result
    p0_pos = result.index("P0-防重复")
    p1_pos = result.index("P1-关键约束")
    p3_pos = result.index("P3-执行指令")
    assert p0_pos < p1_pos < p3_pos


def test_prompt_engine_word_count_anchor():
    from src.config.prompt_engine import build_word_count_anchor
    result = build_word_count_anchor(2500, 3000, 3500)
    assert "2500" in result
    assert "3000" in result
    assert "3500" in result
    assert "硬下限" in result


def test_prompt_engine_anti_rationalization():
    from src.config.prompt_engine import build_anti_rationalization
    result = build_anti_rationalization()
    assert "偷懒" in result
    assert "字数锚定" in result
    assert "感官描写" in result


def test_prompt_engine_ai_denoising():
    from src.config.prompt_engine import build_ai_denoising_prompt
    result = build_ai_denoising_prompt()
    assert "五层AI痕迹消除" in result
    assert "不禁" in result
    assert "微微一笑" in result
    assert "Show Don't Tell" not in result or "感官" in result or "Layer" in result


def test_prompt_engine_show_dont_tell():
    from src.config.prompt_engine import build_show_dont_tell_guide
    result = build_show_dont_tell_guide()
    assert "Show Don't Tell" in result
    assert "五感法" in result
    assert "情绪外化" in result
    assert "环境映射" in result


def test_prompt_engine_compose_writer():
    from src.config.prompt_engine import compose_writer_system_prompt
    result = compose_writer_system_prompt("你是一位网络小说作家。")
    assert "你是一位网络小说作家" in result
    assert "P0-防重复" in result
    assert "P1-关键约束" in result
    assert "AI痕迹消除" in result


def test_new_schemas():
    from src.models.schemas import (
        CandidateScore, CandidateSelectionResult,
        ConsistencyDimensionResult, ConsistencyReport,
        WritingMode, ChapterPipelineCommand,
    )

    score = CandidateScore(
        dimension_scores={"plot_coherence": 80, "writing_quality": 75},
        total_score=77.5,
    )
    assert score.total_score == 77.5

    assert WritingMode.PANTSER.value == "pantser"
    assert WritingMode.PLOTTER.value == "plotter"
    assert WritingMode.HYBRID.value == "hybrid"

    assert ChapterPipelineCommand.NEXT.value == "next"
    assert ChapterPipelineCommand.EXPAND.value == "expand"
    assert ChapterPipelineCommand.FINE.value == "fine"
    assert ChapterPipelineCommand.REVIEW.value == "review"
