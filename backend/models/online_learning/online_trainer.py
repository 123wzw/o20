import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from typing import List, Dict, Optional, Tuple, Callable
from collections import deque
import numpy as np
from datetime import datetime, timedelta
import json
import re
from dataclasses import dataclass, field


@dataclass
class SocialMediaEvent:
    event_id: str
    event_type: str
    source: str
    location: Dict[str, float]
    timestamp: datetime
    severity: float
    confidence: float
    affected_roads: List[str]
    description: str
    raw_text: str
    expiration_time: datetime
    
    def is_active(self) -> bool:
        return datetime.now() < self.expiration_time


@dataclass
class OnlineSample:
    features: np.ndarray
    target: float
    timestamp: datetime
    weight: float = 1.0
    event_context: Optional[Dict] = None


class SocialMediaProcessor:
    def __init__(self):
        self.event_keywords = {
            'concert': ['演唱会', '音乐会', '演出', '音乐节', 'concert', 'music festival'],
            'sports': ['比赛', '球赛', '运动会', '马拉松', 'sports', 'game', 'match'],
            'accident': ['事故', '车祸', '追尾', '撞车', 'accident', 'crash', 'collision'],
            'construction': ['施工', '修路', '封路', '道路维修', 'construction', 'road closed'],
            'parade': ['游行', '庆典', '阅兵', '花车', 'parade', 'celebration'],
            'rush_hour': ['高峰', '拥堵', '堵车', '塞车', 'traffic jam', 'congested'],
            'weather': ['暴雨', '大雪', '雾霾', '结冰', 'rainstorm', 'snow', 'fog'],
        }
        
        self.severity_weights = {
            'concert': 0.7,
            'sports': 0.8,
            'accident': 0.9,
            'construction': 0.6,
            'parade': 0.8,
            'rush_hour': 0.5,
            'weather': 0.75,
        }
    
    def parse_social_media(self, post_data: Dict) -> Optional[SocialMediaEvent]:
        text = post_data.get('text', '').lower()
        raw_text = post_data.get('text', '')
        
        detected_type = None
        max_matches = 0
        
        for event_type, keywords in self.event_keywords.items():
            matches = sum(1 for kw in keywords if kw in text)
            if matches > max_matches:
                max_matches = matches
                detected_type = event_type
        
        if detected_type is None or max_matches == 0:
            return None
        
        timestamp = datetime.fromisoformat(post_data.get('timestamp', datetime.now().isoformat()))
        duration_hours = post_data.get('duration', self._get_default_duration(detected_type))
        expiration_time = timestamp + timedelta(hours=duration_hours)
        
        location = post_data.get('location', {'lat': 39.91, 'lng': 116.40})
        
        affected_roads = self._extract_affected_roads(raw_text, location)
        
        severity = self.severity_weights.get(detected_type, 0.5)
        confidence = min(1.0, 0.5 + max_matches * 0.15)
        
        return SocialMediaEvent(
            event_id=post_data.get('id', f'evt_{int(timestamp.timestamp())}'),
            event_type=detected_type,
            source=post_data.get('source', 'social_media'),
            location=location,
            timestamp=timestamp,
            severity=severity,
            confidence=confidence,
            affected_roads=affected_roads,
            description=f'{detected_type}事件: {raw_text[:100]}',
            raw_text=raw_text,
            expiration_time=expiration_time,
        )
    
    def _get_default_duration(self, event_type: str) -> float:
        durations = {
            'concert': 4.0,
            'sports': 3.0,
            'accident': 1.5,
            'construction': 8.0,
            'parade': 2.0,
            'rush_hour': 3.0,
            'weather': 6.0,
        }
        return durations.get(event_type, 2.0)
    
    def _extract_affected_roads(self, text: str, location: Dict) -> List[str]:
        road_patterns = [
            r'([\u4e00-\u9fa5]{2,}(?:大街|路|大道|街|高速|环路))',
            r'(东单|西单|王府井|国贸|中关村|复兴门|建国门|三元桥|安贞桥)',
        ]
        
        roads = []
        for pattern in road_patterns:
            matches = re.findall(pattern, text)
            roads.extend(matches)
        
        if not roads:
            roads = [f'road_{int(location["lat"]*100)}_{int(location["lng"]*100)}']
        
        return list(set(roads))


class IncrementalLearner:
    def __init__(
        self,
        base_model: nn.Module,
        learning_rate: float = 0.001,
        buffer_size: int = 1000,
        replay_frequency: int = 5,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.base_model = base_model.to(self.device)
        self.learning_rate = learning_rate
        self.replay_frequency = replay_frequency
        
        self.optimizer = optim.Adam(self.base_model.parameters(), lr=learning_rate)
        
        self.replay_buffer = deque(maxlen=buffer_size)
        self.sample_count = 0
        
        self.ewc_lambda = 1000.0
        self.fisher_matrix = {}
        self.initial_params = {}
        
        self.learning_curve = deque(maxlen=100)
    
    def update(self, sample: OnlineSample) -> float:
        self.replay_buffer.append(sample)
        self.sample_count += 1
        
        loss = self._train_on_sample(sample)
        
        if self.sample_count % self.replay_frequency == 0:
            self._replay_experience()
        
        if self.sample_count % 100 == 0:
            self._update_fisher_matrix()
        
        return loss
    
    def _train_on_sample(self, sample: OnlineSample) -> float:
        self.base_model.train()
        
        features = torch.FloatTensor(sample.features).unsqueeze(0).to(self.device)
        target = torch.FloatTensor([sample.target]).unsqueeze(0).to(self.device)
        weight = torch.FloatTensor([sample.weight]).to(self.device)
        
        self.optimizer.zero_grad()
        
        pred = self.base_model(features)
        base_loss = F.mse_loss(pred, target)
        
        ewc_loss = self._compute_ewc_loss()
        
        total_loss = weight * base_loss + self.ewc_lambda * ewc_loss
        
        total_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.base_model.parameters(), 5.0)
        self.optimizer.step()
        
        self.learning_curve.append(total_loss.item())
        
        return total_loss.item()
    
    def _replay_experience(self, batch_size: int = 16) -> float:
        if len(self.replay_buffer) < batch_size:
            return 0.0
        
        indices = np.random.choice(len(self.replay_buffer), batch_size, replace=False)
        samples = [self.replay_buffer[i] for i in indices]
        
        total_loss = 0.0
        for sample in samples:
            total_loss += self._train_on_sample(sample)
        
        return total_loss / batch_size
    
    def _compute_ewc_loss(self) -> torch.Tensor:
        if not self.fisher_matrix:
            return torch.tensor(0.0, device=self.device)
        
        loss = 0.0
        for name, param in self.base_model.named_parameters():
            if name in self.fisher_matrix:
                fisher = self.fisher_matrix[name].to(self.device)
                initial = self.initial_params[name].to(self.device)
                loss += (fisher * (param - initial) ** 2).sum()
        
        return loss
    
    def _update_fisher_matrix(self, num_samples: int = 32):
        if len(self.replay_buffer) < num_samples:
            return
        
        self.base_model.eval()
        
        fisher_matrix = {}
        for name, param in self.base_model.named_parameters():
            fisher_matrix[name] = torch.zeros_like(param.data)
            self.initial_params[name] = param.data.clone()
        
        indices = np.random.choice(len(self.replay_buffer), num_samples, replace=False)
        
        for idx in indices:
            sample = self.replay_buffer[idx]
            features = torch.FloatTensor(sample.features).unsqueeze(0).to(self.device)
            
            self.base_model.zero_grad()
            
            pred = self.base_model(features)
            log_likelihood = -F.mse_loss(pred, torch.FloatTensor([sample.target]).unsqueeze(0).to(self.device))
            log_likelihood.backward()
            
            for name, param in self.base_model.named_parameters():
                if param.grad is not None:
                    fisher_matrix[name] += (param.grad.data ** 2) / num_samples
        
        self.fisher_matrix = fisher_matrix
    
    def get_learning_progress(self) -> Dict:
        if len(self.learning_curve) == 0:
            return {'average_loss': 0.0, 'samples_processed': self.sample_count}
        
        recent_losses = list(self.learning_curve)[-20:]
        return {
            'average_loss': float(np.mean(recent_losses)),
            'recent_loss_trend': 'decreasing' if recent_losses[-1] < recent_losses[0] else 'increasing',
            'samples_processed': self.sample_count,
            'buffer_size': len(self.replay_buffer),
        }


class EventDrivenWeightAdjuster:
    def __init__(self, num_road_segments: int = 6):
        self.num_road_segments = num_road_segments
        self.active_events: Dict[str, SocialMediaEvent] = {}
        self.event_impact_weights = {}
    
    def add_event(self, event: SocialMediaEvent) -> bool:
        if event.event_id in self.active_events:
            return False
        
        self.active_events[event.event_id] = event
        self._update_impact_weights()
        return True
    
    def remove_expired_events(self) -> List[str]:
        expired = []
        for event_id, event in list(self.active_events.items()):
            if not event.is_active():
                expired.append(event_id)
                del self.active_events[event_id]
        
        if expired:
            self._update_impact_weights()
        
        return expired
    
    def _update_impact_weights(self):
        weights = np.ones(self.num_road_segments)
        
        for event in self.active_events.values():
            if not event.is_active():
                continue
            
            event_impact = event.severity * event.confidence
            
            for i in range(self.num_road_segments):
                road_influence = self._compute_road_influence(event, i)
                weights[i] *= (1 + event_impact * road_influence)
        
        self.event_impact_weights = weights
    
    def _compute_road_influence(self, event: SocialMediaEvent, road_idx: int) -> float:
        road_locations = [
            (39.91, 116.40),
            (39.90, 116.43),
            (39.92, 116.45),
            (39.96, 116.42),
            (39.97, 116.32),
            (39.91, 116.35),
        ]
        
        if road_idx >= len(road_locations):
            return 0.0
        
        r_lat, r_lng = road_locations[road_idx]
        e_lat = event.location.get('lat', 39.91)
        e_lng = event.location.get('lng', 116.40)
        
        distance = np.sqrt((r_lat - e_lat) ** 2 + (r_lng - e_lng) ** 2)
        influence = np.exp(-distance * 50)
        
        for road in event.affected_roads:
            if str(road_idx) in road:
                influence = max(influence, 0.9)
        
        return min(1.0, influence)
    
    def get_adjusted_weights(self) -> np.ndarray:
        self.remove_expired_events()
        return self.event_impact_weights if hasattr(self, 'event_impact_weights') else np.ones(self.num_road_segments)
    
    def adjust_predictions(self, base_predictions: np.ndarray) -> np.ndarray:
        weights = self.get_adjusted_weights()
        
        adjusted = base_predictions.copy()
        if len(adjusted.shape) == 1:
            for i in range(min(len(adjusted), len(weights))):
                adjusted[i] = min(1.0, adjusted[i] * weights[i % len(weights)])
        else:
            for i in range(adjusted.shape[0]):
                for j in range(min(adjusted.shape[1], len(weights))):
                    adjusted[i, j] = min(1.0, adjusted[i, j] * weights[j])
        
        return adjusted
    
    def get_active_events(self) -> List[Dict]:
        self.remove_expired_events()
        return [
            {
                'event_id': e.event_id,
                'event_type': e.event_type,
                'severity': e.severity,
                'confidence': e.confidence,
                'description': e.description,
                'expires_in_minutes': max(0, int((e.expiration_time - datetime.now()).total_seconds() / 60)),
            }
            for e in self.active_events.values()
        ]


class OnlineLearningSystem:
    def __init__(
        self,
        base_model: nn.Module,
        num_road_segments: int = 6,
        device: str = "cpu",
    ):
        self.social_processor = SocialMediaProcessor()
        self.incremental_learner = IncrementalLearner(base_model, device=device)
        self.weight_adjuster = EventDrivenWeightAdjuster(num_road_segments)
        
        self.event_log = deque(maxlen=1000)
        self.update_count = 0
    
    def process_social_media_post(self, post_data: Dict) -> Optional[SocialMediaEvent]:
        event = self.social_processor.parse_social_media(post_data)
        if event:
            added = self.weight_adjuster.add_event(event)
            if added:
                self.event_log.append({
                    'timestamp': datetime.now(),
                    'event_id': event.event_id,
                    'action': 'added',
                })
        return event
    
    def process_new_data(
        self,
        features: np.ndarray,
        target: float,
        event_context: Optional[Dict] = None,
    ) -> Dict:
        sample = OnlineSample(
            features=features,
            target=target,
            timestamp=datetime.now(),
            weight=1.0,
            event_context=event_context,
        )
        
        loss = self.incremental_learner.update(sample)
        self.update_count += 1
        
        return {
            'loss': loss,
            'sample_count': self.update_count,
            'event_context': event_context,
        }
    
    def predict_with_adjustment(
        self,
        model_predict_func: Callable,
        features: np.ndarray,
    ) -> Tuple[np.ndarray, Dict]:
        base_prediction = model_predict_func(features)
        adjusted_prediction = self.weight_adjuster.adjust_predictions(base_prediction)
        
        adjustment_info = {
            'weights': self.weight_adjuster.get_adjusted_weights().tolist(),
            'active_events': self.weight_adjuster.get_active_events(),
            'adjustment_factor': float(np.mean(adjusted_prediction) / (np.mean(base_prediction) + 1e-8)),
        }
        
        return adjusted_prediction, adjustment_info
    
    def get_status(self) -> Dict:
        return {
            'incremental_learner': self.incremental_learner.get_learning_progress(),
            'weight_adjuster': {
                'active_events_count': len(self.weight_adjuster.active_events),
                'active_events': self.weight_adjuster.get_active_events(),
            },
            'event_log_count': len(self.event_log),
            'total_updates': self.update_count,
        }


def create_online_learning_system(base_model: nn.Module, **kwargs) -> OnlineLearningSystem:
    return OnlineLearningSystem(base_model=base_model, **kwargs)


if __name__ == "__main__":
    base_model = nn.Sequential(
        nn.Linear(128, 64),
        nn.ReLU(),
        nn.Linear(64, 12),
    )
    
    online_system = create_online_learning_system(base_model, num_road_segments=6)
    
    print("Testing Online Learning System...")
    
    test_post = {
        'id': 'post_001',
        'text': '今晚在工体有演唱会，预计东三环将会严重拥堵！',
        'source': 'weibo',
        'location': {'lat': 39.93, 'lng': 116.45},
        'timestamp': datetime.now().isoformat(),
        'duration': 4.0,
    }
    
    event = online_system.process_social_media_post(test_post)
    if event:
        print(f"\nDetected event: {event.event_type}")
        print(f"Severity: {event.severity}, Confidence: {event.confidence}")
        print(f"Affected roads: {event.affected_roads}")
        print(f"Description: {event.description}")
    
    dummy_features = np.random.randn(128)
    dummy_target = 0.65
    
    for i in range(10):
        result = online_system.process_new_data(dummy_features, dummy_target + np.random.randn() * 0.1)
        if i % 5 == 0:
            print(f"\nUpdate {i+1}: loss = {result['loss']:.4f}")
    
    def mock_predict(x):
        return np.random.rand(12) * 0.5 + 0.3
    
    adjusted, info = online_system.predict_with_adjustment(mock_predict, dummy_features)
    print(f"\nAdjustment factor: {info['adjustment_factor']:.3f}")
    print(f"Active events: {len(info['active_events'])}")
    
    status = online_system.get_status()
    print(f"\nSystem status:")
    print(f"  Samples processed: {status['incremental_learner']['samples_processed']}")
    print(f"  Active events: {status['weight_adjuster']['active_events_count']}")
    
    print("\nOnline Learning System initialized successfully!")
