import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from typing import List, Tuple, Dict, Optional
import copy
import numpy as np


class MAMLNetwork(nn.Module):
    def __init__(
        self,
        input_dim: int = 8,
        hidden_dim: int = 128,
        output_dim: int = 12,
        num_layers: int = 3,
    ):
        super().__init__()
        
        layers = []
        in_dim = input_dim
        
        for _ in range(num_layers):
            layers.extend([
                nn.Linear(in_dim, hidden_dim),
                nn.LayerNorm(hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.1),
            ])
            in_dim = hidden_dim
        
        layers.append(nn.Linear(hidden_dim, output_dim))
        layers.append(nn.Sigmoid())
        
        self.network = nn.Sequential(*layers)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class MAML:
    def __init__(
        self,
        model: nn.Module,
        inner_lr: float = 0.01,
        outer_lr: float = 0.001,
        inner_steps: int = 3,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.model = model.to(self.device)
        self.inner_lr = inner_lr
        self.inner_steps = inner_steps
        
        self.outer_optimizer = optim.Adam(self.model.parameters(), lr=outer_lr)
    
    def clone_model(self) -> nn.Module:
        model_clone = copy.deepcopy(self.model)
        return model_clone.to(self.device)
    
    def inner_loop(
        self,
        model: nn.Module,
        support_x: torch.Tensor,
        support_y: torch.Tensor,
    ) -> nn.Module:
        model_clone = self.clone_model()
        optimizer = optim.SGD(model_clone.parameters(), lr=self.inner_lr)
        
        for _ in range(self.inner_steps):
            optimizer.zero_grad()
            pred = model_clone(support_x)
            loss = F.mse_loss(pred, support_y)
            loss.backward()
            optimizer.step()
        
        return model_clone
    
    def outer_step(
        self,
        tasks: List[Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]],
    ) -> float:
        self.outer_optimizer.zero_grad()
        total_loss = 0.0
        
        for support_x, support_y, query_x, query_y in tasks:
            support_x = support_x.to(self.device)
            support_y = support_y.to(self.device)
            query_x = query_x.to(self.device)
            query_y = query_y.to(self.device)
            
            adapted_model = self.inner_loop(support_x, support_y)
            
            with torch.set_grad_enabled(True):
                pred = adapted_model(query_x)
                loss = F.mse_loss(pred, query_y)
                total_loss += loss
        
        total_loss /= len(tasks)
        total_loss.backward()
        self.outer_optimizer.step()
        
        return total_loss.item()
    
    def fast_adapt(
        self,
        support_x: torch.Tensor,
        support_y: torch.Tensor,
        adapt_steps: Optional[int] = None,
    ) -> nn.Module:
        if adapt_steps is None:
            adapt_steps = self.inner_steps * 2
        
        model_clone = self.clone_model()
        optimizer = optim.SGD(model_clone.parameters(), lr=self.inner_lr)
        
        support_x = support_x.to(self.device)
        support_y = support_y.to(self.device)
        
        for _ in range(adapt_steps):
            optimizer.zero_grad()
            pred = model_clone(support_x)
            loss = F.mse_loss(pred, support_y)
            loss.backward()
            optimizer.step()
        
        return model_clone.eval()
    
    @torch.no_grad()
    def meta_predict(
        self,
        model: nn.Module,
        x: torch.Tensor,
    ) -> torch.Tensor:
        return model(x.to(self.device)).cpu()
    
    def save(self, path: str):
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.outer_optimizer.state_dict(),
        }, path)
    
    def load(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.outer_optimizer.load_state_dict(checkpoint['optimizer_state_dict'])


class TrafficScenarioGenerator:
    def __init__(self, num_nodes: int = 16, seq_len: int = 12):
        self.num_nodes = num_nodes
        self.seq_len = seq_len
    
    def generate_normal_traffic(self, batch_size: int) -> Tuple[torch.Tensor, torch.Tensor]:
        x = torch.rand(batch_size, self.seq_len, self.num_nodes, 8) * 0.5 + 0.25
        y = torch.rand(batch_size, 12) * 0.5 + 0.3
        return x.view(batch_size, -1), y
    
    def generate_rainy_traffic(self, batch_size: int) -> Tuple[torch.Tensor, torch.Tensor]:
        x = torch.rand(batch_size, self.seq_len, self.num_nodes, 8) * 0.4 + 0.35
        y = torch.rand(batch_size, 12) * 0.3 + 0.5
        return x.view(batch_size, -1), y
    
    def generate_accident_traffic(self, batch_size: int) -> Tuple[torch.Tensor, torch.Tensor]:
        x = torch.rand(batch_size, self.seq_len, self.num_nodes, 8) * 0.3 + 0.6
        y = torch.rand(batch_size, 12) * 0.2 + 0.7
        return x.view(batch_size, -1), y
    
    def generate_rush_hour_traffic(self, batch_size: int) -> Tuple[torch.Tensor, torch.Tensor]:
        x = torch.rand(batch_size, self.seq_len, self.num_nodes, 8) * 0.4 + 0.4
        y = torch.rand(batch_size, 12) * 0.4 + 0.45
        return x.view(batch_size, -1), y
    
    def generate_meta_task(
        self,
        scenario_type: str,
        k_shot: int = 5,
        k_query: int = 15,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        generators = {
            'normal': self.generate_normal_traffic,
            'rainy': self.generate_rainy_traffic,
            'accident': self.generate_accident_traffic,
            'rush_hour': self.generate_rush_hour_traffic,
        }
        
        generator = generators[scenario_type]
        
        support_x, support_y = generator(k_shot)
        query_x, query_y = generator(k_query)
        
        return support_x, support_y, query_x, query_y
    
    def sample_batch_tasks(
        self,
        num_tasks: int = 4,
        k_shot: int = 5,
        k_query: int = 15,
    ) -> List[Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]]:
        scenarios = ['normal', 'rainy', 'accident', 'rush_hour']
        tasks = []
        
        for _ in range(num_tasks):
            scenario = np.random.choice(scenarios)
            task = self.generate_meta_task(scenario, k_shot, k_query)
            tasks.append(task)
        
        return tasks


class MetaLearnedPredictor:
    def __init__(
        self,
        input_dim: int = 1536,
        hidden_dim: int = 256,
        output_dim: int = 12,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.base_model = MAMLNetwork(input_dim, hidden_dim, output_dim)
        self.maml = MAML(self.base_model, device=device)
        self.scenario_generator = TrafficScenarioGenerator()
        
        self.current_model = None
        self.current_scenario = 'normal'
    
    def train_meta(self, num_iterations: int = 100) -> List[float]:
        losses = []
        
        for i in range(num_iterations):
            tasks = self.scenario_generator.sample_batch_tasks()
            loss = self.maml.outer_step(tasks)
            losses.append(loss)
            
            if (i + 1) % 20 == 0:
                print(f"Iteration {i + 1}, Loss: {loss:.4f}")
        
        return losses
    
    def adapt_to_scenario(
        self,
        historical_data: torch.Tensor,
        historical_targets: torch.Tensor,
        scenario_type: str = 'normal',
    ):
        self.current_model = self.maml.fast_adapt(
            historical_data.view(historical_data.shape[0], -1),
            historical_targets,
        )
        self.current_scenario = scenario_type
    
    @torch.no_grad()
    def predict(self, x: torch.Tensor) -> torch.Tensor:
        if self.current_model is None:
            self.current_model = self.maml.model.eval()
        
        x_flat = x.view(x.shape[0], -1)
        return self.maml.meta_predict(self.current_model, x_flat)
    
    def predict_with_uncertainty(
        self,
        x: torch.Tensor,
        num_samples: int = 5,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        predictions = []
        
        original_training = self.maml.model.training
        self.maml.model.train()
        
        for _ in range(num_samples):
            pred = self.predict(x)
            predictions.append(pred)
        
        self.maml.model.train(original_training)
        
        predictions = torch.stack(predictions)
        mean = predictions.mean(dim=0)
        std = predictions.std(dim=0)
        
        return mean, std


def create_meta_learning_predictor(**kwargs) -> MetaLearnedPredictor:
    return MetaLearnedPredictor(**kwargs)


if __name__ == "__main__":
    meta_predictor = create_meta_learning_predictor(device="cpu")
    
    print("Testing Meta-Learning framework...")
    print("Generating meta-training tasks...")
    losses = meta_predictor.train_meta(num_iterations=5)
    print(f"Initial losses: {losses[:3]}")
    
    batch_size = 4
    seq_len = 12
    num_nodes = 16
    
    test_x = torch.rand(batch_size, seq_len, num_nodes, 8)
    predictions, uncertainty = meta_predictor.predict_with_uncertainty(test_x)
    
    print(f"\nTest input shape: {test_x.shape}")
    print(f"Predictions shape: {predictions.shape}")
    print(f"Uncertainty range: [{uncertainty.min():.4f}, {uncertainty.max():.4f}]")
    print("Meta-Learning framework initialized successfully!")
