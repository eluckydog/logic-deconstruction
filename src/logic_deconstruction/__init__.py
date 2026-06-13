"""Logic Deconstruction Engine — 逻辑拆解引擎

A systematic argument analysis tool combining formal logic, cognitive psychology,
and critical thinking to detect fallacies, extract argument structure, mine hidden
premises, and provide reconstruction proposals.

系统化论证分析工具，结合形式逻辑、认知心理学与批判性思维。
检测逻辑谬误、提取论证结构、挖掘隐含前提、提供重构方案。
"""

from .engine import (
    FallacyDetector,
    analyze_argument,
    quick_check,
    FALLACY_REGISTRY,
    COUNTER_EXAMPLES,
)

__version__ = "1.1.0"
__all__ = [
    "FallacyDetector",
    "analyze_argument",
    "quick_check",
    "FALLACY_REGISTRY",
    "COUNTER_EXAMPLES",
]
