# Novel Creation System V3.0 迭代优化报告

## 一、V3.0 迭代概述

### 1.1 迭代背景
基于对以下参考项目的深度分析：
- **webnovel-writer** (zc921)：Langchain + Agent架构的AI小说写作系统，RAG上下文管理、多角色Agent、多轮生成
- **ai-novel-writing-system** (zhou491145, v5.4.29)：Trae扩展，11个内置命令、3个Agent、RTCO混合检索、P0-P4提示词分层
- **junli-ai-novel**：Claude Code Skill，四层记忆架构(L1-L4)、伏笔生命周期管理、章节管道命令
- **dramatica-flow-enhanced-v4**：19Agent + 审查闭环 + MiroFish反馈

### 1.2 V3.0 核心改进

| 改进项 | V2.0 | V3.0 | 参考来源 |
|--------|------|------|----------|
| 提示词系统 | 单层系统提示词 | P0-P4五级分层 + AI去味模板 | ai-novel-writing-system |
| 候选生成 | 单次生成 | 多候选生成 + 6维纯规则评分 | ai-novel-writing-system (multiCandidateService) |
| 一致性校验 | 无专门校验 | 6维度后生成校验 | ai-novel-writing-system (consistencyCheckerService) |
| 记忆架构 | 短期+长期两层 | 四层架构(L1-L4) + 伏笔生命周期 | junli-ai-novel |
| 章节管道 | 单一流水线 | 8种管道命令(next/expand/fine/rewrite/simplify/continue/review/audit) | ai-novel-writing-system + junli-ai-novel |
| Agent数量 | 9个 | 11个（+CandidateScorer, +ConsistencyChecker） | - |

---

## 二、V3.0 新增模块详解

### 2.1 提示词工程引擎（PromptEngine）

**文件**: `src/config/prompt_engine.py`

#### P0-P4 优先级分层系统
```
P0: 防重复（最高优先级） - AI最常见的偷懒倾向识别与约束
P1: 关键约束 - AI去味模板、Show Don't Tell、句式多样性、角色语言个性化
P2: 背景参考 - 世界观、角色设定、前文摘要
P3: 执行指令 - 核心写作任务
P4: 补充信息 - 参考资料、风格指引
```

#### AI痕迹消除系统（7层）
| Layer | 规则 | 约束级别 | 示例 |
|-------|------|----------|------|
| 1 | 零容忍词 | MANDATORY | ❌不禁、忽然觉得、仿佛 → ✅直接写动作反应 |
| 2 | 套话转折词 | CRITICAL | ❌与此同时、就在这时 → ✅直接切换场景 |
| 3 | 心理直述 | CRITICAL | ❌他感到愤怒 → ✅他的拳头攥紧了，指节发白 |
| 4 | 总结腔 | CRITICAL | ❌这一刻他明白了 → ✅让角色直接行动 |
| 5 | 段落等长 | MANDATORY | ❌每段3-4句 → ✅长短段交替 |
| 6 | 集体反应模板 | CRITICAL | ❌众人纷纷 → ✅只写1-2个具体角色的反应 |
| 7 | 机械性动作 | MANDATORY | ❌他微微一笑 → ✅他嘴角一扯，露出半颗虎牙 |

#### Show Don't Tell 写作技法
- **五感法**：每段描写必须包含至少2种感官（视觉/听觉/嗅觉/触觉）
- **情绪外化**：用行为和细节让读者自己感受
- **环境映射**：用环境变化暗示情绪转折
- **细节制胜**：用具体细节替代概括性陈述

#### 反合理化约束
识别并阻止AI的5种常见偷懒倾向：
1. "这章内容已经很好了，不需要修改"
2. "字数差不多够了"
3. "角色对话已经很自然了"
4. "这段描写已经够详细了"
5. "整体节奏还可以"

### 2.2 多候选评分Agent（CandidateScorerAgent）

**文件**: `src/agents/candidate_scorer.py`

#### 评分维度（6维纯规则评分）
| 维度 | 权重 | 评分方法 |
|------|------|----------|
| 情节连贯性 | 20% | 章纲关键词覆盖率 + 关键事件匹配 |
| 角色一致性 | 20% | 角色出场率 + 对话匹配 |
| 文笔质量 | 20% | 感官词密度 + 句长多样性 + 段落多样性 |
| 大纲遵循度 | 15% | 标题/POV/情感弧匹配 |
| 对话丰富度 | 10% | 对话比例 + 对话数量 + 语气多样性 |
| AI腔检测 | 15% | 17种AI高频模式检测（逆向评分） |

#### 段落级樱桃采摘
- 生成N个候选版本（默认3个）
- 对每个版本进行独立评分
- 选择总分最高的版本作为最终输出
- 记录评分方差，评估生成稳定性

### 2.3 一致性校验Agent（ConsistencyCheckerAgent）

**文件**: `src/agents/consistency_checker.py`

#### 校验维度（6维）
| 维度 | 权重 | 通过标准 |
|------|------|----------|
| 章纲覆盖率 | 25% | 关键词≥50%，关键事件100% |
| 伏笔使用率 | 15% | 已到回收期必须回收 |
| 世界观冲突 | 20% | 不违反已确立规则 |
| 角色一致性 | 20% | 已故角色不复活，言行符合人设 |
| 时间线逻辑 | 10% | 时间标记不矛盾 |
| 场景连续性 | 10% | 与前文逻辑衔接 |

#### 关键规则
- 世界观规则中含否定词（不可/不能/禁止）的规则进行强制冲突检测
- 已故角色的行动场景自动标记为问题
- 时间标记（昨天/今天/明天）的前后逻辑自动校验

### 2.4 四层记忆架构（FourLayerMemoryManager）

**文件**: `src/agents/memory.py`

#### 架构设计
```
L1: 会话工作记忆 (SessionWorkingMemory)
    - 章节目标、场景推进链、开头钩子、章末悬念
    - 活跃角色、未解决冲突

L2: 项目运行记忆 (Project Running Memory)
    - 任务日志、章节摘要、伏笔记录
    - 角色状态历史、剧情连续性笔记

L3: 结构治理记忆 (Structural Governance Memory)
    - 项目总览、卷纲规划、阶段目标、变更日志

L4: 宪法记忆 (Constitutional Memory)
    - 世界观规则、角色档案、修炼体系
    - 世界观设定、类型惯例
```

#### 消歧优先级
当不同层级的信息发生冲突时：L4 > L3 > L2 > L1

#### 伏笔生命周期
```
planted (埋下) → reinforced (强化) → resolved (回收)
                                 ↘ forgotten (被遗忘，需修复)
```

### 2.5 章节管道命令系统

**文件**: `src/workflow/engine.py`

#### 支持的命令
| 命令 | 功能 | 流程 |
|------|------|------|
| `next` | 创建下一章 | Writer → [多候选评分] → Humanizer |
| `expand` | 扩展章节内容 | Writer（扩写指令） |
| `fine` | 精细打磨 | Humanizer（逐句优化） |
| `rewrite` | 重写指定内容 | Writer（重写指令） |
| `simplify` | 精简压缩 | Writer（精简指令） |
| `continue` | 续写后续内容 | Writer（续写指令） |
| `review` | 预审章节 | ConsistencyChecker |
| `audit` | 质量审计 | QualityAgent |

---

## 三、V2.0 → V3.0 迭代前后对比

### 3.1 Agent体系对比
| 维度 | V2.0 | V3.0 |
|------|------|------|
| Agent数量 | 9个 | 11个（+CandidateScorer, +ConsistencyChecker） |
| 提示词系统 | 单层 | P0-P4五级分层 + 7层AI去味 |
| 候选生成 | 单次 | 多候选 + 6维评分选择 |
| 一致性校验 | 无 | 6维度后生成校验 |
| 记忆架构 | 2层(短期+长期) | 4层(L1-L4) + 伏笔生命周期 |
| 章节操作 | 单一流水线 | 8种管道命令 |

### 3.2 质量保障体系对比
| 维度 | V2.0 | V3.0 |
|------|------|------|
| 生成阶段 | 单次生成 | 多候选生成 + 段落级樱桃采摘 |
| 去AI味 | 基础去味 | 7层AI痕迹消除 + 反合理化约束 |
| 一致性 | 审核Agent | 6维度专门校验Agent |
| 质量审计 | 12维度 | 12维度 + 自检清单 |
| 记忆管理 | 短期+长期 | 四层架构 + 消歧优先级 |

---

## 四、V2.0 原有迭代内容（保留）

> 以下为V2.0迭代的详细内容，完整保留以供参考。

| 维度 | 当前系统 | 参考项目最佳实践 | 差距评估 |
|------|---------|-----------------|---------|
| Agent数量 | 7个 | 19个（dramatica-flow-enhanced-v4） | 缺少专业化细分Agent |
| 叙事理论 | 无 | Dramatica理论深度集成 | 缺乏结构化叙事框架 |
| 记忆管理 | 无跨章节记忆 | 3层记忆体系（Morpheus） | 角色状态无法跨章追踪 |
| 质量审计 | 单维审核 | 12维度/33维度审计 | 评估维度不全面 |
| 审核机制 | 单次审核 | 渐进式闭环审核 | 缺少修订追踪与版本对比 |
| 用户反馈 | 无 | MiroFish反馈集成 | 缺少外部反馈闭环 |

### 1.2 迭代目标
1. 引入Dramatica叙事理论，构建结构化的四线叙事框架
2. 新增MemoryAgent和QualityAgent，实现跨章节记忆管理和多维度质量审计
3. 升级审核机制，实现渐进式闭环审核与修订追踪
4. 优化工作流引擎，集成新Agent并支持质量阈值自动重试
5. 更新数据模型，支持新功能的完整数据流

---

## 二、迭代内容详解

### 2.1 提示词工程全面升级（P0）

#### 2.1.1 PlannerAgent提示词升级
- **新增Dramatica四线叙事结构**：整体故事线(OS)、主角故事线(MC)、影响角色故事线(IC)、关系故事线(RS)
- **新增主题论点(Thematic Argument)**：一句话概括故事要证明或反驳的观点
- **新增故事驱动力分析**：目标驱动/需求驱动、故事限制、结局类型
- **输出结构扩展**：`dramatica_structure` 字段包含完整的叙事理论参数

#### 2.1.2 ArchitectAgent提示词升级
- **角色原型体系**：Protagonist、Antagonist、Guardian、Contagonist、Reason、Emotion、Sidekick、Skeptic
- **章纲Dramatica标注**：每章标注所属幕、推进的叙事线、路标事件、故事驱动事件
- **角色发展追踪**：每章标注目标角色、发展类型、关键发展时刻
- **关系动态追踪**：角色关系演变轨迹与叙事理论意义

#### 2.1.3 WriterAgent提示词升级
- **叙事线写作指导**：明确本章推进的叙事线，通过具体场景体现
- **原型一致性约束**：角色言行必须符合Dramatica原型定位
- **AI高频词规避**：增加"突然"、"忽然"等词的使用限制
- **内在冲突外化**：要求通过行为和对话而非内心独白展现

#### 2.1.4 HumanizerAgent提示词升级
- **原型强化策略**：通过语言风格强化角色的Dramatica原型特征
- **新增AI痕迹检测清单**：模板化情绪描写、机械性动作描写、均匀段落节奏
- **角色区分度要求**：不同角色对话风格需有明显差异

#### 2.1.5 ReviewerAgent提示词升级
- **三重审核机制**：Dramatica叙事一致性 + 内容一致性 + 合规性
- **Dramatica审核规则（DR1-DR5）**：原型符合度、叙事线推进、故事驱动力、角色成长、四线平衡
- **文学质量审核维度（Q1-Q6）**：文笔流畅度、场景画面感、对话生动度、情感感染力、节奏掌控力、悬念钩子力
- **修订指令细化**：区分writer/humanizer目标Agent，增加dramatica_fixes

#### 2.1.6 新增MemoryAgent和QualityAgent提示词
- **MemoryAgent**：角色状态追踪、伏笔管理、世界观变化检测、矛盾预警
- **QualityAgent**：12维度质量审计（语言3维+叙事3维+结构3维+AI痕迹3维）

### 2.2 新增Agent实现（P0）

#### 2.2.1 MemoryAgent（记忆管理Agent）
**文件**: `src/agents/memory.py`

**核心功能**：
- 跨章节角色状态追踪（位置、情绪、身体、能力、关系）
- 伏笔生命周期管理（埋设→活跃→回收）
- 世界观实时状态维护
- 前后矛盾自动检测与预警
- 下章续写要点生成

**输出数据结构**：
```json
{
  "chapter_summary": "本章摘要",
  "character_states": {"角色名": {"location": "", "emotional_state": "", ...}},
  "plot_threads": {"active_foreshadowing": [...], "resolved_foreshadowing": [...]},
  "world_state_changes": [...],
  "consistency_warnings": [...],
  "next_chapter_notes": {"continuation_points": [...], "tension_level": 1-10}
}
```

**辅助方法**：
- `format_character_states_for_writer()` - 格式化角色状态供写手Agent使用
- `format_foreshadowing_for_writer()` - 格式化伏笔信息供写手Agent参考

#### 2.2.2 QualityAgent（质量审计Agent）
**文件**: `src/agents/quality.py`

**12维度审计体系**：
| 类别 | 维度 | 说明 |
|------|------|------|
| 语言 | Q1: 文笔流畅度 | 语言通顺自然度 |
| 语言 | Q2: 词汇丰富度 | 用词多样性 |
| 语言 | Q3: 句式变化度 | 句式灵活度 |
| 叙事 | Q4: 场景画面感 | 视觉冲击力 |
| 叙事 | Q5: 对话生动度 | 对话自然度与个性 |
| 叙事 | Q6: 情感感染力 | 情感共鸣度 |
| 结构 | Q7: 节奏掌控力 | 张弛得当度 |
| 结构 | Q8: 悬念钩子力 | 章末悬念效果 |
| 结构 | Q9: 段落衔接度 | 过渡自然度 |
| AI痕迹 | Q10: 模板化程度 | AI模板句式（逆向） |
| AI痕迹 | Q11: 同质化程度 | 角色区分度（逆向） |
| AI痕迹 | Q12: 机械感程度 | 机械性表达（逆向） |

**评分机制**：`总分 = Q1-Q9均值 × 0.7 + Q10-Q12均值 × 0.3`

**等级划分**：S(≥90) > A(≥80) > B(≥70) > C(≥60) > D(<60)

**核心方法**：
- `should_retry()` - 判断是否需要重写（分数低于阈值或AI痕迹过重）
- `build_revision_context()` - 构建修订上下文，提供具体改进方向

### 2.3 工作流引擎升级（P1）

#### 2.3.1 新增工作流步骤
```python
class WorkflowStep(str, Enum):
    # 原有步骤
    PLANNING = "planning"
    ARCHITECTING = "architecting"
    WRITING = "writing"
    HUMANIZING = "humanizing"
    REVIEWING = "reviewing"
    ADAPTING = "adaptating"
    EDITING = "editing"
    # 新增步骤
    MEMORY_TRACKING = "memory_tracking"    # 记忆追踪
    QUALITY_AUDIT = "quality_audit"        # 质量审计
```

#### 2.3.2 增强版章节处理流水线
```
写手Agent → 去AI味Agent → 审核Agent → [质量审计Agent] → [记忆管理Agent] → 改编Agent
                                              ↓ (低于阈值时)
                                         质量修订循环
```

**关键改进**：
- 质量审计通过后才进入记忆管理，确保记忆基于高质量内容
- 质量不达标时自动触发修订循环（可配置最大重试次数）
- 记忆状态跨章节累积，每章处理完后更新workflow_state
- 修订历史完整记录，支持问题追溯

#### 2.3.3 工作流配置扩展
```python
class WorkflowCreate(BaseModel):
    # 新增配置项
    quality_threshold: int = 70        # 质量审计通过阈值
    max_quality_retry: int = 2         # 质量不达标时最大重试次数
    enable_memory_tracking: bool = True # 是否启用跨章节记忆追踪
    enable_quality_audit: bool = True   # 是否启用多维度质量审计
```

### 2.4 数据模型更新（P1）

#### ReviewResult扩展
```python
class ReviewResult(BaseModel):
    status: ReviewDecision
    dramatica_consistency: dict[str, Any] | None = None  # 新增：Dramatica一致性报告
    consistency_report: dict[str, Any] | None = None
    literary_quality: dict[str, Any] | None = None       # 新增：文学质量报告
    compliance_report: dict[str, Any] | None = None
    revision_instructions: dict[str, Any] | None = None
```

### 2.5 测试用例更新（P1）

新增测试覆盖：
- `test_agent_registry_includes_new_agents` - 验证Agent注册表完整性
- `test_memory_agent_basic` - MemoryAgent基础执行测试
- `test_memory_agent_format_character_states` - 角色状态格式化测试
- `test_memory_agent_format_empty_states` - 空状态处理测试
- `test_memory_agent_format_foreshadowing` - 伏笔格式化测试
- `test_quality_agent_basic` - QualityAgent基础执行测试
- `test_quality_agent_score_recalculation` - 分数重计算测试
- `test_quality_agent_grade_thresholds` - 等级阈值测试
- `test_quality_agent_should_retry` - 重试判断测试
- `test_quality_agent_dimension_analysis` - 维度分析测试

---

## 三、迭代前后对比

### 3.1 Agent体系对比
| 维度 | 迭代前 | 迭代后 |
|------|--------|--------|
| Agent数量 | 7个 | 9个（+MemoryAgent, +QualityAgent） |
| 叙事理论 | 无 | Dramatica四线叙事结构 |
| 记忆管理 | 无 | 跨章节角色状态/伏笔/世界观追踪 |
| 质量审计 | 单维审核 | 12维度质量审计 + SABCD等级 |
| 审核机制 | 单次审核 | 渐进式闭环 + 质量阈值自动重试 |

### 3.2 工作流对比
| 维度 | 迭代前 | 迭代后 |
|------|--------|--------|
| 流水线步骤 | 7步 | 9步（+质量审计+记忆追踪） |
| 章节处理 | 写→润→审→改 | 写→润→审→[质审→记忆]→改 |
| 质量控制 | 合规性审核 | 合规性+文学质量+Dramatica一致性 |
| 重试机制 | 合规重试 | 合规重试 + 质量阈值重试 |
| 状态管理 | 无跨章状态 | 记忆状态跨章累积 |

### 3.3 提示词质量对比
| 维度 | 迭代前 | 迭代后 |
|------|--------|--------|
| 角色设定 | 基础属性 | Dramatica原型+内在冲突+致命弱点 |
| 章纲结构 | 事件+情绪弧线 | +叙事线推进+路标事件+故事驱动 |
| 写作指导 | 风格指令 | +原型一致性+叙事线体现+冲突外化 |
| 审核维度 | 一致性+合规 | +Dramatica一致性+文学质量6维 |

---

## 四、文件变更清单

| 文件 | 变更类型 | 说明 |
|------|---------|------|
| `src/config/prompts.py` | **重写** | 全面升级所有Agent提示词，新增Memory/Quality提示词 |
| `src/agents/memory.py` | **新增** | MemoryAgent实现 |
| `src/agents/quality.py` | **新增** | QualityAgent实现 |
| `src/agents/__init__.py` | **修改** | 注册新Agent |
| `src/models/schemas.py` | **修改** | 扩展ReviewResult和WorkflowCreate |
| `src/workflow/engine.py` | **重写** | 集成新Agent，增强章节处理流水线 |
| `tests/test_agents.py` | **重写** | 新增10个测试用例覆盖新功能 |

---

## 五、核心竞争力提升

### 5.1 对标dramatica-flow-enhanced-v4的差距缩小
| 特性 | dramatica-flow-enhanced-v4 | 本系统V2.0 | 差距 |
|------|---------------------------|-----------|------|
| Dramatica理论集成 | ✅ 深度集成 | ✅ 四线叙事+角色原型+故事驱动 | 接近 |
| 审查闭环 | ✅ 渐进式审核 | ✅ 合规+质量+Dramatica三重审核 | 接近 |
| 记忆管理 | ✅ 跨章节追踪 | ✅ 角色状态+伏笔+世界观追踪 | 接近 |
| Agent数量 | 19个 | 9个 | 可进一步细分 |
| 外部反馈 | MiroFish集成 | 暂无 | 后续迭代 |

### 5.2 核心优势
1. **结构化叙事框架**：Dramatica理论的四线叙事确保故事结构完整
2. **智能质量控制**：12维度审计 + 自动重试机制确保内容质量
3. **跨章记忆一致性**：角色状态和伏笔的自动追踪避免前后矛盾
4. **渐进式审核闭环**：三重审核机制（合规+质量+叙事）确保内容安全与质量
5. **可配置的质量阈值**：用户可自定义质量标准，灵活控制输出质量

---

## 六、后续迭代规划

### 6.1 短期（1-2周）
- [ ] 流式API支持（WebSocket实时进度推送）
- [ ] 角色对话风格个性化模板
- [ ] 章节级编辑与重新生成能力

### 6.2 中期（1-2月）
- [ ] StyleAgent（风格一致性Agent）- 市场趋势驱动的风格适配
- [ ] ReaderAgent（读者反馈Agent）- 集成外部反馈闭环
- [ ] Agent进一步细分（从9个扩展到12-15个）
- [ ] 向量检索增强（Milvus集成优化）

### 6.3 长期（3-6月）
- [ ] 多模态输出（小说+漫画+有声书）
- [ ] 实时协作编辑
- [ ] 个性化创作助手模式
- [ ] A/B测试框架（不同风格/设定的效果对比）
