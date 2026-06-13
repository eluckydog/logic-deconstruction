#!/usr/bin/env python3
"""Logic Deconstruction Engine — Quick Check Examples"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from logic_deconstruction import quick_check, analyze_argument, FallacyDetector


def demo_quick_check():
    """Quick human-readable fallacy detection."""
    print("=" * 60)
    print("Demo 1: Quick Check (Chinese)")
    print("=" * 60)

    texts = [
        "我认识的三个程序员都不善社交，所以程序员都不善社交",
        "我有个朋友抽烟活到90岁，所以抽烟没那么有害",
        "自从修了这条路，附近房价就涨了，所以这条路导致了房价上涨",
        "你要么支持我们，要么就是反对我们，没有第三条路可走",
        "诺贝尔奖得主说这个方案可行，所以这个方案一定可行",
    ]

    for text in texts:
        print(f"\n输入: {text}")
        print(quick_check(text))
        print()


def demo_english():
    """English language example."""
    print("=" * 60)
    print("Demo 2: Quick Check (English)")
    print("=" * 60)

    texts = [
        "Everyone I know uses this product, so it must be the best.",
        "After the new policy was introduced, crime rates dropped. Therefore the policy reduced crime.",
        "Natural ingredients are always better than artificial ones.",
    ]

    for text in texts:
        result = quick_check(text)
        print(f"\nInput: {text}")
        print(result)
        print()


def demo_full_analysis():
    """Structured JSON analysis output."""
    print("=" * 60)
    print("Demo 3: Full Structured Analysis")
    print("=" * 60)

    text = "如果不上大学就找不到好工作，找不到好工作就买不起房，买不起房就结不了婚，最终人生就毁了"

    result = analyze_argument(text)

    print(f"\nText: {text}")
    print(f"Fallacies found: {result['summary']['fallacies_found']}")
    print(f"Risk level: {result['summary']['overall_risk']}")
    print(f"Primary category: {result['summary']['primary_category']}")

    for i, f in enumerate(result["level3"]):
        print(f"\n  #{i+1}: {f['name']} ({f['type']})")
        print(f"       Confidence: {f['confidence']}")
        print(f"       Severity: {f['severity']}")
        print(f"       Explanation: {f['explanation']}")
        print(f"       Counter: {f['counter_example']}")
        print(f"       Fix: {f['reconstruction']}")


def demo_programmatic():
    """Programmatic three-level API."""
    print("=" * 60)
    print("Demo 4: Programmatic 3-Level API")
    print("=" * 60)

    detector = FallacyDetector()
    text = "上帝存在因为圣经说上帝存在，而圣经是上帝的话语所以圣经可信，所以上帝存在"

    print(f"\nText: {text}")

    # Level 1: Presence scan
    l1 = detector.level1_scan(text)
    print(f"\nLevel 1 (Presence Scan):")
    print(f"  Has potential issues: {l1['has_potential']}")
    print(f"  Indicators found: {l1['indicator_count']}")
    print(f"  Scan score: {l1['score']}")

    # Level 2: Category classification
    l2 = detector.level2_classify(l1)
    print(f"\nLevel 2 (Category Classification):")
    print(f"  Categories: {l2['categories']}")
    print(f"  Primary: {l2['primary_category']}")

    # Level 3: Detailed analysis
    l3 = detector.level3_analyze(text, l2)
    print(f"\nLevel 3 (Detailed Analysis):")
    for a in l3["analyses"]:
        print(f"  - {a['name']} (confidence: {a['confidence']})")


if __name__ == "__main__":
    demo_quick_check()
    demo_english()
    demo_full_analysis()
    demo_programmatic()
