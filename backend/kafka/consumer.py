import json
from kafka import KafkaConsumer
from typing import Callable, Dict, Any, Optional
import threading


class TrafficDataConsumer:
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic_prefix: str = "traffic",
        group_id: str = "traffic-consumer-group",
    ):
        self.bootstrap_servers = bootstrap_servers
        self.topic_prefix = topic_prefix
        self.group_id = group_id
        self.consumer: Optional[KafkaConsumer] = None
        self.running = False
        self.callbacks: Dict[str, Callable] = {}
        self.thread: Optional[threading.Thread] = None
        
        self.topics = [
            f"{topic_prefix}-floating-car",
            f"{topic_prefix}-sensor",
            f"{topic_prefix}-camera",
            f"{topic_prefix}-traffic-light",
        ]
    
    def connect(self):
        try:
            self.consumer = KafkaConsumer(
                *self.topics,
                bootstrap_servers=self.bootstrap_servers,
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='latest',
                enable_auto_commit=True,
            )
            print(f"Connected to Kafka at {self.bootstrap_servers}")
            print(f"Subscribed to topics: {self.topics}")
        except Exception as e:
            print(f"Failed to connect to Kafka: {e}")
            print("Running in mock mode...")
    
    def register_callback(self, topic: str, callback: Callable):
        self.callbacks[topic] = callback
    
    def _consume_loop(self):
        if not self.consumer:
            print("No Kafka consumer available, skipping consumption")
            return
            
        try:
            for message in self.consumer:
                if not self.running:
                    break
                
                topic = message.topic
                data = message.value
                
                if topic in self.callbacks:
                    self.callbacks[topic](data)
                
        except Exception as e:
            print(f"Error in consumer loop: {e}")
    
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._consume_loop, daemon=True)
        self.thread.start()
        print("Kafka consumer started")
    
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        print("Kafka consumer stopped")
    
    def close(self):
        self.stop()
        if self.consumer:
            self.consumer.close()
            print("Kafka consumer closed")


def create_consumer(**kwargs) -> TrafficDataConsumer:
    return TrafficDataConsumer(**kwargs)


if __name__ == "__main__":
    consumer = create_consumer()
    consumer.connect()
    
    def handle_floating_car(data):
        print(f"Floating car: {data['vehicleId']} at ({data['latitude']:.4f}, {data['longitude']:.4f})")
    
    def handle_sensor(data):
        print(f"Sensor {data['sensorId']}: {data['vehicleCount']} vehicles, {data['averageSpeed']:.1f} km/h")
    
    consumer.register_callback("traffic-floating-car", handle_floating_car)
    consumer.register_callback("traffic-sensor", handle_sensor)
    
    consumer.start()
    
    try:
        import time
        time.sleep(30)
    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()
