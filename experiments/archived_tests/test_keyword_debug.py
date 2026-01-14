"""
Debug script to understand keyword extraction discrepancy
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.action_formatter import RealWebShopActionFormatter

class MockEnv:
    def get_available_actions(self):
        return []

# Initialize formatter
formatter = RealWebShopActionFormatter(MockEnv())

# The actual instruction from WebShop (from the test output)
instruction = "Instruction: hello, i'm looking for a pair of cargo pants for everyday casual wear? but also hiking-friendly. also, i want an orange pair please, and price lower than 30.00 dollars"

print("=" * 80)
print("KEYWORD EXTRACTION DEBUG")
print("=" * 80)
print(f"\nInstruction (raw):\n{repr(instruction)}\n")

# Test extraction directly
result = formatter._extract_product_keywords(instruction)
print(f"Direct _extract_product_keywords():\n  Result: '{result}'\n")

# Test the full search formatting flow (like in the end-to-end test)
search_subgoal = {
    'subgoal': '',  # Empty, should trigger keyword extraction from context
    'action_type': 'search'
}
context = {'instruction': instruction}

# Simulate what format_action does
query = formatter._extract_search_query(search_subgoal, context)
print(f"Via _extract_search_query():\n  Result: '{query}'\n")

# Format the full action
search_action = formatter.format_action('search', search_subgoal, context=context)
print(f"Full format_action():\n  Result: '{search_action}'\n")

print("=" * 80)
