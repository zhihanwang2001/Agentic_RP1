"""
Experiment #16: Config D - Higher RL Confidence Threshold (50 episodes)

目的: 验证confidence threshold对性能的影响
配置: Full system但RL confidence threshold从0.6提升到0.8
Episodes: 50
预期: Higher threshold → Lower RL usage → Possibly lower performance
"""

import sys
from pathlib import Path
import yaml
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from experiment_11_subgoal_rewards import AblationExperiment, calculate_subgoal_reward
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.embedding_rl_policy import EmbeddingBasedRLPolicy
from models.fewshot_example_manager import FewShotExampleManager
from models.rl_feedback_analyzer import RLFeedbackAnalyzer
from models.adaptive_prompt_optimizer import AdaptivePromptOptimizer
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController
import numpy as np
from datetime import datetime
import json

def run_config_d_high_threshold(config_path: str, num_episodes: int = 50):
    """Run Config D with higher confidence threshold (0.8)"""
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    env = WebShopWrapper(config)
    results = []
    
    print("\n" + "="*70)
    print("  CONFIG D: HIGH RL CONFIDENCE THRESHOLD (0.8)")
    print("  Components: Full System with threshold=0.8 (vs 0.6 baseline)")
    print("="*70 + "\n")
    
    # Initialize components
    llm_planner = LLMPlanner(config)
    rl_policy = EmbeddingBasedRLPolicy(config)
    semantic_mapper = SemanticMapper(config)
    example_manager = FewShotExampleManager(config)
    feedback_analyzer = RLFeedbackAnalyzer(window_size=10)
    prompt_optimizer = AdaptivePromptOptimizer(initial_strategy="conservative")
    action_formatter = RealWebShopActionFormatter(env)
    subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)
    
    for episode in range(1, num_episodes + 1):
        print(f"\n--- Config D - Episode {episode}/{num_episodes} ---")
        
        obs, info = env.reset()
        instruction = info.get('instruction', 'Find and purchase a product')
        
        few_shot_examples = example_manager.select_examples(instruction, k=3)
        few_shot_text = example_manager.format_for_prompt(few_shot_examples)
        
        rl_feedback = feedback_analyzer.analyze()
        rl_suggestions = feedback_analyzer.generate_llm_suggestions(rl_feedback)
        
        subgoals = llm_planner.generate_subgoals(
            task_instruction=instruction,
            current_state=str(obs)[:1000],
            available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                             'add_to_cart', 'checkout', 'back'],
            context=few_shot_text
        )
        
        subgoal_controller.reset(subgoals)
        
        trajectory = []
        total_reward = 0
        done = False
        truncated = False
        step = 0
        max_steps = 100
        rl_action_count = 0
        total_actions = 0
        
        # Loop detection
        last_action = None
        repeat_count = 0
        MAX_REPEATS = 5
        
        while not done and not truncated and step < max_steps:
            step += 1
            current_subgoal = subgoal_controller.get_current_subgoal()
            
            if current_subgoal is None:
                break
            
            rl_action, rl_confidence = rl_policy.predict_action(
                state=str(obs)[:500],
                subgoal=current_subgoal.get('subgoal', ''),
                fallback_action=current_subgoal.get('action_type', 'search')
            )
            
            semantic_action, semantic_confidence = semantic_mapper.map_subgoal_to_action(
                subgoal=current_subgoal,
                current_page='search_results',
                available_actions=['search', 'click_item_0', 'click_item_1', 'click_item_2',
                                 'add_to_cart', 'checkout', 'back'],
                context={'instruction': instruction}
            )
            
            llm_action = current_subgoal.get('action_type', 'search')
            
            # KEY DIFFERENCE: Higher threshold (0.8 instead of 0.6)
            if rl_confidence > 0.8:
                action = rl_action
                used_rl = True
                rl_action_count += 1
            else:
                action = llm_action
                used_rl = False
            
            total_actions += 1
            
            # Loop detection
            if action == last_action:
                repeat_count += 1
                if repeat_count >= MAX_REPEATS:
                    print(f"\\n⚠️ [Config D] LOOP DETECTED: '{action}' repeated {repeat_count} times")
                    if action == 'checkout':
                        action = 'back'
                    elif action == 'click':
                        action = 'search'
                    elif action == 'add_to_cart':
                        action = 'back'
                    else:
                        action = 'back' if len(trajectory) % 2 == 0 else 'search'
                    repeat_count = 0
            else:
                repeat_count = 0
            
            last_action = action
            
            obs_before = str(obs)
            formatted_action = action_formatter.format_action(
                abstract_action=action,
                subgoal=current_subgoal,
                context={
                    'instruction': instruction,
                    'observation': obs_before,
                    'trajectory': trajectory[-3:]
                }
            )
            obs, env_reward, done, truncated, info = env.step(formatted_action)
            
            subgoal_reward = calculate_subgoal_reward(
                subgoal=current_subgoal,
                obs_before=obs_before,
                obs_after=str(obs),
                env_reward=env_reward,
                action=action
            )
            
            step_total_reward = env_reward + subgoal_reward
            total_reward += step_total_reward
            
            subgoal_advanced = subgoal_controller.update(
                observation=str(obs),
                reward=step_total_reward,
                done=done,
                action=formatted_action
            )
            
            trajectory.append({
                'state': obs_before,
                'subgoal': current_subgoal.get('subgoal', ''),
                'action': action,
                'formatted_action': formatted_action,
                'reward': step_total_reward,
                'env_reward': env_reward,
                'subgoal_reward': subgoal_reward,
                'used_rl': used_rl
            })
        
        # RL learning
        success = (total_reward >= 0.95)
        if len(trajectory) > 0:
            rl_policy.learn_from_trajectory(trajectory, total_reward)
            episode_result = {"trajectory": trajectory, "reward": total_reward, "success": success}
            feedback_analyzer.add_episode(episode_result)
        
        rl_usage_rate = (rl_action_count / total_actions * 100) if total_actions > 0 else 0.0
        
        episode_result = {
            'episode': episode,
            'success': success,
            'reward': total_reward,
            'steps': step,
            'rl_usage': rl_usage_rate,
            'num_subgoals': len(subgoals)
        }
        
        results.append(episode_result)
        
        print(f"  Result: {'SUCCESS ✅' if success else 'FAIL'} | Reward: {total_reward:.2f} | Steps: {step} | RL Usage: {rl_usage_rate:.1f}%")
    
    # Print summary
    success_count = sum(1 for ep in results if ep['success'])
    avg_reward = np.mean([ep['reward'] for ep in results])
    avg_steps = np.mean([ep['steps'] for ep in results])
    avg_rl_usage = np.mean([ep['rl_usage'] for ep in results])
    
    print("\n" + "="*70)
    print("  CONFIG D SUMMARY (High Threshold 0.8):")
    print(f"    Episodes: {len(results)}")
    print(f"    Success Rate: {success_count/len(results)*100:.1f}% ({success_count}/{len(results)})")
    print(f"    Avg Reward: {avg_reward:.3f}")
    print(f"    Avg Steps: {avg_steps:.1f}")
    print(f"    Avg RL Usage: {avg_rl_usage:.1f}%")
    print("="*70 + "\n")
    
    return results

def main():
    config_path = 'config/config.yaml'
    
    print("\n" + "="*70)
    print("  EXPERIMENT #16: CONFIG D - HIGH RL CONFIDENCE THRESHOLD")
    print("  Validate Threshold Sensitivity")
    print("="*70 + "\n")
    
    results = run_config_d_high_threshold(config_path, num_episodes=50)
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'experiments/results/exp16_config_d_high_threshold_{timestamp}.json'
    
    results_data = {
        'config_d_high_threshold_0.8': results,
        'metadata': {
            'timestamp': timestamp,
            'threshold': 0.8,
            'baseline_threshold': 0.6,
            'total_episodes': len(results)
        }
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Results saved to: {output_file}")
    print("\n" + "="*70)
    print("  EXPERIMENT #16 COMPLETED!")
    print("="*70 + "\n")

if __name__ == '__main__':
    main()
