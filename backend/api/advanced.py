from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import numpy as np
import torch
import torch.nn as nn
import sys
import os
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.gcn_transformer import create_gcn_transformer_predictor
from models.meta_learning import create_meta_learning_predictor
from models.marl import create_marl_traffic_control
from models.anomaly_detection import create_anomaly_detector, create_distribution_monitor
from models.online_learning import create_online_learning_system
from models.green_wave import create_green_wave_system

router = APIRouter(prefix="/api/advanced", tags=["advanced"])

gcn_predictor = create_gcn_transformer_predictor(num_nodes=16, device="cpu")
meta_predictor = create_meta_learning_predictor(device="cpu")
marl_controller = create_marl_traffic_control(n_intersections=6, device="cpu")
anomaly_detector = create_anomaly_detector(num_nodes=16, device="cpu")
distribution_monitor = create_distribution_monitor()

base_adapter_model = nn.Sequential(
    nn.Linear(128, 64),
    nn.ReLU(),
    nn.Linear(64, 12),
)
online_learner = create_online_learning_system(base_adapter_model, num_road_segments=6, device="cpu")

green_wave_system = create_green_wave_system(num_intersections=6)


class PredictionRequest(BaseModel):
    historical_data: List[List[List[float]]]
    scenario_type: Optional[str] = "normal"
    use_meta_learning: Optional[bool] = False


class PredictionResponse(BaseModel):
    predictions: List[float]
    uncertainty: List[float]
    model_used: str
    scenario: str


class MARLRequest(BaseModel):
    env_state: Dict
    training: Optional[bool] = False


class MARLResponse(BaseModel):
    recommendations: List[Dict]
    global_reward: float
    action_summary: Dict


class AnomalyDetectionRequest(BaseModel):
    traffic_data: List[List[List[float]]]
    weather_condition: Optional[int] = 0
    external_context: Optional[Dict] = None


class AnomalyDetectionResponse(BaseModel):
    event_type: str
    event_name: str
    confidence: float
    severity: str
    anomaly_score: float
    weather_condition: str
    metrics: Dict


class DistributionShiftRequest(BaseModel):
    new_data: List[List[float]]
    set_reference: Optional[bool] = False


class DistributionShiftResponse(BaseModel):
    distribution_shift: bool
    kl_divergence: float
    confidence: float
    features_drift: List[Dict]


@router.post("/predict/gcn-transformer", response_model=PredictionResponse)
async def predict_with_gcn_transformer(request: PredictionRequest):
    try:
        data = np.array(request.historical_data)
        
        predictions, uncertainty = gcn_predictor.predict_numpy(data)
        
        return PredictionResponse(
            predictions=predictions.tolist(),
            uncertainty=uncertainty.tolist(),
            model_used="GCN-Transformer",
            scenario=request.scenario_type,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/meta-learning", response_model=PredictionResponse)
async def predict_with_meta_learning(request: PredictionRequest):
    try:
        import torch
        data = torch.tensor(request.historical_data, dtype=torch.float32)
        
        if len(data.shape) == 3:
            data = data.unsqueeze(0)
        
        predictions, uncertainty = meta_predictor.predict_with_uncertainty(data)
        
        return PredictionResponse(
            predictions=predictions[0].tolist(),
            uncertainty=uncertainty[0].tolist(),
            model_used="Meta-Learning (MAML)",
            scenario=request.scenario_type,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/marl/recommend", response_model=MARLResponse)
async def get_marl_recommendations(request: MARLRequest):
    try:
        recommendations = marl_controller.get_policy_recommendations(request.env_state)
        
        _, reward = marl_controller.step(request.env_state, training=request.training)
        
        action_counts = {}
        for rec in recommendations:
            action = rec['action_name']
            action_counts[action] = action_counts.get(action, 0) + 1
        
        return MARLResponse(
            recommendations=recommendations,
            global_reward=reward,
            action_summary=action_counts,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/marl/train")
async def train_marl(batch_size: int = 32):
    try:
        loss = marl_controller.train(batch_size)
        return {
            "loss": loss,
            "epsilon": marl_controller.agent.epsilon,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/anomaly/detect", response_model=AnomalyDetectionResponse)
async def detect_anomaly(request: AnomalyDetectionRequest):
    try:
        data = np.array(request.traffic_data)
        
        result = anomaly_detector.detect_event(
            data,
            weather_condition=request.weather_condition,
            external_context=request.external_context,
        )
        
        return AnomalyDetectionResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomaly/events")
async def get_recent_events(limit: int = 10):
    try:
        events = anomaly_detector.get_recent_events(limit=limit)
        return {"events": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/anomaly/summary")
async def get_anomaly_summary():
    try:
        summary = anomaly_detector.get_anomaly_summary()
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/distribution/check-shift", response_model=DistributionShiftResponse)
async def check_distribution_shift(request: DistributionShiftRequest):
    try:
        data = np.array(request.new_data)
        
        if request.set_reference:
            distribution_monitor.set_reference_distribution(data)
        
        result = distribution_monitor.update(data)
        
        return DistributionShiftResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class SocialMediaPostRequest(BaseModel):
    id: Optional[str] = None
    text: str
    source: Optional[str] = "social_media"
    location: Optional[Dict[str, float]] = None
    timestamp: Optional[str] = None
    duration: Optional[float] = 2.0


class SocialMediaEventResponse(BaseModel):
    event_id: str
    event_type: str
    severity: float
    confidence: float
    affected_roads: List[str]
    description: str
    expires_in_minutes: int


class OnlineLearningUpdateRequest(BaseModel):
    features: List[float]
    target: float
    event_context: Optional[Dict] = None


class OnlineLearningStatusResponse(BaseModel):
    incremental_learner: Dict
    weight_adjuster: Dict
    event_log_count: int
    total_updates: int


class GreenWavePlanRequest(BaseModel):
    name: str
    direction: str
    intersection_ids: List[str]
    target_speed: Optional[float] = 50.0
    priority: Optional[int] = 1


class GreenWaveActivateRequest(BaseModel):
    plan_id: str
    traffic_data: Dict


class GreenWaveCoordinationRequest(BaseModel):
    plan_id: str
    current_traffic: Dict


@router.post("/online-learning/social-media", response_model=SocialMediaEventResponse)
async def process_social_media_post(request: SocialMediaPostRequest):
    try:
        post_data = {
            'id': request.id,
            'text': request.text,
            'source': request.source,
            'location': request.location or {'lat': 39.91, 'lng': 116.40},
            'timestamp': request.timestamp or datetime.now().isoformat(),
            'duration': request.duration,
        }
        
        event = online_learner.process_social_media_post(post_data)
        
        if event is None:
            raise HTTPException(status_code=400, detail="No event detected in the post")
        
        expires_in = max(0, int((event.expiration_time - datetime.now()).total_seconds() / 60))
        
        return SocialMediaEventResponse(
            event_id=event.event_id,
            event_type=event.event_type,
            severity=event.severity,
            confidence=event.confidence,
            affected_roads=event.affected_roads,
            description=event.description,
            expires_in_minutes=expires_in,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/online-learning/update")
async def process_online_update(request: OnlineLearningUpdateRequest):
    try:
        features = np.array(request.features)
        result = online_learner.process_new_data(features, request.target, request.event_context)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/online-learning/predict")
async def predict_with_online_adjustment(request: PredictionRequest):
    try:
        data = np.array(request.historical_data)
        
        def predict_func(x):
            import torch
            data_tensor = torch.tensor(x, dtype=torch.float32)
            if len(data_tensor.shape) == 3:
                data_tensor = data_tensor.unsqueeze(0)
            return gcn_predictor.predict_numpy(x)[0]
        
        adjusted_prediction, adjustment_info = online_learner.predict_with_adjustment(
            predict_func, data
        )
        
        return {
            "predictions": adjusted_prediction.tolist() if hasattr(adjusted_prediction, 'tolist') else list(adjusted_prediction),
            "adjustment_info": adjustment_info,
            "model_used": "Online-Adjusted GCN-Transformer",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/online-learning/status", response_model=OnlineLearningStatusResponse)
async def get_online_learning_status():
    try:
        status = online_learner.get_status()
        return OnlineLearningStatusResponse(**status)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/online-learning/events")
async def get_active_events():
    try:
        events = online_learner.weight_adjuster.get_active_events()
        return {"active_events": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/green-wave/create-plan")
async def create_green_wave_plan(request: GreenWavePlanRequest):
    try:
        plan = green_wave_system.create_green_wave_plan(
            name=request.name,
            direction=request.direction,
            intersection_ids=request.intersection_ids,
            target_speed=request.target_speed,
            priority=request.priority,
        )
        
        return {
            "plan_id": plan.plan_id,
            "name": plan.name,
            "direction": plan.direction.value,
            "intersections": [i.intersection_id for i in plan.intersections],
            "target_speed": plan.target_speed,
            "cycle_length": plan.cycle_length,
            "green_bandwidth": plan.green_bandwidth,
            "priority": plan.priority,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/green-wave/activate")
async def activate_green_wave(request: GreenWaveActivateRequest):
    try:
        target_plan = None
        
        for p in green_wave_system.created_plans.values():
            if p.plan_id == request.plan_id:
                target_plan = p
                break
        
        if target_plan is None:
            created_plans = green_wave_system.get_created_plans()
            raise HTTPException(status_code=404, detail=f"Plan not found. Available plans: {created_plans}")
        
        result = green_wave_system.activate_green_wave(target_plan, request.traffic_data)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/green-wave/deactivate/{plan_id}")
async def deactivate_green_wave(plan_id: str):
    try:
        result = green_wave_system.deactivate_green_wave(plan_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/green-wave/coordinate")
async def update_platoon_coordination(request: GreenWaveCoordinationRequest):
    try:
        result = green_wave_system.update_platoon_coordination(
            request.current_traffic,
            request.plan_id,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/green-wave/plans")
async def get_green_wave_plans():
    try:
        plans = green_wave_system.get_active_plans()
        return {"active_plans": plans}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/green-wave/timings")
async def get_green_wave_timings():
    try:
        timings = green_wave_system.get_current_timings()
        return {"timings": timings}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/green-wave/effectiveness/{plan_id}")
async def get_green_wave_effectiveness(plan_id: str):
    try:
        metrics = green_wave_system.get_effectiveness_metrics(plan_id)
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models/status")
async def get_models_status():
    return {
        "gcn_transformer": {
            "status": "ready",
            "num_nodes": gcn_predictor.model.num_nodes,
            "prediction_horizon": gcn_predictor.model.pred_len,
        },
        "meta_learning": {
            "status": "ready",
            "current_scenario": meta_predictor.current_scenario,
        },
        "marl": {
            "status": "ready",
            "n_intersections": marl_controller.n_intersections,
            "replay_buffer_size": len(marl_controller.agent.replay_buffer),
            "epsilon": marl_controller.agent.epsilon,
        },
        "anomaly_detection": {
            "status": "ready",
            "event_history_count": len(anomaly_detector.event_history),
        },
        "online_learning": {
            "status": "ready",
            "total_updates": online_learner.update_count,
            "active_events": len(online_learner.weight_adjuster.active_events),
        },
        "green_wave": {
            "status": "ready",
            "active_plans": len(green_wave_system.active_plans),
            "num_intersections": green_wave_system.num_intersections,
        },
    }


@router.get("/health")
async def health_check():
    return {"status": "healthy", "message": "All advanced models are operational"}
