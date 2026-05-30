# 实时交通拥堵预测与调控平台 - 技术架构文档

## 1. 系统架构设计

```mermaid
graph TB
    subgraph "数据采集层"
        A1["浮动车GPS数据"]
        A2["地磁传感器"]
        A3["卡口摄像头"]
        A4["信号灯状态API"]
    end
    
    subgraph "消息队列层"
        B["Kafka集群"]
        B1["floating-car-topic"]
        B2["sensor-topic"]
        B3["camera-topic"]
        B4["traffic-light-topic"]
    end
    
    subgraph "数据处理层"
        C["Flink/Spark Streaming"]
        C1["数据清洗"]
        C2["特征工程"]
        C3["时空数据融合"]
    end
    
    subgraph "AI预测层"
        D["Transformer预测模型"]
        D1["拥堵指数预测"]
        D2["时空注意力机制"]
    end
    
    subgraph "强化学习层"
        E["DQN智能体"]
        E1["信号灯配时决策"]
        E2["奖励函数优化"]
    end
    
    subgraph "仿真验证层"
        F["SUMO交通仿真"]
        F1["路网模型"]
        F2["交通流模拟"]
        F3["效果评估"]
    end
    
    subgraph "前端展示层"
        G["React + Deck.gl"]
        G1["拥堵热力图"]
        G2["信号灯控制面板"]
        G3["预测曲线"]
    end
    
    A1 --> B
    A2 --> B
    A3 --> B
    A4 --> B
    B --> C
    C --> D
    C --> E
    D --> E
    E --> F
    F --> G
    D --> G
```

## 2. 技术栈说明

### 2.1 前端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| React | ^18.2.0 | 前端框架 |
| Vite | ^5.0.0 | 构建工具 |
| TypeScript | ^5.0.0 | 类型系统 |
| Deck.gl | ^8.9.0 | 时空数据可视化 |
| React-Map-GL | ^7.1.0 | 地图组件 |
| ECharts | ^5.4.0 | 图表可视化 |
| TailwindCSS | ^3.3.0 | 样式框架 |
| Socket.io-client | ^4.7.0 | 实时数据推送 |

### 2.2 后端技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | ^3.10 | 主要开发语言 |
| FastAPI | ^0.104.0 | API服务框架 |
| Kafka-Python | ^2.0.2 | Kafka客户端 |
| PyTorch | ^2.1.0 | 深度学习框架 |
| SUMO | ^1.18.0 | 交通仿真 |
| TraCI | ^1.18.0 | SUMO接口 |
| Redis | ^7.2.0 | 缓存/消息中间件 |

### 2.3 数据存储

| 技术 | 用途 |
|------|------|
| PostgreSQL + PostGIS | 时空数据存储 |
| InfluxDB | 时序数据存储 |
| Redis | 实时数据缓存 |

## 3. 目录结构

```
o20/
├── frontend/                    # 前端项目
│   ├── src/
│   │   ├── components/          # 组件
│   │   │   ├── Heatmap/         # Deck.gl热力图
│   │   │   ├── TrafficLight/    # 信号灯面板
│   │   │   ├── PredictionChart/ # 预测图表
│   │   │   └── Dashboard/       # 仪表盘
│   │   ├── pages/               # 页面
│   │   ├── services/            # API服务
│   │   ├── store/               # 状态管理
│   │   └── utils/               # 工具函数
│   └── package.json
├── backend/                     # 后端服务
│   ├── api/                     # FastAPI接口
│   ├── kafka/                   # Kafka生产者/消费者
│   ├── models/                  # ML模型
│   │   ├── transformer/         # Transformer预测
│   │   └── dqn/                 # DQN强化学习
│   ├── sumo_simulation/         # SUMO仿真
│   └── data_processing/         # 数据处理
├── config/                      # 配置文件
└── docker-compose.yml           # Docker编排
```

## 4. API 接口定义

### 4.1 类型定义

```typescript
// 拥堵指数数据
interface CongestionData {
  id: string;
  timestamp: number;
  location: {
    lat: number;
    lng: number;
  };
  speed: number;
  congestionIndex: number; // 0-1, 1为最拥堵
  roadSegmentId: string;
}

// 预测结果
interface PredictionResult {
  timestamp: number;
  roadSegmentId: string;
  predictedIndex: number;
  confidence: number;
}

// 信号灯状态
interface TrafficLight {
  id: string;
  location: { lat: number; lng: number };
  intersectionId: string;
  currentPhase: 'red' | 'yellow' | 'green';
  timingPlan: {
    northSouth: number;
    eastWest: number;
    offset: number;
  };
  nextChangeTime: number;
}

// DQN策略
interface DQNPolicy {
  intersectionId: string;
  action: number;
  expectedReward: number;
  timingAdjustment: {
    phase: string;
    durationDelta: number;
  };
}
```

### 4.2 接口列表

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | /api/congestion/realtime | 获取实时拥堵数据 |
| GET | /api/congestion/prediction | 获取拥堵预测数据 |
| GET | /api/traffic-lights | 获取信号灯状态 |
| PUT | /api/traffic-lights/:id/timing | 更新信号灯配时 |
| POST | /api/simulation/start | 启动SUMO仿真 |
| GET | /api/simulation/metrics | 获取仿真指标 |

## 5. 数据模型

### 5.1 时空数据模型

```mermaid
erDiagram
    FLOATING_CAR_DATA {
        string vehicle_id
        timestamp timestamp
        float latitude
        float longitude
        float speed
        float heading
    }
    
    SENSOR_DATA {
        string sensor_id
        timestamp timestamp
        int vehicle_count
        float occupancy
        float average_speed
    }
    
    CAMERA_DATA {
        string camera_id
        timestamp timestamp
        int vehicle_count
        string license_plates
    }
    
    TRAFFIC_LIGHT_STATE {
        string light_id
        timestamp timestamp
        string phase
        int duration_remaining
    }
    
    CONGESTION_INDEX {
        string segment_id
        timestamp timestamp
        float index_value
        float average_speed
        int vehicle_count
    }
```

## 6. 核心算法设计

### 6.1 Transformer拥堵预测模型

- **输入特征**：历史1小时时空序列（车速、流量、占有率）
- **模型结构**：6层Encoder + 时空注意力机制
- **输出**：未来1小时每5分钟的拥堵指数预测
- **损失函数**：MSE + 空间平滑正则化

### 6.2 DQN信号灯控制

- **状态空间**：各方向排队长度、当前相位、预测拥堵指数
- **动作空间**：信号灯相位时长调整（±5s, ±10s, 保持）
- **奖励函数**：-Σ(排队长度) - α×切换次数
- **经验回放**：优先级回放机制

## 7. 部署架构

使用Docker Compose进行服务编排，包含：
- Kafka + Zookeeper集群
- FastAPI后端服务
- Redis缓存
- PostgreSQL + PostGIS
- SUMO仿真服务
- Nginx前端服务
