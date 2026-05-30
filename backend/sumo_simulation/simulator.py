import random
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass


@dataclass
class SimulationConfig:
    duration: int = 3600
    step_length: float = 1.0
    demand_factor: float = 1.0
    enable_dqn: bool = True
    seed: int = 42


@dataclass
class IntersectionState:
    id: str
    name: str
    current_phase: int
    phase_duration: int
    queue_lengths: Dict[str, int]
    waiting_times: Dict[str, float]


@dataclass
class VehicleState:
    id: str
    position: Tuple[float, float]
    speed: float
    route: str
    waiting_time: float


class SUMOSimulator:
    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or SimulationConfig()
        self.running = False
        self.step = 0
        self.metrics_history: List[Dict[str, Any]] = []
        
        self.intersections: Dict[str, IntersectionState] = {}
        self.vehicles: Dict[str, VehicleState] = {}
        
        self._initialize_intersections()
        self._initialize_vehicles()
    
    def _initialize_intersections(self):
        intersection_data = [
            ("int_001", "东单路口", {"lat": 39.91, "lng": 116.40}),
            ("int_002", "建国门桥", {"lat": 39.91, "lng": 116.42}),
            ("int_003", "三元桥", {"lat": 39.95, "lng": 116.45}),
            ("int_004", "安贞桥", {"lat": 39.96, "lng": 116.42}),
            ("int_005", "中关村", {"lat": 39.97, "lng": 116.32}),
            ("int_006", "复兴门", {"lat": 39.91, "lng": 116.36}),
        ]
        
        for int_id, name, pos in intersection_data:
            self.intersections[int_id] = IntersectionState(
                id=int_id,
                name=name,
                current_phase=0,
                phase_duration=0,
                queue_lengths={"north": random.randint(5, 20), 
                               "south": random.randint(5, 20),
                               "east": random.randint(5, 20), 
                               "west": random.randint(5, 20)},
                waiting_times={"north": 0.0, "south": 0.0, "east": 0.0, "west": 0.0},
            )
    
    def _initialize_vehicles(self):
        num_vehicles = int(500 * self.config.demand_factor)
        
        for i in range(num_vehicles):
            self.vehicles[f"veh_{i:04d}"] = VehicleState(
                id=f"veh_{i:04d}",
                position=(
                    116.35 + random.random() * 0.15,
                    39.90 + random.random() * 0.1,
                ),
                speed=random.uniform(10, 60),
                route=f"route_{random.randint(0, 9):02d}",
                waiting_time=0.0,
            )
    
    def start(self):
        self.running = True
        self.step = 0
        self.metrics_history = []
        random.seed(self.config.seed)
        print("SUMO simulation started")
    
    def stop(self):
        self.running = False
        print("SUMO simulation stopped")
    
    def simulation_step(self) -> Dict[str, Any]:
        if not self.running:
            return {}
        
        self.step += 1
        
        time_factor = np.sin(self.step / 300) * 0.3 + 0.5
        
        for int_id, intersection in self.intersections.items():
            arrival_rate = 0.5 + time_factor * 0.5
            for direction in ["north", "south", "east", "west"]:
                if random.random() < arrival_rate:
                    intersection.queue_lengths[direction] += 1
            
            if intersection.current_phase == 0:
                for direction in ["north", "south"]:
                    if intersection.queue_lengths[direction] > 0:
                        passed = min(intersection.queue_lengths[direction], random.randint(2, 5))
                        intersection.queue_lengths[direction] -= passed
            else:
                for direction in ["east", "west"]:
                    if intersection.queue_lengths[direction] > 0:
                        passed = min(intersection.queue_lengths[direction], random.randint(2, 5))
                        intersection.queue_lengths[direction] -= passed
            
            intersection.phase_duration += 1
            
            phase_duration = 30 if intersection.current_phase == 0 else 40
            if intersection.phase_duration >= phase_duration:
                intersection.current_phase = 1 - intersection.current_phase
                intersection.phase_duration = 0
            
            for direction in ["north", "south", "east", "west"]:
                intersection.waiting_times[direction] += intersection.queue_lengths[direction] * 0.1
        
        metrics = self._calculate_metrics(time_factor)
        self.metrics_history.append(metrics)
        
        return metrics
    
    def _calculate_metrics(self, time_factor: float) -> Dict[str, Any]:
        total_queue = sum(
            sum(intersection.queue_lengths.values())
            for intersection in self.intersections.values()
        )
        
        total_waiting = sum(
            sum(intersection.waiting_times.values())
            for intersection in self.intersections.values()
        )
        
        avg_speed = (60 - time_factor * 30) * (1 - total_queue / 500)
        congestion_level = min(1.0, total_queue / 400)
        throughput = int(1000 * (1 - congestion_level * 0.5))
        
        return {
            "step": self.step,
            "timestamp": datetime.now().timestamp() * 1000,
            "totalVehicles": len(self.vehicles),
            "averageSpeed": max(5, avg_speed),
            "congestionLevel": congestion_level,
            "totalQueueLength": total_queue,
            "averageWaitingTime": total_waiting / max(1, total_queue),
            "throughput": throughput,
            "emissions": {
                "CO2": 500 + congestion_level * 300,
                "NOx": 5 + congestion_level * 5,
            },
        }
    
    def apply_traffic_light_action(self, intersection_id: str, action: int) -> bool:
        if intersection_id not in self.intersections:
            return False
        
        intersection = self.intersections[intersection_id]
        
        if action == 1:
            pass
        elif action == 2:
            pass
        
        return True
    
    def get_intersection_state(self, intersection_id: str) -> Optional[Dict[str, Any]]:
        if intersection_id not in self.intersections:
            return None
        
        int_state = self.intersections[intersection_id]
        return {
            "id": int_state.id,
            "name": int_state.name,
            "currentPhase": int_state.current_phase,
            "phaseDuration": int_state.phase_duration,
            "queueLengths": int_state.queue_lengths,
            "waitingTimes": int_state.waiting_times,
        }
    
    def get_all_intersection_states(self) -> List[Dict[str, Any]]:
        return [
            self.get_intersection_state(int_id)
            for int_id in self.intersections.keys()
        ]
    
    def get_summary_metrics(self) -> Dict[str, Any]:
        if not self.metrics_history:
            return {}
        
        recent_metrics = self.metrics_history[-100:]
        return {
            "averageSpeed": np.mean([m["averageSpeed"] for m in recent_metrics]),
            "congestionLevel": np.mean([m["congestionLevel"] for m in recent_metrics]),
            "averageWaitingTime": np.mean([m["averageWaitingTime"] for m in recent_metrics]),
            "throughput": np.mean([m["throughput"] for m in recent_metrics]),
            "totalSteps": self.step,
        }


def create_simulator(**kwargs) -> SUMOSimulator:
    config = SimulationConfig(**kwargs) if kwargs else None
    return SUMOSimulator(config)


if __name__ == "__main__":
    sim = create_simulator(duration=100)
    sim.start()
    
    try:
        for _ in range(50):
            metrics = sim.simulation_step()
            print(f"Step {metrics['step']}: Congestion={metrics['congestionLevel']:.3f}, "
                  f"Speed={metrics['averageSpeed']:.1f} km/h, "
                  f"Queue={metrics['totalQueueLength']}")
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sim.stop()
        print("Simulation complete")
        print(f"Summary: {sim.get_summary_metrics()}")
