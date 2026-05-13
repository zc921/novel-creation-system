from enum import IntEnum
from typing import Any


class PromptPriority(IntEnum):
    ANTI_DUPLICATE = 0
    KEY_CONSTRAINT = 1
    BACKGROUND = 2
    INSTRUCTION = 3
    SUPPLEMENTARY = 4


PRIORITY_LABELS = {
    PromptPriority.ANTI_DUPLICATE: "【P0-防重复·最高优先级】",
    PromptPriority.KEY_CONSTRAINT: "【P1-关键约束】",
    PromptPriority.BACKGROUND: "【P2-背景参考】",
    PromptPriority.INSTRUCTION: "【P3-执行指令】",
    PromptPriority.SUPPLEMENTARY: "【P4-补充信息】",
}

CONSTRAINT_LEVELS = {
    "MANDATORY": "⚠️ 违反即判定为失败",
    "CRITICAL": "❗ 必须严格执行",
    "PREFERRED": "📌 建议遵守",
}


class PromptComposer:
    def __init__(self) -> None:
        self._sections: dict[PromptPriority, list[str]] = {p: [] for p in PromptPriority}

    def add(self, priority: PromptPriority, content: str) -> "PromptComposer":
        self._sections[priority].append(content)
        return self

    def compose(self) -> str:
        ordered_parts: list[str] = []
        for priority in PromptPriority:
            sections = self._sections[priority]
            if not sections:
                continue
            label = PRIORITY_LABELS[priority]
            ordered_parts.append(f"\n{'=' * 50}\n{label}\n{'=' * 50}")
            ordered_parts.extend(sections)
        return "\n".join(ordered_parts)


def build_word_count_anchor(min_words: int, target_words: int, max_words: int) -> str:
    return f"""【字数锚定 - 硬性要求】
- 硬下限：{min_words}字（低于此数判定为不合格）
- 理想目标：{target_words}字（允许±10%浮动）
- 硬上限：{max_words}字（超过此数必须精简）
- 验证规则：输出前自检字数，不达标则补充细节直至达标"""


def build_capability_boundary(forbidden_actions: list[str], required_actions: list[str]) -> str:
    forbidden_block = "\n".join(f"[X] {action}" for action in forbidden_actions)
    required_block = "\n".join(f"[OK] {action}" for action in required_actions)
    return f"""【能力边界声明】
绝对禁止：
{forbidden_block}

必须做到：
{required_block}"""


def build_anti_rationalization() -> str:
    return """【反合理化约束 - 阻止AI偷懒】
AI常见的5种偷懒倾向，每一种都不可接受：
1. "这章内容已经很好了，不需要修改" → 每章都有优化空间，必须至少优化3处
2. "字数差不多够了" → 必须达到字数锚定的硬下限
3. "角色对话已经很自然了" → 对话必须有角色个性差异，不能千人一面
4. "这段描写已经够详细了" → 关键场景必须包含至少2种感官描写
5. "整体节奏还可以" → 每段必须包含长度差异≥10字的句子
违反以上任何一条，视为输出不合格。"""


def build_quality_verification(check_items: list[str]) -> str:
    checks = "\n".join(f"□ {item}" for item in check_items)
    return f"""【输出前自检清单 - 必须逐项确认】
{checks}
若有任何一项不满足，必须修正后再输出。"""


AI_DENOISING_RULES: dict[str, dict[str, Any]] = {
    "zero_tolerance_words": {
        "description": "零容忍词 - 出现即替换",
        "bad": ["不禁", "忽然觉得", "仿佛", "似乎在这一刻", "心中涌起"],
        "good": ["直接写动作反应", "用具体感受替代", "删除，用场景暗示", "删除时间状语", "用行为外化情绪"],
        "constraint_level": "MANDATORY",
    },
    "cliche_transitions": {
        "description": "套话转折词 - 消除模板感",
        "bad": ["与此同时", "就在这时", "话音刚落", "不等对方反应", "一时间"],
        "good": ["直接切换场景", "用动作过渡", "用环境变化暗示时间", "用对话节奏自然衔接"],
        "constraint_level": "CRITICAL",
    },
    "psychological_naming": {
        "description": "心理直述 - 违反Show Don't Tell",
        "bad": ["他感到愤怒", "她心中一阵酸楚", "他不由得紧张起来", "她觉得有些失落"],
        "good": ["他的拳头攥紧了，指节发白", "她低下头，睫毛颤了颤", "他的喉结滚动了一下，手不自觉地摸向腰间", "她把杯子放下，起身走到窗边"],
        "constraint_level": "CRITICAL",
    },
    "summary_tone": {
        "description": "总结腔 - 破坏沉浸感",
        "bad": ["这一刻他明白了", "他终于知道", "从此以后", "这一切都说明"],
        "good": ["让角色直接行动，不加总结", "用下一个行为暗示理解", "省略，让读者自己领悟"],
        "constraint_level": "CRITICAL",
    },
    "uniform_paragraphs": {
        "description": "段落等长 - AI典型节奏特征",
        "bad": ["每段3-4句，长度相近", "段间过渡方式雷同", "叙述与对话比例均匀"],
        "good": ["长短段交替（1句段+6句段混排）", "用空行、碎句、对话打断节奏", "高能段拉长，过渡段压缩"],
        "constraint_level": "MANDATORY",
    },
    "collective_reaction": {
        "description": "集体反应模板 - 缺乏个体性",
        "bad": ["众人纷纷", "所有人都", "大家不约而同", "在场的人无一例外"],
        "good": ["只写1-2个具体角色的反应", "用对比反应（有人震惊有人无动于衷）", "用一个细节代替群体描写"],
        "constraint_level": "CRITICAL",
    },
    "mechanical_actions": {
        "description": "机械性动作描写 - AI高频模式",
        "bad": ["他微微一笑", "她轻轻叹了口气", "他缓缓地", "她默默地", "他紧紧地"],
        "good": ["他嘴角一扯，露出半颗虎牙", "她呼出一口气，肩膀塌下去", "他停了两秒才迈步", "她把脸转向窗外"],
        "constraint_level": "MANDATORY",
    },
}


def build_ai_denoising_prompt() -> str:
    sections = ["【五层AI痕迹消除系统 - 必须全部执行】"]
    for idx, (rule_name, rule) in enumerate(AI_DENOISING_RULES.items(), 1):
        level_tag = CONSTRAINT_LEVELS.get(rule["constraint_level"], "")
        bad_examples = "、".join(rule["bad"][:5])
        good_examples = "\n".join(f"  ✅ {g}" for g in rule["good"][:3])
        sections.append(f"""
Layer {idx}: {rule['description']} {level_tag}
❌ 禁止使用：{bad_examples}
✅ 替换方案：
{good_examples}""")
    return "\n".join(sections)


def build_show_dont_tell_guide() -> str:
    return """【Show Don't Tell 写作技法 - 强制执行】
核心原则：用行为和细节让读者自己感受，不要用旁白告诉读者。

技法1：五感法
每段描写必须包含至少2种感官：
- 视觉：光影变化、色彩对比、动态画面
- 听觉：环境音、人声、自然声
- 嗅觉：气味描写
- 触觉：温度、质感、痛感

技法2：情绪外化
❌ "他很愤怒" → ✅ "他的指节捏得发白，下颌线绷紧"
❌ "她很悲伤" → ✅ "她把指甲嵌进掌心，嘴唇抿成一条线"
❌ "他很紧张" → ✅ "他第三次摸向腰间，那里什么都没有"

技法3：环境映射
用环境变化暗示情绪转折，而非直接叙述：
- 压抑→"走廊尽头的灯泡闪了两下，灭了"
- 释然→"窗外的风灌进来，桌上的纸哗哗响了一阵"
- 危险→"巷子里的野猫突然弓起背，钻进了墙缝"

技法4：细节制胜
用具体细节替代概括性陈述：
❌ "他受了重伤" → ✅ "刀口从肩膀切下去，皮肤往两侧翻"
❌ "她很失望" → ✅ "她没说话，拿起外套走了"
❌ "房间里很乱" → ✅ "烟灰缸满了三个，桌上的泡面桶长了白毛" """


def build_sentence_variety_guide() -> str:
    return """【句式多样性强制要求】
✅ 句长变化：
- 每段必须包含5-35字不等的句子
- 相邻句子长度差异应≥10字
- 避免连续使用相同长度的句子

✅ 特殊句式：
- 破碎句：每200字至少1个（如"不对。""完了。""三秒。"）
- 感叹句：每300字至少1个
- 短句独段：关键转折处用1-2字独立成段

✅ 节奏控制：
- 高能场景：短句密集，段落碎片化
- 过渡场景：长句舒缓，允许描写铺陈
- 对话场景：句子长短交替，模拟真实对话节奏"""


def build_character_voice_guide() -> str:
    return """【角色语言个性化 - 强制执行】
每个角色的对话必须有可辨识的语言特征：

差异维度：
1. 句式长短：有人习惯长句（知识分子型），有人习惯短句（行动派）
2. 口头禅/语气词：每个主要角色至少1个标志性用语
3. 信息密度：有人说话直击重点，有人绕弯子
4. 情感表达：有人外放（感叹号多），有人内敛（省略号多）
5. 称呼习惯：对不同关系的人使用不同称呼

验证标准：遮住角色名，仅凭对话内容应能分辨出说话者。"""


def compose_writer_system_prompt(base_prompt: str) -> str:
    composer = PromptComposer()
    composer.add(PromptPriority.ANTI_DUPLICATE, build_anti_rationalization())
    composer.add(
        PromptPriority.KEY_CONSTRAINT,
        "\n".join([
            build_ai_denoising_prompt(),
            build_show_dont_tell_guide(),
            build_sentence_variety_guide(),
            build_character_voice_guide(),
        ]),
    )
    composer.add(PromptPriority.INSTRUCTION, base_prompt)
    return composer.compose()


def compose_humanizer_system_prompt(base_prompt: str) -> str:
    composer = PromptComposer()
    composer.add(PromptPriority.ANTI_DUPLICATE, build_anti_rationalization())
    composer.add(
        PromptPriority.KEY_CONSTRAINT,
        "\n".join([
            build_ai_denoising_prompt(),
            build_show_dont_tell_guide(),
            build_capability_boundary(
                forbidden_actions=[
                    "改变任何情节走向",
                    "增删核心事件",
                    "改变角色设定与Dramatica原型定位",
                    "引入前后矛盾",
                    "声称原文已经足够好不需要修改",
                ],
                required_actions=[
                    "至少消除5处AI痕迹",
                    "至少增加2处感官细节",
                    "确保角色对话有个性化差异",
                    "打破均匀段落节奏",
                ],
            ),
        ]),
    )
    composer.add(PromptPriority.INSTRUCTION, base_prompt)
    return composer.compose()


def compose_quality_system_prompt(base_prompt: str) -> str:
    composer = PromptComposer()
    composer.add(
        PromptPriority.KEY_CONSTRAINT,
        "\n".join([
            build_quality_verification([
                "12个维度是否都已评分？",
                "总分计算公式是否正确（Q1-Q9均值×0.7 + Q10-Q12均值×0.3）？",
                "AI痕迹检测是否列出了具体模式和出现次数？",
                "改进建议是否具体可执行？",
                "等级判定是否符合阈值（S≥90/A≥80/B≥70/C≥60/D<60）？",
            ]),
        ]),
    )
    composer.add(PromptPriority.INSTRUCTION, base_prompt)
    return composer.compose()
