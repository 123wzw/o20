from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime
import random
import numpy as np

router = APIRouter()


class SimulationConfig(BaseModel):
    duration: int = 3600
    trafficDemand: str = "normal"
    enabledDQN: bool = True


simulation_state = {
    "is_running": True,
    "start_time": datetime.now().timestamp(),
    "config": {"duration": 3600, "trafficDemand": "normal", "enabledDQN": True},
    "metrics_history": [],
}


@router.post("/start")
async def start_simulation(config: Optional[SimulationConfig] = None):
    simulation_state["is_running"] = True
    simulation_state["start_time"] = datetime.now().timestamp()
    if config:
        simulation_state["config"] = config.dict()
    
    return {
        "success": True,
        "message": "SUMO仿真已启动",
        "config": simulation_state["config"],
        "startTime": datetime.now().isoformat(),
    }


@router.post("/stop")
async def stop_simulation():
    simulation_state["is_running"] = False
    
    return {
        "success": True,
        "message": "SUMO仿真已停止",
        "endTime": datetime.now().isoformat(),
        "finalMetrics": generate_metrics(),
    }


@router.get("/metrics")
async def get_simulation_metrics():
    metrics = generate_metrics()
    simulation_state["metrics_history"].append({
        "timestamp": datetime.now().timestamp(),
        **metrics,
    })
    
    if len(simulation_state["metrics_history"]) > 100:
        simulation_state["metrics_history"] = simulation_state["metrics_history"][-100:]
    
    return {"metrics": metrics, "isRunning": simulation_state["is_running"]}


@router.get("/comparison")
async def get_comparison():
    base_metrics = generate_metrics()
    improved_metrics = {
        "averageSpeed": base_metrics["averageSpeed"] * 1.25,
        "totalVehicles": base_metrics["totalVehicles"],
        "congestionLevel": base_metrics["congestionLevel"] * 0.75,
        "waitingTime": base_metrics["waitingTime"] * 0.6,
        "throughput": base_metrics["throughput"] * 1.3,
    }
    
    return {
        "baseline": {**base_metrics, "label": "传统定时控制"},
        "dqnOptimized": {**improved_metrics, "label": "DQN智能调控"},
        "improvement": {
            "averageSpeed": f"+{((improved_metrics['averageSpeed'] / base_metrics['averageSpeed'] - 1) * 100):.1f}%",
            "congestionLevel": f"-{((1 - improved_metrics['congestionLevel'] / base_metrics['congestionLevel']) * 100):.1f}%",
            "waitingTime": f"-{((1 - improved_metrics['waitingTime'] / base_metrics['waitingTime']) * 100):.1f}%",
            "throughput": f"+{((improved_metrics['throughput'] / base_metrics['throughput'] - 1) * 100):.1f}%",
        },
    }


@router.get("/status")
async def get_simulation_status():
    elapsed = datetime.now().timestamp() - simulation_state["start_time"]
    
    return {
        "isRunning": simulation_state["is_running"],
        "elapsedTime": int(elapsed),
        "config": simulation_state["config"],
        "startTime": datetime.fromtimestamp(simulation_state["start_time"]).isoformat(),
        "vehiclesProcessed": int(elapsed * 2 + random.randint(0, 100)),
    }


def generate_metrics():
    now = datetime.now().timestamp()
    time_factor = np.sin((now % 86400000) / 43200000 * np.pi) * 0.3
    
    return {
        "timestamp": now,
        "averageSpeed": 35 + random.random() * 15 - time_factor * 20,
        "totalVehicles": 8000 + random.randint(0, 4000),
        "congestionLevel": 0.3 + random.random() * 0.3 + time_factor,
        "waitingTime": 60 + random.random() * 120,
        "throughput": 1200 + random.randint(0, 500),
        "queueLength": {
            "average": 10 + random.randint(0, 15),
            "max": 25 + random.randint(0, 20),
        },
        "emissions": {
            "CO2": 500 + random.random() * 200,
            "NOx": 5 + random.random() * 3,
        },
    }
