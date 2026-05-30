import json
import time
import random
from datetime import datetime
from kafka import KafkaProducer
from typing import Dict, Any, Optional
import numpy as np


class TrafficDataProducer:
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic_prefix: str = "traffic",
    ):
        self.bootstrap_servers = bootstrap_servers
        self.topic_prefix = topic_prefix
        self.producer: Optional[KafkaProducer] = None
        
        self.topics = {
            'floating_car': f"{topic_prefix}-floating-car",
            'sensor': f"{topic_prefix}-sensor",
            'camera': f"{topic_prefix}-camera",
            'traffic_light': f"{topic_prefix}-traffic-light",
        }
    
    def connect(self):
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None,
                acks='all',
                retries=3,
            )
            print(f"Connected to Kafka at {self.bootstrap_servers}")
        except Exception as e:
            print(f"Failed to connect to Kafka: {e}")
            print("Running in mock mode...")
    
    def _on_delivery(self, record_metadata):
        pass
    
    def produce_floating_car_data(self, vehicle_id: str, num_samples: int = 1) -> Dict[str, Any]:
        data = {
            "vehicleId": vehicle_id,
            "timestamp": datetime.now().timestamp() * 1000,
            "latitude": 39.9042 + (random.random() - 0.5) * 0.1,
            "longitude": 116.4074 + (random.random() - 0.5) * 0.15,
            "speed": random.uniform(0, 80),
            "heading": random.uniform(0, 360),
            "accuracy": random.uniform(1, 10),
        }
        
        if self.producer:
            self.producer.send(
                self.topics['floating_car'],
                key=vehicle_id,
                value=data,
            )
        
        return data
    
    def produce_sensor_data(self, sensor_id: str) -> Dict[str, Any]:
        base_traffic = 0.3 + np.sin(datetime.now().timestamp() / 300) * 0.2
        
        data = {
            "sensorId": sensor_id,
            "timestamp": datetime.now().timestamp() * 1000,
            "vehicleCount": int(random.uniform(0, 50) + base_traffic * 50),
            "occupancy": random.uniform(0, 1) * base_traffic,
            "averageSpeed": random.uniform(10, 60) * (1 - base_traffic * 0.5),
            "vehicleTypes": {
                "car": int(random.uniform(0.7, 0.9) * 50),
                "truck": int(random.uniform(0.1, 0.2) * 50),
                "bus": int(random.uniform(0, 0.1) * 50),
            },
        }
        
        if self.producer:
            self.producer.send(
                self.topics['sensor'],
                key=sensor_id,
                value=data,
            )
        
        return data
    
    def produce_camera_data(self, camera_id: str) -> Dict[str, Any]:
        data = {
            "cameraId": camera_id,
            "timestamp": datetime.now().timestamp() * 1000,
            "vehicleCount": random.randint(0, 30),
            "detectedPlates": [
                f"京{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}{random.randint(10000, 99999)}"
                for _ in range(random.randint(0, 5))
            ],
            "trafficViolations": random.randint(0, 3),
            "confidence": random.uniform(0.8, 0.99),
        }
        
        if self.producer:
            self.producer.send(
                self.topics['camera'],
                key=camera_id,
                value=data,
            )
        
        return data
    
    def produce_traffic_light_data(self, light_id: str, phase: str, timing: Dict[str, int]) -> Dict[str, Any]:
        data = {
            "lightId": light_id,
            "timestamp": datetime.now().timestamp() * 1000,
            "currentPhase": phase,
            "timingPlan": timing,
            "queueLengths": {
                "north": random.randint(0, 40),
                "south": random.randint(0, 40),
                "east": random.randint(0, 40),
                "west": random.randint(0, 40),
            },
        }
        
        if self.producer:
            self.producer.send(
                self.topics['traffic_light'],
                key=light_id,
                value=data,
            )
        
        return data
    
    def flush(self):
        if self.producer:
            self.producer.flush()
    
    def close(self):
        if self.producer:
            self.producer.close()
            print("Kafka producer closed")


def simulate_data_stream(duration_seconds: int = 60):
    producer = TrafficDataProducer()
    producer.connect()
    
    vehicle_ids = [f"vehicle_{i:04d}" for i in range(100)]
    sensor_ids = [f"sensor_{i:03d}" for i in range(20)]
    camera_ids = [f"camera_{i:02d}" for i in range(10)]
    light_ids = [f"light_{i:02d}" for i in range(6)]
    
    start_time = time.time()
    message_count = 0
    
    try:
        while time.time() - start_time < duration_seconds:
            for vid in random.sample(vehicle_ids, 20):
                producer.produce_floating_car_data(vid)
                message_count += 1
            
            for sid in random.sample(sensor_ids, 5):
                producer.produce_sensor_data(sid)
                message_count += 1
            
            for cid in random.sample(camera_ids, 2):
                producer.produce_camera_data(cid)
                message_count += 1
            
            for lid in light_ids:
                phase = random.choice(['red', 'yellow', 'green'])
                timing = {'northSouth': random.randint(20, 50), 'eastWest': random.randint(20, 50)}
                producer.produce_traffic_light_data(lid, phase, timing)
                message_count += 1
            
            producer.flush()
            time.sleep(0.5)
            
            if message_count % 100 == 0:
                print(f"Produced {message_count} messages...")
    
    except KeyboardInterrupt:
        print("\nStopping simulation...")
    finally:
        producer.close()
        print(f"Total messages produced: {message_count}")


if __name__ == "__main__":
    simulate_data_stream(30)
