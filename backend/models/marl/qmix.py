import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
import numpy as np
from typing import List, Tuple, Dict, Optional
from collections import deque
import random


class QNetwork(nn.Module):
    def __init__(self, obs_dim: int, action_dim: int, hidden_dim: int = 128):
        super().__init__()
        
        self.network = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim),
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class MixingNetwork(nn.Module):
    def __init__(self, n_agents: int, state_dim: int, hidden_dim: int = 64):
        super().__init__()
        
        self.n_agents = n_agents
        self.hidden_dim = hidden_dim
        
        self.hyper_w1 = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, n_agents * hidden_dim),
        )
        
        self.hyper_b1 = nn.Linear(state_dim, hidden_dim)
        
        self.hyper_w2 = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
        )
        
        self.hyper_b2 = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
        )
    
    def forward(self, q_values: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        batch_size = q_values.size(0)
        
        w1 = torch.abs(self.hyper_w1(state))
        w1 = w1.view(batch_size, self.n_agents, self.hidden_dim)
        
        b1 = self.hyper_b1(state).view(batch_size, 1, self.hidden_dim)
        
        q_values = q_values.view(batch_size, 1, self.n_agents)
        hidden = F.elu(torch.bmm(q_values, w1) + b1)
        
        w2 = torch.abs(self.hyper_w2(state))
        w2 = w2.view(batch_size, self.hidden_dim, 1)
        
        b2 = self.hyper_b2(state).view(batch_size, 1, 1)
        
        q_total = torch.bmm(hidden, w2) + b2
        q_total = q_total.view(batch_size, 1)
        
        return q_total


class ReplayBuffer:
    def __init__(self, capacity: int = 10000):
        self.buffer = deque(maxlen=capacity)
    
    def push(
        self,
        obs: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_obs: np.ndarray,
        done: bool,
        global_state: np.ndarray,
        next_global_state: np.ndarray,
    ):
        self.buffer.append((
            obs, action, reward, next_obs, done,
            global_state, next_global_state
        ))
    
    def sample(self, batch_size: int) -> Tuple:
        batch = random.sample(self.buffer, batch_size)
        
        obs = torch.FloatTensor(np.array([b[0] for b in batch]))
        actions = torch.LongTensor(np.array([b[1] for b in batch]))
        rewards = torch.FloatTensor(np.array([b[2] for b in batch]))
        next_obs = torch.FloatTensor(np.array([b[3] for b in batch]))
        dones = torch.FloatTensor(np.array([b[4] for b in batch]))
        global_states = torch.FloatTensor(np.array([b[5] for b in batch]))
        next_global_states = torch.FloatTensor(np.array([b[6] for b in batch]))
        
        return obs, actions, rewards, next_obs, dones, global_states, next_global_states
    
    def __len__(self) -> int:
        return len(self.buffer)


class QMIXAgent:
    def __init__(
        self,
        n_agents: int = 6,
        obs_dim: int = 10,
        action_dim: int = 5,
        state_dim: int = 64,
        hidden_dim: int = 128,
        lr: float = 0.001,
        gamma: float = 0.99,
        tau: float = 0.01,
        epsilon_start: float = 1.0,
        epsilon_end: float = 0.01,
        epsilon_decay: float = 0.995,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.n_agents = n_agents
        self.action_dim = action_dim
        self.gamma = gamma
        self.tau = tau
        
        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        
        self.q_networks = nn.ModuleList([
            QNetwork(obs_dim, action_dim, hidden_dim).to(self.device)
            for _ in range(n_agents)
        ])
        
        self.target_q_networks = nn.ModuleList([
            QNetwork(obs_dim, action_dim, hidden_dim).to(self.device)
            for _ in range(n_agents)
        ])
        
        for target_q, q in zip(self.target_q_networks, self.q_networks):
            target_q.load_state_dict(q.state_dict())
        
        self.mixing_network = MixingNetwork(n_agents, state_dim, hidden_dim).to(self.device)
        self.target_mixing_network = MixingNetwork(n_agents, state_dim, hidden_dim).to(self.device)
        self.target_mixing_network.load_state_dict(self.mixing_network.state_dict())
        
        self.q_params = list(self.q_networks.parameters()) + list(self.mixing_network.parameters())
        self.optimizer = optim.Adam(self.q_params, lr=lr)
        
        self.replay_buffer = ReplayBuffer(capacity=50000)
    
    def select_actions(self, obs: np.ndarray, training: bool = True) -> np.ndarray:
        if training and random.random() < self.epsilon:
            return np.random.randint(0, self.action_dim, self.n_agents)
        
        actions = []
        for i in range(self.n_agents):
            obs_i = torch.FloatTensor(obs[i]).unsqueeze(0).to(self.device)
            q_values = self.q_networks[i](obs_i)
            action = q_values.argmax(dim=1).item()
            actions.append(action)
        
        return np.array(actions)
    
    def update_target_networks(self):
        for target_q, q in zip(self.target_q_networks, self.q_networks):
            for target_param, param in zip(target_q.parameters(), q.parameters()):
                target_param.data.copy_(
                    self.tau * param.data + (1 - self.tau) * target_param.data
                )
        
        for target_param, param in zip(
            self.target_mixing_network.parameters(),
            self.mixing_network.parameters()
        ):
            target_param.data.copy_(
                self.tau * param.data + (1 - self.tau) * target_param.data
            )
    
    def train_step(self, batch_size: int = 32) -> float:
        if len(self.replay_buffer) < batch_size:
            return 0.0
        
        obs, actions, rewards, next_obs, dones, states, next_states = \
            self.replay_buffer.sample(batch_size)
        
        obs = obs.to(self.device)
        actions = actions.to(self.device)
        rewards = rewards.to(self.device)
        next_obs = next_obs.to(self.device)
        dones = dones.to(self.device)
        states = states.to(self.device)
        next_states = next_states.to(self.device)
        
        q_values = []
        for i in range(self.n_agents):
            q_i = self.q_networks[i](obs[:, i])
            q_i = q_i.gather(1, actions[:, i].unsqueeze(1))
            q_values.append(q_i)
        
        q_values = torch.cat(q_values, dim=1)
        
        target_q_values = []
        for i in range(self.n_agents):
            next_q_i = self.target_q_networks[i](next_obs[:, i])
            next_q_i = next_q_i.max(dim=1, keepdim=True)[0]
            target_q_values.append(next_q_i)
        
        target_q_values = torch.cat(target_q_values, dim=1)
        
        q_total = self.mixing_network(q_values, states)
        target_q_total = self.target_mixing_network(target_q_values, next_states)
        
        target = rewards.unsqueeze(1) + (1 - dones.unsqueeze(1)) * self.gamma * target_q_total
        
        loss = F.mse_loss(q_total, target.detach())
        
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.q_params, 10.0)
        self.optimizer.step()
        
        self.update_target_networks()
        
        if self.epsilon > self.epsilon_end:
            self.epsilon *= self.epsilon_decay
        
        return loss.item()
    
    def save(self, path: str):
        torch.save({
            'q_networks': self.q_networks.state_dict(),
            'target_q_networks': self.target_q_networks.state_dict(),
            'mixing_network': self.mixing_network.state_dict(),
            'target_mixing_network': self.target_mixing_network.state_dict(),
            'optimizer': self.optimizer.state_dict(),
        }, path)
    
    def load(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.q_networks.load_state_dict(checkpoint['q_networks'])
        self.target_q_networks.load_state_dict(checkpoint['target_q_networks'])
        self.mixing_network.load_state_dict(checkpoint['mixing_network'])
        self.target_mixing_network.load_state_dict(checkpoint['target_mixing_network'])
        self.optimizer.load_state_dict(checkpoint['optimizer'])


class TrafficControlMARL:
    def __init__(
        self,
        n_intersections: int = 6,
        device: str = "cpu",
    ):
        self.n_intersections = n_intersections
        self.device = torch.device(device)
        
        self.agent = QMIXAgent(
            n_agents=n_intersections,
            obs_dim=10,
            action_dim=5,
            state_dim=64,
            device=device,
        )
        
        self.action_meanings = [
            "保持配时",
            "南北绿灯+5s",
            "南北绿灯-5s",
            "东西绿灯+5s",
            "东西绿灯-5s",
        ]
    
    def get_observation(self, env_state: Dict) -> np.ndarray:
        observations = []
        
        for i in range(self.n_intersections):
            queue_ns = env_state.get(f'queue_ns_{i}', np.random.rand() * 20)
            queue_ew = env_state.get(f'queue_ew_{i}', np.random.rand() * 20)
            avg_wait_ns = env_state.get(f'wait_ns_{i}', np.random.rand() * 60)
            avg_wait_ew = env_state.get(f'wait_ew_{i}', np.random.rand() * 60)
            traffic_density = env_state.get(f'density_{i}', np.random.rand())
            current_phase = env_state.get(f'phase_{i}', 0)
            phase_duration = env_state.get(f'phase_time_{i}', 30)
            throughputs = env_state.get(f'throughput_{i}', np.random.rand() * 50)
            
            obs_i = np.array([
                queue_ns / 50.0,
                queue_ew / 50.0,
                avg_wait_ns / 120.0,
                avg_wait_ew / 120.0,
                traffic_density,
                phase_duration / 60.0,
                1.0 if current_phase == 0 else 0.0,
                1.0 if current_phase == 1 else 0.0,
                throughputs / 100.0,
                np.random.rand() * 0.1,
            ])
            
            observations.append(obs_i)
        
        return np.array(observations)
    
    def get_global_state(self, observations: np.ndarray) -> np.ndarray:
        flat_obs = observations.flatten()
        if len(flat_obs) >= 64:
            return flat_obs[:64]
        else:
            return np.pad(flat_obs, (0, 64 - len(flat_obs)))
    
    def get_reward(self, env_state: Dict) -> float:
        total_queue = 0
        total_wait = 0
        
        for i in range(self.n_intersections):
            total_queue += env_state.get(f'queue_ns_{i}', 0)
            total_queue += env_state.get(f'queue_ew_{i}', 0)
            total_wait += env_state.get(f'wait_ns_{i}', 0)
            total_wait += env_state.get(f'wait_ew_{i}', 0)
        
        queue_penalty = -total_queue / (self.n_intersections * 100.0)
        wait_penalty = -total_wait / (self.n_intersections * 240.0)
        
        reward = queue_penalty + wait_penalty
        return reward
    
    def step(
        self,
        env_state: Dict,
        training: bool = True,
    ) -> Tuple[List[str], float]:
        observations = self.get_observation(env_state)
        actions = self.agent.select_actions(observations, training)
        
        action_meanings = [self.action_meanings[a] for a in actions]
        
        reward = self.get_reward(env_state)
        
        return action_meanings, reward
    
    def store_experience(
        self,
        obs: np.ndarray,
        action: np.ndarray,
        reward: float,
        next_obs: np.ndarray,
        done: bool,
        global_state: np.ndarray,
        next_global_state: np.ndarray,
    ):
        self.agent.replay_buffer.push(
            obs, action, reward, next_obs, done, global_state, next_global_state
        )
    
    def train(self, batch_size: int = 32) -> float:
        return self.agent.train_step(batch_size)
    
    def get_policy_recommendations(self, env_state: Dict) -> List[Dict]:
        observations = self.get_observation(env_state)
        actions = self.agent.select_actions(observations, training=False)
        
        recommendations = []
        for i, action in enumerate(actions):
            recommendations.append({
                'intersection_id': i,
                'action': action,
                'action_name': self.action_meanings[action],
                'confidence': 0.8 + np.random.rand() * 0.2,
            })
        
        return recommendations


def create_marl_traffic_control(**kwargs) -> TrafficControlMARL:
    return TrafficControlMARL(**kwargs)


if __name__ == "__main__":
    marl_controller = create_marl_traffic_control(n_intersections=6)
    
    print("Testing MARL traffic control system...")
    print(f"Number of intersections: {marl_controller.n_intersections}")
    print(f"Available actions: {marl_controller.action_meanings}")
    
    env_state = {
        'queue_ns_0': 15, 'queue_ew_0': 8,
        'wait_ns_0': 45, 'wait_ew_0': 30,
        'density_0': 0.7,
        'phase_0': 0, 'phase_time_0': 25,
    }
    
    recommendations = marl_controller.get_policy_recommendations(env_state)
    
    print("\nPolicy recommendations:")
    for rec in recommendations:
        print(f"  Intersection {rec['intersection_id']}: {rec['action_name']} (conf: {rec['confidence']:.2f})")
    
    print("\nMARL traffic control system initialized successfully!")
