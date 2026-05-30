import torch
import torch.nn as nn
import torch.nn.functional as F
import math
from typing import Optional, Tuple
import numpy as np

from .gcn_layers import GATLayer, DiffusionConv, RoadNetworkGraph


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


class GCNTransformerBlock(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.1, use_gat: bool = True):
        super().__init__()
        
        self.use_gat = use_gat
        
        if use_gat:
            self.gcn = GATLayer(d_model, d_model, n_heads=4)
        else:
            self.gcn = DiffusionConv(d_model, d_model)
        
        self.temporal_attn = nn.MultiheadAttention(d_model, n_heads, batch_first=True, dropout=dropout)
        self.feed_forward = nn.Sequential(
            nn.Linear(d_model, d_model * 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 4, d_model),
        )
        
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.norm3 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)
    
    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        batch_size, seq_len, num_nodes, d_model = x.shape
        
        x_reshaped = x.view(batch_size * seq_len, num_nodes, d_model)
        
        if self.use_gat:
            x_spatial = self.gcn(x_reshaped, adj)
        else:
            x_spatial = self.gcn(x_reshaped, adj)
        
        x_spatial = x_spatial.view(batch_size, seq_len, num_nodes, d_model)
        x = self.norm1(x + x_spatial)
        
        x_temporal_in = x.permute(0, 2, 1, 3).contiguous().view(batch_size * num_nodes, seq_len, d_model)
        x_temporal, _ = self.temporal_attn(x_temporal_in, x_temporal_in, x_temporal_in)
        x_temporal = x_temporal.view(batch_size, num_nodes, seq_len, d_model).permute(0, 2, 1, 3)
        x = self.norm2(x + self.dropout(x_temporal))
        
        x_ff = self.feed_forward(x)
        x = self.norm3(x + self.dropout(x_ff))
        
        return x


class GCNTransformerPredictor(nn.Module):
    def __init__(
        self,
        input_dim: int = 8,
        d_model: int = 128,
        n_heads: int = 8,
        num_layers: int = 4,
        pred_len: int = 12,
        num_nodes: int = 16,
        dropout: float = 0.1,
        use_gat: bool = True,
    ):
        super().__init__()
        
        self.num_nodes = num_nodes
        self.d_model = d_model
        self.pred_len = pred_len
        
        self.input_proj = nn.Linear(input_dim, d_model)
        self.pos_encoding = PositionalEncoding(d_model, dropout=dropout)
        
        self.graph = RoadNetworkGraph(num_nodes)
        
        self.blocks = nn.ModuleList([
            GCNTransformerBlock(d_model, n_heads, dropout, use_gat)
            for _ in range(num_layers)
        ])
        
        self.output_proj = nn.Sequential(
            nn.Linear(d_model * num_nodes, d_model),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model, pred_len),
            nn.Sigmoid(),
        )
    
    def get_adjacency(self, batch_size: int, device: torch.device) -> torch.Tensor:
        return self.graph.get_adjacency(batch_size, str(device))
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch_size, seq_len, num_nodes, features = x.shape
        
        adj = self.get_adjacency(batch_size, x.device)
        
        x = self.input_proj(x)
        
        x = x.permute(1, 0, 2, 3).contiguous().view(seq_len, batch_size * num_nodes, self.d_model)
        x = self.pos_encoding(x)
        x = x.view(seq_len, batch_size, num_nodes, self.d_model).permute(1, 0, 2, 3)
        
        for block in self.blocks:
            x = block(x, adj)
        
        x = x.mean(dim=1)
        x = x.view(batch_size, -1)
        
        output = self.output_proj(x)
        return output


class RobustCongestionPredictor:
    def __init__(
        self,
        input_dim: int = 8,
        d_model: int = 128,
        n_heads: int = 8,
        num_layers: int = 4,
        pred_len: int = 12,
        num_nodes: int = 16,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.model = GCNTransformerPredictor(
            input_dim=input_dim,
            d_model=d_model,
            n_heads=n_heads,
            num_layers=num_layers,
            pred_len=pred_len,
            num_nodes=num_nodes,
        ).to(self.device)
        self.model.eval()
        
        self.feature_mean = torch.tensor([0.5, 30.0, 50.0, 0.3, 25.0, 0.0, 0.5, 0.5])
        self.feature_std = torch.tensor([0.3, 15.0, 30.0, 0.2, 15.0, 1.0, 0.5, 0.5])
    
    def normalize(self, x: torch.Tensor) -> torch.Tensor:
        mean = self.feature_mean[:x.shape[-1]].to(x.device)
        std = self.feature_std[:x.shape[-1]].to(x.device)
        return (x - mean) / (std + 1e-8)
    
    @torch.no_grad()
    def predict(self, historical_data: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        if len(historical_data.shape) == 3:
            historical_data = historical_data.unsqueeze(0)
        
        normalized_data = self.normalize(historical_data.to(self.device))
        predictions = self.model(normalized_data)
        
        mean_pred = predictions.squeeze(0).cpu()
        std_pred = torch.ones_like(mean_pred) * 0.05
        
        return mean_pred, std_pred
    
    def predict_numpy(self, historical_data):
        data_tensor = torch.tensor(historical_data, dtype=torch.float32)
        mean, std = self.predict(data_tensor)
        return mean.numpy(), std.numpy()
    
    def load_weights(self, path: str):
        self.model.load_state_dict(torch.load(path, map_location=self.device))
    
    def save_weights(self, path: str):
        torch.save(self.model.state_dict(), path)


def create_gcn_transformer_predictor(**kwargs) -> RobustCongestionPredictor:
    return RobustCongestionPredictor(**kwargs)


if __name__ == "__main__":
    predictor = create_gcn_transformer_predictor(num_nodes=16)
    
    batch_size = 4
    seq_len = 12
    num_nodes = 16
    features = 8
    
    dummy_data = torch.randn(batch_size, seq_len, num_nodes, features)
    
    predictions, uncertainty = predictor.predict(dummy_data)
    
    print(f"Input shape: {dummy_data.shape}")
    print(f"Predictions shape: {predictions.shape}")
    print(f"Predictions range: [{predictions.min():.3f}, {predictions.max():.3f}]")
    print("GCN-Transformer model initialized successfully!")
