export interface CongestionData {
  id: string;
  timestamp: number;
  location: {
    lat: number;
    lng: number;
  };
  speed: number;
  congestionIndex: number;
  roadSegmentId: string;
  vehicleCount: number;
}

export interface PredictionResult {
  timestamp: number;
  roadSegmentId: string;
  predictedIndex: number;
  confidence: number;
}

export interface TrafficLight {
  id: string;
  location: { lat: number; lng: number };
  intersectionId: string;
  intersectionName: string;
  currentPhase: 'red' | 'yellow' | 'green';
  timingPlan: {
    northSouth: number;
    eastWest: number;
    offset: number;
  };
  nextChangeTime: number;
  queueLength: {
    north: number;
    south: number;
    east: number;
    west: number;
  };
}

export interface DQNPolicy {
  intersectionId: string;
  action: number;
  expectedReward: number;
  timingAdjustment: {
    phase: string;
    durationDelta: number;
  };
}

export interface RoadSegment {
  id: string;
  name: string;
  coordinates: [number, number][];
}

export interface SimulationMetrics {
  timestamp: number;
  averageSpeed: number;
  totalVehicles: number;
  congestionLevel: number;
  waitingTime: number;
  throughput: number;
}

export interface KafkaStatus {
  topic: string;
  messagesPerSecond: number;
  totalMessages: number;
  lag: number;
}

export interface SocialMediaEvent {
  event_id: string;
  event_type: string;
  severity: number;
  confidence: number;
  affected_roads: string[];
  description: string;
  expires_in_minutes: number;
}

export interface GreenWavePlan {
  plan_id: string;
  name: string;
  direction: 'east_west' | 'north_south';
  intersections: string[];
  target_speed: number;
  cycle_length: number;
  green_bandwidth: number;
  priority: number;
  state: 'inactive' | 'activating' | 'active' | 'deactivating';
}

export interface SignalTiming {
  intersection_id: string;
  north_south_green: number;
  east_west_green: number;
  yellow_time: number;
  offset: number;
  phase: number;
}

export interface GreenWaveEffectiveness {
  success: boolean;
  plan_id: string;
  green_bandwidth_efficiency: number;
  expected_stop_rate: number;
  average_speed_improvement: number;
  estimated_travel_time_reduction: number;
  cooperation_strength: number;
}

export interface OnlineLearningStatus {
  incremental_learner: {
    average_loss: number;
    recent_loss_trend: string;
    samples_processed: number;
    buffer_size: number;
  };
  weight_adjuster: {
    active_events_count: number;
    active_events: SocialMediaEvent[];
  };
  event_log_count: number;
  total_updates: number;
}
