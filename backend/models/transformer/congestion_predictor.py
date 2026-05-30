import torch
import torch.nn as nn
import torch.nn.functional as F
import math
from typing import Tuple, Optional


class PositionalEncoding(nn.Module):
    def __init__(self, d_model: int, max_len: int = 5000, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)
        
        position = torch.arange(max_len).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2) * (-math.log(10000.0) / d_model))
        pe = torch.zeros(max_len, 1, d_model)
        pe[:, 0, 0::2] = torch.sin(position * div_term)
        pe[:, 0, 1::2] = torch.cos(position * div_term)
        self.register_buffer('pe', pe)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.pe[:x.size(0)]
        return self.dropout(x)


class SpatialAttentionLayer(nn.Module):
    def __init__(self, d_model: int, n_heads: int):
        super().__init__()
        self.attention = nn.MultiheadAttention(d_model, n_heads, batch_first=True)
        self.norm = nn.LayerNorm(d_model)
    
    def forward(self, x: torch.Tensor, adj_matrix: Optional[torch.Tensor] = None) -> torch.Tensor:
        attn_output, _ = self.attention(x, x, x)
        return self.norm(x + attn_output)


class TemporalAttentionLayer(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.1):
        super().__init__()
        self.self_attn = nn.MultiheadAttention(d_model, n_heads, batch_first=True)
        self.feed_forward = nn.Sequential(
            nn.Linear(d_model, d_model * 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 4, d_model),
        )
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)
    
    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        attn_output, _ = self.self_attn(x, x, x, attn_mask=mask)
        x = self.norm1(x + self.dropout(attn_output))
        ff_output = self.feed_forward(x)
        x = self.norm2(x + self.dropout(ff_output))
        return x


class SpatioTemporalTransformer(nn.Module):
    def __init__(
        self,
        input_dim: int = 5,
        d_model: int = 128,
        n_heads: int = 8,
        num_layers: int = 6,
        output_dim: int = 12,
        num_nodes: int = 20,
        dropout: float = 0.1,
    ):
        super().__init__()
        
        self.input_projection = nn.Linear(input_dim, d_model)
        self.positional_encoding = PositionalEncoding(d_model, dropout=dropout)
        
        self.spatial_layers = nn.ModuleList([
            SpatialAttentionLayer(d_model, n_heads) for _ in range(num_layers)
        ])
        
        self.temporal_layers = nn.ModuleList([
            TemporalAttentionLayer(d_model, n_heads, dropout) for _ in range(num_layers)
        ])
        
        self.output_projection = nn.Sequential(
            nn.Linear(d_model * num_nodes, d_model),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model, output_dim),
            nn.Sigmoid(),
        )
        
        self.d_model = d_model
        self.num_nodes = num_nodes
    
    def forward(
        self,
        x: torch.Tensor,
        adj_matrix: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        batch_size, seq_len, num_nodes, features = x.shape
        
        x = x.reshape(batch_size * seq_len, num_nodes, features)
        x = self.input_projection(x)
        
        for spatial_layer in self.spatial_layers:
            x = spatial_layer(x, adj_matrix)
        
        x = x.reshape(batch_size, seq_len, num_nodes, self.d_model)
        x = x.permute(0, 2, 1, 3).reshape(batch_size * num_nodes, seq_len, self.d_model)
        x = self.positional_encoding(x)
        
        for temporal_layer in self.temporal_layers:
            x = temporal_layer(x)
        
        x = x.reshape(batch_size, num_nodes, seq_len, self.d_model)
        x = x.mean(dim=2)
        x = x.reshape(batch_size, -1)
        
        output = self.output_projection(x)
        return output


class CongestionPredictor:
    def __init__(
        self,
        input_dim: int = 5,
        d_model: int = 128,
        n_heads: int = 8,
        num_layers: int = 6,
        pred_len: int = 12,
        num_nodes: int = 20,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.model = SpatioTemporalTransformer(
            input_dim=input_dim,
            d_model=d_model,
            n_heads=n_heads,
            num_layers=num_layers,
            output_dim=pred_len,
            num_nodes=num_nodes,
        ).to(self.device)
        self.model.eval()
        
        self.feature_mean = torch.tensor([0.5, 30.0, 50.0, 0.3, 25.0])
        self.feature_std = torch.tensor([0.3, 15.0, 30.0, 0.2, 15.0])
    
    def normalize(self, x: torch.Tensor) -> torch.Tensor:
        return (x - self.feature_mean) / (self.feature_std + 1e-8)
    
    def denormalize(self, x: torch.Tensor) -> torch.Tensor:
        return x * self.feature_std[0] + self.feature_mean[0]
    
    @torch.no_grad()
    def predict(self, historical_data: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        if len(historical_data.shape) == 3:
            historical_data = historical_data.unsqueeze(0)
        
        normalized_data = self.normalize(historical_data.to(self.device))
        predictions = self.model(normalized_data)
        
        mean_pred = predictions.squeeze(0).cpu()
        std_pred = torch.ones_like(mean_pred) * 0.1
        
        return mean_pred, std_pred
    
    def predict_numpy(self, historical_data):
        import numpy as np
        data_tensor = torch.tensor(historical_data, dtype=torch.float32)
        mean, std = self.predict(data_tensor)
        return mean.numpy(), std.numpy()
    
    def load_weights(self, path: str):
        self.model.load_state_dict(torch.load(path, map_location=self.device))
    
    def save_weights(self, path: str):
        torch.save(self.model.state_dict(), path)


def create_predictor(**kwargs) -> CongestionPredictor:
    return CongestionPredictor(**kwargs)


if __name__ == "__main__":
    predictor = create_predictor()
    
    batch_size = 4
    seq_len = 12
    num_nodes = 20
    features = 5
    
    dummy_data = torch.randn(batch_size, seq_len, num_nodes, features)
    predictions, confidence = predictor.predict(dummy_data)
    
    print(f"Input shape: {dummy_data.shape}")
    print(f"Predictions shape: {predictions.shape}")
    print(f"Predictions range: [{predictions.min():.3f}, {predictions.max():.3f}]")
    print("Model initialized successfully!")
