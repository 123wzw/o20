import torch
import torch.nn as nn
import torch.nn.functional as F
import math
from typing import Optional, Tuple


class GraphConvolution(nn.Module):
    def __init__(self, in_features: int, out_features: int, bias: bool = True):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.weight = nn.Parameter(torch.FloatTensor(in_features, out_features))
        if bias:
            self.bias = nn.Parameter(torch.FloatTensor(out_features))
        else:
            self.register_parameter('bias', None)
        self.reset_parameters()
    
    def reset_parameters(self):
        stdv = 1. / math.sqrt(self.weight.size(1))
        self.weight.data.uniform_(-stdv, stdv)
        if self.bias is not None:
            self.bias.data.uniform_(-stdv, stdv)
    
    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        support = torch.matmul(x, self.weight)
        output = torch.matmul(adj, support)
        if self.bias is not None:
            output = output + self.bias
        return output


class GATLayer(nn.Module):
    def __init__(self, in_features: int, out_features: int, n_heads: int = 4, dropout: float = 0.1, alpha: float = 0.2):
        super().__init__()
        self.n_heads = n_heads
        self.dropout = dropout
        
        self.attentions = nn.ModuleList([
            GraphAttentionHead(in_features, out_features // n_heads, dropout, alpha)
            for _ in range(n_heads)
        ])
        
        self.output_proj = nn.Linear(out_features, out_features)
    
    def forward(self, x: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        head_outputs = [att(x, adj) for att in self.attentions]
        x = torch.cat(head_outputs, dim=-1)
        x = self.output_proj(x)
        return x


class GraphAttentionHead(nn.Module):
    def __init__(self, in_features: int, out_features: int, dropout: float = 0.1, alpha: float = 0.2):
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        self.leakyrelu = nn.LeakyReLU(alpha)
        
        self.W = nn.Parameter(torch.empty(size=(in_features, out_features)))
        self.a = nn.Parameter(torch.empty(size=(2 * out_features, 1)))
        
        nn.init.xavier_uniform_(self.W.data, gain=1.414)
        nn.init.xavier_uniform_(self.a.data, gain=1.414)
    
    def forward(self, h: torch.Tensor, adj: torch.Tensor) -> torch.Tensor:
        Wh = torch.matmul(h, self.W)
        
        a_input = self._prepare_attentional_mechanism_input(Wh)
        e = self.leakyrelu(torch.matmul(a_input, self.a).squeeze(-1))
        
        zero_vec = -9e15 * torch.ones_like(e)
        attention = torch.where(adj > 0, e, zero_vec)
        attention = F.softmax(attention, dim=-1)
        attention = self.dropout(attention)
        
        h_prime = torch.matmul(attention, Wh)
        return F.elu(h_prime)
    
    def _prepare_attentional_mechanism_input(self, Wh: torch.Tensor) -> torch.Tensor:
        N = Wh.size(-2)
        Wh_repeated_in_chunks = Wh.repeat_interleave(N, dim=-2)
        Wh_repeated_alternating = Wh.repeat(1, N, 1)
        if len(Wh.shape) == 4:
            batch_size, seq_len = Wh.shape[0], Wh.shape[1]
            Wh_repeated_in_chunks = Wh_repeated_in_chunks.view(batch_size, seq_len, N, N, -1)
            Wh_repeated_alternating = Wh_repeated_alternating.view(batch_size, seq_len, N, N, -1)
            all_combinations_matrix = torch.cat([Wh_repeated_in_chunks, Wh_repeated_alternating], dim=-1)
        else:
            all_combinations_matrix = torch.cat([Wh_repeated_in_chunks, Wh_repeated_alternating], dim=-1)
            all_combinations_matrix = all_combinations_matrix.view(N, N, 2 * Wh.size(-1))
        return all_combinations_matrix


class DiffusionConv(nn.Module):
    def __init__(self, in_features: int, out_features: int, K: int = 3):
        super().__init__()
        self.K = K
        self.in_features = in_features
        self.out_features = out_features
        self.weights = nn.Parameter(torch.FloatTensor(K, in_features, out_features))
        self.bias = nn.Parameter(torch.FloatTensor(out_features))
        self.reset_parameters()
    
    def reset_parameters(self):
        stdv = 1. / math.sqrt(self.weights.size(1))
        self.weights.data.uniform_(-stdv, stdv)
        self.bias.data.uniform_(-stdv, stdv)
    
    def forward(self, x: torch.Tensor, trans_matrix: torch.Tensor) -> torch.Tensor:
        x_out = []
        
        for k in range(self.K):
            if k == 0:
                x_k = x
            else:
                x_k = torch.matmul(trans_matrix, x_k if k == 1 else x_k)
            
            x_out.append(torch.matmul(x_k, self.weights[k]))
        
        output = torch.sum(torch.stack(x_out), dim=0) + self.bias
        return output


def build_adjacency_matrix(num_nodes: int, edge_list: list, normalize: bool = True) -> torch.Tensor:
    adj = torch.zeros(num_nodes, num_nodes)
    
    for i, j in edge_list:
        adj[i, j] = 1
        adj[j, i] = 1
    
    if normalize:
        row_sum = adj.sum(dim=1, keepdim=True)
        row_sum[row_sum == 0] = 1
        adj = adj / row_sum
    
    return adj


def build_transition_matrix(adj: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
    row_sum = adj.sum(dim=-1, keepdim=True)
    row_sum[row_sum == 0] = 1
    
    P = adj / row_sum
    P_T = P.transpose(-1, -2)
    
    return P, P_T


class RoadNetworkGraph:
    def __init__(self, num_nodes: int = 20):
        self.num_nodes = num_nodes
        self.edges = self._build_default_edges()
        self.adj_matrix = build_adjacency_matrix(num_nodes, self.edges)
        self.trans_matrix, self.trans_matrix_T = build_transition_matrix(self.adj_matrix)
    
    def _build_default_edges(self) -> list:
        edges = []
        grid_size = int(self.num_nodes ** 0.5)
        
        for i in range(grid_size):
            for j in range(grid_size):
                idx = i * grid_size + j
                if j < grid_size - 1:
                    edges.append((idx, idx + 1))
                if i < grid_size - 1:
                    edges.append((idx, idx + grid_size))
        
        return edges
    
    def get_adjacency(self, batch_size: int = None, device: str = 'cpu') -> torch.Tensor:
        adj = self.adj_matrix.to(device)
        if batch_size:
            adj = adj.unsqueeze(0).expand(batch_size, -1, -1)
        return adj
    
    def get_transition_matrices(self, batch_size: int = None, device: str = 'cpu') -> Tuple[torch.Tensor, torch.Tensor]:
        P = self.trans_matrix.to(device)
        P_T = self.trans_matrix_T.to(device)
        
        if batch_size:
            P = P.unsqueeze(0).expand(batch_size, -1, -1)
            P_T = P_T.unsqueeze(0).expand(batch_size, -1, -1)
        
        return P, P_T


if __name__ == "__main__":
    batch_size = 4
    seq_len = 12
    num_nodes = 16
    features = 5
    
    graph = RoadNetworkGraph(num_nodes)
    adj = graph.get_adjacency(batch_size)
    
    gcn = GraphConvolution(features, 32)
    x = torch.randn(batch_size, num_nodes, features)
    out = gcn(x, adj)
    print(f"GCN output shape: {out.shape}")
    
    gat = GATLayer(features, 32, n_heads=4)
    out_gat = gat(x, adj)
    print(f"GAT output shape: {out_gat.shape}")
    
    print("Graph layers initialized successfully!")
