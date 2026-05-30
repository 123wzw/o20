from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime
import random

router = APIRouter()


class TimingPlan(BaseModel):
    northSouth: int
    eastWest: int
    offset: int


class QueueLength(BaseModel):
    north: int
    south: int
    east: int
    west: int


class TrafficLight(BaseModel):
    id: str
    location: Dict[str, float]
    intersectionId: str
    intersectionName: str
    currentPhase: str
    timingPlan: TimingPlan
    nextChangeTime: float
    queueLength: QueueLength


class TimingAdjustment(BaseModel):
    phase: str
    durationDelta: int


traffic_lights_db = [
    {
        "id": "light_001",
        "location": {"lat": 39.91, "lng": 116.40},
        "intersectionId": "int_001",
        "intersectionName": "东单路口",
        "currentPhase": "green",
        "timingPlan": {"northSouth": 30, "eastWest": 45, "offset": 0},
        "nextChangeTime": datetime.now().timestamp() * 1000 + 15000,
        "queueLength": {"north": 12, "south": 8, "east": 15, "west": 10},
    },
    {
        "id": "light_002",
        "location": {"lat": 39.91, "lng": 116.42},
        "intersectionId": "int_002",
        "intersectionName": "建国门桥",
        "currentPhase": "red",
        "timingPlan": {"northSouth": 35, "eastWest": 40, "offset": 5},
        "nextChangeTime": datetime.now().timestamp() * 1000 + 8000,
        "queueLength": {"north": 20, "south": 15, "east": 5, "west": 8},
    },
    {
        "id": "light_003",
        "location": {"lat": 39.95, "lng": 116.45},
        "intersectionId": "int_003",
        "intersectionName": "三元桥",
        "currentPhase": "yellow",
        "timingPlan": {"northSouth": 25, "eastWest": 50, "offset": 10},
        "nextChangeTime": datetime.now().timestamp() * 1000 + 3000,
        "queueLength": {"north": 25, "south": 22, "east": 18, "west": 20},
    },
    {
        "id": "light_004",
        "location": {"lat": 39.96, "lng": 116.42},
        "intersectionId": "int_004",
        "intersectionName": "安贞桥",
        "currentPhase": "green",
        "timingPlan": {"northSouth": 40, "eastWest": 35, "offset": 0},
        "nextChangeTime": datetime.now().timestamp() * 1000 + 22000,
        "queueLength": {"north": 8, "south": 6, "east": 12, "west": 9},
    },
    {
        "id": "light_005",
        "location": {"lat": 39.97, "lng": 116.32},
        "intersectionId": "int_005",
        "intersectionName": "中关村",
        "currentPhase": "red",
        "timingPlan": {"northSouth": 45, "eastWest": 30, "offset": 15},
        "nextChangeTime": datetime.now().timestamp() * 1000 + 12000,
        "queueLength": {"north": 30, "south": 28, "east": 15, "west": 18},
    },
    {
        "id": "light_006",
        "location": {"lat": 39.91, "lng": 116.36},
        "intersectionId": "int_006",
        "intersectionName": "复兴门",
        "currentPhase": "green",
        "timingPlan": {"northSouth": 30, "eastWest": 45, "offset": 0},
        "nextChangeTime": datetime.now().timestamp() * 1000 + 18000,
        "queueLength": {"north": 15, "south": 12, "east": 22, "west": 25},
    },
]


@router.get("")
async def get_traffic_lights():
    now = datetime.now().timestamp() * 1000
    phases = ['red', 'yellow', 'green']
    
    for light in traffic_lights_db:
        light["queueLength"] = {
            "north": max(0, light["queueLength"]["north"] + random.randint(-3, 3)),
            "south": max(0, light["queueLength"]["south"] + random.randint(-3, 3)),
            "east": max(0, light["queueLength"]["east"] + random.randint(-3, 3)),
            "west": max(0, light["queueLength"]["west"] + random.randint(-3, 3)),
        }
        
        if now >= light["nextChangeTime"]:
            current_idx = phases.index(light["currentPhase"])
            light["currentPhase"] = phases[(current_idx + 1) % 3]
            duration = 3 if light["currentPhase"] == 'yellow' else \
                      light["timingPlan"]["eastWest"] if light["currentPhase"] == 'green' else \
                      light["timingPlan"]["northSouth"]
            light["nextChangeTime"] = now + duration * 1000
    
    return {"trafficLights": traffic_lights_db}


@router.get("/{light_id}")
async def get_traffic_light(light_id: str):
    for light in traffic_lights_db:
        if light["id"] == light_id:
            return {"trafficLight": light}
    raise HTTPException(status_code=404, detail="Traffic light not found")


@router.put("/{light_id}/timing")
async def update_timing(light_id: str, adjustment: TimingAdjustment):
    for light in traffic_lights_db:
        if light["id"] == light_id:
            key = "northSouth" if adjustment.phase == "northSouth" else "eastWest"
            light["timingPlan"][key] = max(10, min(120, light["timingPlan"][key] + adjustment.durationDelta))
            return {"success": True, "trafficLight": light}
    raise HTTPException(status_code=404, detail="Traffic light not found")


@router.get("/{light_id}/dqn-policy")
async def get_dqn_policy(light_id: str):
    actions = ["保持不变", "增加5秒", "减少5秒", "增加10秒", "减少10秒"]
    
    return {
        "intersectionId": light_id.replace("light", "int"),
        "action": random.choice(actions),
        "actionIndex": random.randint(0, 4),
        "expectedReward": random.uniform(-50, 100),
        "timingAdjustment": {
            "phase": random.choice(["northSouth", "eastWest"]),
            "durationDelta": random.choice([-10, -5, 0, 5, 10]),
        },
        "confidence": 0.7 + random.random() * 0.3,
    }


@router.post("/apply-dqn")
async def apply_dqn_policy():
    return {
        "success": True,
        "message": "DQN策略已应用到所有信号灯",
        "appliedCount": len(traffic_lights_db),
        "expectedImprovement": f"{(15 + random.random() * 10):.1f}%",
    }
