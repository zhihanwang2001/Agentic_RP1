"""
实验#4：Few-shot Prompt优化验证

研究目标（对齐README.md核心研究点）：
1. 验证Few-shot examples能否提升LLM规划一致性（TODO 2.1）
2. 测试是否能将详细规划率从30%提升到70%+
3. 评估Few-shot对任务成功率的影响（预期20%→40-50%）
4. 对比实验#3（无Few-shot）vs 实验#4（有Few-shot）

实验设计：
- 环境：WebShop（真实产品数据）
- 任务：完成10个不同难度的购物任务
- 方法：LLM规划（Few-shot优化）+ 语义映射 + 规则执行
- 对照：与实验#3对比

优化内容：
- 添加3个Few-shot examples（简单、中等、复杂任务）
- 强化"ALWAYS generate 5-8 subgoals"约束
- 明确要求包含checkout步骤

评估指标：
- 详细规划率（≥5个子目标的episodes比例）
- 任务成功率（目标: 40-50%）
- 平均子目标数（目标: 5-6）
- LLM规划一致性
"""

import sys
from pathlib import Path
import json
import yaml
import time
from datetime import datetime
from typing import Dict, List, Any
import random

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from models.llm_planner import LLMPlanner
from models.semantic_mapper import SemanticMapper
from env.webshop_simple import WebShopSimpleEnv


class Experiment04Runner:
    """实验#4执行器：Few-shot Prompt优化验证"""

    def __init__(self, config_path: str, output_dir: str):
        """
        初始化实验

        Args:
            config_path: 配置文件路径
            output_dir: 输出目录
        """
        self.config_path = config_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 加载配置
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # 初始化组件
        self.llm_planner = LLMPlanner(self.config['llm'])
        self.semantic_mapper = SemanticMapper(self.config['llm'])  # Use same config for embeddings
        self.env = WebShopSimpleEnv(self.config['environment'])

        # 实验记录
        self.experiment_id = f"exp04_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.results = {
            'experiment_id': self.experiment_id,
            'config': self.config,
            'start_time': datetime.now().isoformat(),
            'episodes': []
        }

        print(f"\n{'='*60}")
        print(f"实验#4：Few-shot Prompt优化验证")
        print(f"{'='*60}")
        print(f"实验ID: {self.experiment_id}")
        print(f"输出目录: {self.output_dir}")
        print(f"LLM Provider: {self.config['llm']['provider']}")
        print(f"LLM Model: {self.config['llm'][self.config['llm']['provider']]['model']}")
        print(f"环境: WebShop ({len(self.env.products)} 产品, {len(self.env.instructions)} 指令)")
        print(f"语义映射: {'✓ 启用' if self.semantic_mapper.embeddings_available else '✗ 未启用（使用规则映射）'}")
        print(f"{'='*60}\n")

    def run_single_episode(self, episode_id: int, instruction: Dict[str, Any]) -> Dict[str, Any]:
        """
        运行单个episode

        Args:
            episode_id: Episode编号
            instruction: 任务指令

        Returns:
            Episode结果数据
        """
        print(f"\n{'─'*60}")
        print(f"Episode {episode_id + 1}")
        print(f"{'─'*60}")
        print(f"任务: {instruction.get('instruction_text', instruction.get('instruction', 'N/A'))}")
        print()

        # 重置环境
        observation, info = self.env.reset(options={'instruction': instruction})
        task_instruction = info['instruction']

        episode_data = {
            'episode_id': episode_id,
            'task_instruction': task_instruction,
            'task_attributes': instruction.get('attributes', {}),
            'start_time': datetime.now().isoformat(),
            'steps': [],
            'llm_subgoals': [],
            'mapped_actions': [],
            'mapping_confidences': [],
            'rewards': [],
            'total_reward': 0.0,
            'success': False,
            'total_steps': 0
        }

        # Step 1: LLM生成子目标
        print("Step 1: LLM生成子目标...")
        start_time = time.time()

        llm_subgoals = self.llm_planner.generate_subgoals(
            task_instruction=task_instruction,
            current_state=observation,
            available_actions=info['available_actions']
        )

        llm_time = time.time() - start_time

        episode_data['llm_subgoals'] = llm_subgoals
        episode_data['llm_generation_time'] = llm_time

        print(f"  生成时间: {llm_time:.2f}s")
        print(f"  子目标数量: {len(llm_subgoals)}")
        for i, subgoal in enumerate(llm_subgoals):
            print(f"    {i+1}. [{subgoal.get('action_type', 'N/A')}] {subgoal.get('subgoal', 'N/A')}")
            print(f"       Priority: {subgoal.get('priority', 0)}, Reasoning: {subgoal.get('reasoning', 'N/A')[:50]}...")
        print()

        # Step 2: 语义映射子目标到动作序列
        print("Step 2: 语义映射子目标到动作序列...")
        mapping_start = time.time()

        mapped_actions_with_confidence = self.semantic_mapper.map_subgoals_to_actions(
            subgoals=llm_subgoals,
            initial_page=info.get('current_page', 'home'),
            available_actions=info['available_actions'],
            context={'task_instruction': task_instruction}
        )

        mapping_time = time.time() - mapping_start

        # Extract actions and confidences
        mapped_actions = [action for action, _ in mapped_actions_with_confidence]
        confidences = [conf for _, conf in mapped_actions_with_confidence]

        episode_data['mapped_actions'] = mapped_actions
        episode_data['mapping_confidences'] = confidences
        episode_data['mapping_time'] = mapping_time

        print(f"  映射时间: {mapping_time:.2f}s")
        print(f"  映射的动作数量: {len(mapped_actions)}")
        print(f"  平均置信度: {sum(confidences)/len(confidences):.3f}" if confidences else "  平均置信度: N/A")
        for i, (action, conf) in enumerate(list(zip(mapped_actions, confidences))[:5]):
            print(f"    {i+1}. {action} (置信度: {conf:.3f})")
        if len(mapped_actions) > 5:
            print(f"    ... 还有 {len(mapped_actions) - 5} 个动作")
        print()

        # Step 3: 执行动作序列
        print("Step 3: 执行动作序列...")
        step_count = 0
        total_reward = 0.0
        done = False
        effective_actions = 0  # 有效动作计数

        for action_name, confidence in zip(mapped_actions, confidences):
            if done or step_count >= self.env.max_steps:
                break

            # 将动作名称转换为动作ID
            action_id = self._action_name_to_id(action_name, info['available_actions'])

            if action_id is None:
                print(f"  Warning: 无效动作 '{action_name}'，跳过")
                continue

            # 执行动作
            observation, reward, terminated, truncated, info = self.env.step(action_id)
            done = terminated or truncated

            step_count += 1
            total_reward += reward

            # 统计有效动作（正reward）
            if reward > 0:
                effective_actions += 1

            # 记录step数据
            step_data = {
                'step': step_count,
                'action': action_name,
                'action_id': action_id,
                'reward': reward,
                'cumulative_reward': total_reward,
                'done': done,
                'page': info.get('current_page', 'N/A'),
                'mapping_confidence': confidence
            }
            episode_data['steps'].append(step_data)
            episode_data['rewards'].append(reward)

            # 打印进度（每5步）
            if step_count % 5 == 0 or done:
                print(f"  Step {step_count}: {action_name} (conf={confidence:.2f}) → reward={reward:.3f}, total={total_reward:.3f}, page={info.get('current_page', 'N/A')}")

        # 判断任务成功
        success = info.get('task_success', False) or (done and total_reward >= 0.9)

        episode_data['total_steps'] = step_count
        episode_data['total_reward'] = total_reward
        episode_data['success'] = success
        episode_data['effective_actions'] = effective_actions
        episode_data['action_effectiveness'] = effective_actions / step_count if step_count > 0 else 0.0
        episode_data['end_time'] = datetime.now().isoformat()

        # 打印Episode总结
        print()
        print(f"Episode {episode_id + 1} 总结:")
        print(f"  任务: {task_instruction[:60]}...")
        print(f"  总steps: {step_count}")
        print(f"  有效动作: {effective_actions}/{step_count} ({episode_data['action_effectiveness']*100:.1f}%)")
        print(f"  总reward: {total_reward:.3f}")
        print(f"  成功: {'✓' if success else '✗'}")
        print(f"  LLM子目标数: {len(llm_subgoals)}")
        print(f"  映射动作数: {len(mapped_actions)}")
        print(f"  平均映射置信度: {sum(confidences)/len(confidences):.3f}" if confidences else "  平均映射置信度: N/A")
        print(f"{'─'*60}\n")

        return episode_data

    def _action_name_to_id(self, action_name: str, available_actions: List[str]) -> int:
        """将动作名称转换为动作ID"""
        # WebShop动作映射
        action_map = {
            'search': 0,
            'back': 52,
            'next_page': 53,
            'prev_page': 54
        }

        # click_item_X 动作
        if action_name.startswith('click_item_'):
            try:
                idx = int(action_name.split('_')[-1])
                return idx + 1  # click_item_0 -> action 1
            except:
                return None

        # 其他特定动作
        specific_actions = {
            'add_to_cart': 50,
            'buy_now': 50,  # Same as add_to_cart in WebShop
            'checkout': 51,
            'click_description': 10,
            'click_features': 11,
            'click_reviews': 12,
            'click_options': 13,
        }

        if action_name in specific_actions:
            return specific_actions[action_name]

        # Filter/sort actions (if implemented in environment)
        # For now, these map to generic click actions
        if action_name.startswith('click_') or action_name.startswith('sort_'):
            return 1  # Default to click first item

        return action_map.get(action_name)

    def run_experiment(self, num_episodes: int = 10):
        """
        运行完整实验

        Args:
            num_episodes: Episode数量
        """
        print(f"\n开始运行实验，共 {num_episodes} 个episodes\n")

        # 选择测试任务（从extended instructions中选择）
        test_instructions = random.sample(
            self.env.instructions,
            min(num_episodes, len(self.env.instructions))
        )

        # 运行episodes
        for i, instruction in enumerate(test_instructions):
            try:
                episode_data = self.run_single_episode(i, instruction)
                self.results['episodes'].append(episode_data)
            except Exception as e:
                print(f"Episode {i+1} 失败: {e}")
                import traceback
                traceback.print_exc()

        # 实验结束
        self.results['end_time'] = datetime.now().isoformat()

        # 计算统计数据
        self._compute_statistics()

        # 保存结果
        self._save_results()

        # 打印最终报告
        self._print_final_report()

    def _compute_statistics(self):
        """计算实验统计数据"""
        episodes = self.results['episodes']

        if not episodes:
            self.results['statistics'] = {}
            return

        stats = {
            'total_episodes': len(episodes),
            'successful_episodes': sum(1 for ep in episodes if ep['success']),
            'success_rate': sum(1 for ep in episodes if ep['success']) / len(episodes),
            'avg_steps': sum(ep['total_steps'] for ep in episodes) / len(episodes),
            'avg_reward': sum(ep['total_reward'] for ep in episodes) / len(episodes),
            'avg_llm_subgoals': sum(len(ep['llm_subgoals']) for ep in episodes) / len(episodes),
            'avg_mapped_actions': sum(len(ep['mapped_actions']) for ep in episodes) / len(episodes),
            'avg_llm_time': sum(ep.get('llm_generation_time', 0) for ep in episodes) / len(episodes),
            'avg_mapping_time': sum(ep.get('mapping_time', 0) for ep in episodes) / len(episodes),
            'avg_mapping_confidence': sum(sum(ep.get('mapping_confidences', [0])) / max(len(ep.get('mapping_confidences', [1])), 1) for ep in episodes) / len(episodes),
            'avg_action_effectiveness': sum(ep.get('action_effectiveness', 0) for ep in episodes) / len(episodes)
        }

        self.results['statistics'] = stats

    def _save_results(self):
        """保存实验结果"""
        # 保存完整结果（JSON）
        results_file = self.output_dir / f"{self.experiment_id}_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)

        print(f"\n✓ 结果已保存: {results_file}")

        # 保存统计摘要（TXT）
        summary_file = self.output_dir / f"{self.experiment_id}_summary.txt"
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(self._generate_summary_text())

        print(f"✓ 摘要已保存: {summary_file}\n")

    def _generate_summary_text(self) -> str:
        """生成摘要文本"""
        stats = self.results.get('statistics', {})

        summary = f"""
{'='*60}
实验#4：Few-shot Prompt优化验证 - 结果摘要
{'='*60}

实验信息:
  实验ID: {self.experiment_id}
  开始时间: {self.results['start_time']}
  结束时间: {self.results['end_time']}
  LLM Provider: {self.config['llm']['provider']}
  LLM Model: {self.config['llm'][self.config['llm']['provider']]['model']}

实验结果:
  总Episodes: {stats.get('total_episodes', 0)}
  成功Episodes: {stats.get('successful_episodes', 0)}
  成功率: {stats.get('success_rate', 0)*100:.1f}%

性能指标:
  平均Steps数: {stats.get('avg_steps', 0):.1f}
  平均Reward: {stats.get('avg_reward', 0):.3f}
  平均动作有效性: {stats.get('avg_action_effectiveness', 0)*100:.1f}%

LLM规划质量:
  平均子目标数: {stats.get('avg_llm_subgoals', 0):.1f}
  平均生成时间: {stats.get('avg_llm_time', 0):.2f}s

语义映射质量:
  平均映射动作数: {stats.get('avg_mapped_actions', 0):.1f}
  平均映射时间: {stats.get('avg_mapping_time', 0):.3f}s
  平均映射置信度: {stats.get('avg_mapping_confidence', 0):.3f}

核心研究点验证:
  ✓ LLM高层规划器: {'有效' if stats.get('avg_llm_subgoals', 0) > 0 else '失败'}
  ✓ 语义子目标映射: {'有效' if stats.get('avg_mapping_confidence', 0) > 0.5 else '需改进'}
  ✓ 动作有效性: {'良好' if stats.get('avg_action_effectiveness', 0) > 0.5 else '一般' if stats.get('avg_action_effectiveness', 0) > 0.3 else '较差'}
  ✓ 任务完成能力: {'成功' if stats.get('success_rate', 0) > 0.5 else '部分成功' if stats.get('success_rate', 0) > 0 else '需改进'}

{'='*60}
"""
        return summary

    def _print_final_report(self):
        """打印最终报告"""
        print(self._generate_summary_text())


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='实验#4：Few-shot Prompt优化验证')
    parser.add_argument('--config', type=str, default='config/config.yaml',
                       help='配置文件路径')
    parser.add_argument('--output', type=str, default='experiments/results',
                       help='输出目录')
    parser.add_argument('--episodes', type=int, default=10,
                       help='测试episodes数量')
    parser.add_argument('--seed', type=int, default=42,
                       help='随机种子（可复现性）')

    args = parser.parse_args()

    # 设置随机种子
    random.seed(args.seed)

    # 运行实验
    experiment = Experiment04Runner(args.config, args.output)
    experiment.run_experiment(num_episodes=args.episodes)


if __name__ == '__main__':
    main()
