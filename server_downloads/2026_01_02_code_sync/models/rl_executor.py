"""
RL Executor - Low-level execution module
Implements PPO algorithm to execute actions based on high-level subgoals
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.distributions import Categorical
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
import logging
from collections import deque

logger = logging.getLogger(__name__)


class PolicyNetwork(nn.Module):
    """
    Policy Network
    Input: state representation
    Output: action probabilities
    """

    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        action_dim: int,
        dropout: float = 0.1
    ):
        super(PolicyNetwork, self).__init__()

        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, action_dim),
            nn.Softmax(dim=-1)
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """Forward pass to get action probabilities"""
        return self.network(state)


class ValueNetwork(nn.Module):
    """
    Value Network
    Input: state representation
    Output: state value estimate
    """

    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        dropout: float = 0.1
    ):
        super(ValueNetwork, self).__init__()

        self.network = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 1)
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        """Forward pass to estimate state value"""
        return self.network(state)


class TextEncoder(nn.Module):
    """
    Text Encoder
    Converts text observations to fixed-dimension vectors
    Uses simple embedding + average pooling
    """

    def __init__(
        self,
        vocab_size: int = 10000,
        embedding_dim: int = 128,
        output_dim: int = 256
    ):
        super(TextEncoder, self).__init__()

        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        self.fc = nn.Linear(embedding_dim, output_dim)
        self.vocab_size = vocab_size

    def tokenize(self, text: str) -> List[int]:
        """
        Simple tokenization using hash-based word mapping
        """
        # Simple word splitting
        words = text.lower().split()

        # Map words to vocab using hash
        tokens = [hash(word) % self.vocab_size for word in words]

        return tokens

    def forward(self, text: str) -> torch.Tensor:
        """Text encoding forward pass"""
        tokens = self.tokenize(text)

        # Get device from embedding layer
        device = self.embedding.weight.device

        if len(tokens) == 0:
            # Return zero vector for empty text
            return torch.zeros(1, self.fc.out_features, device=device)

        # Convert to tensor on correct device
        token_tensor = torch.tensor(tokens, dtype=torch.long, device=device)

        # Embedding
        embedded = self.embedding(token_tensor)

        # Average pooling
        pooled = embedded.mean(dim=0, keepdim=True)

        # Projection
        encoded = self.fc(pooled)

        return encoded


class ExperienceBuffer:
    """Experience replay buffer"""

    def __init__(self, capacity: int = 10000):
        self.capacity = capacity
        self.buffer = deque(maxlen=capacity)

    def push(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool,
        log_prob: float,
        value: float
    ):
        """Add experience"""
        self.buffer.append({
            'state': state,
            'action': action,
            'reward': reward,
            'next_state': next_state,
            'done': done,
            'log_prob': log_prob,
            'value': value
        })

    def sample_all(self) -> Dict[str, List]:
        """Get all experiences"""
        if len(self.buffer) == 0:
            return {
                'states': [],
                'actions': [],
                'rewards': [],
                'next_states': [],
                'dones': [],
                'log_probs': [],
                'values': []
            }

        batch = {
            'states': [exp['state'] for exp in self.buffer],
            'actions': [exp['action'] for exp in self.buffer],
            'rewards': [exp['reward'] for exp in self.buffer],
            'next_states': [exp['next_state'] for exp in self.buffer],
            'dones': [exp['done'] for exp in self.buffer],
            'log_probs': [exp['log_prob'] for exp in self.buffer],
            'values': [exp['value'] for exp in self.buffer]
        }

        return batch

    def clear(self):
        """Clear buffer"""
        self.buffer.clear()

    def __len__(self) -> int:
        return len(self.buffer)


class RLExecutor:
    """
    RL Executor
    Uses PPO algorithm to execute subgoals
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

        # Device
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"Using device: {self.device}")

        # Network parameters
        self.state_dim = config.get('state_dim', 256)
        self.hidden_dim = config.get('hidden_dim', 256)
        self.action_dim = config.get('action_dim', 100)

        # Initialize networks
        self.text_encoder = TextEncoder(output_dim=self.state_dim).to(self.device)
        self.policy_net = PolicyNetwork(
            self.state_dim, self.hidden_dim, self.action_dim
        ).to(self.device)
        self.value_net = ValueNetwork(
            self.state_dim, self.hidden_dim
        ).to(self.device)

        # Optimizers
        self.policy_optimizer = optim.Adam(
            list(self.policy_net.parameters()) + list(self.text_encoder.parameters()),
            lr=config.get('learning_rate', 3e-4)
        )
        self.value_optimizer = optim.Adam(
            self.value_net.parameters(),
            lr=config.get('learning_rate', 3e-4)
        )

        # PPO parameters
        self.gamma = config.get('gamma', 0.99)
        self.gae_lambda = config.get('gae_lambda', 0.95)
        self.clip_range = config.get('clip_range', 0.2)
        self.value_coef = config.get('value_coef', 0.5)
        self.entropy_coef = config.get('entropy_coef', 0.01)
        self.n_epochs = config.get('n_epochs', 10)
        self.batch_size = config.get('batch_size', 64)

        # Experience buffer
        self.buffer = ExperienceBuffer(capacity=config.get('buffer_capacity', 10000))

        # Statistics
        self.training_step = 0
        self.episode_count = 0

    def encode_state(self, observation: str) -> torch.Tensor:
        """
        Encode text observation to state vector

        Args:
            observation: Text observation

        Returns:
            State vector tensor
        """
        with torch.no_grad():
            state_vector = self.text_encoder(observation)
        return state_vector

    def select_action(
        self,
        observation: str,
        deterministic: bool = False
    ) -> Tuple[int, float, float]:
        """
        Select action based on current observation

        Args:
            observation: Text observation
            deterministic: Whether to use deterministic policy (for evaluation)

        Returns:
            (action, log_prob, value)
        """
        # Encode state
        state = self.encode_state(observation).to(self.device)

        # Get action probabilities
        action_probs = self.policy_net(state)

        # Get state value
        value = self.value_net(state).item()

        if deterministic:
            # Deterministic: select highest probability action
            action = torch.argmax(action_probs).item()
            log_prob = torch.log(action_probs[0, action]).item()
        else:
            # Stochastic sampling
            dist = Categorical(action_probs)
            action_tensor = dist.sample()
            action = action_tensor.item()
            log_prob = dist.log_prob(action_tensor).item()

        return action, log_prob, value

    def compute_gae(
        self,
        rewards: List[float],
        values: List[float],
        dones: List[bool],
        next_value: float = 0.0
    ) -> Tuple[List[float], List[float]]:
        """
        Compute Generalized Advantage Estimation (GAE)

        Args:
            rewards: Reward list
            values: Value list
            dones: Done flags
            next_value: Next state value

        Returns:
            (advantages, returns)
        """
        advantages = []
        returns = []

        gae = 0
        next_value = next_value

        for t in reversed(range(len(rewards))):
            if t == len(rewards) - 1:
                next_non_terminal = 1.0 - float(dones[t])
                next_val = next_value
            else:
                next_non_terminal = 1.0 - float(dones[t])
                next_val = values[t + 1]

            delta = rewards[t] + self.gamma * next_val * next_non_terminal - values[t]
            gae = delta + self.gamma * self.gae_lambda * next_non_terminal * gae

            advantages.insert(0, gae)
            returns.insert(0, gae + values[t])

        return advantages, returns

    def update(self) -> Dict[str, float]:
        """
        Update policy and value networks using PPO

        Returns:
            Update statistics
        """
        if len(self.buffer) < self.batch_size:
            logger.warning(f"Buffer too small ({len(self.buffer)}), skipping update")
            return {}

        # Get all experiences
        batch = self.buffer.sample_all()

        # Compute GAE
        advantages, returns = self.compute_gae(
            batch['rewards'],
            batch['values'],
            batch['dones']
        )

        # Convert to tensors
        states = [self.encode_state(obs) if isinstance(obs, str) else torch.tensor(obs, dtype=torch.float32)
                  for obs in batch['states']]
        states = torch.cat(states).to(self.device)

        actions = torch.tensor(batch['actions'], dtype=torch.long).to(self.device)
        old_log_probs = torch.tensor(batch['log_probs'], dtype=torch.float32).to(self.device)
        advantages_tensor = torch.tensor(advantages, dtype=torch.float32).to(self.device)
        returns_tensor = torch.tensor(returns, dtype=torch.float32).to(self.device)

        # Normalize advantages
        advantages_tensor = (advantages_tensor - advantages_tensor.mean()) / (advantages_tensor.std() + 1e-8)

        # PPO update for multiple epochs
        total_policy_loss = 0
        total_value_loss = 0
        total_entropy = 0

        for epoch in range(self.n_epochs):
            # Forward pass
            action_probs = self.policy_net(states)
            values = self.value_net(states).squeeze()

            # Compute current log probs
            dist = Categorical(action_probs)
            curr_log_probs = dist.log_prob(actions)

            # Entropy
            entropy = dist.entropy().mean()

            # PPO ratio
            ratio = torch.exp(curr_log_probs - old_log_probs)

            # Clipped surrogate objective
            surr1 = ratio * advantages_tensor
            surr2 = torch.clamp(ratio, 1.0 - self.clip_range, 1.0 + self.clip_range) * advantages_tensor
            policy_loss = -torch.min(surr1, surr2).mean()

            # Value loss
            value_loss = nn.MSELoss()(values, returns_tensor)

            # Total loss
            loss = policy_loss + self.value_coef * value_loss - self.entropy_coef * entropy

            # Update networks
            self.policy_optimizer.zero_grad()
            self.value_optimizer.zero_grad()
            loss.backward()

            # Gradient clipping
            torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), max_norm=0.5)
            torch.nn.utils.clip_grad_norm_(self.value_net.parameters(), max_norm=0.5)

            self.policy_optimizer.step()
            self.value_optimizer.step()

            total_policy_loss += policy_loss.item()
            total_value_loss += value_loss.item()
            total_entropy += entropy.item()

        self.training_step += 1

        # Clear buffer
        self.buffer.clear()

        stats = {
            'policy_loss': total_policy_loss / self.n_epochs,
            'value_loss': total_value_loss / self.n_epochs,
            'entropy': total_entropy / self.n_epochs,
            'training_step': self.training_step
        }

        return stats

    def execute_subgoal(
        self,
        env: Any,
        subgoal: Any,
        max_steps: int = 20,
        collect_experience: bool = True
    ) -> Tuple[bool, List[Tuple], float]:
        """
        Execute a single subgoal

        Args:
            env: Environment
            subgoal: Subgoal object
            max_steps: Maximum steps
            collect_experience: Whether to collect experience for training

        Returns:
            (success, trajectory, total_reward)
        """
        trajectory = []
        total_reward = 0.0
        success = False

        for step in range(max_steps):
            # Get current observation
            try:
                # Try to get observation from env
                obs = env._get_observation() if hasattr(env, '_get_observation') else ""
            except:
                obs = ""

            # Select action
            action, log_prob, value = self.select_action(obs, deterministic=False)

            # Execute action
            try:
                next_obs, reward, terminated, truncated, info = env.step(action)
            except Exception as e:
                logger.error(f"Error executing action: {e}")
                break

            # Encode states for storage
            state_encoded = self.encode_state(obs).cpu().numpy()
            next_state_encoded = self.encode_state(next_obs).cpu().numpy()

            # Record trajectory
            trajectory.append((obs, action, reward, terminated, truncated, info))
            total_reward += reward

            # Collect experience
            if collect_experience:
                self.buffer.push(
                    state=state_encoded,
                    action=action,
                    reward=reward,
                    next_state=next_state_encoded,
                    done=terminated or truncated,
                    log_prob=log_prob,
                    value=value
                )

            # Check if done
            if terminated or truncated:
                success = terminated and reward > 0
                break

        return success, trajectory, total_reward

    def save_checkpoint(self, path: str):
        """Save model checkpoint"""
        checkpoint = {
            'policy_net': self.policy_net.state_dict(),
            'value_net': self.value_net.state_dict(),
            'text_encoder': self.text_encoder.state_dict(),
            'policy_optimizer': self.policy_optimizer.state_dict(),
            'value_optimizer': self.value_optimizer.state_dict(),
            'training_step': self.training_step,
            'episode_count': self.episode_count,
            'config': self.config
        }
        torch.save(checkpoint, path)
        logger.info(f"Checkpoint saved to {path}")

    def load_checkpoint(self, path: str):
        """Load model checkpoint"""
        checkpoint = torch.load(path, map_location=self.device)
        self.policy_net.load_state_dict(checkpoint['policy_net'])
        self.value_net.load_state_dict(checkpoint['value_net'])
        self.text_encoder.load_state_dict(checkpoint['text_encoder'])
        self.policy_optimizer.load_state_dict(checkpoint['policy_optimizer'])
        self.value_optimizer.load_state_dict(checkpoint['value_optimizer'])
        self.training_step = checkpoint['training_step']
        self.episode_count = checkpoint['episode_count']
        logger.info(f"Checkpoint loaded from {path}")
