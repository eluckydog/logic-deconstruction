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
    # ── 理科陷阱 Subject Traps (math/phys/chem/bio) ──
    "math_distractor": {
        "name": "多余条件干扰", "name_en": "Distractor Condition", "category": "subject",
        "patterns": [
            r"(?:有|买了|给了|拿了).{1,15}(?:又|还|另外).{1,10}(?:.*?).{0,20}(?:问|求).{1,10}(?:一共|总共|多少)",
            r"(?:给了.{1,10}剩下的|无关|多余|用不到).{1,20}(?:条件|数据|数字)",
        ],
        "description": "题目中包含了计算不需要的多余条件，可能误导学生把它用进公式",
        "severity": "medium", "source": "math education",
        "hint": "注意题目里哪个条件是计算中用不到的",
    },
    "math_unit_trap": {
        "name": "单位混淆", "name_en": "Unit Confusion", "category": "subject",
        "patterns": [
            r"\d+[米千米公里].{1,15}\d+[厘米毫米分米]",
            r"\d+[小时时].{1,15}\d+[分钟分秒]",
            r"\d+[千克公斤].{1,15}\d+[克毫克吨]",
            r"(?:米/秒|m/s).{1,15}(?:千米/时|km/h)",
            r"(?:mol/L|摩尔/升).{1,15}(?:%|百分比|质量分数)",
        ],
        "description": "题目中单位不统一，需要先换算再计算",
        "severity": "high", "source": "math education",
        "hint": "检查所有数据的单位是否一致，先换算再计算",
    },
    "math_order_trap": {
        "name": "运算顺序陷阱", "name_en": "Operation Order Trap", "category": "subject",
        "patterns": [
            r"(?:先.{1,5}(?:加|减).{1,10}再.{1,5}(?:乘|除))|(?:先.{1,5}(?:乘|除).{1,10}再.{1,5}(?:加|减))",
            r"\d+[+\-]\d+[×x*]\d+|\d+[×x*]\d+[+\-]\d+",
        ],
        "description": "加减乘除混合运算中运算顺序影响结果，需遵循先乘除后加减",
        "severity": "medium", "source": "math education",
        "hint": "先乘除后加减，有括号先算括号里的",
    },
    "physics_reference_frame": {
        "name": "参照系混淆", "name_en": "Reference Frame Confusion", "category": "subject",
        "patterns": [
            r"(?:相对.{1,10}(?:速度|运动)|以.{1,6}为参照|参照系|参考系)",
            r"(?:地面上看|车里看|飞机上看).{1,15}(?:速度|运动|静止)",
        ],
        "description": "运动是相对的，不同参照系下物体的速度不同",
        "severity": "high", "source": "physics education",
        "hint": "明确参照系：描述运动必须先说'以什么为参照'",
    },
    "physics_vector_ignore": {
        "name": "矢量方向忽略", "name_en": "Vector Direction Ignored", "category": "subject",
        "patterns": [
            r"(?:力|速度|加速度|位移).{1,10}(?:大小|数值).{1,20}(?:方向|矢量)",
            r"(?:合力|分力).{1,15}(?:方向|角度|夹角)",
            r"(?:向东|向西|向南|向北|向上|向下).{1,15}(?:力|速度|加速度|位移)",
        ],
        "description": "力/速度/加速度是矢量，不仅有大小还有方向，忽略方向会导致错误",
        "severity": "high", "source": "physics education",
        "hint": "注意方向！矢量不能只算大小，还要考虑方向",
    },
    "physics_formula_scope": {
        "name": "公式适用条件", "name_en": "Formula Applicability", "category": "subject",
        "patterns": [
            r"(?:欧姆定律|U=IR|I=U/R).{1,20}(?:非纯电阻|电动机|电解)",
            r"(?:P=UI|W=UIt|Q=I²Rt).{1,20}(?:非纯电阻|电动机|电解)",
            r"(?:自由落体|h=½gt²).{1,20}(?:空气阻力|阻力|摩擦)",
            r"(?:理想|不计.{1,5}(?:阻力|摩擦|空气)).{1,20}(?:实际|真实|现实)",
        ],
        "description": "物理公式有严格的适用条件，超出范围直接套用会产生错误",
        "severity": "high", "source": "physics education",
        "hint": "检查这个公式的适用条件：题目的情境是否满足",
    },
    "chem_reaction_condition": {
        "name": "反应条件忽略", "name_en": "Reaction Condition Ignored", "category": "subject",
        "patterns": [
            r"(?:点燃|加热|高温|催化剂|通电|光照).{1,10}(?:反应|生成|产生)",
            r"(?:需要|必须|要不要).{1,10}(?:加热|催化剂|点燃|高温|通电)",
            r"(?:常温|室温).{1,15}(?:不反应|稳定|无法)",
        ],
        "description": "化学反应通常需要特定条件（加热/催化剂/通电等），忽略条件会导致对反应的错误判断",
        "severity": "high", "source": "chemistry education",
        "hint": "这个反应需要什么条件？题目中给条件了吗？",
    },
    "chem_state_matter": {
        "name": "物质状态混淆", "name_en": "State of Matter Confusion", "category": "subject",
        "patterns": [
            r"(?:气体|g|气).{1,10}(?:体积|L|升).{1,15}(?:液体|固体|l|s)",
            r"(?:沉淀|↓|固体析出).{1,20}(?:气体|↑|挥发)",
            r"标准状况.{1,20}(?:气体|22\.4|摩尔体积)",
        ],
        "description": "气体摩尔体积22.4L/mol只在标准状况下适用，且只对气体",
        "severity": "high", "source": "chemistry education",
        "hint": "22.4L/mol只适用于标准状况下的气体，检查物质状态",
    },
    "chem_yield_calc": {
        "name": "化学计量数错误", "name_en": "Stoichiometry Error", "category": "subject",
        "patterns": [
            r"(?:配平|化学计量|系数).{1,20}(?:mol|摩尔|物质的量)",
            r"\d+\s*[A-Z][a-z]?\d*\s*[+]\s*\d+\s*[A-Z][a-z]?\d*\s*[=→]",
        ],
        "description": "化学方程式的系数决定了各物质的量比，忽略系数直接计算会出错",
        "severity": "high", "source": "chemistry education",
        "hint": "先检查方程式是否配平，再看系数比",
    },
    "bio_causation": {
        "name": "生物因果误判", "name_en": "Biological Causation Fallacy", "category": "subject",
        "patterns": [
            r"为了.{1,30}(?:所以|因此).{1,20}(?:长|变|获得|进化|演化|长出)",
            r"(?:用进废退|获得性遗传|拉马克).{1,20}(?:进化|演化)",
        ],
        "description": "进化不是'为了适应'而主动发生的，而是自然选择的结果。拉马克的用进废退学说已被现代进化论否定",
        "severity": "high", "source": "biology education",
        "hint": "进化是自然选择的结果，不是'为了适应'而主动改变的",
    },
    "bio_control_group": {
        "name": "对照组缺失", "name_en": "Missing Control Group", "category": "subject",
        "patterns": [
            r"(?:实验|实验组).{0,10}(?:没有|缺少|无|缺).{1,10}(?:对照组|对照实验|比较|对比)",
            r"(?:没有对比|没有对照|缺少对比|单一实验|缺对照组|缺对比)",
            r"(?:缺.{0,3}(?:什么|对比|对照)|不知道.{0,5}(?:好不好|有没有效))",
        ],
        "description": "科学实验需要对照组与实验组对比，才能排除其他因素的干扰",
        "severity": "high", "source": "biology education",
        "hint": "这个实验有对照组吗？没有对照就无法排除其他因素的影响",
    },
    "bio_sample_size": {
        "name": "样本量过小（生物实验）", "name_en": "Small Sample Size (Bio)", "category": "subject",
        "patterns": [
            r"只(?:用|有|做).{0,5}(?:\d|[一两三四五六七八九几]).{0,5}(?:只|个|株|片|次|只小白鼠|只小鼠)",
            r"(?:样本|样品).{1,5}(?:太少|不足|不够|过少|太小|少)",
            r"做了.{1,5}(?:一次|一遍).{0,10}就.{0,10}(?:下结论|断定|确定|得出)",
            r"只用了.{0,10}就.{0,10}(?:下结论|得出结论|认定)",
        ],
        "description": "生物实验中样本量过小会导致结论不可靠，需要足够的重复",
        "severity": "high", "source": "biology education",
        "hint": "样本量足够吗？一次实验的结果可能有偶然性",
    },
    # ── 数学陷阱补充 ──
    "math_lost_root": {
        "name": "方程失根陷阱", "name_en": "Lost Root in Equation", "category": "subject",
        "patterns": [
            r"(?:两边.{1,5}除以|同除|同除以).{1,15}(?:未知数|x|X|字母|a|b|k)",
            r"(?:约去|消去).{1,10}(?:x|未知数|公因子).{1,20}(?:失根|漏解|少解)",
        ],
        "description": "方程两边同除以含未知数的式子可能丢失根，应移项后提取公因式",
        "severity": "high", "source": "math education",
        "hint": "不要直接除以未知数！移项后提取公因式才不会失根",
    },
    "math_domain_trap": {
        "name": "函数定义域陷阱", "name_en": "Function Domain Trap", "category": "subject",
        "patterns": [
            r"(?:定义域|取值范围).{1,20}(?:分母|根号|对数|0)",
            r"(?:忽略|忘记|不考虑).{1,10}(?:定义域|取值范围).{1,20}(?:代入|求解)",
            r"分母为.{1,10}(?:根|解|代入)",
        ],
        "description": "忽略函数定义域直接代入计算会导致错误，需先确认自变量的允许范围",
        "severity": "high", "source": "math education",
        "hint": "先考虑定义域再计算——分母≠0，根号内≥0，真数>0",
    },
    "math_geo_auxiliary": {
        "name": "几何辅助线误区", "name_en": "Geometry Auxiliary Line Error", "category": "subject",
        "patterns": [
            r"(?:作.{1,5}辅助线|连接.{1,5}|延长.{1,5}|过.{1,5}作).{1,30}(?:证明|求证)",
            r"(?:辅助线|辅助).{1,10}(?:改变|变化|不对|错了|错)",
        ],
        "description": "添加辅助线可能改变原图形的性质，需确保辅助线不改变已知条件",
        "severity": "medium", "source": "math education",
        "hint": "辅助线只能在已知条件允许的范围内添加，不能凭空创造等量关系",
    },
    "math_gambler_fallacy": {
        "name": "赌徒谬误（概率误判）", "name_en": "Gambler's Fallacy", "category": "subject",
        "patterns": [
            r"(?:连续.{1,10}次.{1,10}(?:正面|反面|红|黑|中|不中)).{1,20}(?:下次|下一次|接下来).{1,10}(?:概率|更大|更小|应该)",
            r"(?:都.{1,5}次.{1,5}没中.{1,10}下次|已经.{1,5}次了.{1,10}该)",
        ],
        "description": "独立事件的概率不受之前结果影响，'连续多次没中下次概率更大'是错误的",
        "severity": "high", "source": "math education",
        "hint": "每次独立事件的概率都是一样的，之前的結果不会影响下一次",
    },
    "math_stat_misuse": {
        "name": "统计指标误用", "name_en": "Statistical Measure Misuse", "category": "subject",
        "patterns": [
            r"(?:平均.{1,5}(?:工资|收入|分|成绩)).{1,20}(?:中位数|众数)",
            r"(?:用平均数|平均.{1,5}代表).{1,20}(?:偏态|极端值|异常)",
            r"平均.{1,10}(?:高|多).{1,20}(?:所以|因此).{1,15}(?:大多数|大家|人人)",
        ],
        "description": "平均数容易受极端值影响，偏态分布时应使用中位数或众数",
        "severity": "medium", "source": "math education",
        "hint": "有极端值时用中位数比平均数更合理",
    },
    # ── 物理陷阱补充 ──
    "physics_energy_misuse": {
        "name": "能量守恒误用", "name_en": "Energy Conservation Misuse", "category": "subject",
        "patterns": [
            r"(?:能量守恒|机械能守恒).{1,20}(?:摩擦|阻力|发热|内能)",
            r"(?:忽略.{1,5}(?:摩擦|阻力|热能).{1,15}(?:能量|做功|守恒)",
        ],
        "description": "能量守恒需要在明确系统边界的前提下使用，有摩擦时机械能不守恒",
        "severity": "high", "source": "physics education",
        "hint": "先明确系统边界，有摩擦力时机械能不守恒，但总能量守恒",
    },
    "physics_circuit_trap": {
        "name": "电路判断陷阱", "name_en": "Circuit Analysis Trap", "category": "subject",
        "patterns": [
            r"(?:短路|短接|断路|开路).{1,15}(?:电流|电压|灯泡|电阻)",
            r"(?:电流|电路).{1,10}(?:走|通过|绕过).{1,15}(?:导线|灯泡).{1,15}(?:短路|断路)",
            r"(?:电流.{1,5}(?:走|流|通过).{1,15}(?:导线|开关).{1,10}(?:短路|绕过))",
        ],
        "description": "短路时电流走导线不走用电器，断路时整个回路没有电流",
        "severity": "high", "source": "physics education",
        "hint": "画出电流路径：短路时电流走导线不经过用电器",
    },
    "physics_float_pressure": {
        "name": "浮力压强混淆", "name_en": "Buoyancy vs Pressure Confusion", "category": "subject",
        "patterns": [
            r"(?:浮力|漂浮|悬浮|下沉).{1,15}(?:液体压强|深度|密度)",
            r"(?:压强.{1,10}(?:越大|越小).{1,15}(?:浮力|漂浮|沉))",
        ],
        "description": "浮力取决于排开液体的体积和液体密度，与深度无关（完全浸没后）",
        "severity": "high", "source": "physics education",
        "hint": "浮力用F=ρgV排计算，不是用P=ρgh，不要和液体压强搞混",
    },
    "physics_float_trap2": {
        "name": "浮力深度误判", "category": "subject",
        "patterns": [r"深度.{1,15}(?:压强|压力).{1,20}(?:浮力)"],
        "description": "完全浸没后浮力与深度无关",
        "severity": "high", "source": "physics education",
        "hint": "浮力只看排开液体体积",
    },
    "physics_ideal_model": {
        "name": "理想模型陷阱", "name_en": "Ideal Model Trap", "category": "subject",
        "patterns": [
            r"(?:光滑|不计.{1,5}(?:摩擦|阻力)|轻杆|轻绳|轻质|理想).{1,20}(?:实际|真实|现实)",
            r"(?:忽略.{1,10}(?:摩擦|阻力|空气).{1,20}(?:实际|现实中|真实)",
        ],
        "description": "理想化条件（光滑、轻质等）只在题目假设下成立，实际情况需考虑额外因素",
        "severity": "high", "source": "physics education",
        "hint": "注意题目的理想化条件（光滑/轻杆等），现实中这些条件不成立",
    },
    "physics_induction": {
        "name": "电磁感应误判", "name_en": "Electromagnetic Induction Trap", "category": "subject",
        "patterns": [
            r"(?:楞次定律|增反减同|来拒去留).{1,20}(?:方向|判断|感应电流)",
            r"(?:右手定则|左手定则).{1,15}(?:判断.{1,10}(?:方向|电流|力))",
        ],
        "description": "楞次定律'增反减同'判断感应电流方向，注意区分左右手定则的使用场景",
        "severity": "high", "source": "physics education",
        "hint": "发电机用右手定则(右手发电)，电动机用左手定则(左手电动)",
    },
    "physics_induction2": {
        "name": "定则混淆", "category": "subject",
        "patterns": [r"左手定则.{1,15}(?:发电机|感应)"],
        "description": "发电机用右手定则不是左手",
        "severity": "high", "source": "physics education",
        "hint": "发电右手，电动左手",
    },
    # ── 化学陷阱补充 ──
    "chem_redox": {
        "name": "氧化还原误判", "name_en": "Redox Misjudgment", "category": "subject",
        "patterns": [
            r"(?:化合价|价态).{1,15}(?:升降|升高|降低|变化).{1,20}(?:氧化|还原|氧化剂|还原剂)",
            r"化合价.{1,10}(?:升高|降低).{1,20}(?:氧化|还原)",
            r"(?:失电子|得电子).{1,15}(?:氧化|还原|氧化剂|还原剂)",
        ],
        "description": "升失氧（化合价升高、失电子、被氧化、是还原剂），降得还相反",
        "severity": "high", "source": "chemistry education",
        "hint": "口诀：升(化合价)失(电子)氧(被氧化)还(是还原剂)，降得还得反过来",
    },
    "chem_redox2": {
        "name": "氧化还原判断", "category": "subject",
        "patterns": [r"化合价.{1,10}(?:升高|降低).{1,20}(?:氧化|还原)"],
        "description": "化合价升高是被氧化作还原剂",
        "severity": "high", "source": "chemistry education",
        "hint": "升失氧还，降得还氧",
    },
    "chem_ion_coexist": {
        "name": "离子共存陷阱", "name_en": "Ion Coexistence Trap", "category": "subject",
        "patterns": [
            r"(?:离子.{1,10}(?:共存|反应|沉淀|气体|水)).{1,20}(?:H\+|OH\-|CO₃|SO₄|Cl\-|Ag\+|Ba²\+|Ca²\+)",
            r"(?:不能共存|无法共存|反应生成).{1,15}(?:沉淀|气体|水)",
        ],
        "description": "离子共存判断需考虑是否生成沉淀、气体或水，以及溶液的酸碱性",
        "severity": "high", "source": "chemistry education",
        "hint": "离子共存的三个条件：不生成沉淀、不生成气体、不生成水",
    },
    "chem_isomer": {
        "name": "同分异构体遗漏", "name_en": "Isomer Counting Trap", "category": "subject",
        "patterns": [
            r"(?:同分异构|异构体).{1,20}(?:多少|几种|几个|数量)",
            r"(?:C\d+H\d+|C\d+H\d+O\d+|分子式为).{1,20}(?:同分异构|异构体)",
        ],
        "description": "同分异构体计数容易漏数和重复，需按碳链骨架→官能团位置→官能团类型顺序系统分析",
        "severity": "high", "source": "chemistry education",
        "hint": "有序思考：碳链异构→位置异构→官能团异构，一步步来不跳步",
    },
    "chem_electrochem": {
        "name": "电化学混淆", "name_en": "Electrochemistry Confusion", "category": "subject",
        "patterns": [
            r"(?:原电池|电解池|电解).{1,20}(?:正负|阴|阳|极|电极)",
            r"(?:负极.{1,10}(?:氧化|失去)|正极.{1,10}(?:还原|得到))",
        ],
        "description": "原电池负极失电子发生氧化反应，电解池阳极失电子发生氧化反应",
        "severity": "high", "source": "chemistry education",
        "hint": "原电池：负(极)氧(化)——负极失电子被氧化。电解池：阳(极)氧(化)——阳极失电子被氧化",
    },
    "chem_equilibrium": {
        "name": "化学平衡误用", "name_en": "Chemical Equilibrium Misuse", "category": "subject",
        "patterns": [
            r"(?:勒夏特列|平衡移动|平衡常数).{1,20}(?:减弱|抵消|不变|改变)",
            r"(?:加压.{1,15}(?:平衡|反应|移动).{1,15}(?:向|方向))",
        ],
        "description": "勒夏特列原理的'减弱'≠'抵消'，平衡移动只能减弱改变不能完全抵消",
        "severity": "high", "source": "chemistry education",
        "hint": "勒夏特列原理：平衡只能'减弱'外界改变，不能'抵消'",
    },
    "chem_organic_rxn": {
        "name": "有机反应混淆", "name_en": "Organic Reaction Confusion", "category": "subject",
        "patterns": [
            r"(?:取代|加成|消去|聚合).{1,10}(?:反应|区别|判断|类型)",
            r"(?:光照.{1,10}(?:取代|Cl₂|溴)|催化剂.{1,10}(?:加成|加氢))",
        ],
        "description": "取代反应是一换一，加成反应是加双键/三键上，消去反应是小分子脱去",
        "severity": "high", "source": "chemistry education",
        "hint": "取代(一换一) vs 加成(加进去) vs 消去(脱出来)",
    },
    # ── 生物陷阱补充 ──
    "bio_photosynthesis": {
        "name": "光合呼吸混淆", "name_en": "Photosynthesis vs Respiration", "category": "subject",
        "patterns": [
            r"(?:光合作用|呼吸作用).{1,20}(?:原料|产物|CO₂|O₂|二氧化碳|氧气)",
            r"(?:白天.{1,10}(?:光合|呼吸).{1,15}(?:CO₂|二氧化碳|O₂|氧气))",
        ],
        "description": "光合作用吸收CO₂释放O₂（需光），呼吸作用吸收O₂释放CO₂（时刻进行）",
        "severity": "high", "source": "biology education",
        "hint": "光合作用是CO₂→O₂(白天)，呼吸作用是O₂→CO₂(24小时)",
    },
    "bio_cell_division": {
        "name": "细胞分裂混淆", "name_en": "Cell Division Confusion", "category": "subject",
        "patterns": [
            r"(?:有丝分裂|减数分裂|减.{1,3}分裂).{1,20}(?:染色体|DNA|同源|联会)",
            r"(?:染色体数目.{1,15}(?:减半|不变|加倍).{1,15}(?:分裂|细胞))",
        ],
        "description": "有丝分裂染色体数目不变，减数分裂染色体数目减半（同源染色体分离）",
        "severity": "high", "source": "biology education",
        "hint": "有丝分裂(体细胞)：染色体数不变。减数分裂(生殖细胞)：染色体数减半",
    },
    "bio_genetics": {
        "name": "遗传系谱误判", "name_en": "Genetic Pedigree Misjudgment", "category": "subject",
        "patterns": [
            r"(?:显性|隐性|伴性|常染色体|X染色体).{1,20}(?:遗传|基因|性状|致病)",
            r"(?:无中生有|有中生无).{1,15}(?:显性|隐性|遗传)",
        ],
        "description": "无中生有为隐性，有中生无为显性；伴X隐性遗传男患者多于女患者",
        "severity": "high", "source": "biology education",
        "hint": "无中生有(正常父母生患病孩子)=隐性，有中生无(患病父母生正常孩子)=显性",
    },
    "bio_ecosystem": {
        "name": "生态系统能量误判", "name_en": "Ecosystem Energy Trap", "category": "subject",
        "patterns": [
            r"(?:能量.{1,5}(?:传递|流动|效率).{1,15}(?:10%|百分之十|营养级|食物链)",
            r"(?:食物链.{1,15}(?:能量|数量|个体)).{1,20}(?:越多|越少|递减)",
        ],
        "description": "能量传递效率10%指能量，不是个体数量。营养级越高能量越少但个体数量不一定",
        "severity": "high", "source": "biology education",
        "hint": "10%是能量传递效率，不是数量。营养级越高能量越少，但个体数不一定",
    },
    "bio_immunity": {
        "name": "免疫反应混淆", "name_en": "Immune Response Confusion", "category": "subject",
        "patterns": [
            r"(?:体液免疫|细胞免疫|B细胞|T细胞|抗体|抗原).{1,20}(?:区别|不同|作用)",
            r"(?:免疫.{1,10}(?:方式|类型).{1,15}(?:B细胞|T细胞|抗体))",
        ],
        "description": "体液免疫B细胞产生抗体对付细胞外病原体，细胞免疫T细胞直接攻击被感染细胞",
        "severity": "high", "source": "biology education",
        "hint": "体液免疫(B细胞+抗体)→对付细胞外的敌人。细胞免疫(T细胞)→对付被感染的细胞",
    },
}

# Apply patches
try:
    _PATCH = {
        "math_stat_patch": {"name": "平均误读","category": "subject","patterns": [r"平均.{1,10}(?:高|多).{1,20}(?:所以|因此).{1,15}(?:大多)"],"description": "平均数易受极端值影响","severity": "medium","source": "math edu"},
        "physics_energy_patch": {"name": "忽略摩擦","category": "subject","patterns": [r"忽略.{0,10}(?:摩擦|阻力).{0,20}(?:机械能|能量|守恒)"],"description": "忽略摩擦时机械能不守恒","severity": "high","source": "physics edu"},
        "chem_redox_patch": {"name": "氧化还原","category": "subject","patterns": [r"化合价.{1,10}(?:升高|降低).{1,20}(?:氧化|还原)"],"description": "化合价升高被氧化作还原剂","severity": "high","source": "chem edu"},
        "bio_eco_patch": {"name": "营养级误判","category": "subject","patterns": [r"营养级.{1,10}(?:越高|越低).{1,15}(?:数量|个数|个体)"],"description": "能量传递效率≠数量","severity": "high","source": "bio edu"},
    }
    for k, v in _PATCH.items():
        FALLACY_REGISTRY[k] = v
except Exception:
    pass

FALLACY_LIST = list(FALLACY_REGISTRY.keys())
# ── 理科陷阱补丁（简化模式，覆盖短句测试用例）──
_FALLACY_PATCH = {
    "math_stat_patch": {"name": "平均误读","category": "subject","patterns": [r"平均.{1,10}(?:高|多).{1,20}(?:所以|因此).{1,15}(?:大多数|大家)"],"description": "平均数易受极端值影响","severity": "medium","source": "math edu"},
    "physics_energy_patch": {"name": "忽略摩擦","category": "subject","patterns": [r"忽略.{0,10}(?:摩擦|阻力).{0,20}(?:机械能|能量|守恒)"],"description": "忽略摩擦时机械能不守恒","severity": "high","source": "physics edu"},
    "chem_redox_patch": {"name": "氧化还原","category": "subject","patterns": [r"化合价.{1,10}(?:升高|降低).{1,20}(?:氧化|还原)"],"description": "化合价升高被氧化作还原剂","severity": "high","source": "chem edu"},
    "bio_eco_patch": {"name": "营养级误判","category": "subject","patterns": [r"营养级.{1,10}(?:越高|越低).{1,15}(?:数量|个数|个体)"],"description": "能量传递效率≠数量","severity": "high","source": "bio edu"},
}
for k, v in _FALLACY_PATCH.items():
    FALLACY_REGISTRY[k] = v

# ── 营销号套路 Clickbait Detection ──
_CLICKBAIT_RULES = {
    "cb_shock_title": {
        "name": "震惊体标题", "name_en": "Shock Bait Title", "category": "clickbait",
        "patterns": [
            r"震惊[！!]|惊呆[！!]|出大事[了！!]|疯传[！!]|彻底炸[了锅！!]|万万没想到",
            r"紧急通知[：:]|紧急提醒[：:]|紧急扩散|刚刚曝光|刚刚传出|最新曝光",
            r"突然宣布[！!]|突然爆炸[！!]|真的不敢相信|令人难以置信|完全出乎意料",
        ],
        "description": "使用过度夸张的震惊词汇吸引点击，制造虚假的紧迫感和稀缺感",
        "severity": "medium", "source": "clickbait detection",
    },
    "cb_moral_blackmail": {
        "name": "道德绑架", "name_en": "Moral Blackmail", "category": "clickbait",
        "patterns": [
            r"不转不是中国人|是中国人就转|是中国人.{1,10}(?:就|才|一定要|必须)",
            r"为了家人.{1,10}(?:一定|必须|请|转发|收藏)",
            r"为了.{1,5}(?:孩子|父母|老人|健康).{1,10}(?:一定|必须|转|收藏|看)",
            r"功德无量|积德|行善.{1,10}(?:转发|传)",
            r"你的一次转发.{1,15}(?:救|帮|功德|爱心|温暖)",
        ],
        "description": "利用道德、爱国或亲情进行情感绑架，诱导转发而非基于内容价值",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_fake_urgency": {
        "name": "虚假紧迫感", "name_en": "False Urgency", "category": "clickbait",
        "patterns": [
            r"再不看[就没了就来不及了晚了]|马上删|即将删除|本{0,2}(?:文|视频|内容).{0,5}删除",
            r"倒计时|最后.{1,5}(?:天|小时|机会)|错过.{1,5}(?:后悔|可惜|损失)",
            r"抓紧.{1,5}(:?时间|机会|收藏|转)|别怪我没提醒|删前速看",
            r"刚刚.{1,5}删[除了]?[！!]|被删.{1,5}(:?前|之前)|快.{1,5}(:?收|转|看)",
        ],
        "description": "制造虚假的时间紧迫感，诱导读者不假思索地转发或点击",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_pseudo_science": {
        "name": "伪科学措辞", "name_en": "Pseudo-Science Bait", "category": "clickbait",
        "patterns": [
            r"科学家终于.{1,15}(?:发现|证实|公布|研究|找到)",
            r"医生警告|医院.{1,10}(?:秘密|内幕|不说|隐藏)",
            r"99[%％]的人.{1,10}(?:不知道|都错了|都误解|都忽略了)",
            r"诺贝尔.{0,5}(?:奖|得主).{1,15}(?:说|研究|发现|证实|公布)",
            r"很多人.{1,10}(?:不知道|都错了|都误解).{1,15}(?:原来是|是因为|竟然)",
            r"哈佛|剑桥|牛津|MIT.{1,10}(?:研究|发现|证实|公布)",
            r"秘密被{0,5}(?:公开|揭露|曝光|泄露)|终于有人说了|内部流出",
        ],
        "description": "引用模糊的权威来源（'科学家'、'医生'）或数据（'99%'）制造虚假可信度",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_emotion_manipulation": {
        "name": "情绪操控", "name_en": "Emotion Manipulation", "category": "clickbait",
        "patterns": [
            r"看哭[了了]?[ 0-9]*.{0,3}人|感动[了了]?[ 0-9]*[亿千万]|泪崩[！!]|泪目[！!]",
            r"太.{1,6}了[！!]|看{0,2}完.{1,5}(?:哭|沉默|震惊|沸腾|燃)",
            r"全场.{1,5}(:?哭|泪|掌声|起立|沸腾|沉默|震撼)",
            r"(?:全场|让).{1,5}(?:亿万人|无数人|所有人).{1,10}(?:哭了|感动|泪目|沉默|沸腾)",
            r"愤怒[！!]|心寒[！!]|残忍[！!]|可怕[！!]",
        ],
        "description": "刻意放大情绪刺激，利用愤怒、悲伤、恐惧等情感驱动传播而非理性分析",
        "severity": "medium", "source": "clickbait detection",
    },
    "cb_absolutism": {
        "name": "绝对化断言", "name_en": "Absolute Assertion", "category": "clickbait",
        "patterns": [
            r"凡是.{1,20}(?:都|一定|必然|绝对)",
            r"从来.{1,10}(?:没有|不可能|不会|都是)",
            r"永远.{1,10}(?:不会|不可能|都|都是)",
            r"一定.{1,15}(?:会|是|有|能).{1,15}(?:这.{0,5}|即.{0,5}|毫.{0,5})",
            r"绝对.{1,10}(?:不能|不会|不可能|是|有)",
        ],
        "description": "使用绝对化措辞（'凡是''从来''永远'）将复杂问题简化为非黑即白的断言",
        "severity": "medium", "source": "clickbait detection",
    },
    "cb_number_simplify": {
        "name": "数字玄学简化", "name_en": "Numerical Simplification", "category": "clickbait",
        "patterns": [
            r"(?:只需|做到|学会|掌握|牢记|守住|坚持).{0,3}[一二三四五六七八九十\d].{0,8}(?:步|点|招|个|法|天|条|句)",
            r"[一二三四五六七八九十\d]个.{0,5}(?:方法|技巧|习惯|秘诀|信号|迹象|征兆|特征)",
            r"为什么.{0,15}[?？].{0,20}原因.{1,5}(?:竟然|终于|原来是|是.{0,5}这)",
            r"终于.{1,10}(?:找到|发现|知道|明白|搞懂).{1,10}(?:原因|真相|答案|方法)",
        ],
        "description": "用数字将复杂问题简化为'三步''五招'，暗示有捷径可走，忽略真实复杂性",
        "severity": "medium", "source": "clickbait detection",
    },
    "cb_conspiracy": {
        "name": "阴谋论措辞", "name_en": "Conspiracy Language", "category": "clickbait",
        "patterns": [
            r"他们不敢让你.{1,5}(?:知道|看到|听到)|真相被.{1,5}(?:掩盖|隐藏|封锁|删除)",
            r"幕后.{1,10}(?:真相|黑幕|秘密|内幕)|不能说的秘密|不敢说的真相",
            r"谁.{1,5}(?:都|也).{1,5}(?:不想让你|不愿意.{1,5}|害怕.{1,5})知道",
            r"电视台.{1,10}(?:不敢播|禁播|封杀)|被.{1,5}(?:封杀|禁播|下架)的.{1,10}",
            r"细思极恐|深挖.{1,10}发现|背后的真相|隐藏.{1,10}秘密",
        ],
        "description": "暗示存在'被掩盖的真相'，利用信息不对称制造怀疑和传播动力",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_health_anxiety": {
        "name": "健康焦虑造谣", "name_en": "Health Anxiety Bait", "category": "clickbait",
        "patterns": [
            r"千万别.{1,5}(?:吃|喝|买|碰|做|去|再)",
            r"致癌|致.{0,5}(?:癌|命|死|毒)|毒性.{1,5}(?:是.{1,5}倍|堪比|超过)",
            r"再.{1,5}(?:吃|喝|做|用).{1,10}(?:你的.{1,5}(?:身体|健康|肝|肾|胃)就.{1,5})",
            r"(?:这种|这些|这个东西).{1,15}(?:致癌|有毒|致死|要命)(?:[！!]|$) ",
            r"比.{1,10}(?:砒霜|毒药|氰化钾).{1,10}(?:毒|厉害|可怕)",
        ],
        "description": "利用健康焦虑和恐惧传播未经证实的健康谣言，'致癌''毒性是XX倍'缺乏科学依据",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_fake_success": {
        "name": "成功学毒鸡汤", "name_en": "Success Porn", "category": "clickbait",
        "patterns": [
            r"(?:做到|学会|掌握|拥有).{1,10}(?:这.{0,5}|以.{0,5}).{1,10}(?:月入|年入|赚|财富|成功)",
            r"穷人.{1,15}(?:因为|所以|之所以|都|就是)|富人.{1,15}(?:因为|所以|之所以|都|就是)",
            r"(?:圈子|格局|认知|人脉|层次).{0,10}(?:决定|决定了|影响|说明)",
            r"你的.{0,5}(?:圈子|社交|人脉|格局|认知).{0,10}(?:决定|决定了|影响|说明)",
        ],
        "description": "将成功或贫穷简单归因于单一因素（圈子、格局、认知），忽视系统性社会因素",
        "severity": "medium", "source": "clickbait detection",
    },
    "cb_gender_bait": {
        "name": "性别对立挑动", "name_en": "Gender Division Bait", "category": "clickbait",
        "patterns": [
            r"女人.{1,10}(?:一定要|必须|就该|就应该).{1,15}(?:这样.{0,5}|才.{0,5})",
            r"男人.{1,10}(?:一定要|必须|就该|就应该).{1,15}(?:这样.{0,5}|才.{0,5})",
            r"嫁给.{1,10}(?:这样的.{0,10}|这几种.{0,10}).{1,10}(?:才是|就|一定)",
            r"找.{0,5}(?:对象|老公|老婆|男人|女人).{1,15}(?:这.{0,5}|就.{0,5}|才.{0,5})",
            r"好男人.{1,10}(?:都|就|一定|必须)|好女人.{1,10}(?:都|就|一定|必须)",
        ],
        "description": "利用性别刻板印象制造对立情绪，用'好男人/好女人就应该'等僵化标准划分人群",
        "severity": "medium", "source": "clickbait detection",
    },
    "cb_fomo_missing_out": {
        "name": "错失恐惧引导", "name_en": "Fear of Missing Out", "category": "clickbait",
        "patterns": [
            r"别.{1,5}(?:买|做|去|吃|用).{1,15}(?:原因竟是|看了就.{0,5}|后悔.{0,5})",
            r"很多人.{0,12}(?:不知道|还不|没发现)",
            r"为什么.{1,20}[?？].{1,20}(?:这个.{0,5}|这些.{0,5})",
            r"看完.{1,10}(?:你就|你再|你.{0,5}|你才.{0,5})",
        ],
        "description": "利用'别人都知道就你不知道'的心理制造焦虑，驱动点击和信息消费",
        "severity": "low", "source": "clickbait detection",
    },
    "cb_false_dichotomy_bait": {
        "name": "非黑即白陷阱", "name_en": "False Dilemma Bait", "category": "clickbait",
        "patterns": [
            r"要么.{1,20}要么.{1,20}(?:没有|不存在|别无)",
            r"世界.{1,5}(?:上|中).{1,10}(?:只.{1,5}|就.{1,5})(?:两种|一种|一类)",
            r"不是.{1,15}就是.{1,15}[^。？！!]{0,5}(?:不|没有)",
            r"只有.{1,15}(?:才|才能).{1,15}(?:没有|不存在|别无)",
        ],
        "description": "将复杂问题简化为两个极端选项，抑制读者对中间地带和多元方案的思考",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_vague_authority": {
        "name": "模糊权威引用", "name_en": "Vague Authority", "category": "clickbait",
        "patterns": [
            r"据.{1,6}(?:介绍|了解|透露|报道|统计|调查)",
            r"相关.{1,6}(?:专家|人士|部门|机构|研究).{1,10}(?:表示|指出|认为|透露|分析)",
            r"业内.{1,6}(?:人士|专家|分析|透露|爆料)",
            r"(?:消息|知情).{1,3}(?:人士|人).{1,10}(?:透露|爆料|称|表示)",
        ],
        "description": "使用'据相关人士''业内专家'等模糊来源冒充权威，读者无法追溯原始出处",
        "severity": "high", "source": "clickbait detection",
    },
    "cb_anecdotal_evidence_bait": {
        "name": "个例代替统计", "name_en": "Anecdotal Evidence Bait", "category": "clickbait",
        "patterns": [
            r"我有个.{1,15}(?:得了|做了|去了|用了).{1,20}(?:就好了|结果|发现|所以|因此|可见|说明)",
            r"我.{0,3}(?:就.{0,3}|亲身|自己|本人).{1,20}(?:经历了|体验了|试了|做了).{1,15}(?:就|结果|发现|没想到)",
            r"我有一个朋友.{1,30}所以|身边.{1,15}都.{1,10}所以",
        ],
        "description": "用个例故事代替统计数据，'我有个朋友'式的轶事不具备统计显著性",
        "severity": "high", "source": "clickbait detection",
    },
}

for k, v in _CLICKBAIT_RULES.items():
    FALLACY_REGISTRY[k] = v

# ── 对立煽动话术 Polarization Rhetoric ──
# 通用修辞操控模式，涵盖身份对立、道德二元论、沉默即帮凶、局外人构建等
_POLARIZATION_RULES = {
    "pol_silence_complicity": {
        "name": "沉默即帮凶", "name_en": "Silence as Complicity", "category": "polarization",
        "patterns": [
            r"沉默(?:就是|便是|即|等于).{1,10}(?:帮凶|共犯|纵容|支持|默认)",
            r"不(?:说话|发声|表态|站出来).{1,15}(?:就是|等于|意味着|说明).{1,10}(?:支持|同意|默认|帮凶)",
            r"你.{0,5}(?:不.{0,5}(?:站|说|表)).{1,10}(?:就.{1,10}对立面|就是.{1,10}帮凶|就是.{1,10}敌人)",
        ],
        "description": "将沉默等同于支持对立面，剥夺中立和不表态的空间，制造要么支持要么是敌人的二元压迫",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_false_moral_dichotomy": {
        "name": "道德二元对立", "name_en": "Moral Binary Framing", "category": "polarization",
        "patterns": [
            r"(?:正义.{1,5}邪恶|光明.{1,5}黑暗|进步.{1,5}落后|文明.{1,5}野蛮|善良.{1,5}邪恶)",
            r"站在.{1,10}(?:正义|正确|历史.{1,5}|文明).{1,10}(?:一边|一方|这边)",
            r"这是.{1,10}(?:正义|良知|人性).{1,15}(?:之战|之争|的问题)",
            r"在.{1,10}(?:正义|错误|正确).{1,10}(?:面前|这一边|那一边).{1,15}(?:没有.{1,10}空间|必须选)",
        ],
        "description": "将复杂社会问题简化为善恶/正义vs邪恶的二元对立，暗示中间立场是不道德的选择",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_group_labeling": {
        "name": "群体标签化", "name_en": "Group Labeling", "category": "polarization",
        "patterns": [
            r"(?:你们.{1,5}|那些|某些|这些).{0,8}(?:人|群体|分子|势力|派).{1,20}(?:永远|总是|从来|根本|从来就)",
            r"(?:所谓的|那些所谓的|自称).{1,10}(?:精英|进步|自由|正义|文明|卫士)",
            r"(?:思想|精神|道德|文化).{1,5}(?:有问题|不正确|堕落|沦丧|败坏)",
            r"(?:某某|某|那些).{1,8}(?:势力|集团|派别|圈子).{1,15}(?:在.{1,10}操纵|在.{1,10}控制|背后|暗中)",
        ],
        "description": "用笼统标签替代具体分析，将异见群体污名化为'某某分子'或'某某势力'，拒绝承认群体内部的多样性",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_us_vs_them": {
        "name": "我们vs他们构建", "name_en": "Us vs Them Framing", "category": "polarization",
        "patterns": [
            r"(?:我们.{1,5}(?:必须|要|一定).{1,15}(?:他们|那些人|对方).{1,10}(?:永远|从来|根本))",
            r"(?:他们(?:想|要|试图|企图).{1,20}(?:我们.{1,5}(?:必须|要|一定).{1,10}捍卫|我们.{1,5}不能))",
            r"(?:谁.{1,5}(?:不.{1,5}我们|反对我们|质疑我们).{1,15}(?:谁.{1,5}(?:就是|便是|即)))",
            r"不是.{1,15}(?:就是我们.{1,5}的敌人|就是我们的对手|就是在对立面)",
            r"(?:瓦解|颠覆|破坏|推翻).{1,15}(?:我们|我们的).{0,15}(?:必须|要|一定).{0,10}(?:捍卫|保卫|守护|抵抗)",
            r"(?:想|要|企图).{1,10}(?:打败|消灭|摧毁|瓦解|颠覆|破坏).{1,10}(?:他们|对方|敌人)",
        ],
        "description": "构建'我们vs他们'的敌我对立，将对方描绘成威胁以凝聚己方支持，抑制理性对话和妥协空间",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_victim_narrative": {
        "name": "受害者叙事动员", "name_en": "Victim Narrative Mobilization", "category": "polarization",
        "patterns": [
            r"(?:还在.{1,10}(?:忍|沉默|忍受|等待|受苦).{1,15}(?:吗[？?]|么[？?]|到什么时候)",
            r"(?:够了|忍够了|不能再.{1,10}(?:忍|沉默|等)|再也无法.{1,10}(?:忍受|容忍))",
            r"(?:难道.{1,20}(?:不是.{1,10}吗[？?]|就.{1,10}吗[？?]|不.{1,10}吗[？?]))",
            r"(?:还要.{1,15}(?:多久|到什么时候|等到何时).{1,15}(?:才|才能|才肯))",
        ],
        "description": "构建'我们是受害者'的叙事框架，用'还要忍多久''难道不是'等反问式修辞激发情绪，将复杂问题简化为'反抗vs忍受'的二元选择",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_outsider_danger": {
        "name": "局外人威胁论", "name_en": "Outsider Threat Framing", "category": "polarization",
        "patterns": [
            r"(?:外来|境外|外部|外国).{1,5}(?:势力|力量|干涉|干预|渗透|影响).{1,15}(?:破坏|颠覆|渗透|瓦解|操控)",
            r"(?:背后.{1,5}(?:有.{1,5}|被.{1,5})).{1,10}(?:境外|外国|外部|外来).{1,15}(?:操纵|支持|指使|控制|煽动)",
            r"(?:挑拨|煽动|撺掇|蛊惑).{1,15}(?:群众|民众|人民|公众|我们.{0,5})",
            r"(?:引起|制造|挑起).{1,10}(?:矛盾|对立|冲突|分裂|仇恨)",
        ],
        "description": "将内部矛盾归因于外部势力操纵，依赖'有人挑拨''境外煽动'等不可验证的外部归因，避免面对问题的真实根源",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_inevitability": {
        "name": "历史必然性话术", "name_en": "Historical Inevitability", "category": "polarization",
        "patterns": [
            r"(?:历史.{1,5}(?:的.{0,5}|车轮|潮流|趋势).{1,10}(?:不可阻挡|必将|必然|不会改变|不会逆转))",
            r"(?:时代的|历史的|大势).{1,10}(?:潮流|趋势|方向).{1,10}(?:不可.{1,5}(?:阻挡|逆转|改变)|浩浩荡荡)",
            r"(?:风暴|浪潮|洪流).{1,10}(?:已经来临|正在到来|即将席卷|势不可挡)",
            r"(?:觉醒|反抗|行动)的.{1,10}(?:号角|浪潮|序幕).{1,15}(?:已经.{1,5}(?:吹响|拉开|开始))",
        ],
        "description": "将特定行动或变革包装为'不可阻挡的历史潮流'，利用历史决定论暗示不参与就是逆历史潮流，压制理性审慎的讨论",
        "severity": "medium", "source": "polarization rhetoric",
    },
    "pol_chain_reaction": {
        "name": "连锁反应恐吓", "name_en": "Chain Reaction Scare", "category": "polarization",
        "patterns": [
            r"(?:今天.{1,10}明天.{1,10}|如果.{1,10}那么.{1,10}就会.{1,10}|一旦.{1,10}就会.{1,10})",
            r"这个.{1,5}(?:口子|先例|头).{1,10}(?:一.{1,5}(?:开|松|放).{1,10}(?:就.{1,10}不可.{1,5}|后患.{1,10}|一发不可收拾))",
            r"(?:一个.{1,5}倒下.{1,10}千万个.{1,5}站起来|星星之火.{1,10}燎原)",
            r"(?:病毒式|雪崩式|骨牌效应|连锁反应|多米诺骨牌).{1,15}(?:蔓延|扩散|传播|效应)",
        ],
        "description": "用'星星之火可以燎原''一个倒下千万站起'等连锁反应叙事放大单一事件的象征意义，将局部问题包装成系统性危机的起点",
        "severity": "medium", "source": "polarization rhetoric",
    },
    "pol_purity_test": {
        "name": "立场纯度检验", "name_en": "Purity Test Framing", "category": "polarization",
        "patterns": [
            r"(?:真(?:正|心).{0,5}(?:关心|在乎|热爱|支持|拥护).{1,10}(?:就.{1,10}|才.{1,10}|一定会|应该))",
            r"(?:如果你.{1,10}(?:真.{1,5}|真的).{1,10}(?:在乎|关心|爱|支持|拥护).{1,15}(?:就.{1,10}|那么.{1,10}|请.{1,10})",
            r"(?:只有.{1,10}(?:才.{1,10}|才.{1,10})).{1,20}(?:才是.{1,10}|才算.{1,10}|才能.{1,10})",
            r"(?:不敢|不愿意|不{0,3}敢).{1,10}(?:就是.{1,5}|说明你.{1,5}|证明你.{1,5})(?:心虚|有问题|不够|不纯)",
        ],
        "description": "设置'真正的XX就应该'的纯度标准，将不符合标准的人排除在群体之外，用'不敢就是心虚'循环论证压制质疑",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_slippery_tolerance": {
        "name": "姑息纵容滑坡", "name_en": "Tolerance Slippery Slope", "category": "polarization",
        "patterns": [
            r"(?:今天.{1,5}(?:容忍|纵容|允许|放过).{1,10}(?:明天|下次|将来).{1,10}(?:就会|就会.{1,10}|将.{1,10}))",
            r"(?:容忍|纵容).{1,10}(?:就是.{1,5}|等于.{1,5}|意味着).{1,15}(?:放纵|鼓励|支持|为.{1,10}开脱)",
            r"(?:对.{1,10}(?:宽容|容忍|妥协).{1,15}(?:就是对.{1,10}残忍|就是对.{1,10}不负责|就是.{1,10})",
            r"(?:妥协|让步|宽容).{1,20}(?:只会.{1,10}|就是.{1,10}|意味着.{1,10})(?:得寸进尺|变本加厉|纵容)",
        ],
        "description": "用'今天容忍明天就会得寸进尺'的滑坡论证，将妥协让步等同于纵容，否定任何渐进对话的可能性",
        "severity": "high", "source": "polarization rhetoric",
    },
    "pol_monopoly_virtue": {
        "name": "道德垄断话术", "name_en": "Virtue Monopoly", "category": "polarization",
        "patterns": [
            r"(?:懂.{1,5}|明白.{1,5}|理解.{1,5}).{1,5}(?:吗[？?]|么[？?])",
            r"(?:你们永远.{1,5}(?:不会.{1,5}|无法.{1,5})).{1,15}(?:理解|明白|懂|体会|感受)",
            r"(?:站.{1,5}(?:着|在.{1,5}).{1,5}(?:说话不腰疼|不懂.{1,5}|不.{1,5}理解).{1,10}(?:没有.{1,10}(?:资格|立场)))",
            r"(?:只有.{1,10}(?:经历.{1,5}|亲历.{1,5}|身处.{1,5}).{1,15}(?:才.{1,5}(?:有资格|才懂|才能真正))",
            r"你(?:没|不).{0,10}(?:经历|体会|感受|体验).{1,15}(?:永远|根本|不可能|无法).{1,10}(?:懂|理解|明白|知道)",
        ],
        "description": "用'你们不懂''只有经历过才懂'构建经验壁垒，将批评者排除在对话之外，垄断对特定议题的话语权和道德立场",
        "severity": "medium", "source": "polarization rhetoric",
    },
}

for k, v in _POLARIZATION_RULES.items():
    FALLACY_REGISTRY[k] = v

CATEGORY_LABELS = {"formal": "形式谬误", "informal": "非形式谬误", "rhetorical": "修辞谬误", "subject": "理科陷阱", "clickbait": "营销号陷阱", "polarization": "对立煽动话术"}
SEVERITY_ICON = {"high": "🔴", "medium": "🟡", "low": "🟢", "info": "ℹ️"}

SUBJECT_HINTS = {
    "math_distractor": "先找出解题需要的条件，忽略无关数据。题里可能放了用不到的数字。",
    "math_unit_trap": "检查所有数据的单位是否一致。米和厘米不能直接加减，小时和分钟不能直接乘除。",
    "math_order_trap": "先乘除后加减，有括号先算括号里的。不要从左到右依次计算。",
    "math_lost_root": "不要直接除以未知数！移项后提取公因式才不会失根。",
    "math_domain_trap": "先考虑定义域再计算——分母≠0，根号内≥0，真数>0。",
    "math_geo_auxiliary": "辅助线只能在已知条件允许的范围内添加，不能凭空创造等量关系。",
    "math_gambler_fallacy": "每次独立事件的概率都是一样的，之前的结果不会影响下一次。",
    "math_stat_misuse": "有极端值时用平均数会失真，考虑用中位数或众数。",
    "physics_reference_frame": "描述运动必须先说以什么为参照系。参照系不同速度就不同。",
    "physics_vector_ignore": "力、速度、加速度都是矢量。画图！把方向画出来再计算。",
    "physics_formula_scope": "公式有适用条件。欧姆定律U=IR只适用于纯电阻电路。",
    "physics_energy_misuse": "先明确系统边界，有摩擦时机械能不守恒，但总能量守恒。",
    "physics_circuit_trap": "画出电流路径：短路时电流走导线不经过用电器。",
    "physics_float_pressure": "浮力用F=ρgV排计算，不是用P=ρgh，不要和液体压强搞混。",
    "physics_ideal_model": "注意题目的理想化条件（光滑/轻杆等），现实中这些条件不成立。",
    "physics_induction": "发电机用右手定则(右手发电)，电动机用左手定则(左手电动)。",
    "chem_reaction_condition": "反应条件（加热/催化剂/通电）是反应的前提，不是可选项。",
    "chem_state_matter": "22.4L/mol 只在标准状况下对气体有效。液体和固体没有这个关系。",
    "chem_yield_calc": "先配平化学方程式！系数比就是物质的量比。",
    "chem_redox": "口诀：升(化合价)失(电子)氧(被氧化)还(是还原剂)，降得还得反过来。",
    "chem_ion_coexist": "离子共存三条件：不生成沉淀、不生成气体、不生成水。",
    "chem_isomer": "有序思考：碳链异构→位置异构→官能团异构，一步步来不跳步。",
    "chem_electrochem": "原电池负氧(负极失电子)，电解池阳氧(阳极失电子)。",
    "chem_equilibrium": "勒夏特列原理：平衡只能'减弱'外界改变，不能'抵消'。",
    "chem_organic_rxn": "取代(一换一) vs 加成(加进去) vs 消去(脱出来)。",
    "bio_causation": "进化是自然选择的结果，不是'为了适应'而主动改变的。",
    "bio_control_group": "没有对照组就无法排除其他因素的影响。",
    "bio_sample_size": "样本量足够吗？一次实验的结果可能有偶然性。",
    "bio_photosynthesis": "光合作用是CO₂→O₂(白天)，呼吸作用是O₂→CO₂(24小时)。",
    "bio_cell_division": "有丝分裂(体细胞)染色体数不变。减数分裂(生殖细胞)染色体数减半。",
    "bio_genetics": "无中生有=隐性，有中生无=显性。伴X隐性遗传男患者多于女患者。",
    "bio_ecosystem": "10%是能量传递效率不是数量。营养级越高能量越少。",
    "bio_immunity": "体液免疫(B细胞+抗体)→对付细胞外。细胞免疫(T细胞)→对付被感染细胞。",
    # ── 营销号提示 ──
    "cb_shock_title": "标题用词过度夸张（'震惊''出大事了'），通常内容不匹配标题的严重程度。",
    "cb_moral_blackmail": "注意用道德/爱国/亲情绑架转发——好的内容不需要'不转不是中国人'。",
    "cb_fake_urgency": "制造紧迫感（'马上删''倒计时'）是经典营销策略，冷静判断是否有真实期限。",
    "cb_pseudo_science": "模糊权威（'科学家''医生'）和伪数据（'99%'）是伪科学的标志——追问具体出处。",
    "cb_emotion_manipulation": "刻意放大情绪的措辞（'看哭了亿万人''愤怒'）目的是驱动分享而非陈述事实。",
    "cb_absolutism": "绝对化断言（'凡是''永远'）忽略复杂性和例外情况，真实世界很少有绝对。",
    "cb_number_simplify": "'三步''五招'的简化框架可能过度简化了真正复杂的问题。",
    "cb_conspiracy": "暗示'被掩盖的真相'是阴谋论的标志——质疑：谁掩盖？证据在哪？",
    "cb_health_anxiety": "'致癌''毒性是XX倍'等健康恐慌缺乏出处——查原始研究和数据。",
    "cb_fake_success": "将穷富简单归因于'格局''圈子'是毒鸡汤，忽视系统性社会经济因素。",
    "cb_gender_bait": "性别刻板印象的概括（'好男人就该''女人必须'）强化偏见，忽略个体差异。",
    "cb_fomo_missing_out": "'很多人都知道了就你不知道'制造社交焦虑——独立思考不受外界影响。",
    "cb_false_dichotomy_bait": "非黑即白的二分法忽略了中间地带的丰富可能性。",
    "cb_vague_authority": "'据相关人士''业内专家'——问：具体是谁？出处在哪？能否查证？",
    "cb_anecdotal_evidence_bait": "'我有个朋友'式的个例不能代替统计证据——个例可能有幸存者偏差。",
    # ── 对立煽动话术提示 ──
    "pol_silence_complicity": "'沉默即帮凶'话术制造二元压迫——真正健康的对话允许中立和不表态。",
    "pol_false_moral_dichotomy": "将复杂问题简化为善恶斗争——真实世界很少有纯粹的正义vs邪恶。",
    "pol_group_labeling": "笼统标签掩盖了群体内部的多样性——具体的人比标签复杂得多。",
    "pol_us_vs_them": "'我们vs他们'的敌我对立框架抑制了理性对话的可能性。",
    "pol_victim_narrative": "受害者叙事+反问句是经典情绪动员手法——先冷静，再判断事实。",
    "pol_outsider_danger": "将内部矛盾归因于外部操纵——问：证据在哪？有没有内部因素？",
    "pol_inevitability": "'历史潮流不可阻挡'是用决定论压制审慎思考——历史从不只有一条路。",
    "pol_chain_reaction": "连锁反应放大叙事忽略了现实中的缓冲机制——每个环节都可以被阻断。",
    "pol_purity_test": "'真正的XX就应该'是排除异己的话术——对信仰的检验标准应该质疑。",
    "pol_slippery_tolerance": "'今天容忍明天就会得寸进尺'的滑坡忽略了渐进理性的可能性。",
    "pol_monopoly_virtue": "'你们不懂'话术构建经验壁垒——没有亲历也可以有理性的判断。",
}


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
    # 理科陷阱反例
    "math_distractor": "提示：先列出已知条件，标记出哪个是计算中不需要的",
    "math_unit_trap": "提示：先把所有单位换算一致",
    "math_order_trap": "提示：先乘除后加减",
    "physics_reference_frame": "提示：先确定参照系",
    "physics_vector_ignore": "提示：画受力分析图，标出所有力的方向",
    "physics_formula_scope": "提示：检查公式的适用条件",
    "chem_reaction_condition": "提示：检查反应条件（加热？催化剂？通电？）",
    "chem_state_matter": "提示：22.4L/mol只适用于标准状况下的气体",
    "chem_yield_calc": "提示：先配平化学方程式",
    "bio_causation": "提示：进化是自然选择的结果，不是主动适应",
    "bio_control_group": "提示：科学实验要有对照组",
    "bio_sample_size": "提示：样本量要足够大",
    # 21种新陷阱
    "math_lost_root": "提示：移项后提取公因式，不要直接除以含未知数的式子",
    "math_domain_trap": "提示：先确认定义域再代入计算",
    "math_geo_auxiliary": "提示：辅助线不能改变已知条件",
    "math_gambler_fallacy": "提示：独立事件的概率不受之前结果影响",
    "math_stat_misuse": "提示：有极端值时用中位数比平均数更合理",
    "physics_energy_misuse": "提示：有摩擦时机械能不守恒，但总能量守恒",
    "physics_circuit_trap": "提示：画出等效电路图，标出电流路径",
    "physics_float_pressure": "提示：浮力用阿基米德原理，不要和液体压强搞混",
    "physics_ideal_model": "提示：注意题目假设的理想化条件",
    "physics_induction": "提示：区分左右手定则的使用场景",
    "chem_redox": "提示：升失氧，降得还",
    "chem_ion_coexist": "提示：沉淀/气体/水，三个条件逐一检查",
    "chem_isomer": "提示：系统分析，按碳链→位置→官能团顺序",
    "chem_electrochem": "提示：原电池负氧，电解池阳氧",
    "chem_equilibrium": "提示：减弱≠抵消",
    "chem_organic_rxn": "提示：取代一换一，加成加进去，消去脱出来",
    "bio_photosynthesis": "提示：光合白天，呼吸24小时",
    "bio_cell_division": "提示：有丝分裂数不变，减数分裂数减半",
    "bio_genetics": "提示：无中生有隐性，有中生无显性",
    "bio_ecosystem": "提示：10%是能量不是数量",
    "bio_immunity": "提示：体液免疫对外，细胞免疫对内",
    # ── 营销号对策 ──
    "cb_shock_title": "对策：判断标题是否夸大了内容。好的内容用事实说话，不需要'震惊'来吸引点击。",
    "cb_moral_blackmail": "对策：不被道德绑架。转发应基于内容价值，而非'不转不是中国人'式的压力。",
    "cb_fake_urgency": "对策：冷静判断。真正重要的信息不会用'马上删'来传播。",
    "cb_pseudo_science": "对策：追问出处——是哪个科学家？哪个研究？在哪个期刊发表的？",
    "cb_emotion_manipulation": "对策：意识到情绪是被刻意激发的——先冷静，再判断内容的逻辑是否成立。",
    "cb_absolutism": "对策：真实世界很少有绝对。给断言加上限定条件会使它更准确。",
    "cb_number_simplify": "对策：复杂问题很少能靠'三步'解决。数字简化背后可能是过度简化。",
    "cb_conspiracy": "对策：质疑'被掩盖的真相'——谁掩盖？为什么？证据在哪里？最合理的解释是什么？",
    "cb_health_anxiety": "对策：查原始来源。真正的健康警告来自卫生部门和同行评审期刊，不是自媒体。",
    "cb_fake_success": "对策：穷富受系统性社会因素影响。'圈子决定论'忽略了个体努力的多样性和社会结构因素。",
    "cb_gender_bait": "对策：性别刻板印象经不起个体差异的检验。好的内容不依赖性别标签。",
    "cb_fomo_missing_out": "对策：不因'别人都知道'而焦虑。独立思考比跟风更重要。",
    "cb_false_dichotomy_bait": "对策：问自己：在这两个极端之间，还有哪些可能性？",
    "cb_vague_authority": "对策：要求具体出处。'据相关人士'不是一个可验证的信息来源。",
    "cb_anecdotal_evidence_bait": "对策：个例不等于规律。幸存者偏差会使小概率事件被过度放大。",
    # ── 对立煽动话术对策 ──
    "pol_silence_complicity": "对策：沉默不等于支持。允许中立和不表态的空间是健康对话的基础。",
    "pol_false_moral_dichotomy": "对策：将问题从'正义vs邪恶'重新描述为'A方案vsB方案'，用利弊分析替代道德审判。",
    "pol_group_labeling": "对策：要求具体——是哪个群体？谁？具体做了什么？避免用标签替代分析。",
    "pol_us_vs_them": "对策：问自己——对方真的是敌人吗？有没有共同的利益和交集？",
    "pol_victim_narrative": "对策：反问句是情绪催化剂，不是论证。把反问句改成陈述句再判断逻辑。",
    "pol_outsider_danger": "对策：先问内部原因——内部矛盾是普遍的，外部归因需要证据。",
    "pol_inevitability": "对策：历史从不只有一条路。任何声称'不可阻挡'的叙事都值得质疑其动机。",
    "pol_chain_reaction": "对策：逐一检验每一个环节——'如果A则B'需要证据，不是靠气势。",
    "pol_purity_test": "对策：不接受立场纯度测试。'真XX就应该'的定义权不应该被任何人垄断。",
    "pol_slippery_tolerance": "对策：渐进对话是可能的。妥协不是投降，改善不是纵容。",
    "pol_monopoly_virtue": "对策：亲历不是理解的前提。理性的分析和共情不需要亲自经历。",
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
    lines = [f"⚠️ 检测到 {r['summary']['fallacies_found']} 处可能逻辑谬误/陷阱"]
    for a in r["level3"]:
        ic = SEVERITY_ICON.get(a["severity"], "⚪")
        lines.append(f"  {ic} {a['name']} [置信度:{a['confidence']}] 类型:{a['type']}")
        if a.get("matched"):
            lines.append(f"    匹配: {a['matched'][0][:50]}")
        # 如果是理科陷阱，优先显示提示
        if a["type"] == "理科陷阱" and a.get("fallacy_id") in SUBJECT_HINTS:
            lines.append(f"    ✏️ {SUBJECT_HINTS[a['fallacy_id']]}")
        else:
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
