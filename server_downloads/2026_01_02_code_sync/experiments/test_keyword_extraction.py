"""
Unit Test: Keyword Extraction for WebShop Search Queries

Tests the improved _extract_product_keywords() method to ensure it produces
concise queries (2-5 words) that won't overwhelm WebShop's search engine.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.action_formatter import RealWebShopActionFormatter


class MockEnv:
    """Mock environment for testing"""
    def get_available_actions(self):
        return []


def main():
    print("=" * 80)
    print("  KEYWORD EXTRACTION UNIT TEST")
    print("=" * 80 + "\n")

    # Initialize formatter
    formatter = RealWebShopActionFormatter(MockEnv())

    # Test cases: (input, expected_output_contains)
    test_cases = [
        # Test 1: Long verbose query with greetings
        (
            "hello, i'm looking for pair of cargo pants for everyday casual wear? but also hiking-friendly. also, i want orange pair please",
            ["cargo", "pants"],
            "Should extract core product name only"
        ),
        # Test 2: Query with price constraints
        (
            "I want a red cotton t-shirt with good reviews under $30",
            ["red", "cotton", "t-shirt"],
            "Should remove price and review constraints"
        ),
        # Test 3: Query with usage context
        (
            "Find me orange hiking boots for mountain climbing",
            ["orange", "hiking", "boots"],
            "Should remove usage context"
        ),
        # Test 4: Simple query
        (
            "blue jeans",
            ["blue", "jeans"],
            "Should preserve simple queries"
        ),
        # Test 5: WebShop instruction format
        (
            "Instruction: I am looking for a black leather jacket with good quality",
            ["black", "leather", "jacket"],
            "Should handle WebShop instruction format"
        ),
        # Test 6: Query with articles
        (
            "I need a pair of running shoes",
            ["running", "shoes"],
            "Should remove articles and 'pair of'"
        ),
        # Test 7: Very long query with multiple clauses
        (
            "Looking for comfortable office chair with lumbar support, and also ergonomic design for long work hours",
            ["comfortable", "office", "chair"],
            "Should extract first clause only"
        ),
    ]

    print("Running test cases...\n")
    passed = 0
    failed = 0

    for i, (input_text, expected_keywords, description) in enumerate(test_cases, 1):
        print(f"TEST {i}: {description}")
        print(f"  Input: \"{input_text}\"")

        # Extract keywords
        result = formatter._extract_product_keywords(input_text)

        print(f"  Output: \"{result}\"")

        # Count words
        word_count = len(result.split())
        print(f"  Word count: {word_count}")

        # Check if expected keywords are present
        all_found = all(kw in result.lower() for kw in expected_keywords)

        # Check word count is reasonable (1-5 words)
        word_count_ok = 1 <= word_count <= 5

        # Determine pass/fail
        if all_found and word_count_ok:
            print(f"  Result: ✓ PASS\n")
            passed += 1
        else:
            print(f"  Result: ✗ FAIL")
            if not all_found:
                print(f"    Missing keywords: {[kw for kw in expected_keywords if kw not in result.lower()]}")
            if not word_count_ok:
                print(f"    Word count out of range: {word_count} (expected 1-5)")
            print()
            failed += 1

    # Summary
    print("=" * 80)
    print("  TEST SUMMARY")
    print("=" * 80)
    print(f"  Total tests: {len(test_cases)}")
    print(f"  Passed: {passed}")
    print(f"  Failed: {failed}")
    print()

    if failed == 0:
        print("✓ ALL TESTS PASSED")
        return 0
    else:
        print(f"✗ {failed} TEST(S) FAILED")
        return 1


if __name__ == "__main__":
    exit(main())
