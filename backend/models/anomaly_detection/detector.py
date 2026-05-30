import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import List, Tuple, Dict, Optional
from collections import deque
import math


class AnomalyScorer:
    def __init__(
        self,
        window_size: int = 30,
        threshold: float = 2.5,
    ):
        self.window_size = window_size
        self.threshold = threshold
        self.history = deque(maxlen=window_size * 2)
    
    def update(self, value: float) -> Tuple[float, bool]:
        self.history.append(value)
        
        if len(self.history) < self.window_size:
            return 0.0, False
        
        recent_values = list(self.history)[-self.window_size:]
        mean = np.mean(recent_values)
        std = np.std(recent_values) + 1e-8
        
        z_score = abs(value - mean) / std
        is_anomaly = z_score > self.threshold
        
        return z_score, is_anomaly


class Autoencoder(nn.Module):
    def __init__(self, input_dim: int = 8, latent_dim: int = 16, hidden_dim: int = 64):
        super().__init__()
        
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, latent_dim),
        )
        
        self.decoder = nn.Sequential(
            nn.Linear(latent_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, input_dim),
        )
    
    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        z = self.encoder(x)
        x_recon = self.decoder(z)
        return x_recon, z
    
    def reconstruction_error(self, x: torch.Tensor) -> torch.Tensor:
        x_recon, _ = self.forward(x)
        return F.mse_loss(x_recon, x, reduction='none').mean(dim=-1)


class TrafficAnomalyDetector:
    def __init__(
        self,
        num_nodes: int = 16,
        feature_dim: int = 8,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.num_nodes = num_nodes
        self.feature_dim = feature_dim
        
        self.autoencoder = Autoencoder(input_dim=feature_dim).to(self.device)
        self.autoencoder.eval()
        
        self.scorers = {
            'flow': AnomalyScorer(window_size=30, threshold=2.5),
            'speed': AnomalyScorer(window_size=30, threshold=2.5),
            'density': AnomalyScorer(window_size=30, threshold=3.0),
        }
        
        self.event_history = []
        self.max_history = 100
        
        self.weather_conditions = {
            0: '晴朗',
            1: '多云',
            2: '小雨',
            3: '大雨',
            4: '暴雨/雪',
        }
        
        self.event_types = {
            'normal': '正常',
            'congestion_spike': '拥堵激增',
            'speed_drop': '车速骤降',
            'flow_anomaly': '流量异常',
            'accident_suspected': '疑似事故',
            'weather_impact': '天气影响',
            'special_event': '特殊事件',
        }
    
    @torch.no_grad()
    def compute_reconstruction_error(self, traffic_data: np.ndarray) -> np.ndarray:
        x = torch.FloatTensor(traffic_data).to(self.device)
        
        if len(x.shape) == 4:
            batch_size, seq_len, num_nodes, features = x.shape
            x = x.view(batch_size * seq_len * num_nodes, features)
        
        errors = self.autoencoder.reconstruction_error(x)
        
        if len(traffic_data.shape) == 4:
            errors = errors.view(batch_size, seq_len, num_nodes)
        
        return errors.cpu().numpy()
    
    def detect_statistical_anomalies(
        self,
        traffic_metrics: Dict[str, float],
    ) -> Dict[str, Tuple[float, bool]]:
        results = {}
        
        for metric_name, value in traffic_metrics.items():
            if metric_name in self.scorers:
                score, is_anomaly = self.scorers[metric_name].update(value)
                results[metric_name] = (score, is_anomaly)
        
        return results
    
    def analyze_traffic_pattern(
        self,
        current_data: np.ndarray,
        historical_baseline: Optional[np.ndarray] = None,
    ) -> Dict:
        if historical_baseline is None:
            historical_baseline = np.array([0.5, 30.0, 50.0, 0.3, 25.0, 0.0, 0.5, 0.5])
        
        current_mean = current_data.mean(axis=(0, 1)) if len(current_data.shape) > 2 else current_data.mean(axis=0)
        
        deviations = abs(current_mean - historical_baseline) / (historical_baseline + 1e-8)
        
        recon_errors = self.compute_reconstruction_error(current_data)
        
        return {
            'deviations': deviations,
            'reconstruction_errors': recon_errors,
            'mean_recon_error': float(recon_errors.mean()),
            'max_deviation': float(deviations.max()),
        }
    
    def detect_event(
        self,
        traffic_data: np.ndarray,
        weather_condition: int = 0,
        external_context: Optional[Dict] = None,
    ) -> Dict:
        pattern_analysis = self.analyze_traffic_pattern(traffic_data)
        
        mean_congestion = traffic_data[..., 0].mean() if len(traffic_data.shape) > 2 else traffic_data[:, 0].mean()
        mean_speed = traffic_data[..., 1].mean() if len(traffic_data.shape) > 2 else traffic_data[:, 1].mean()
        flow_rate = traffic_data[..., 2].mean() if len(traffic_data.shape) > 2 else traffic_data[:, 2].mean()
        
        event_type = 'normal'
        confidence = 0.0
        severity = 'low'
        
        anomaly_score = pattern_analysis['mean_recon_error'] + pattern_analysis['max_deviation'] * 0.5
        
        if weather_condition >= 3:
            event_type = 'weather_impact'
            confidence = 0.7 + (weather_condition - 3) * 0.1
            severity = 'high' if weather_condition >= 4 else 'medium'
        
        elif mean_congestion > 0.8 and mean_speed < 15:
            if anomaly_score > 1.5:
                event_type = 'accident_suspected'
                confidence = min(0.9, 0.6 + anomaly_score * 0.2)
                severity = 'high'
            else:
                event_type = 'congestion_spike'
                confidence = 0.75
                severity = 'medium'
        
        elif mean_speed < 20 and flow_rate > 60:
            event_type = 'speed_drop'
            confidence = 0.7
            severity = 'medium'
        
        elif flow_rate > 80 or flow_rate < 10:
            event_type = 'flow_anomaly'
            confidence = 0.65
            severity = 'low'
        
        elif external_context and 'special_event' in external_context:
            event_type = 'special_event'
            confidence = 0.85
            severity = external_context.get('severity', 'medium')
        
        if event_type != 'normal':
            event_info = {
                'event_type': event_type,
                'event_name': self.event_types[event_type],
                'confidence': float(confidence),
                'severity': severity,
                'anomaly_score': float(anomaly_score),
                'weather_condition': self.weather_conditions.get(weather_condition, '未知'),
                'metrics': {
                    'mean_congestion': float(mean_congestion),
                    'mean_speed': float(mean_speed),
                    'flow_rate': float(flow_rate),
                },
                'timestamp': None,
            }
            
            self.event_history.append(event_info)
            if len(self.event_history) > self.max_history:
                self.event_history.pop(0)
        else:
            event_info = {
                'event_type': 'normal',
                'event_name': '正常',
                'confidence': 0.95,
                'severity': 'none',
                'anomaly_score': float(anomaly_score),
                'weather_condition': self.weather_conditions.get(weather_condition, '未知'),
                'metrics': {
                    'mean_congestion': float(mean_congestion),
                    'mean_speed': float(mean_speed),
                    'flow_rate': float(flow_rate),
                },
            }
        
        return event_info
    
    def get_recent_events(self, limit: int = 10) -> List[Dict]:
        return list(self.event_history[-limit:])
    
    def get_anomaly_summary(self) -> Dict:
        if not self.event_history:
            return {
                'total_events': 0,
                'events_by_type': {},
                'high_severity_count': 0,
                'recent_trend': 'stable',
            }
        
        events_by_type = {}
        high_severity = 0
        
        for event in self.event_history:
            et = event['event_type']
            events_by_type[et] = events_by_type.get(et, 0) + 1
            if event['severity'] == 'high':
                high_severity += 1
        
        recent_events = self.event_history[-10:]
        normal_count = sum(1 for e in recent_events if e['event_type'] == 'normal')
        
        if normal_count >= 8:
            trend = 'stable'
        elif normal_count >= 5:
            trend = 'fluctuating'
        else:
            trend = 'unstable'
        
        return {
            'total_events': len(self.event_history),
            'events_by_type': events_by_type,
            'high_severity_count': high_severity,
            'recent_trend': trend,
        }


class DistributionMonitor:
    def __init__(self, num_features: int = 8, window_size: int = 100):
        self.num_features = num_features
        self.window_size = window_size
        self.reference_mean = None
        self.reference_std = None
        self.current_window = deque(maxlen=window_size)
        
        self.kl_divergence_history = deque(maxlen=50)
        self.shift_threshold = 0.3
    
    def set_reference_distribution(self, data: np.ndarray):
        self.reference_mean = data.mean(axis=0)
        self.reference_std = data.std(axis=0) + 1e-8
    
    def update(self, new_data: np.ndarray) -> Dict:
        self.current_window.append(new_data)
        
        if len(self.current_window) < self.window_size // 2:
            return {
                'distribution_shift': False,
                'kl_divergence': 0.0,
                'shift_magnitude': 0.0,
                'confidence': 0.0,
            }
        
        current_data = np.array(list(self.current_window))
        current_mean = current_data.mean(axis=0)
        current_std = current_data.std(axis=0) + 1e-8
        
        if self.reference_mean is None:
            self.reference_mean = current_mean
            self.reference_std = current_std
            return {
                'distribution_shift': False,
                'kl_divergence': 0.0,
                'shift_magnitude': 0.0,
                'confidence': 0.0,
            }
        
        kl_div = self._compute_kl_divergence(
            self.reference_mean, self.reference_std,
            current_mean, current_std,
        )
        
        self.kl_divergence_history.append(kl_div)
        
        is_shift = kl_div > self.shift_threshold
        confidence = min(1.0, kl_div / (self.shift_threshold * 2))
        
        return {
            'distribution_shift': is_shift,
            'kl_divergence': float(kl_div),
            'shift_magnitude': float(kl_div),
            'confidence': float(confidence) if is_shift else 0.0,
            'features_drift': self._detect_feature_drift(current_mean, current_std),
        }
    
    def _compute_kl_divergence(
        self,
        mean1: np.ndarray,
        std1: np.ndarray,
        mean2: np.ndarray,
        std2: np.ndarray,
    ) -> float:
        var1 = std1 ** 2
        var2 = std2 ** 2
        
        kl = np.log(std2 / std1) + (var1 + (mean1 - mean2) ** 2) / (2 * var2) - 0.5
        return float(kl.mean())
    
    def _detect_feature_drift(
        self,
        current_mean: np.ndarray,
        current_std: np.ndarray,
    ) -> List[Dict]:
        feature_names = ['congestion', 'speed', 'flow', 'occupancy', 'queue', 'weather', 'time', 'holiday']
        drifts = []
        
        for i, name in enumerate(feature_names[:self.num_features]):
            z_score = abs(current_mean[i] - self.reference_mean[i]) / (self.reference_std[i] + 1e-8)
            if z_score > 2.0:
                drifts.append({
                    'feature': name,
                    'z_score': float(z_score),
                    'direction': 'increase' if current_mean[i] > self.reference_mean[i] else 'decrease',
                })
        
        return drifts


def create_anomaly_detector(**kwargs) -> TrafficAnomalyDetector:
    return TrafficAnomalyDetector(**kwargs)


def create_distribution_monitor(**kwargs) -> DistributionMonitor:
    return DistributionMonitor(**kwargs)


if __name__ == "__main__":
    detector = create_anomaly_detector(num_nodes=16)
    
    print("Testing anomaly detection system...")
    
    normal_data = np.random.rand(12, 16, 8) * 0.4 + 0.3
    normal_result = detector.detect_event(normal_data)
    print(f"\nNormal traffic - Event: {normal_result['event_name']}, Confidence: {normal_result['confidence']:.2f}")
    
    accident_data = np.random.rand(12, 16, 8) * 0.2 + 0.7
    accident_data[..., 1] *= 0.3
    accident_result = detector.detect_event(accident_data)
    print(f"Accident scenario - Event: {accident_result['event_name']}, Confidence: {accident_result['confidence']:.2f}")
    
    rainy_result = detector.detect_event(normal_data, weather_condition=3)
    print(f"Weather impact - Event: {rainy_result['event_name']}, Confidence: {rainy_result['confidence']:.2f}")
    
    summary = detector.get_anomaly_summary()
    print(f"\nAnomaly summary: {summary}")
    
    monitor = create_distribution_monitor()
    monitor.set_reference_distribution(normal_data.reshape(-1, 8))
    
    shift_result = monitor.update(accident_data.reshape(-1, 8))
    print(f"\nDistribution shift detected: {shift_result['distribution_shift']}")
    print(f"KL divergence: {shift_result['kl_divergence']:.4f}")
    
    print("\nAnomaly detection system initialized successfully!")
