import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import numpy as np
from collections import deque, namedtuple
import random
from typing import List, Tuple, Dict, Optional


Transition = namedtuple('Transition', ('state', 'action', 'reward', 'next_state', 'done'))


class ReplayBuffer:
    def __init__(self, capacity: int = 100000):
        self.buffer = deque(maxlen=capacity)
    
    def push(self, *args):
        self.buffer.append(Transition(*args))
    
    def sample(self, batch_size: int) -> Transition:
        return random.sample(self.buffer, batch_size)
    
    def __len__(self) -> int:
        return len(self.buffer)


class DQNNetwork(nn.Module):
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256):
        super().__init__()
        
        self.layers = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.LayerNorm(hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim),
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.layers(x)


class DuelingDQN(nn.Module):
    def __init__(self, state_dim: int, action_dim: int, hidden_dim: int = 256):
        super().__init__()
        
        self.feature = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
        )
        
        self.advantage = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim),
        )
        
        self.value = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        features = self.feature(x)
        advantage = self.advantage(features)
        value = self.value(features)
        return value + advantage - advantage.mean(dim=1, keepdim=True)


class TrafficLightDQNAgent:
    def __init__(
        self,
        state_dim: int = 16,
        action_dim: int = 5,
        hidden_dim: int = 256,
        lr: float = 1e-4,
        gamma: float = 0.95,
        epsilon_start: float = 1.0,
        epsilon_end: float = 0.01,
        epsilon_decay: float = 0.995,
        target_update: int = 100,
        buffer_size: int = 100000,
        batch_size: int = 64,
        device: str = "cpu",
        use_dueling: bool = True,
    ):
        self.device = torch.device(device)
        self.action_dim = action_dim
        self.gamma = gamma
        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        self.target_update = target_update
        self.batch_size = batch_size
        self.update_count = 0
        
        if use_dueling:
            self.policy_net = DuelingDQN(state_dim, action_dim, hidden_dim).to(self.device)
            self.target_net = DuelingDQN(state_dim, action_dim, hidden_dim).to(self.device)
        else:
            self.policy_net = DQNNetwork(state_dim, action_dim, hidden_dim).to(self.device)
            self.target_net = DQNNetwork(state_dim, action_dim, hidden_dim).to(self.device)
        
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()
        
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=lr)
        self.replay_buffer = ReplayBuffer(buffer_size)
        
        self.action_descriptions = [
            "保持不变",
            "南北方向+5秒",
            "南北方向-5秒",
            "东西方向+5秒",
            "东西方向-5秒",
        ]
    
    def get_state(
        self,
        queue_lengths: Dict[str, int],
        current_phase: int,
        phase_duration: int,
        congestion_prediction: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        state = [
            queue_lengths.get('north', 0) / 50.0,
            queue_lengths.get('south', 0) / 50.0,
            queue_lengths.get('east', 0) / 50.0,
            queue_lengths.get('west', 0) / 50.0,
            current_phase / 2.0,
            phase_duration / 60.0,
            sum(queue_lengths.values()) / 200.0,
            max(queue_lengths.values()) / 50.0,
        ]
        
        if congestion_prediction is not None:
            state.extend(congestion_prediction[:8] / 100.0)
        
        while len(state) < 16:
            state.append(0.0)
        
        return np.array(state[:16], dtype=np.float32)
    
    def select_action(self, state: np.ndarray, deterministic: bool = False) -> Tuple[int, float]:
        if not deterministic and random.random() < self.epsilon:
            action = random.randint(0, self.action_dim - 1)
            q_value = 0.0
        else:
            with torch.no_grad():
                state_tensor = torch.tensor(state, dtype=torch.float32).unsqueeze(0).to(self.device)
                q_values = self.policy_net(state_tensor)
                action = q_values.argmax(dim=1).item()
                q_value = q_values[0, action].item()
        
        return action, q_value
    
    def store_transition(
        self,
        state: np.ndarray,
        action: int,
        reward: float,
        next_state: np.ndarray,
        done: bool,
    ):
        self.replay_buffer.push(
            torch.tensor(state, dtype=torch.float32),
            torch.tensor([action], dtype=torch.long),
            torch.tensor([reward], dtype=torch.float32),
            torch.tensor(next_state, dtype=torch.float32),
            torch.tensor([done], dtype=torch.float32),
        )
    
    def train_step(self) -> Dict[str, float]:
        if len(self.replay_buffer) < self.batch_size:
            return {'loss': 0.0}
        
        transitions = self.replay_buffer.sample(self.batch_size)
        batch = Transition(*zip(*transitions))
        
        state_batch = torch.stack(batch.state).to(self.device)
        action_batch = torch.cat(batch.action).to(self.device)
        reward_batch = torch.cat(batch.reward).to(self.device)
        next_state_batch = torch.stack(batch.next_state).to(self.device)
        done_batch = torch.cat(batch.done).to(self.device)
        
        current_q_values = self.policy_net(state_batch).gather(1, action_batch.unsqueeze(1))
        
        with torch.no_grad():
            next_actions = self.policy_net(next_state_batch).argmax(1)
            next_q_values = self.target_net(next_state_batch).gather(1, next_actions.unsqueeze(1)).squeeze(1)
            target_q_values = reward_batch + self.gamma * next_q_values * (1 - done_batch)
        
        loss = F.smooth_l1_loss(current_q_values.squeeze(), target_q_values)
        
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 100)
        self.optimizer.step()
        
        self.update_count += 1
        if self.update_count % self.target_update == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())
        
        self.epsilon = max(self.epsilon_end, self.epsilon * self.epsilon_decay)
        
        return {
            'loss': loss.item(),
            'epsilon': self.epsilon,
            'avg_q_value': current_q_values.mean().item(),
        }
    
    def compute_reward(
        self,
        queue_lengths: Dict[str, int],
        phase_switches: int = 0,
        waiting_time: float = 0.0,
    ) -> float:
        total_queue = sum(queue_lengths.values())
        max_queue = max(queue_lengths.values())
        
        queue_penalty = -(total_queue + max_queue * 2)
        switch_penalty = -phase_switches * 5
        waiting_penalty = -waiting_time / 10.0
        
        reward = queue_penalty + switch_penalty + waiting_penalty
        
        return reward
    
    def apply_action(
        self,
        action: int,
        current_timing: Dict[str, int],
    ) -> Dict[str, int]:
        new_timing = current_timing.copy()
        
        if action == 1:
            new_timing['northSouth'] = min(120, new_timing.get('northSouth', 30) + 5)
        elif action == 2:
            new_timing['northSouth'] = max(10, new_timing.get('northSouth', 30) - 5)
        elif action == 3:
            new_timing['eastWest'] = min(120, new_timing.get('eastWest', 30) + 5)
        elif action == 4:
            new_timing['eastWest'] = max(10, new_timing.get('eastWest', 30) - 5)
        
        return new_timing
    
    def save(self, path: str):
        torch.save({
            'policy_net': self.policy_net.state_dict(),
            'target_net': self.target_net.state_dict(),
            'optimizer': self.optimizer.state_dict(),
            'epsilon': self.epsilon,
        }, path)
    
    def load(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.policy_net.load_state_dict(checkpoint['policy_net'])
        self.target_net.load_state_dict(checkpoint['target_net'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])
        self.epsilon = checkpoint['epsilon']
    
    def get_action_description(self, action: int) -> str:
        return self.action_descriptions[action]


def create_traffic_light_agent(**kwargs) -> TrafficLightDQNAgent:
    return TrafficLightDQNAgent(**kwargs)


if __name__ == "__main__":
    agent = create_traffic_light_agent()
    
    queue_lengths = {'north': 10, 'south': 8, 'east': 15, 'west': 12}
    state = agent.get_state(queue_lengths, current_phase=0, phase_duration=25)
    
    action, q_value = agent.select_action(state, deterministic=True)
    
    print(f"State shape: {state.shape}")
    print(f"Selected action: {action} ({agent.get_action_description(action)})")
    print(f"Q-value: {q_value:.3f}")
    print(f"Agent initialized successfully!")
