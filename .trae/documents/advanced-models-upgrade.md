# 高级模型升级方案 - 技术文档

## 升级概述

针对原系统在恶劣天气/突发事件下的模型失效问题、数据分布偏移导致的过拟合问题、强化学习收敛慢及局部优化问题，本升级方案实现了以下四大核心改进：

1. **GCN-Transformer融合预测模型** - 融合图卷积网络处理路网拓扑结构
2. **元学习(MAML)框架** - 提升少见场景下的模型适应性
3. **多智能体强化学习(MARL/QMIX)** - 实现全局交通网络协同优化
4. **异常事件检测与分布偏移监控** - 实时检测异常并监控数据分布变化

---

## 1. GCN-Transformer 融合预测模型

### 核心思想
将图卷积网络(GCN)与Transformer结合，利用GCN建模路网的空间拓扑关系，利用Transformer建模时间序列依赖，实现更精准的时空预测。

### 模块文件
- [gcn_layers.py](file:///d:/桌面/biaozhu/cbiaozhu/o20/backend/models/gcn_transformer/gcn_layers.py)
- [predictor.py](file:///d:/桌面/biaozhu/cbiaozhu/o20/backend/models/gcn_transformer/predictor.py)

### 技术架构

```
输入数据 (batch, seq_len, num_nodes, features)
    ↓
[输入投影] → d_model
    ↓
[位置编码] + 图拓扑嵌入
    ↓
┌──────────────────────────────────┐
│  GCN-Transformer Block × 4       │
│  ┌────────────────────────────┐ │
│  │  GAT 图注意力层           │ │  ← 空间依赖建模
│  └────────────────────────────┘ │
│  ┌────────────────────────────┐ │
│  │  Multi-Head Attention      │ │  ← 时间依赖建模
│  └────────────────────────────┘ │
│  ┌────────────────────────────┐ │
│  │  Feed-Forward Network      │ │
│  └────────────────────────────┘ │
└──────────────────────────────────┘
    ↓
[时间平均池化]
    ↓
[输出投影] → 预测序列 (pred_len)
```

### 核心组件

#### 1.1 图注意力网络 (GATLayer)
- 多头注意力机制建模节点间空间关系
- 支持批量处理 (batch_size, seq_len, num_nodes, features)
- 自适应学习路网节点间的权重

#### 1.2 扩散卷积 (DiffusionConv)
- 基于交通流传播的图卷积
- K阶扩散建模交通流传播
- 可选替代GAT用于不同场景

#### 1.3 路网拓扑构建 (RoadNetworkGraph)
- 自动构建网格状路网邻接矩阵
- 支持自定义边连接
- 生成标准化的邻接矩阵和转移矩阵

### API 接口

**预测接口**
```
POST /api/advanced/predict/gcn-transformer
Request: {
    "historical_data": [[[float]]],  # [seq_len, num_nodes, features]
    "scenario_type": "normal"
}
Response: {
    "predictions": [float],          # 12步预测
    "uncertainty": [float],          # 不确定性估计
    "model_used": "GCN-Transformer",
    "scenario": "normal"
}
```

---

## 2. 元学习 (MAML) 框架

### 核心思想
使用模型无关元学习(MAML)算法，让模型在多种交通场景下进行元训练，遇到少见场景时能够快速适应。

### 模块文件
- [maml.py](file:///d:/桌面/biaozhu/cbiaozhu/o20/backend/models/meta_learning/maml.py)

### 技术架构

```
元训练阶段:
┌─────────────────────────────────────────┐
│  任务分布 (正常/雨天/事故/高峰)         │
│  ┌─────┐  ┌─────┐  ┌─────┐  ┌─────┐   │
│  │任务1│  │任务2│  │任务3│  │任务4│   │
│  └──┬──┘  └──┬──┘  └──┬──┘  └──┬──┘   │
└─────┼──────────┼──────────┼──────────┼──┘
      ↓          ↓          ↓          ↓
   内循环优化  内循环优化  内循环优化  内循环优化
   (K-shot SGD) (K-shot SGD) (K-shot SGD) (K-shot SGD)
      ↓          ↓          ↓          ↓
      └──────────┴─────┬────┴──────────┘
                        ↓
                   外循环优化
               (元目标: 快速适应能力)

快速适应阶段:
┌─────────────────────────────────────────┐
│  新场景少量数据 (5-10个样本)            │
│         ↓ 少数几步梯度下降              │
│     适应后的模型 → 高精度预测           │
└─────────────────────────────────────────┘
```

### 核心组件

#### 2.1 MAML 基模型 (MAMLNetwork)
- 多层全连接网络
- LayerNorm 稳定训练
- Dropout 防止过拟合

#### 2.2 MAML 训练器
- 内循环: SGD 快速适应
- 外循环: Adam 元优化
- 支持自定义 inner_lr / outer_lr

#### 2.3 交通场景生成器
- 4种典型场景：正常、雨天、事故、高峰
- 自动生成元训练任务
- 支持 K-shot / K-query 配置

### API 接口

**元学习预测接口**
```
POST /api/advanced/predict/meta-learning
Request: {
    "historical_data": [[[float]]],
    "scenario_type": "rainy",
    "use_meta_learning": true
}
Response: {
    "predictions": [float],
    "uncertainty": [float],    # Monte-Carlo Dropout估计
    "model_used": "Meta-Learning (MAML)",
    "scenario": "rainy"
}
```

---

## 3. 多智能体强化学习 (QMIX)

### 核心思想
使用QMIX算法实现多信号灯协同控制，通过混合网络将各智能体的局部Q值混合为全局Q值，实现全局最优的交通信号配时策略。

### 模块文件
- [qmix.py](file:///d:/桌面/biaozhu/cbiaozhu/o20/backend/models/marl/qmix.py)

### 技术架构

```
┌───────────────────────────────────────────────────────────┐
│                       全局状态 S                           │
└───────────────┬───────────────────────────┬───────────────┘
                ↓                           ↓
┌───────────────┴───────┐       ┌───────────┴───────────────┐
│  智能体1 (路口1)       │       │  智能体N (路口6)           │
│  ┌─────────────────┐  │       │  ┌─────────────────┐      │
│  │ 局部观测 o₁     │  │  ...  │  │ 局部观测 o_N    │      │
│  └────────┬────────┘  │       │  └────────┬────────┘      │
│           ↓           │       │           ↓                │
│  ┌─────────────────┐  │       │  ┌─────────────────┐      │
│  │ DRQN Q₁(o₁,a₁) │  │       │  │ DRQN Q_N(o_N,a_N)│    │
│  └────────┬────────┘  │       │  └────────┬────────┘      │
└───────────┼───────────┘       └───────────┼───────────────┘
            ↓                               ↓
            └───────────────┬───────────────┘
                            ↓
                    ┌─────────────────┐
                    │  混合网络 (QMIX) │  ← 非线性混合Q值
                    │  Q_total = f(Q₁...Q_N, S) │
                    └────────┬────────┘
                             ↓
                     全局最大化奖励
```

### 核心组件

#### 3.1 QMIX 智能体
- 每个路口一个独立的Q网络
- 参数共享加速训练
- epsilon-greedy 探索策略

#### 3.2 混合网络 (MixingNetwork)
- 超网络生成混合权重
- 单调性保证 (非负权重)
- 全局状态条件化

#### 3.3 全局奖励设计
```
R = -w₁*Σ(排队长度) - w₂*Σ(等待时间) - w₃*Σ(切换次数)
```
- w₁: 排队惩罚权重
- w₂: 等待时间惩罚权重
- w₃: 信号灯切换惩罚

### API 接口

**策略推荐接口**
```
POST /api/advanced/marl/recommend
Request: {
    "env_state": {
        "queue_ns_0": 15,
        "queue_ew_0": 8,
        "wait_ns_0": 45,
        ...
    },
    "training": false
}
Response: {
    "recommendations": [
        {
            "intersection_id": 0,
            "action": 1,
            "action_name": "南北绿灯+5s",
            "confidence": 0.87
        },
        ...
    ],
    "global_reward": -0.35,
    "action_summary": {"保持配时": 4, "南北绿灯+5s": 2}
}
```

**训练接口**
```
POST /api/advanced/marl/train?batch_size=32
Response: {
    "loss": 0.023,
    "epsilon": 0.35
}
```

---

## 4. 异常事件检测与分布偏移监控

### 核心思想
结合统计方法和深度学习方法，实时检测交通异常事件，并监控数据分布变化，为模型自适应提供依据。

### 模块文件
- [detector.py](file:///d:/桌面/biaozhu/cbiaozhu/o20/backend/models/anomaly_detection/detector.py)

### 技术架构

```
┌───────────────────────────────────────────────────────────┐
│                     输入交通流数据                         │
└───────────────┬───────────────────────────┬───────────────┘
                ↓                           ↓
┌───────────────┴───────┐       ┌───────────┴───────────────┐
│  统计异常检测          │       │  重建误差检测 (Autoencoder)│
│  - Z-score 分析       │       │  - 编码-解码重建          │
│  - 滑动窗口统计        │       │  - 重建误差阈值判断       │
└───────────────┬───────┘       └───────────┬───────────────┘
                ↓                           ↓
                └───────────────┬───────────┘
                                ↓
                    ┌─────────────────────┐
                    │  事件分类引擎        │
                    │  - 拥堵激增         │
                    │  - 车速骤降         │
                    │  - 疑似事故         │
                    │  - 天气影响         │
                    └───────────┬─────────┘
                                ↓
                    ┌─────────────────────┐
                    │  分布偏移监控        │
                    │  - KL散度计算        │
                    │  - 特征漂移检测      │
                    └─────────────────────┘
```

### 核心组件

#### 4.1 Autoencoder 异常检测
- 学习正常交通模式的流形
- 重建误差作为异常分数
- 支持多维度特征输入

#### 4.2 事件分类器
基于规则的启发式分类：
| 条件 | 事件类型 |
|------|----------|
| 天气≥大雨 | 天气影响 |
| 拥堵>0.8 且 车速<15 且 异常分高 | 疑似事故 |
| 拥堵>0.8 且 车速<15 | 拥堵激增 |
| 车速<20 且 流量>60 | 车速骤降 |
| 流量异常高/低 | 流量异常 |

#### 4.3 分布偏移监控
- KL散度衡量分布差异
- 逐特征Z-score漂移检测
- 参考分布自适应更新

### API 接口

**异常检测接口**
```
POST /api/advanced/anomaly/detect
Request: {
    "traffic_data": [[[float]]],  # [seq_len, num_nodes, features]
    "weather_condition": 0,       # 0-4: 晴朗→暴雨
    "external_context": null
}
Response: {
    "event_type": "accident_suspected",
    "event_name": "疑似事故",
    "confidence": 0.78,
    "severity": "high",
    "anomaly_score": 1.85,
    "weather_condition": "晴朗",
    "metrics": {"mean_congestion": 0.85, "mean_speed": 12.3, "flow_rate": 45}
}
```

**分布偏移检测接口**
```
POST /api/advanced/distribution/check-shift
Request: {
    "new_data": [[float]],
    "set_reference": false
}
Response: {
    "distribution_shift": true,
    "kl_divergence": 0.42,
    "confidence": 0.7,
    "features_drift": [
        {"feature": "congestion", "z_score": 2.8, "direction": "increase"}
    ]
}
```

---

## 5. 高级模型总览接口

```
GET /api/advanced/models/status
Response: {
    "gcn_transformer": {
        "status": "ready",
        "num_nodes": 16,
        "prediction_horizon": 12
    },
    "meta_learning": {
        "status": "ready",
        "current_scenario": "normal"
    },
    "marl": {
        "status": "ready",
        "n_intersections": 6,
        "replay_buffer_size": 0,
        "epsilon": 1.0
    },
    "anomaly_detection": {
        "status": "ready",
        "event_history_count": 0
    }
}
```

---

## 6. 新增文件清单

| 路径 | 说明 |
|------|------|
| `backend/models/gcn_transformer/gcn_layers.py` | GCN/GAT/扩散卷积层实现 |
| `backend/models/gcn_transformer/predictor.py` | GCN-Transformer预测器 |
| `backend/models/gcn_transformer/__init__.py` | 模块初始化 |
| `backend/models/meta_learning/maml.py` | MAML元学习框架 |
| `backend/models/meta_learning/__init__.py` | 模块初始化 |
| `backend/models/marl/qmix.py` | QMIX多智能体强化学习 |
| `backend/models/marl/__init__.py` | 模块初始化 |
| `backend/models/anomaly_detection/detector.py` | 异常检测与分布监控 |
| `backend/models/anomaly_detection/__init__.py` | 模块初始化 |
| `backend/models/__init__.py` | 模型包总入口 |
| `backend/api/advanced.py` | 高级模型API |

---

## 7. 使用建议

### 7.1 场景适配策略

| 场景 | 推荐模型组合 |
|------|-------------|
| 常规交通 | GCN-Transformer + MARL |
| 恶劣天气 | 元学习快速适应 + 异常告警 |
| 交通事故 | 异常检测触发 → 元学习微调 → MARL重规划 |
| 数据分布漂移 | 分布监控告警 → 模型在线更新 |

### 7.2 训练流程建议

1. **预训练阶段**: 在大规模历史数据上预训练GCN-Transformer
2. **元训练阶段**: 构造多样化场景进行MAML元训练
3. **MARL训练**: 在仿真环境中训练QMIX策略
4. **在线部署**: 异常检测监控 → 触发元学习快速适应 → MARL实时决策

### 7.3 性能优化建议

- GCN部分可考虑使用PyG库加速
- QMIX训练可使用并行环境采样
- 元学习可使用Reptile等一阶近似算法加速
