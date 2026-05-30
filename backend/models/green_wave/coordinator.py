import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from collections import deque
import math
from enum import Enum


class GreenWaveState(Enum):
    INACTIVE = "inactive"
    ACTIVATING = "activating"
    ACTIVE = "active"
    DEACTIVATING = "deactivating"


class Direction(Enum):
    EAST_WEST = "east_west"
    NORTH_SOUTH = "north_south"


@dataclass
class IntersectionConfig:
    intersection_id: str
    index: int
    position: float
    distance_to_next: float
    location: Dict[str, float]
    default_timing: Dict[str, int]


@dataclass
class GreenWavePlan:
    plan_id: str
    name: str
    direction: Direction
    intersections: List[IntersectionConfig]
    target_speed: float
    cycle_length: int
    green_bandwidth: float
    priority: int
    created_at: float
    state: GreenWaveState = GreenWaveState.INACTIVE


@dataclass
class SignalTiming:
    intersection_id: str
    north_south_green: int
    east_west_green: int
    yellow_time: int
    offset: int
    phase: int = 0


class PlatoonPredictor:
    def __init__(self, look_ahead_steps: int = 10):
        self.look_ahead_steps = look_ahead_steps
    
    def predict_platoon_arrival(
        self,
        current_traffic: Dict,
        target_intersection: int,
        target_speed: float,
    ) -> List[Dict]:
        predictions = []
        
        for step in range(self.look_ahead_steps):
            base_flow = current_traffic.get('flow_rate', 50)
            congestion = current_traffic.get('congestion_level', 0.3)
            
            arrival_time = (target_intersection * 0.3) / max(target_speed, 1) * 3600
            arrival_time += step * 60
            
            expected_vehicles = int(base_flow * (1 - congestion * 0.5) * (1 / 60))
            
            predictions.append({
                'step': step,
                'predicted_arrival_time': arrival_time,
                'expected_vehicles': expected_vehicles,
                'confidence': max(0.3, 1.0 - step * 0.08),
            })
        
        return predictions


class GreenWaveOptimizer:
    def __init__(
        self,
        min_cycle: int = 40,
        max_cycle: int = 120,
        min_green: int = 10,
        max_green: int = 80,
    ):
        self.min_cycle = min_cycle
        self.max_cycle = max_cycle
        self.min_green = min_green
        self.max_green = max_green
    
    def calculate_optimal_offsets(
        self,
        intersections: List[IntersectionConfig],
        target_speed: float,
        cycle_length: int,
        direction: Direction,
    ) -> List[int]:
        offsets = []
        
        for i, intersection in enumerate(intersections):
            if i == 0:
                offsets.append(0)
            else:
                distance = intersection.position - intersections[0].position
                travel_time = (distance / max(target_speed, 1)) * 3600
                offset = int(travel_time) % cycle_length
                
                if direction == Direction.EAST_WEST:
                    offsets.append(offset)
                else:
                    offsets.append((cycle_length - offset) % cycle_length)
        
        return offsets
    
    def calculate_cycle_length(
        self,
        traffic_demands: List[float],
        critical_flow_ratio: float = 0.9,
    ) -> int:
        base_cycle = self.min_cycle
        
        max_demand = max(traffic_demands) if traffic_demands else 0.5
        demand_factor = max_demand / critical_flow_ratio
        
        calculated_cycle = int(base_cycle * (1 + demand_factor * 0.5))
        
        return max(self.min_cycle, min(self.max_cycle, calculated_cycle))
    
    def calculate_green_bandwidth(
        self,
        offsets: List[int],
        cycle_length: int,
        direction: Direction,
    ) -> float:
        if len(offsets) < 2:
            return 0.0
        
        start_green = 0
        end_green = cycle_length // 2
        
        for i in range(1, len(offsets)):
            rel_offset = (offsets[i] - offsets[0]) % cycle_length
            start_green = max(start_green, rel_offset)
            end_green = min(end_green, rel_offset + cycle_length // 2)
        
        bandwidth = max(0, end_green - start_green)
        return bandwidth / cycle_length


class MASCoordinator:
    def __init__(
        self,
        num_intersections: int = 6,
        coordination_weight: float = 0.7,
        local_weight: float = 0.3,
    ):
        self.num_intersections = num_intersections
        self.coordination_weight = coordination_weight
        self.local_weight = local_weight
        
        self.communication_channels = {i: deque(maxlen=10) for i in range(num_intersections)}
        self.cooperation_matrix = np.eye(num_intersections) * 0.5
        
        self.learning_rate = 0.01
        self.reward_history = deque(maxlen=100)
    
    def build_cooperation_graph(self, green_wave_plan: GreenWavePlan):
        plan_indices = [i.index for i in green_wave_plan.intersections]
        
        for i in range(len(plan_indices)):
            for j in range(len(plan_indices)):
                idx_i, idx_j = plan_indices[i], plan_indices[j]
                distance = abs(i - j)
                self.cooperation_matrix[idx_i, idx_j] = max(
                    self.cooperation_matrix[idx_i, idx_j],
                    1.0 / (distance + 1) * 0.8,
                )
    
    def communicate(
        self,
        sender_id: int,
        receiver_id: int,
        message: Dict,
    ):
        message['timestamp'] = np.random.rand()
        self.communication_channels[receiver_id].append(message)
    
    def get_neighbor_messages(self, agent_id: int) -> List[Dict]:
        return list(self.communication_channels[agent_id])
    
    def compute_coordinated_reward(
        self,
        local_rewards: np.ndarray,
        global_reward: float,
    ) -> np.ndarray:
        coordinated_rewards = np.zeros_like(local_rewards)
        
        for i in range(len(local_rewards)):
            neighbor_rewards = 0
            total_weight = 0
            
            for j in range(len(local_rewards)):
                if i != j and self.cooperation_matrix[i, j] > 0.1:
                    neighbor_rewards += self.cooperation_matrix[i, j] * local_rewards[j]
                    total_weight += self.cooperation_matrix[i, j]
            
            if total_weight > 0:
                neighbor_rewards /= total_weight
            
            coordinated_rewards[i] = (
                self.local_weight * local_rewards[i]
                + self.coordination_weight * (0.7 * neighbor_rewards + 0.3 * global_reward)
            )
        
        return coordinated_rewards
    
    def update_cooperation(self, plan_success: float):
        if plan_success > 0.7:
            self.cooperation_matrix *= (1 + self.learning_rate * (plan_success - 0.5))
        else:
            self.cooperation_matrix *= (1 - self.learning_rate * (0.5 - plan_success))
        
        np.fill_diagonal(self.cooperation_matrix, 0.5)


class GreenWaveSystem:
    def __init__(
        self,
        num_intersections: int = 6,
        default_cycle: int = 60,
    ):
        self.num_intersections = num_intersections
        self.default_cycle = default_cycle
        
        self.intersection_configs = self._initialize_intersections()
        
        self.optimizer = GreenWaveOptimizer()
        self.platoon_predictor = PlatoonPredictor()
        self.mas_coordinator = MASCoordinator(num_intersections)
        
        self.created_plans: Dict[str, GreenWavePlan] = {}
        self.active_plans: Dict[str, GreenWavePlan] = {}
        self.plan_history = deque(maxlen=100)
        
        self.current_timings: Dict[str, SignalTiming] = {}
        self._initialize_default_timings()
    
    def _initialize_intersections(self) -> Dict[str, IntersectionConfig]:
        configs = {}
        
        default_locations = [
            {'lat': 39.91, 'lng': 116.36},
            {'lat': 39.91, 'lng': 116.38},
            {'lat': 39.91, 'lng': 116.40},
            {'lat': 39.91, 'lng': 116.42},
            {'lat': 39.91, 'lng': 116.44},
            {'lat': 39.91, 'lng': 116.46},
        ]
        
        for i in range(self.num_intersections):
            config = IntersectionConfig(
                intersection_id=f'int_{i+1:03d}',
                index=i,
                position=i * 0.5,
                distance_to_next=0.5 if i < self.num_intersections - 1 else 0,
                location=default_locations[i],
                default_timing={'ns': 30, 'ew': 30},
            )
            configs[config.intersection_id] = config
        
        return configs
    
    def _initialize_default_timings(self):
        for config in self.intersection_configs.values():
            self.current_timings[config.intersection_id] = SignalTiming(
                intersection_id=config.intersection_id,
                north_south_green=config.default_timing['ns'],
                east_west_green=config.default_timing['ew'],
                yellow_time=3,
                offset=0,
                phase=0,
            )
    
    def create_green_wave_plan(
        self,
        name: str,
        direction: str,
        intersection_ids: List[str],
        target_speed: float = 50.0,
        priority: int = 1,
    ) -> GreenWavePlan:
        direction_enum = Direction(direction)
        
        intersections = []
        for idx, int_id in enumerate(intersection_ids):
            if int_id in self.intersection_configs:
                config = self.intersection_configs[int_id]
                config.position = idx * 0.5
                intersections.append(config)
        
        if len(intersections) < 2:
            raise ValueError("At least 2 intersections required for green wave")
        
        traffic_demands = [np.random.uniform(0.3, 0.8) for _ in intersections]
        cycle_length = self.optimizer.calculate_cycle_length(traffic_demands)
        
        offsets = self.optimizer.calculate_optimal_offsets(
            intersections,
            target_speed,
            cycle_length,
            direction_enum,
        )
        
        green_bandwidth = self.optimizer.calculate_green_bandwidth(
            offsets,
            cycle_length,
            direction_enum,
        )
        
        plan = GreenWavePlan(
            plan_id=f'gw_{np.random.randint(10000):05d}',
            name=name,
            direction=direction_enum,
            intersections=intersections,
            target_speed=target_speed,
            cycle_length=cycle_length,
            green_bandwidth=green_bandwidth,
            priority=priority,
            created_at=np.random.rand(),
            state=GreenWaveState.INACTIVE,
        )
        
        self.created_plans[plan.plan_id] = plan
        
        return plan
    
    def activate_green_wave(self, plan: GreenWavePlan, traffic_data: Dict) -> Dict:
        if plan.plan_id in self.active_plans:
            return {'success': False, 'message': 'Plan already active'}
        
        plan.state = GreenWaveState.ACTIVATING
        self.active_plans[plan.plan_id] = plan
        
        self.mas_coordinator.build_cooperation_graph(plan)
        
        for i, intersection in enumerate(plan.intersections):
            timing = self.current_timings[intersection.intersection_id]
            
            green_time = int(plan.cycle_length * 0.6)
            other_time = plan.cycle_length - green_time - timing.yellow_time * 2
            
            if plan.direction == Direction.EAST_WEST:
                timing.east_west_green = max(self.optimizer.min_green, min(self.optimizer.max_green, green_time))
                timing.north_south_green = max(self.optimizer.min_green, min(self.optimizer.max_green, other_time))
            else:
                timing.north_south_green = max(self.optimizer.min_green, min(self.optimizer.max_green, green_time))
                timing.east_west_green = max(self.optimizer.min_green, min(self.optimizer.max_green, other_time))
            
            timing.offset = plan.cycle_length if i == 0 else self.optimizer.calculate_optimal_offsets(
                plan.intersections[:i+1],
                plan.target_speed,
                plan.cycle_length,
                plan.direction,
            )[-1]
        
        plan.state = GreenWaveState.ACTIVE
        
        self.plan_history.append({
            'plan_id': plan.plan_id,
            'action': 'activated',
            'timestamp': np.random.rand(),
        })
        
        return {
            'success': True,
            'plan_id': plan.plan_id,
            'cycle_length': plan.cycle_length,
            'green_bandwidth': plan.green_bandwidth,
            'timings_updated': len(plan.intersections),
        }
    
    def deactivate_green_wave(self, plan_id: str) -> Dict:
        if plan_id not in self.active_plans:
            return {'success': False, 'message': 'Plan not active'}
        
        plan = self.active_plans[plan_id]
        plan.state = GreenWaveState.DEACTIVATING
        
        for intersection in plan.intersections:
            timing = self.current_timings[intersection.intersection_id]
            timing.north_south_green = intersection.default_timing['ns']
            timing.east_west_green = intersection.default_timing['ew']
            timing.offset = 0
        
        plan.state = GreenWaveState.INACTIVE
        del self.active_plans[plan_id]
        
        self.plan_history.append({
            'plan_id': plan_id,
            'action': 'deactivated',
            'timestamp': np.random.rand(),
        })
        
        return {'success': True, 'message': 'Plan deactivated'}
    
    def update_platoon_coordination(
        self,
        current_traffic: Dict,
        active_plan_id: str,
    ) -> Dict:
        if active_plan_id not in self.active_plans:
            return {'success': False, 'message': 'Plan not active'}
        
        plan = self.active_plans[active_plan_id]
        
        platoon_predictions = {}
        for intersection in plan.intersections:
            predictions = self.platoon_predictor.predict_platoon_arrival(
                current_traffic,
                intersection.index,
                plan.target_speed,
            )
            platoon_predictions[intersection.intersection_id] = predictions
        
        local_rewards = np.zeros(self.num_intersections)
        for intersection in plan.intersections:
            idx = intersection.index
            pred = platoon_predictions[intersection.intersection_id]
            local_rewards[idx] = sum(p['expected_vehicles'] * p['confidence'] for p in pred) / 100
        
        global_reward = np.mean(local_rewards) * (1 - current_traffic.get('congestion_level', 0.3))
        coordinated_rewards = self.mas_coordinator.compute_coordinated_reward(
            local_rewards,
            global_reward,
        )
        
        for i, intersection in enumerate(plan.intersections):
            for j in range(i + 1, len(plan.intersections)):
                self.mas_coordinator.communicate(
                    plan.intersections[i].index,
                    plan.intersections[j].index,
                    {
                        'reward': coordinated_rewards[plan.intersections[i].index],
                        'platoon_info': platoon_predictions[intersection.intersection_id][:3],
                    },
                )
        
        success_metric = plan.green_bandwidth * (1 - current_traffic.get('congestion_level', 0.5))
        self.mas_coordinator.update_cooperation(success_metric)
        
        return {
            'success': True,
            'global_reward': float(global_reward),
            'local_rewards': local_rewards.tolist(),
            'coordinated_rewards': coordinated_rewards.tolist(),
            'platoon_predictions': {k: v[:5] for k, v in platoon_predictions.items()},
        }
    
    def get_current_timings(self) -> List[Dict]:
        timings = []
        for timing in self.current_timings.values():
            timings.append({
                'intersection_id': timing.intersection_id,
                'north_south_green': timing.north_south_green,
                'east_west_green': timing.east_west_green,
                'yellow_time': timing.yellow_time,
                'offset': timing.offset,
                'phase': timing.phase,
            })
        return timings
    
    def get_created_plans(self) -> List[Dict]:
        plans = []
        for plan in self.created_plans.values():
            plans.append({
                'plan_id': plan.plan_id,
                'name': plan.name,
                'direction': plan.direction.value,
                'intersections': [i.intersection_id for i in plan.intersections],
                'target_speed': plan.target_speed,
                'cycle_length': plan.cycle_length,
                'green_bandwidth': plan.green_bandwidth,
                'priority': plan.priority,
                'state': plan.state.value,
            })
        return plans
    
    def get_active_plans(self) -> List[Dict]:
        plans = []
        for plan in self.active_plans.values():
            plans.append({
                'plan_id': plan.plan_id,
                'name': plan.name,
                'direction': plan.direction.value,
                'intersections': [i.intersection_id for i in plan.intersections],
                'target_speed': plan.target_speed,
                'cycle_length': plan.cycle_length,
                'green_bandwidth': plan.green_bandwidth,
                'priority': plan.priority,
                'state': plan.state.value,
            })
        return plans
    
    def get_effectiveness_metrics(self, plan_id: str) -> Dict:
        if plan_id not in self.active_plans:
            return {'success': False, 'message': 'Plan not active'}
        
        plan = self.active_plans[plan_id]
        
        return {
            'success': True,
            'plan_id': plan_id,
            'green_bandwidth_efficiency': plan.green_bandwidth,
            'expected_stop_rate': max(0, 1.0 - plan.green_bandwidth * 1.5),
            'average_speed_improvement': plan.target_speed * 0.3,
            'estimated_travel_time_reduction': plan.green_bandwidth * 30,
            'cooperation_strength': float(np.mean(self.mas_coordinator.cooperation_matrix)),
        }


def create_green_wave_system(**kwargs) -> GreenWaveSystem:
    return GreenWaveSystem(**kwargs)


if __name__ == "__main__":
    gw_system = create_green_wave_system(num_intersections=6)
    
    print("Testing Green Wave System...")
    
    print("\nCreating green wave plan for East-West direction...")
    plan = gw_system.create_green_wave_plan(
        name="长安街东西绿波带",
        direction="east_west",
        intersection_ids=["int_001", "int_002", "int_003", "int_004"],
        target_speed=45.0,
    )
    
    print(f"Plan ID: {plan.plan_id}")
    print(f"Cycle length: {plan.cycle_length}s")
    print(f"Green bandwidth: {plan.green_bandwidth:.2%}")
    print(f"Intersections: {[i.intersection_id for i in plan.intersections]}")
    
    traffic_data = {
        'flow_rate': 60,
        'congestion_level': 0.35,
        'average_speed': 35,
    }
    
    print("\nActivating green wave plan...")
    result = gw_system.activate_green_wave(plan, traffic_data)
    print(f"Activation result: {result['success']}")
    print(f"Timings updated: {result['timings_updated']}")
    
    print("\nRunning platoon coordination...")
    coord_result = gw_system.update_platoon_coordination(traffic_data, plan.plan_id)
    print(f"Global reward: {coord_result['global_reward']:.4f}")
    print(f"Coordinated rewards: {[f'{r:.3f}' for r in coord_result['coordinated_rewards']]}")
    
    print("\nCurrent signal timings:")
    for timing in gw_system.get_current_timings()[:4]:
        print(f"  {timing['intersection_id']}: NS={timing['north_south_green']}s, EW={timing['east_west_green']}s, offset={timing['offset']}s")
    
    print("\nActive plans:")
    for active_plan in gw_system.get_active_plans():
        print(f"  {active_plan['name']} ({active_plan['direction']}) - {active_plan['state']}")
    
    print("\nEffectiveness metrics:")
    metrics = gw_system.get_effectiveness_metrics(plan.plan_id)
    print(f"  Bandwidth efficiency: {metrics['green_bandwidth_efficiency']:.2%}")
    print(f"  Expected stop rate: {metrics['expected_stop_rate']:.2%}")
    print(f"  Travel time reduction: {metrics['estimated_travel_time_reduction']:.1f}%")
    
    print("\nGreen Wave System initialized successfully!")
