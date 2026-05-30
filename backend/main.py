from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import asyncio
import json
import random
from datetime import datetime
import numpy as np

from api.congestion import router as congestion_router
from api.traffic_lights import router as traffic_lights_router
from api.simulation import router as simulation_router
from api.advanced import router as advanced_router

app = FastAPI(title="Traffic Control Platform API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(congestion_router, prefix="/api/congestion", tags=["congestion"])
app.include_router(traffic_lights_router, prefix="/api/traffic-lights", tags=["traffic-lights"])
app.include_router(simulation_router, prefix="/api/simulation", tags=["simulation"])
app.include_router(advanced_router)


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


def generate_congestion_data():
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
    
    return data


def generate_traffic_lights():
    lights = [
        {"id": "light_001", "location": {"lat": 39.91, "lng": 116.40}, "intersectionId": "int_001", "intersectionName": "东单路口"},
        {"id": "light_002", "location": {"lat": 39.91, "lng": 116.42}, "intersectionId": "int_002", "intersectionName": "建国门桥"},
        {"id": "light_003", "location": {"lat": 39.95, "lng": 116.45}, "intersectionId": "int_003", "intersectionName": "三元桥"},
        {"id": "light_004", "location": {"lat": 39.96, "lng": 116.42}, "intersectionId": "int_004", "intersectionName": "安贞桥"},
        {"id": "light_005", "location": {"lat": 39.97, "lng": 116.32}, "intersectionId": "int_005", "intersectionName": "中关村"},
        {"id": "light_006", "location": {"lat": 39.91, "lng": 116.36}, "intersectionId": "int_006", "intersectionName": "复兴门"},
    ]
    
    phases = ['red', 'yellow', 'green']
    now = datetime.now().timestamp() * 1000
    
    return [{
        **light,
        "currentPhase": random.choice(phases),
        "timingPlan": {"northSouth": 30 + random.randint(-10, 10), "eastWest": 40 + random.randint(-10, 10), "offset": random.randint(0, 15)},
        "nextChangeTime": now + random.randint(5000, 30000),
        "queueLength": {"north": random.randint(0, 30), "south": random.randint(0, 30), "east": random.randint(0, 30), "west": random.randint(0, 30)},
    } for light in lights]


@app.websocket("/ws/realtime")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = {
                "type": "update",
                "timestamp": datetime.now().isoformat(),
                "congestionData": generate_congestion_data(),
                "trafficLights": generate_traffic_lights(),
                "metrics": {
                    "averageSpeed": 35 + random.random() * 15,
                    "totalVehicles": 8000 + random.randint(0, 4000),
                    "congestionLevel": 0.3 + random.random() * 0.3,
                    "waitingTime": 60 + random.random() * 120,
                    "throughput": 1200 + random.randint(0, 500),
                }
            }
            await manager.broadcast(data)
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/")
async def root():
    return {"message": "Traffic Control Platform API", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
