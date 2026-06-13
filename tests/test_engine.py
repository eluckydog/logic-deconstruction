#!/usr/bin/env python3
"""Unit tests for Logic Deconstruction Engine."""

import sys
import os
import json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from logic_deconstruction import FallacyDetector, analyze_argument, quick_check, FALLACY_REGISTRY


def test_registry_completeness():
    """Verify all fallacy types have required fields."""
    required = {"name", "name_en", "category", "patterns", "description", "severity", "source"}
    for fid, data in FALLACY_REGISTRY.items():
        missing = required - set(data.keys())
        assert not missing, f"{fid} missing fields: {missing}"
        assert data["severity"] in ("high", "medium", "low"), f"{fid} invalid severity"
        assert data["category"] in ("formal", "informal", "rhetorical"), f"{fid} invalid category"
        assert len(data["patterns"]) > 0, f"{fid} has no patterns"
    print(f"✅ Registry check: {len(FALLACY_REGISTRY)} fallacies OK")


def test_detector_initialization():
    """Verify FallacyDetector compiles all patterns."""
    detector = FallacyDetector()
    compiled_count = len(detector._compiled)
    assert compiled_count > 0, "No patterns compiled"
    print(f"✅ Detector initialized: {compiled_count} fallacy types compiled")


def test_level1_scan():
    """Verify level 1 presence scan."""
    detector = FallacyDetector()
    
    # Should detect
    result = detector.level1_scan("我认识的三个程序员都不善社交，所以程序员都不善社交")
    assert result["has_potential"], "Should detect hasty generalization"
    
    # Should not detect
    result = detector.level1_scan("今天天气很好，我想去散步。")
    assert not result["has_potential"], "Should not detect in neutral text"
    
    print("✅ Level 1 scan OK")


def test_level2_classify():
    """Verify level 2 category classification."""
    detector = FallacyDetector()
    # Use a text that WILL trigger detection
    l1 = detector.level1_scan("我认识的三个程序员都不善社交，所以程序员都不善社交")
    l2 = detector.level2_classify(l1)
    
    assert "informal" in l2["categories"], f"Should classify informal fallacy, got {l2['categories']}"
    assert l2["primary_category"] is not None, "Should have primary category"
    print(f"✅ Level 2 classify OK (primary: {l2['primary_category']})")


def test_level3_analyze():
    """Verify level 3 detailed analysis provides counter-examples and reconstruction."""
    detector = FallacyDetector()
    text = "我认识的三个程序员都不善社交，所以程序员都不善社交"
    l1 = detector.level1_scan(text)
    l2 = detector.level2_classify(l1)
    l3 = detector.level3_analyze(text, l2)
    
    assert len(l3["analyses"]) > 0, "Should have analyses"
    for a in l3["analyses"]:
        assert "name" in a, "Missing name"
        assert "confidence" in a, "Missing confidence"
        assert "counter_example" in a, "Missing counter-example"
        assert "reconstruction" in a, "Missing reconstruction"
        assert "severity" in a, "Missing severity"
        assert 0.0 <= a["confidence"] <= 1.0, f"Invalid confidence: {a['confidence']}"
    
    print(f"✅ Level 3 analyze OK ({len(l3['analyses'])} analyses)")


def test_analyze_argument():
    """Verify analyze_argument returns full structured output."""
    result = analyze_argument("自从修了这条路，附近房价就涨了，所以这条路导致了房价上涨")
    
    assert "version" in result, "Missing version"
    assert "summary" in result, "Missing summary"
    assert "level1" in result, "Missing level1"
    assert "level2" in result, "Missing level2"
    assert "level3" in result, "Missing level3"
    assert result["summary"]["fallacies_found"] > 0, "Should find fallacies"
    assert result["summary"]["overall_risk"] in ("high", "medium", "low", "none")
    
    print(f"✅ analyze_argument OK (found {result['summary']['fallacies_found']} fallacies)")


def test_quick_check():
    """Verify quick_check returns human-readable output."""
    result = quick_check("我认识的三个程序员都不善社交，所以程序员都不善社交")
    assert "⚠️" in result or "✅" in result, "Should have status indicator"
    
    result = quick_check("今天天气不错")
    assert "未检测到" in result, "Clean text should show no fallacies"
    
    print("✅ quick_check OK")


def test_builtin_test_suite():
    """Run the builtin test suite and verify detection rate."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "engine",
        os.path.join(os.path.dirname(__file__), "..", "src", "logic_deconstruction", "engine.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    test_cases = mod.test_cases
    
    detector = FallacyDetector()
    detected = 0
    for name, case in test_cases:
        r = detector.full_analysis(case)
        if r["summary"]["fallacies_found"] > 0:
            detected += 1
    
    rate = detected / len(test_cases) * 100
    assert rate >= 60, f"Detection rate too low: {rate:.0f}%"
    print(f"✅ Built-in test suite: {detected}/{len(test_cases)} ({rate:.0f}%)")


def test_english_patterns():
    """Verify English pattern detection."""
    detector = FallacyDetector()
    result = detector.full_analysis("Everyone I know uses this product, so it must be the best.")
    assert result["summary"]["fallacies_found"] > 0, "Should detect English hasty generalization"
    
    result = detector.full_analysis("Natural ingredients are always better than artificial ones.")
    assert result["summary"]["fallacies_found"] > 0, "Should detect appeal to nature"
    
    print("✅ English patterns OK")


def test_edge_cases():
    """Verify edge cases don't crash the engine."""
    detector = FallacyDetector()
    
    edges = [
        "",                    # Empty
        "你好",               # Minimal
        "a" * 10000,          # Very long
        "      ",             # Whitespace
        "abc123!@#$%^&*()",  # Special chars
    ]
    
    for text in edges:
        try:
            result = detector.full_analysis(text)
            assert "summary" in result, f"Failed on: '{text[:20]}'"
        except Exception as e:
            assert False, f"Crashed on '{text[:20]}': {e}"
    
    print(f"✅ Edge cases OK ({len(edges)} cases)")


if __name__ == "__main__":
    tests = [
        test_registry_completeness,
        test_detector_initialization,
        test_level1_scan,
        test_level2_classify,
        test_level3_analyze,
        test_analyze_argument,
        test_quick_check,
        test_builtin_test_suite,
        test_english_patterns,
        test_edge_cases,
    ]
    
    passed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"❌ {test.__name__}: {e}")
        except Exception as e:
            print(f"💥 {test.__name__}: {e}")
    
    print(f"\n{'=' * 40}")
    print(f"Results: {passed}/{len(tests)} passed")
    if passed == len(tests):
        print("🎉 All tests passed!")
    else:
        print(f"⚠️  {len(tests) - passed} tests failed")
