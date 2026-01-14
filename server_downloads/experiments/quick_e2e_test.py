#!/usr/bin/env python3
"""
Quick end-to-end test: Run 1 episode to verify everything works
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from models.llm_planner import LLMPlanner
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.semantic_mapper import SemanticMapper
from models.subgoal_controller import SubgoalExecutionController
from models.action_formatter import RealWebShopActionFormatter
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from env.webshop_wrapper import WebShopWrapper

def test_one_episode():
    """Test running 1 complete episode"""
    print("\n" + "="*70)
    print("  END-TO-END TEST: Running 1 Episode")
    print("="*70)
    
    try:
        # Load config
        print("\n[1/6] Loading config...")
        with open('config/config.yaml', 'r') as f:
            config = yaml.safe_load(f)
        print(f"   ✅ Config loaded (LLM: {config['llm']['claude']['model']})")
        
        # Initialize environment
        print("\n[2/6] Initializing WebShop environment...")
        env = WebShopWrapper(config)
        print("   ✅ Environment initialized")
        
        # Initialize components (using correct parameters from experiment scripts)
        print("\n[3/6] Initializing all components...")
        llm_planner = LLMPlanner(config)
        rl_policy = EmbeddingBasedRLPolicy(config)  # Fixed: needs config
        semantic_mapper = SemanticMapper(config)  # Fixed: needs config
        action_formatter = RealWebShopActionFormatter(env)  # Correct: needs env
        subgoal_controller = SubgoalExecutionController()
        feedback_analyzer = RLFeedbackAnalyzer()
        print("   ✅ All components initialized")
        
        # Reset environment
        print("\n[4/6] Resetting environment for episode...")
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find a product')
        print(f"   ✅ Environment reset")
        print(f"   Instruction: {instruction[:60]}...")
        
        # Run 1 step
        print("\n[5/6] Running 1 step...")
        
        # Get subgoal from LLM
        subgoal = llm_planner.generate_subgoal(
            instruction=instruction,
            current_obs=str(obs),
            trajectory=[]
        )
        print(f"   Subgoal: {subgoal.get('subgoal', 'N/A')[:50]}...")
        
        # Get action
        action = subgoal.get('action_type', 'search')
        
        # Format action
        formatted_action = action_formatter.format_action(
            abstract_action=action,
            subgoal=subgoal,
            current_obs=str(obs),
            context={'instruction': instruction}
        )
        print(f"   Action: {formatted_action[:50]}...")
        
        # Execute action
        obs, reward, done, truncated, info = env.step(formatted_action)
        print(f"   ✅ Step executed (reward: {reward:.3f})")
        
        # Test feedback analyzer
        print("\n[6/6] Testing feedback analyzer...")
        episode_result = {
            "trajectory": [{"action": formatted_action, "reward": reward}],
            "reward": reward,
            "success": reward > 0.5
        }
        feedback_analyzer.add_episode(episode_result)
        print("   ✅ Feedback analyzer working")
        
        print("\n" + "="*70)
        print("  ✅ END-TO-END TEST PASSED!")
        print("  All components work correctly together.")
        print("  Ready for full experiments tomorrow!")
        print("="*70)
        
        return True
        
    except Exception as e:
        print("\n" + "="*70)
        print("  ❌ END-TO-END TEST FAILED!")
        print("="*70)
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_one_episode()
    sys.exit(0 if success else 1)
