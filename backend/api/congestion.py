from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict
from datetime import datetime
import random
import numpy as np

router = APIRouter()


class CongestionData(BaseModel):
    id: str
    timestamp: float
    location: Dict[str, float]
    speed: float
    congestionIndex: float
    roadSegmentId: str
    vehicleCount: int


class PredictionResult(BaseModel):
    timestamp: float
    roadSegmentId: str
    predictedIndex: float
    confidence: float


@router.get("/realtime")
async def get_realtime_congestion():
    roads = [
        {"id": "road_001", "name": "长安街东段", "coords": [[116.38, 39.91], [116.39, 39.91], [116.40, 39.91], [116.41, 39.91], [116.42, 39.91]]},
        {"id": "road_002", "name": "建国门外大街", "coords": [[116.42, 39.90], [116.43, 39.90], [116.44, 39.90]]},
        {"id": "road_003", "name": "东三环北路", "coords": [[116.45, 39.93], [116.45, 39.92], [116.45, 39.91], [116.45, 39.90]]},
        {"id": "road_004", "name": "北三环东路", "coords": [[116.40, 39.96], [116.42, 39.96], [116.44, 39.96]]},
        {"id": "road_005", "name": "中关村大街", "coords": [[116.32, 39.98], [116.32, 39.97], [116.32, 39.96], [116.32, 39.95]]},
        {"id": "road_006", "name": "复兴门外大街", "coords": [[116.34, 39.91], [116.35, 39.91], [116.36, 39.91], [116.37, 39.91]]},
    ]
    
    data = []
    now = datetime.now().timestamp() * 1000
    base_congestion = 0.3 + np.sin(now / 300000) * 0.2
    
    for road in roads:
        for idx, coord in enumerate(road["coords"]):
            congestion = min(1.0, max(0.0, base_congestion + random.random() * 0.3))
            data.append({
                "id": f"{road['id']}_{idx}",
                "timestamp": now,
                "location": {
                    "lat": coord[1] + (random.random() - 0.5) * 0.005,
                    "lng": coord[0] + (random.random() - 0.5) * 0.005,
                },
                "speed": (1 - congestion) * 60,
                "congestionIndex": congestion,
                "roadSegmentId": road["id"],
                "vehicleCount": int(congestion * 100),
            })
    
    return {"data": data, "timestamp": now}


@router.get("/prediction/{road_segment_id}")
async def get_congestion_prediction(road_segment_id: str):
    now = datetime.now().timestamp() * 1000
    base_value = 0.4 + random.random() * 0.2
    predictions = []
    
    for i in range(12):
        time_variation = np.sin(i / 3) * 0.15
        random_noise = (random.random() - 0.5) * 0.1
        
        predictions.append({
            "timestamp": now + i * 5 * 60 * 1000,
            "roadSegmentId": road_segment_id,
            "predictedIndex": min(1, max(0, base_value + time_variation + random_noise)),
            "confidence": 0.75 + random.random() * 0.2,
        })
    
    return {"predictions": predictions}


@router.get("/road-segments")
async def get_road_segments():
    segments = [
        {"id": "road_001", "name": "长安街东段"},
        {"id": "road_002", "name": "建国门外大街"},
        {"id": "road_003", "name": "东三环北路"},
        {"id": "road_004", "name": "北三环东路"},
        {"id": "road_005", "name": "中关村大街"},
        {"id": "road_006", "name": "复兴门外大街"},
    ]
    return {"segments": segments}
