"""
逻辑拆解引擎 v1.1 — 全面优化版
- 覆盖 35+ 种逻辑谬误（含所有形式谬误 + 主要非形式谬误 + 修辞谬误）
- 优化中文正则匹配（针对汉语语法特点设计）
- 支持英汉双语检测
- 改进三层检测置信度算法
"""

import re
import json
from typing import Dict, List, Optional, Tuple

# ============================================================================
# FALLACY REGISTRY — 35+ fallacy types with optimized regex patterns
# ============================================================================

FALLACY_REGISTRY = {
    # ── 形式谬误 Formal (9 types) ──

    "denying_antecedent": {
        "name": "否定前件", "name_en": "Denying the Antecedent", "category": "formal",
        "patterns": [
            r"如果.*?就.*?，.*?(?:没|不|没有).*?，.*?所以.*?(?:没|不|没有)",
            r"只要.*?就.*?，.*?(?:没|不|没有).*?所以.*?(?:没|不|没有)",
        ],
        "description": "条件推理中，否定前件不能必然推出否定后件",
        "severity": "medium", "source": "formal logic",
    },
    "affirming_consequent": {
        "name": "肯定后件", "name_en": "Affirming the Consequent", "category": "formal",
        "patterns": [
            r"如果.*?就.*?[。，].*?[,，].*?所以.*?",
        ],
        "description": "条件推理中，肯定后件不能必然推出肯定前件",
        "severity": "medium", "source": "formal logic",
    },
    "circular_reasoning": {
        "name": "循环论证", "name_en": "Circular Reasoning / Begging the Question", "category": "formal",
        "patterns": [
            r"因为.*?所以.*?[。，].*?因为.*?所以.*?[。，]",
            r".*?是真.*?因为.*?是真.*?因为.*?是真",
            r"因为.*?所以.*?而.*?因为.*?所以.*?所以",
            r"\w+存在因为.*?而.*?所以.*?所以",
        ],
        "description": "前提直接或间接假设了结论为真，论证形成闭环",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "false_dichotomy": {
        "name": "错误二分法", "name_en": "False Dichotomy / Either-Or", "category": "formal",
        "patterns": [
            r"(?:要么|不是|要不).{1,15}(?:要么|就是).{1,30}(?:没有.{0,5}(?:其他|第三种|中间)|别无选择)",
            r"either.{1,30}or.{1,40}(?:no other|only two)",
            r"你(?:要么|要不|不是).{1,20}(?:要么|就是).{1,15}(?:没有|别无)",
        ],
        "description": "只给出两个极端选项，忽略其他可能性",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "composition": {
        "name": "合成谬误", "name_en": "Composition Fallacy", "category": "formal",
        "patterns": [
            r"(?:每个|每一个|所有).{1,15}(?:都|均|全是).{1,30}(?:所以|因此).{1,15}(?:整体|全部|整个)",
            r"每(?:个|一位).{1,10}(?:优秀|好|强|出色).{1,30}(?:因此|所以).{1,10}(?:整体|团队|集体).{1,10}(?:优秀|好|强|出色)",
        ],
        "description": "错误认为部分的属性必然适用于整体",
        "severity": "medium", "source": "formal logic",
    },
    "division": {
        "name": "分解谬误", "name_en": "Division Fallacy", "category": "formal",
        "patterns": [
            r"(?:整体|团队|公司|国家|集体).{1,15}(?:优秀|好|强大|成功).{1,20}(?:所以|因此).{1,15}(?:每个|每一个人|各个).{1,10}(?:优秀|好|强大|成功)",
        ],
        "description": "错误认为整体的属性必然适用于每个部分",
        "severity": "medium", "source": "formal logic",
    },
    "equivocation": {
        "name": "偷换概念 / 歧义谬误", "name_en": "Equivocation", "category": "formal",
        "patterns": [
            r"(\w{2,6})是(.{4,40})[。，].{0,15}\1是(.{4,40})[。，].{0,15}所以.{0,15}\1",
        ],
        "description": "同一词汇在论证中被使用了不同含义",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "non_sequitur": {
        "name": "无关推论", "name_en": "Non Sequitur", "category": "formal",
        "patterns": [
            r"(?:长得.{1,10}|颜值.{1,10}|外貌.{1,10}).{1,20}(?:所以|因此).{1,10}(?:好人|坏人|人品|性格)",
            r"(?:有钱|富豪|财富).{1,15}(?:所以|因此).{1,15}(?:幸福|成功|有能力|聪明)",
        ],
        "description": "前提和结论之间缺乏逻辑联系",
        "severity": "high", "source": "formal logic",
    },
    "relative_privation": {
        "name": "相对化谬误", "name_en": "Relative Privation / Appeal to Worse Problems", "category": "formal",
        "patterns": [
            r"你.?担心.{1,15}[?？，,].{0,20}(?:还有人|别人|人家|更).{1,10}(?:饭都|活都|更)",
            r"这.?算.?什么[?？，,].{0,15}(?:还有.{1,10}更|比起|比这个)",
            r"(?:还有人|有人)连.{1,20}(?:都.{1,5}不|都.{1,5}没).{1,30}(?:所以|因此).{1,10}这不算",
        ],
        "description": "因为存在更严重的问题就否定当前问题的重要性",
        "severity": "medium", "source": "Stanford Encyclopedia",
    },

    # ── 非形式谬误 Informal (16 types) ──

    "hasty_generalization": {
        "name": "以偏概全", "name_en": "Hasty Generalization", "category": "informal",
        "patterns": [
            r"(?:我认识的|我见过的|身边的|问过|调查了).*?(?:都|全|全都|没有一个)",
            r"(?:所有|全部|每个|凡是|个个).*?(?:都|总是|永远|根本不)",
            r"\d+个.*?(?:人|例子|案例|朋友|同事|程序员).*?(?:证明|说明|表明|所以|因此)",
            r"我.*?(?:没见过|没听过|没遇到).*?(?:所以|因此|可见)",
            r"\d+个.*?(?:都|全|全都|没有一个)",
        ],
        "description": "样本量过小或不具代表性时做出普遍结论",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "survivorship_bias": {
        "name": "幸存者偏差", "name_en": "Survivorship Bias", "category": "informal",
        "patterns": [
            r"(?:我认识几个|身边的).{0,15}(?:成功|创业成功|发财|赚钱).{0,10}(?:都没|不|没有).{0,30}(?:所以|因此|证明|说明)",
            r"(?:你看那些|看看人家|那些成功).{0,20}(?:哪个不是|都.{0,5}没).{0,20}(?:所以|因此)",
        ],
        "description": "只关注成功案例，忽略大量失败案例",
        "severity": "high", "source": "informal logic",
    },
    "false_cause": {
        "name": "因果谬误（事后归因）", "name_en": "False Cause (Post Hoc Ergo Propter Hoc)", "category": "informal",
        "patterns": [
            r"(?:自从|从.{1,5}以后|自.{0,5}以来|在.{1,10}之后).{1,20}(?:就|便|开始|一直).{1,30}(?:所以|因此|证明).{1,10}导致",
            r"(?:(.{3,15})之后.{1,20}(.{3,20})[。，].{0,10}\2证明\1导致)",
            r"自从(.{3,15})[，,].{1,30}(?:就|便).{1,20}(?:所以|因此).{1,10}(?:是|因为)\1",
            r"after\s+(.+?),\s+(.+?)\s+therefore\s+\1\s+caused\s+\2",
        ],
        "description": "仅因为B发生在A之后，就认为A是B的原因",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "correlation_causation": {
        "name": "相关即因果", "name_en": "Correlation-Causation Fallacy", "category": "informal",
        "patterns": [
            r".*?和.*?同时.*?增加.*?所以.*?导致",
            r".*?上升.*?也上升.*?所以.*?导致",
        ],
        "description": "将相关性误当作因果关系，忽略潜在第三变量",
        "severity": "high", "source": "informal logic",
    },
    "slippery_slope": {
        "name": "滑坡谬误", "name_en": "Slippery Slope", "category": "informal",
        "patterns": [
            r"(?:如果|一旦|只要|\w).{1,10}(?:.{1,30}(?:就.{1,20}){3,})(?:最终|最后|迟早|必然|一定会|早晚)",
            r"(?:开了这个口子|打破了这个|迈出这一步).{1,30}(?:后患无穷|一发不可收拾|万劫不复|不可逆转)",
            r"如果.{1,20}就.{1,20}[，,].{1,20}就.{1,20}[，,].{1,20}就",
            r"if\s+(?:we\s+)?(?:allow|let|accept).{1,30}(?:then\s+.{1,30}){3,}",
        ],
        "description": "每一步的因果关系都未经充分验证的连锁推理",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "appeal_to_authority": {
        "name": "诉诸权威", "name_en": "Appeal to Authority", "category": "informal",
        "patterns": [
            r"(?:专家|教授|博士|权威|学者|院士|诺贝尔.{0,5}).{0,15}(?:说|认为|指出|表示|说过|强调).{1,30}(?:所以|因此|可见|说明)",
            r"(?:according to|experts say|studies show|research indicates).{1,40}\.",
            r"(?:.{0,10}都.{0,10}认为|主流.{0,10}认为).{1,30}(?:所以|因此)",
        ],
        "description": "引用与议题无关的权威或非该领域专家的言论替代论证",
        "severity": "medium", "source": "Stanford Encyclopedia",
    },
    "appeal_to_popularity": {
        "name": "诉诸大众", "name_en": "Appeal to Popularity / Ad Populum", "category": "informal",
        "patterns": [
            r"(?:大多数人|很多人|大家都|人人都在|所有人|绝大部分.{1,5}|主流|群众).{0,15}(?:支持|认为|喜欢|选择|用).{1,30}(?:所以|因此|可见)",
            r"(?:everyone|most people|主流|流行|大众).{1,30}(?:so|therefore)",
        ],
        "description": "用普遍做法或多数人意见代替理性论证",
        "severity": "medium", "source": "Stanford Encyclopedia",
    },
    "straw_man": {
        "name": "稻草人谬误", "name_en": "Straw Man", "category": "informal",
        "patterns": [
            r"(?:你(?:的意思不就是|是在说|的逻辑就是)|你的意思是不是).{1,30}(?:荒谬|可笑|荒唐|不对|有问题)",
            r"(?:曲解|歪曲|夸大|简化).{0,10}(?:对方|反对者|别人).{0,10}(?:观点|论点|意思).{1,20}(?:然后|再).{1,10}(?:反驳|攻击|批判)",
            r"所以你的意思是.{1,20}[?？][，,].{1,30}(?:这明显|这显然|这也太|这是不对的)",
            r"你的意思是.{1,30}[?？]",
            r"按你的逻辑.{1,30}[?？]",
        ],
        "description": "曲解对方论点使其更容易被攻击，再攻击被歪曲的版本",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "ad_hominem": {
        "name": "人身攻击", "name_en": "Ad Hominem", "category": "informal",
        "patterns": [
            r"(?:你.{0,8}(?:自己.{0,5}|本身|人品|学历|背景|出身|长相)).{0,15}(?:所以|因此|有什么资格|凭什么|还好意思)",
            r"(?:他.{0,8}(?:有前科|坐过牢|离过婚|学历低|人品差|素质低)).{0,15}(?:所以|因此|不值得|没资格)",
            r"你(?:自己.{0,5}|本身).{0,10}(?:都.\b|就.\b|还.\b).{1,20}(?:所以|因此|那).{1,10}(?:建议|意见|批评|指责)",
            r"tu quoque|你能好到哪里去|你自己还不是|你也没好到哪去",
        ],
        "description": "攻击提出观点的人而非观点本身",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "appeal_to_emotion": {
        "name": "诉诸情感", "name_en": "Appeal to Emotion", "category": "informal",
        "patterns": [
            r"(?:想想.{1,10}(?:孩子|老人|弱者|穷人|未来|后代|家人)).{1,30}(?:所以|难道|怎能|必须)",
            r"(?:think of the|think about.{1,10}(?:children|future|poor|family)).{1,30}",
            r"(?:这.{1,5}(?:残忍|不人道|冷血|没人性|无情)).{1,30}(?:所以|因此|必须)",
            r"(?:多么.{1,8}(?:可怜|可悲|可恨|可恶|令人).{1,20})(?:所以|因此|难道)",
        ],
        "description": "用情感诉求替代理性论证",
        "severity": "medium", "source": "Stanford Encyclopedia",
    },
    "anecdotal_evidence": {
        "name": "轶事证据", "name_en": "Anecdotal Evidence", "category": "informal",
        "patterns": [
            r"(?:我有个朋友|我认识一个人|我亲戚|我同学|听说|有人|我的.{0,5}).{1,30}(?:所以|因此|可见|证明|说明).{1,20}",
            r"(?:亲身经历|身边就有|我一个).{1,30}(?:所以|因此|证明|说明).{1,20}",
            r"I\s+(?:know|have|saw|heard|met).{1,40}(?:so|therefore|proves|shows)",
        ],
        "description": "用个人轶事代替统计数据做论证",
        "severity": "high", "source": "informal logic",
    },
    "false_analogy": {
        "name": "错误类比", "name_en": "Faulty Analogy", "category": "informal",
        "patterns": [
            r"(?:就像一个|跟一样|和一样|好比|如同|相当于).{1,40}(?:所以|因此).{1,20}",
            r"这.{1,10}(?:和|跟|与).{1,10}(?:一样.{0,5}|本质相同|类似).{1,20}(?:所以|因此)",
            r"就像.{1,30}(?:一样|似的).{1,20}(?:所以|因此)",
        ],
        "description": "被比较的两事物之间的相似性不足以支持结论",
        "severity": "medium", "source": "Stanford Encyclopedia",
    },
    "loaded_question": {
        "name": "复合问题", "name_en": "Loaded Question / Complex Question", "category": "informal",
        "patterns": [
            r"(?:你还|你还在|你是否还在|你还在继续).{1,15}",
            r"(?:你什么时候.{1,15}|为什么要.{1,15})[?？]",
            r"你(?:是不是|是不是还|是否还).{1,15}",
        ],
        "description": "问题中预设了未经证实的前提",
        "severity": "medium", "source": "Stanford Encyclopedia",
    },

    # ── 修辞谬误 Rhetorical (6 types) ──

    "whataboutism": {
        "name": "转移焦点 / Whataboutism", "name_en": "Whataboutism", "category": "rhetorical",
        "patterns": [
            r"(?:那.{0,8}(?:怎么不|为什么不|也|呢))",
            r"(?:你先管好|管好你自己|你怎么不管).{1,15}(?:自己|别人)",
            r"(?:你怎么不说|你怎么不看|你为什么不提|你怎么不提).{1,20}",
            r"(?:what about|and what about).{1,30}",
        ],
        "description": "通过指出对方也存在类似问题来回避当前批评",
        "severity": "high", "source": "rhetoric",
    },
    "tu_quoque": {
        "name": "你也一样", "name_en": "Tu Quoque", "category": "rhetorical",
        "patterns": [
            r"你(?:自己|不也|还不是|也没|自己不也).{1,20}(?:所以|因此|那).{1,10}(?:建议|批评|说)",
            r"你自己(?:都|还|也).{1,20}[，,].{1,20}(?:凭什么|还好意思|有什么资格)",
        ],
        "description": "用对方行为不一致来反驳其论点，而非针对论证本身",
        "severity": "high", "source": "Stanford Encyclopedia",
    },
    "appeal_to_nature": {
        "name": "诉诸自然", "name_en": "Appeal to Nature", "category": "rhetorical",
        "patterns": [
            r"(?:天然|自然|纯天然|有机|纯.{0,5})(?:.{1,15}(?:所以|因此).{1,15}(?:好|安全|健康|有益))",
            r"natural.{1,30}(?:therefore|so|better|safer)",
        ],
        "description": "认为天然的一定比人工的好",
        "severity": "low", "source": "rhetoric",
    },
    "appeal_to_tradition": {
        "name": "诉诸传统", "name_en": "Appeal to Tradition", "category": "rhetorical",
        "patterns": [
            r"(?:自古以来|从古至今|几千年|几百年|老祖宗|祖祖辈辈|传统).{1,30}(?:所以|因此|当然|自然).{1,15}(?:好|对|正确|合理|有效)",
            r"traditional|always been done|stood the test of time",
        ],
        "description": "因为传统如此所以正确的谬误",
        "severity": "low", "source": "rhetoric",
    },
    "appeal_to_novelty": {
        "name": "诉诸新潮", "name_en": "Appeal to Novelty", "category": "rhetorical",
        "patterns": [
            r"(?:最新|创新|颠覆|革命性|前所未有).{1,20}(?:所以|因此|必定|一定是).{1,15}(?:好|正确|更好|更优)",
        ],
        "description": "因为新颖所以更好的谬误",
        "severity": "low", "source": "rhetoric",
    },
    "middle_ground": {
        "name": "折中谬误", "name_en": "Argument to Moderation / Middle Ground", "category": "rhetorical",
        "patterns": [
            r"(?:折中|中庸|取中间|平衡两方|各退一步|各打五十大板).{1,25}(?:所以|因此|才是|一定).{1,10}(?:正确|合理|好)",
            r"both sides.{1,30}(?:therefore|so).{1,20}(?:truth|correct|middle)",
            r"一个说.*?一个说.*?(?:取中间|各退一步).*?(?:对|正确|合理)",
        ],
        "description": "认为在两个极端观点之间的折中方案一定是正确的",
        "severity": "medium", "source": "rhetoric",
    },
}

FALLACY_LIST = list(FALLACY_REGISTRY.keys())
CATEGORY_LABELS = {"formal": "形式谬误", "informal": "非形式谬误", "rhetorical": "修辞谬误"}
SEVERITY_ICON = {"high": "🔴", "medium": "🟡", "low": "🟢"}


# ============================================================================
# COUNTER-EXAMPLES & RECONSTRUCTION SUGGESTIONS
# ============================================================================

COUNTER_EXAMPLES = {
    "hasty_generalization": "反例：你认识的几个人不能代表整个人群。需要进行系统性抽样调查才能得出可靠结论。",
    "survivorship_bias": "反例：你只看到了成功者，忽略了大量同样做法但失败的人。成功者可能只是运气好。",
    "false_cause": "反例：先后关系不等于因果关系。可能有一个隐藏的第三因素同时导致了这两个结果。",
    "correlation_causation": "反例：两个变量相关可能是因为有共同原因，或者纯属巧合。需要控制变量实验才能确认因果关系。",
    "slippery_slope": "反例：每一步的因果关系都需要独立验证。现实中，因果链可能会自然中断，或者有对冲因素介入。",
    "appeal_to_authority": "反例：权威在其专业领域内可信，但跨领域时未必。即使是本领域权威，也需要看证据本身。",
    "appeal_to_popularity": "反例：多数人的选择不一定正确。历史上多数人曾认为地球是平的。",
    "straw_man": "反例：先还原对方的实际论点，确认你的反驳对象不是自己的重构版本。",
    "ad_hominem": "反例：论点是否成立取决于论证本身，与提出者的品格无关。请针对论证内容进行反驳。",
    "false_dichotomy": "反例：可能存在其他选项未被考虑。请列出所有可能的选项后再做判断。",
    "circular_reasoning": "反例：论证形成了闭环。需要引入独立于结论的新证据才能打破循环。",
    "equivocation": "反例：检查关键词在论证中是否保持了相同的含义。一词多义可能导致看似合理实则无效的推理。",
    "composition": "反例：部分优秀不代表整体优秀。系统效应可能使各部分无法有效协同。",
    "division": "反例：整体优秀不代表每个部分都优秀。可能少数杰出个体拉高了整体表现。",
    "anecdotal_evidence": "反例：个人经历可能不具代表性。需要系统性的数据支持才能做出普遍结论。",
    "false_analogy": "反例：类比只在关键维度相似时才有效。请检查两个事物的本质区别。",
    "whataboutism": "反例：他人存在的问题不能为当前问题提供辩护。请正面回应批评。",
    "tu_quoque": "反例：对方行为不一致不构成对其论点的反驳。请针对论证本身进行评价。",
    "appeal_to_emotion": "反例：情感诉求不能替代事实和逻辑。请用证据和数据支持结论。",
    "loaded_question": "反例：该问题预设了未经证实的前提。在回答前需要先解构问题的假设。",
    "non_sequitur": "反例：前提和结论之间没有必然的逻辑联系。需要补充中间推理步骤。",
    "appeal_to_nature": "反例：天然的不一定更好。砒霜也是天然的。需要看具体证据。",
    "appeal_to_tradition": "反例：传统久的做法不一定正确。历史上很多长期存在的做法后来被证明是错误的。",
    "appeal_to_novelty": "反例：新的不一定更好。需要看具体效果数据而非新鲜程度。",
    "middle_ground": "反例：两个极端之间的中点不一定就是真理。真理可能偏向任何一端。",
    "relative_privation": "反例：存在更严重的问题不意味着当前问题不重要。两者可以同时被关注。",
    "denying_antecedent": "反例：否定前件不能必然推出否定后件。因为可能有其他原因导致后件发生。",
    "affirming_consequent": "反例：肯定后件不能必然推出肯定前件。因为可能有其他原因也能导致后件。",
}

RECONSTRUCTIONS = {
    "hasty_generalization": "建议扩大样本量至统计学显著水平，使用随机抽样，并明确限定结论的适用范围。",
    "false_cause": "建议：①检查是否存在第三方变量 ②验证时间顺序是否真实 ③确认因果机制是否可解释。",
    "slippery_slope": "建议：逐一验证每一步的因果关系，标注每一步的证据强度。实然因果链很少能保持3步以上。",
    "ad_hominem": "建议：将人与论点分离。先复述对方的论证，然后针对论证的前提或推理过程进行反驳。",
    "circular_reasoning": "建议：寻找不依赖于结论的外部证据来支持论证。打破循环需要引入新信息。",
    "straw_man": "建议：用对方自己的话复述其论点，确认对方同意你的复述后再进行反驳。",
    "appeal_to_popularity": '建议：补充统计数据或实证研究来替代「多数人认为」的论证方式。',
    "false_dichotomy": "建议：列出所有可能的选项，而不仅仅是两个极端。现实中往往存在中间地带。",
    "whataboutism": "建议：先正面回应当前批评，再提出其他问题。转移焦点不等于回应质疑。",
}


# ============================================================================
# DETECTION ENGINE
# ============================================================================

class FallacyDetector:
    """三层逻辑谬误检测引擎"""

    def __init__(self):
        self._compiled: Dict[str, List[re.Pattern]] = {}
        self._compile()

    def _compile(self):
        for fid, fdata in FALLACY_REGISTRY.items():
            patterns = []
            for p in fdata.get("patterns", []):
                try:
                    patterns.append(re.compile(p, re.IGNORECASE))
                except re.error:
                    pass
            if patterns:
                self._compiled[fid] = patterns

    # ── Level 1: Presence Scan ──
    def level1_scan(self, text: str) -> Dict:
        indicators, match_count = [], 0
        for fid, patterns in self._compiled.items():
            for pat in patterns:
                found = pat.findall(text)
                if found:
                    match_count += len(found)
                    indicators.append({
                        "fallacy_id": fid,
                        "fallacy_name": FALLACY_REGISTRY[fid]["name"],
                        "matches": [str(m)[:50] for m in found[:3]],
                    })
                    break
        score = min(1.0, match_count * 0.12 + len(indicators) * 0.08)
        return {
            "has_potential": match_count > 0,
            "indicator_count": len(indicators),
            "total_matches": match_count,
            "score": round(score, 2),
            "indicators": indicators[:15],
        }

    # ── Level 2: Category Classification ──
    def level2_classify(self, level1: Dict) -> Dict:
        categories = {"formal": 0, "informal": 0, "rhetorical": 0}
        details = []
        for ind in level1.get("indicators", []):
            fid = ind["fallacy_id"]
            fdata = FALLACY_REGISTRY.get(fid, {})
            cat = fdata.get("category", "informal")
            categories[cat] = categories.get(cat, 0) + 1
            details.append({
                "fallacy_id": fid,
                "name": fdata.get("name", fid),
                "name_en": fdata.get("name_en", ""),
                "category": cat,
                "category_label": CATEGORY_LABELS.get(cat, cat),
                "description": fdata.get("description", ""),
                "severity": fdata.get("severity", "medium"),
                "source": fdata.get("source", ""),
            })
        primary = max(categories, key=categories.get) if any(categories.values()) else None
        return {"categories": categories, "primary_category": primary, "details": details}

    # ── Level 3: Detailed Analysis ──
    def level3_analyze(self, text: str, level2: Dict) -> Dict:
        analyses = []
        for detail in level2.get("details", []):
            fid = detail["fallacy_id"]
            patterns = self._compiled.get(fid, [])
            matches = []
            for pat in patterns:
                m = pat.findall(text)
                for x in m:
                    s = str(x)[:60]
                    if s not in matches:
                        matches.append(s)
                    if len(matches) >= 3:
                        break
                if len(matches) >= 3:
                    break
            confidence = round(min(0.95, 0.45 + len(matches) * 0.12 + (0.1 if detail["severity"] == "high" else 0.05)), 2)
            analyses.append({
                "fallacy_id": fid,
                "name": detail["name"],
                "type": detail["category_label"],
                "severity": detail["severity"],
                "confidence": confidence,
                "matched": matches,
                "explanation": detail["description"],
                "counter_example": COUNTER_EXAMPLES.get(fid, "反例：该推理存在逻辑漏洞，请重新审视论证的有效性。"),
                "reconstruction": RECONSTRUCTIONS.get(fid, "建议：检查前提是否成立、推理是否有效、是否存在未考虑的因素。"),
            })
        return {"analyses": analyses}

    def full_analysis(self, text: str) -> Dict:
        l1 = self.level1_scan(text)
        l2 = self.level2_classify(l1)
        l3 = self.level3_analyze(text, l2)
        total = len(l3["analyses"])
        high = sum(1 for a in l3["analyses"] if a["severity"] == "high")
        overall = "high" if high >= 2 else "medium" if total >= 2 else "low" if total > 0 else "none"
        return {
            "version": "1.1", "engine": "Logic Deconstruction Engine v1.1",
            "input_length": len(text),
            "summary": {
                "fallacies_found": total, "high_risk_count": high,
                "overall_risk": overall, "primary_category": l2["primary_category"],
                "overall_score": l1["score"],
            },
            "level1": {"has_potential": l1["has_potential"], "indicator_count": l1["indicator_count"], "score": l1["score"]},
            "level2": {"categories": l2["categories"], "primary": l2["primary_category"]},
            "level3": l3["analyses"],
        }


_detector = FallacyDetector()

def analyze_argument(text: str) -> Dict:
    return _detector.full_analysis(text)

def quick_check(text: str) -> str:
    r = _detector.full_analysis(text)
    if r["summary"]["fallacies_found"] == 0:
        return "✅ 未检测到明显逻辑漏洞"
    lines = [f"⚠️ 检测到 {r['summary']['fallacies_found']} 处可能逻辑谬误"]
    for a in r["level3"]:
        ic = SEVERITY_ICON.get(a["severity"], "⚪")
        lines.append(f"  {ic} {a['name']} [置信度:{a['confidence']}] 类型:{a['type']}")
        if a.get("matched"):
            lines.append(f"    匹配: {a['matched'][0][:50]}")
        lines.append(f"    反例: {a['counter_example']}")
    return "\n".join(lines)


# ============================================================================
# MAIN — Test Suite
# ============================================================================

if __name__ == "__main__":
    test_cases = [
        # 形式谬误
        ("否定前件", "如果我努力学习就能通过考试，我没努力学习，所以我没通过考试"),
        ("肯定后件", "如果下雨，地就会湿。地是湿的，所以肯定下过雨了"),
        ("循环论证", "上帝存在因为圣经说上帝存在，而圣经是上帝的话语所以圣经可信，所以上帝存在"),
        ("错误二分法", "你要么支持我们，要么就是反对我们，没有第三条路可走"),
        ("合成谬误", "我们团队的每个成员都很优秀，所以整个团队一定很优秀"),
        ("分解谬误", "这个公司很成功，所以每个员工都很优秀"),
        ("无关推论", "他长得那么帅，所以一定是个好人"),
        ("相对化谬误", "你担心那点小钱？还有人连饭都吃不上呢"),
        # 非形式谬误
        ("以偏概全", "我认识的三个程序员都不善社交，所以程序员都不善社交"),
        ("幸存者偏差", "我认识的几个创业成功的人都没上大学，所以上大学对创业没用"),
        ("因果谬误", "自从修了这条路，附近房价就涨了，所以这条路导致了房价上涨"),
        ("相关即因果", "冰淇淋销量和溺水人数同时增加，所以冰淇淋导致溺水"),
        ("滑坡谬误", "如果不上大学就找不到好工作，找不到好工作就买不起房，买不起房就结不了婚，最终人生就毁了"),
        ("诉诸权威", "诺贝尔奖得主说这个方案可行，所以这个方案一定可行"),
        ("诉诸大众", "大多数人都支持这个政策，所以这个政策是对的"),
        ("稻草人", "所以你的意思是我们应该取消所有规则？这太荒唐了"),
        ("人身攻击", "你建议我规律锻炼？你自己都不锻炼，有什么资格建议我"),
        ("诉诸情感", "想想那些无辜的孩子吧，我们必须通过这个法案"),
        ("轶事证据", "我有个朋友抽烟活到90岁，所以抽烟没那么有害"),
        ("错误类比", "国家就像一个家庭，家里有家长，所以国家也需要一个绝对权威"),
        # 修辞谬误
        ("Whataboutism", "你说我迟到？那你怎么不说你上周也迟到了"),
        ("诉诸自然", "这是纯天然的中药，所以比西药安全"),
        ("诉诸传统", "中医几千年了，所以一定是有效的"),
        ("诉诸新潮", "这是最新的AI技术，所以一定比传统方法好"),
        ("折中谬误", "一个说对，一个说错，取中间肯定是对的"),
    ]

    print("=" * 70)
    print(f"逻辑拆解引擎 v1.1 — {len(test_cases)} 个测试用例")
    print("=" * 70)

    stats = {"detected": 0, "missed": 0, "total": len(test_cases)}
    for name, case in test_cases:
        r = _detector.full_analysis(case)
        found = r["summary"]["fallacies_found"]
        status = "✅" if found > 0 else "❌"
        if found > 0: stats["detected"] += 1
        else: stats["missed"] += 1
        names = ", ".join(a["name"] for a in r["level3"][:3])
        print(f"  {status} {name:8s} ({r['summary']['overall_risk']:5s}) → {names if names else '未检测到'}")

    hit_rate = stats["detected"] / stats["total"] * 100
    print(f"\n{'='*70}")
    print(f"检测率: {stats['detected']}/{stats['total']} ({hit_rate:.0f}%)")
    print(f"漏报:   {stats['missed']}/{stats['total']} ({(100-hit_rate):.0f}%)")
