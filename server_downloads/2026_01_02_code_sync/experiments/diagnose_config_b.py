"""
诊断Config B失败的根本原因

发现:
1. Config B的84%的episodes都是恰好8步结束
2. Config B没有计算subgoal rewards，只有env rewards
3. SubgoalController的Condition 4依赖reward > 0.01来推进

假设:
Config B因为没有subgoal rewards，导致SubgoalController无法正常推进，
每个subgoal在第1步就被判定"完成"（由于Condition 3的关键词匹配）

验证方法:
模拟Config B的执行，记录每步的reward和SubgoalController的推进决策
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import yaml
from env.webshop_wrapper import WebShopWrapper
from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from models.action_formatter import RealWebShopActionFormatter
from models.subgoal_controller import SubgoalExecutionController


def diagnose_single_episode():
    """运行单个Config B episode并记录详细诊断信息"""

    # Load config
    with open('config/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    # Initialize components (same as Config B)
    env = WebShopWrapper(config)
    llm_planner = LLMPlanner(config)
    semantic_mapper = SemanticMapper(config)
    action_formatter = RealWebShopActionFormatter(env)
    subgoal_controller = SubgoalExecutionController(max_steps_per_subgoal=15)

    print("\n" + "="*80)
    print("  CONFIG B DIAGNOSTIC RUN")
    print("="*80)

    # Reset environment
    obs, info = env.reset()
    instruction = info.get('instruction', 'Find and purchase a product')

    print(f"\nTask: {instruction}\n")

    # Generate subgoals
    subgoals = llm_planner.generate_subgoals(
        task_instruction=instruction,
        current_state=str(obs)[:1000],
        available_actions=['search', 'click_item_0', 'add_to_cart', 'checkout', 'back'],
        context=None
    )

    print(f"Generated {len(subgoals)} subgoals:")
    for i, sg in enumerate(subgoals):
        print(f"  {i+1}. {sg.get('subgoal', 'N/A')} (action_type: {sg.get('action_type', 'N/A')})")

    print("\n" + "-"*80)
    print("  EXECUTION TRACE")
    print("-"*80 + "\n")

    # Reset controller
    subgoal_controller.reset(subgoals)

    # Execute loop
    trajectory = []
    done = False
    truncated = False
    max_steps = 20  # Limit to 20 steps for diagnosis

    while not (done or truncated) and len(trajectory) < max_steps:
        step_num = len(trajectory) + 1

        # Get current subgoal
        current_subgoal = subgoal_controller.get_current_subgoal()

        if current_subgoal is None:
            print(f"\n[Step {step_num}] All subgoals completed - STOPPING")
            break

        # Use semantic mapping
        action, confidence = semantic_mapper.map_subgoal_to_action(
            subgoal=current_subgoal,
            current_page='search_results',
            available_actions=[],
            context={'instruction': instruction}
        )

        # Format action
        formatted_action = action_formatter.format_action(
            abstract_action=action,
            subgoal=current_subgoal,
            current_obs=str(obs)[:500],
            context={'instruction': instruction}
        )

        # Execute action
        obs_before = str(obs)[:100]
        obs, reward, done, truncated, info = env.step(formatted_action)
        obs_after = str(obs)[:100]

        # Check if SubgoalController would advance
        advanced = subgoal_controller.update(
            observation=str(obs),
            reward=reward,
            done=done,
            action=formatted_action
        )

        # Get controller stats
        stats = subgoal_controller.get_progress_stats()

        # Print detailed info
        print(f"[Step {step_num}]")
        print(f"  Subgoal #{stats['current_index']+1}: {current_subgoal.get('subgoal', 'N/A')[:60]}")
        print(f"  Action: {action} → {formatted_action}")
        print(f"  Reward: {reward:.3f}")
        print(f"  Obs changed: {obs_before != obs_after}")
        print(f"  Controller advanced: {advanced}")
        print(f"  Controller stats: steps_for_current={stats['steps_for_current']}, "
              f"no_progress={stats['no_progress_count']}")

        if advanced:
            print(f"  ✓ Advanced to next subgoal")

        print()

        trajectory.append({
            'step': step_num,
            'subgoal_idx': stats['current_index'],
            'action': action,
            'reward': reward,
            'advanced': advanced
        })

    # Summary
    print("\n" + "="*80)
    print("  SUMMARY")
    print("="*80)
    print(f"Total steps: {len(trajectory)}")
    print(f"Total subgoals: {len(subgoals)}")
    print(f"Subgoals completed: {subgoal_controller.get_current_subgoal_index()}")
    print(f"Total reward: {sum(s['reward'] for s in trajectory):.3f}")
    print(f"Done: {done}, Truncated: {truncated}")

    # Analyze advancement pattern
    advancement_steps = [s['step'] for s in trajectory if s['advanced']]
    print(f"\nSubgoal advancements at steps: {advancement_steps}")

    if len(advancement_steps) == len(subgoals) - 1:
        print("⚠️  PROBLEM DETECTED: Each subgoal advanced after exactly 1 step!")
        print("    This explains why 84% of Config B episodes are 8 steps.")
        print("    Root cause: Likely Condition 3 (keyword matching) too loose,")
        print("    or every action satisfies completion criteria immediately.")

    return trajectory


if __name__ == "__main__":
    trajectory = diagnose_single_episode()
