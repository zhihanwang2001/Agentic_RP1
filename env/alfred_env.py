"""
ALFRED Environment Wrapper
Implements the ALFRED benchmark for embodied AI agents
Uses AI2-THOR simulator for 3D interactive environments
"""

import json
import numpy as np
import gymnasium as gym
from typing import Dict, Tuple, Any, List, Optional
from pathlib import Path
import random


class ALFREDEnv(gym.Env):
    """
    ALFRED Environment Wrapper
    Integrates AI2-THOR simulator with hierarchical RL framework
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__()

        self.config = config
        self.max_steps = config.get('max_steps', 200)
        self.headless = config.get('headless', True)

        # Load ALFRED data
        alfred_data_path = Path(__file__).parent / "alfred" / "data"
        self.tasks = self._load_alfred_tasks(alfred_data_path)

        if not self.tasks:
            print("WARNING: No ALFRED tasks loaded. Using demo mode.")
            self.demo_mode = True
        else:
            print(f"✓ Loaded {len(self.tasks)} ALFRED tasks")
            self.demo_mode = False

        # Initialize AI2-THOR controller
        try:
            import ai2thor.controller
            self.controller = self._init_controller()
            self.thor_available = True
            print("✓ AI2-THOR controller initialized")
        except ImportError:
            print("WARNING: ai2thor not installed. Running in demo mode.")
            self.controller = None
            self.thor_available = False
            self.demo_mode = True
        except Exception as e:
            print(f"WARNING: AI2-THOR initialization failed: {str(e)[:100]}")
            print("  This is expected on macOS or systems without rendering libraries.")
            print("  Running in demo mode.")
            self.controller = None
            self.thor_available = False
            self.demo_mode = True

        # Define action space
        # ALFRED action types: MoveAhead, RotateLeft, RotateRight, LookUp, LookDown,
        # PickupObject, PutObject, OpenObject, CloseObject, ToggleObjectOn, ToggleObjectOff, SliceObject
        self.action_map = {
            0: 'MoveAhead',
            1: 'MoveBack',
            2: 'RotateLeft',
            3: 'RotateRight',
            4: 'LookUp',
            5: 'LookDown',
            6: 'PickupObject',
            7: 'PutObject',
            8: 'OpenObject',
            9: 'CloseObject',
            10: 'ToggleObjectOn',
            11: 'ToggleObjectOff',
            12: 'SliceObject',
            13: 'Done'
        }
        self.action_space = gym.spaces.Discrete(len(self.action_map))

        # Define observation space (text-based for LLM integration)
        self.observation_space = gym.spaces.Text(max_length=4096)

        # Environment state
        self.reset()

    def _load_alfred_tasks(self, data_path: Path) -> List[Dict]:
        """Load ALFRED task definitions"""
        tasks = []

        # Try to load from JSON splits
        splits_file = data_path / "splits" / "train.json"
        if splits_file.exists():
            with open(splits_file, 'r') as f:
                task_ids = json.load(f)

            # Load task annotations
            for task_id in task_ids[:100]:  # Limit to 100 tasks for initial testing
                task_file = data_path / "json_2.1.0" / f"{task_id}.json"
                if task_file.exists():
                    with open(task_file, 'r') as f:
                        task_data = json.load(f)
                        tasks.append(task_data)

        return tasks

    def _init_controller(self):
        """Initialize AI2-THOR controller"""
        import ai2thor.controller

        controller_config = {
            'width': 300,
            'height': 300,
            'renderDepthImage': False,
            'renderInstanceSegmentation': False,
            'visibilityDistance': 1.5,
            'gridSize': 0.25
        }

        if self.headless:
            controller_config['platform'] = 'CloudRendering'

        return ai2thor.controller.Controller(**controller_config)

    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[str, Dict]:
        """Reset environment to initial state"""
        super().reset(seed=seed)

        if self.demo_mode:
            return self._reset_demo_mode()

        # Select random task
        self.current_task = random.choice(self.tasks)

        # Extract task information
        self.goal = self.current_task.get('turk_annotations', [{}])[0].get('task_desc', 'Complete the task')
        self.task_type = self.current_task.get('task_type', 'unknown')

        # Get initial scene configuration
        scene = self.current_task.get('scene', {})
        scene_num = scene.get('scene_num', 1)
        floor_plan = f"FloorPlan{scene_num}"

        # Reset THOR controller to initial scene
        if self.thor_available:
            self.controller.reset(floor_plan)

            # Set agent initial position
            init_action = self.current_task.get('scene', {}).get('init_action', {})
            if init_action:
                self.controller.step(
                    action='TeleportFull',
                    x=init_action.get('x', 0),
                    y=init_action.get('y', 0),
                    z=init_action.get('z', 0),
                    rotation=dict(x=0, y=init_action.get('rotation', 0), z=0),
                    horizon=init_action.get('horizon', 0)
                )

        # Reset environment state
        self.current_step = 0
        self.done = False
        self.inventory = []
        self.completed_subgoals = []

        observation = self._get_observation()
        info = {
            'instruction': self.goal,
            'task_type': self.task_type,
            'available_actions': list(self.action_map.values()),
            'step': self.current_step
        }

        return observation, info

    def _reset_demo_mode(self) -> Tuple[str, Dict]:
        """Reset in demo mode (no THOR/tasks available)"""
        self.current_step = 0
        self.done = False
        self.inventory = []
        self.goal = "Heat a slice of apple and put it in the trash"
        self.task_type = "demo"

        observation = (
            f"Task: {self.goal}\n"
            f"You are in a kitchen.\n"
            f"Visible objects: apple, knife, microwave, trash can\n"
            f"Inventory: {self.inventory}\n"
            f"Step: {self.current_step}/{self.max_steps}"
        )

        info = {
            'instruction': self.goal,
            'task_type': self.task_type,
            'available_actions': list(self.action_map.values()),
            'step': self.current_step,
            'demo_mode': True
        }

        return observation, info

    def step(self, action: int) -> Tuple[str, float, bool, bool, Dict]:
        """Execute one step in the environment"""
        if self.done:
            raise RuntimeError("Episode is done. Call reset().")

        self.current_step += 1

        if self.demo_mode:
            return self._step_demo_mode(action)

        # Get action name
        action_name = self.action_map.get(action, 'MoveAhead')

        # Execute action in THOR
        reward = 0.0
        if self.thor_available:
            event = self.controller.step(action=action_name)

            # Compute reward based on task progress
            reward = self._compute_reward(event, action_name)

            # Check if task is complete
            if action_name == 'Done' or self._check_goal_satisfied(event):
                self.done = True
                reward += 10.0  # Large completion bonus
        else:
            # Fallback if THOR not available
            reward = -0.01  # Small step penalty

        # Check timeout
        if self.current_step >= self.max_steps:
            self.done = True
            reward -= 0.5

        observation = self._get_observation()
        info = {
            'instruction': self.goal,
            'task_type': self.task_type,
            'available_actions': list(self.action_map.values()),
            'step': self.current_step,
            'inventory': self.inventory
        }

        terminated = self.done
        truncated = self.current_step >= self.max_steps

        return observation, reward, terminated, truncated, info

    def _step_demo_mode(self, action: int) -> Tuple[str, float, bool, bool, Dict]:
        """Execute step in demo mode"""
        action_name = self.action_map.get(action, 'MoveAhead')

        # Simple heuristic rewards for demo
        reward = -0.01  # Step penalty

        if action_name == 'PickupObject' and 'apple' not in self.inventory:
            self.inventory.append('apple')
            reward = 0.5
        elif action_name == 'SliceObject' and 'apple' in self.inventory:
            self.inventory.remove('apple')
            self.inventory.append('apple_slice')
            reward = 0.5
        elif action_name == 'Done' and 'apple_slice' in self.inventory:
            self.done = True
            reward = 10.0

        if self.current_step >= self.max_steps:
            self.done = True
            reward -= 0.5

        observation = (
            f"Task: {self.goal}\n"
            f"You are in a kitchen.\n"
            f"Visible objects: apple, knife, microwave, trash can\n"
            f"Inventory: {self.inventory}\n"
            f"Step: {self.current_step}/{self.max_steps}\n"
            f"Last action: {action_name}"
        )

        info = {
            'instruction': self.goal,
            'task_type': self.task_type,
            'available_actions': list(self.action_map.values()),
            'step': self.current_step,
            'inventory': self.inventory,
            'demo_mode': True
        }

        terminated = self.done
        truncated = self.current_step >= self.max_steps

        return observation, reward, terminated, truncated, info

    def _get_observation(self) -> str:
        """Get text observation of current state"""
        if self.demo_mode or not self.thor_available:
            return (
                f"Task: {self.goal}\n"
                f"Current step: {self.current_step}/{self.max_steps}\n"
                f"Inventory: {self.inventory}\n"
                f"(Demo mode - AI2-THOR not available)"
            )

        # Get state from THOR
        event = self.controller.last_event

        # Extract visible objects
        visible_objects = [obj['objectType'] for obj in event.metadata['objects'] if obj['visible']]

        # Build observation string
        obs_parts = [
            f"Task: {self.goal}",
            f"Task Type: {self.task_type}",
            f"Step: {self.current_step}/{self.max_steps}",
            f"",
            f"Agent Status:",
            f"  Position: ({event.metadata['agent']['position']['x']:.2f}, "
            f"{event.metadata['agent']['position']['z']:.2f})",
            f"  Rotation: {event.metadata['agent']['rotation']['y']:.0f}°",
            f"  Inventory: {self.inventory}",
            f"",
            f"Visible Objects ({len(visible_objects)}):",
        ]

        # Add visible objects (limit to 10)
        for i, obj in enumerate(visible_objects[:10]):
            obs_parts.append(f"  [{i}] {obj}")

        if len(visible_objects) > 10:
            obs_parts.append(f"  ... and {len(visible_objects) - 10} more")

        return "\n".join(obs_parts)

    def _compute_reward(self, event, action_name: str) -> float:
        """Compute reward based on task progress"""
        reward = -0.01  # Small step penalty

        # Reward for successful actions
        if event.metadata['lastActionSuccess']:
            reward += 0.1

            # Specific action rewards
            if action_name == 'PickupObject':
                reward += 0.3
            elif action_name == 'PutObject':
                reward += 0.3
            elif action_name in ['ToggleObjectOn', 'ToggleObjectOff']:
                reward += 0.2
            elif action_name == 'SliceObject':
                reward += 0.4
        else:
            # Penalty for failed actions
            reward -= 0.05

        return reward

    def _check_goal_satisfied(self, event) -> bool:
        """Check if the goal has been satisfied"""
        # This would need task-specific goal checking logic
        # For now, return False (goal checking happens via 'Done' action)
        return False

    def render(self):
        """Render the environment"""
        print("\n" + "=" * 60)
        print(self._get_observation())
        print("=" * 60)

    def close(self):
        """Close the environment and cleanup"""
        if self.thor_available and self.controller:
            self.controller.stop()
