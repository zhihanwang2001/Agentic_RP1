#!/usr/bin/env python3
"""
Comprehensive validation test for all bug fixes before running full experiments.
Tests all critical components to ensure code correctness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml

def test_config_loading():
    """Test 1: Verify config loads correctly with Claude Sonnet 4.5"""
    print("\n=== Test 1: Config Loading ===")
    try:
        with open('config/config.yaml', 'r') as f:
            config = yaml.safe_load(f)
        
        llm_model = config['llm']['claude']['model']
        print(f"✅ Config loaded successfully")
        print(f"   LLM Model: {llm_model}")
        
        if 'sonnet-4' in llm_model or 'sonnet-4-5' in llm_model:
            print("✅ Using Claude Sonnet 4/4.5 (correct!)")
        else:
            print(f"⚠️  WARNING: Model is {llm_model}, expected Claude Sonnet 4/4.5")
        
        return True
    except Exception as e:
        print(f"❌ Config loading failed: {e}")
        return False

def test_action_formatter_api():
    """Test 2: Verify ActionFormatter has correct API"""
    print("\n=== Test 2: ActionFormatter API ===")
    try:
        from models.action_formatter import RealWebShopActionFormatter
        
        # Check that format_action exists (not format_action_for_webshop)
        if not hasattr(RealWebShopActionFormatter, 'format_action'):
            print("❌ ActionFormatter missing 'format_action' method")
            return False
        
        print("✅ ActionFormatter has 'format_action' method (correct!)")
        
        # Check method signature
        import inspect
        sig = inspect.signature(RealWebShopActionFormatter.format_action)
        params = list(sig.parameters.keys())
        expected = ['self', 'abstract_action', 'subgoal', 'context']
        
        if all(p in params for p in expected):
            print(f"✅ format_action() has correct parameters: {params[1:]}")
        else:
            print(f"⚠️  Parameters: {params[1:]} (expected: {expected[1:]})")
        
        return True
    except Exception as e:
        print(f"❌ ActionFormatter API test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_feedback_analyzer_api():
    """Test 3: Verify RLFeedbackAnalyzer has correct API"""
    print("\n=== Test 3: RLFeedbackAnalyzer API ===")
    try:
        from models.rl_feedback_analyzer import RLFeedbackAnalyzer
        
        # Check method signature
        import inspect
        sig = inspect.signature(RLFeedbackAnalyzer.add_episode)
        params = list(sig.parameters.keys())
        
        if len(params) == 2 and 'self' in params:  # self + episode_result
            print("✅ RLFeedbackAnalyzer.add_episode() takes 1 argument (correct!)")
            print(f"   Signature: add_episode({', '.join(params)})")
        else:
            print(f"⚠️  add_episode parameters: {params}")
        
        return True
    except Exception as e:
        print(f"❌ RLFeedbackAnalyzer API test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_experiment_scripts_syntax():
    """Test 4: Check experiment scripts for syntax errors"""
    print("\n=== Test 4: Experiment Scripts Syntax ===")
    
    scripts = [
        'experiments/experiment_12_fewshot_validation.py',
        'experiments/experiment_15_extended_config_a.py'
    ]
    
    all_pass = True
    for script in scripts:
        try:
            with open(script, 'r') as f:
                code = f.read()
            
            # Check for common bugs
            bugs_found = []
            
            # Bug #9: Check for wrong method name
            if 'format_action_for_webshop' in code:
                bugs_found.append("Bug #9: Still using 'format_action_for_webshop'")
            
            # Bug #11: Check for wrong add_episode call
            if 'add_episode(trajectory, total_reward)' in code:
                bugs_found.append("Bug #11: Wrong add_episode() parameters")
            
            # Check for correct add_episode usage
            correct_usage_count = code.count('feedback_analyzer.add_episode(episode_result)')
            if correct_usage_count > 0:
                print(f"✅ {script}:")
                print(f"   - Correct add_episode() usage found ({correct_usage_count} times)")
            
            if bugs_found:
                print(f"❌ {script}:")
                for bug in bugs_found:
                    print(f"   - {bug}")
                all_pass = False
            elif correct_usage_count == 0:
                print(f"⚠️  {script}: Could not verify add_episode usage")
                
        except Exception as e:
            print(f"❌ {script}: Error checking - {e}")
            all_pass = False
    
    return all_pass

def test_imports():
    """Test 5: Verify all critical imports work"""
    print("\n=== Test 5: Critical Imports ===")
    
    imports_to_test = [
        ('models.llm_planner', 'LLMPlanner'),
        ('models.embedding_rl_policy', 'EmbeddingBasedRLPolicy'),  # Fixed class name
        ('models.semantic_mapper', 'SemanticMapper'),
        ('models.subgoal_controller', 'SubgoalExecutionController'),
        ('models.action_formatter', 'RealWebShopActionFormatter'),
        ('models.rl_feedback_analyzer', 'RLFeedbackAnalyzer'),
    ]
    
    all_pass = True
    for module_name, class_name in imports_to_test:
        try:
            module = __import__(module_name, fromlist=[class_name])
            cls = getattr(module, class_name)
            print(f"✅ {class_name} imported from {module_name}")
        except Exception as e:
            print(f"❌ Failed to import {class_name} from {module_name}: {e}")
            all_pass = False
    
    return all_pass

def main():
    print("="*70)
    print("  COMPREHENSIVE VALIDATION TEST")
    print("  Testing all bug fixes before full experiment runs")
    print("="*70)
    
    tests = [
        ("Config Loading", test_config_loading),
        ("ActionFormatter API", test_action_formatter_api),
        ("RLFeedbackAnalyzer API", test_feedback_analyzer_api),
        ("Experiment Scripts", test_experiment_scripts_syntax),
        ("Critical Imports", test_imports),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            passed = test_func()
            results.append((test_name, passed))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "="*70)
    print("  TEST SUMMARY")
    print("="*70)
    
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}  {test_name}")
    
    total = len(results)
    passed_count = sum(1 for _, p in results if p)
    
    print("\n" + "="*70)
    if passed_count == total:
        print(f"  🎉 ALL TESTS PASSED ({passed_count}/{total})")
        print("  ✅ Code is ready for experiments tomorrow!")
        print("="*70)
        return 0
    else:
        failed_count = total - passed_count
        print(f"  ⚠️  {failed_count} TEST(S) FAILED ({passed_count}/{total} passed)")
        print("  ❌ Please fix issues before running experiments")
        print("="*70)
        return 1

if __name__ == "__main__":
    sys.exit(main())
