# 逻辑拆解引擎 — OpenClaw Skill

## 概述

94 种检测规则覆盖六大领域，纯 Python 零外部依赖，检测结果 100% 可解释可溯源。

## 检测能力

| 类别 | 规则数 | 说明 |
|------|--------|------|
| 形式谬误 | 9 | 否定前件、肯定后件、循环论证、错误二分法、合成/分解谬误等 |
| 非形式谬误 | 16 | 以偏概全、幸存者偏差、因果谬误、诉诸权威/大众、稻草人、人身攻击等 |
| 修辞谬误 | 6 | Whataboutism、诉诸自然/传统/新潮、折中谬误 |
| 理科陷阱 | 32+ | 数学/物理/化学/生物 K12 常见认知陷阱 |
| 营销号陷阱 | 15 | 震惊体、道德绑架、伪科学、健康焦虑、成功学鸡汤等 |
| 对立煽动话术 | 11 | 沉默即帮凶、道德二元、局外人威胁论、纯度检验、道德垄断等 |

## 安装

```bash
pip install -e C:\Users\13918\.qclaw\workspace-mirror-vibe\logic-deconstruction
```

## 使用

```python
from logic_deconstruction import analyze_argument, quick_check, FallacyDetector

# 快速检测
result = quick_check("你的论点文本")
print(result)

# 完整结构化分析
analysis = analyze_argument("你的论点文本")
analysis["summary"]   # 摘要：漏洞数量、风险等级、主要类别
analysis["level3"]    # 逐条：名称、类型、置信度、反例

# 分步 API
detector = FallacyDetector()
l1 = detector.level1_scan(text)    # 存在性扫描
l2 = detector.level2_classify(l1)  # 类别分类
l3 = detector.level3_analyze(text, l2)  # 精确定位
```

## 路径

`C:\Users\13918\.qclaw\workspace-mirror-vibe\logic-deconstruction\`
