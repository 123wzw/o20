import { CongestionData, TrafficLight, PredictionResult, RoadSegment, SimulationMetrics, GreenWavePlan, SignalTiming, SocialMediaEvent } from '../types';

const BEIJING_CENTER = { lat: 39.9042, lng: 116.4074 };

const generateRandomOffset = (range: number) => (Math.random() - 0.5) * range;

export const roadSegments: RoadSegment[] = [
  {
    id: 'road_001',
    name: '长安街东段',
    coordinates: [
      [116.38, 39.91],
      [116.39, 39.91],
      [116.40, 39.91],
      [116.41, 39.91],
      [116.42, 39.91],
    ],
  },
  {
    id: 'road_002',
    name: '建国门外大街',
    coordinates: [
      [116.42, 39.90],
      [116.43, 39.90],
      [116.44, 39.90],
    ],
  },
  {
    id: 'road_003',
    name: '东三环北路',
    coordinates: [
      [116.45, 39.93],
      [116.45, 39.92],
      [116.45, 39.91],
      [116.45, 39.90],
    ],
  },
  {
    id: 'road_004',
    name: '北三环东路',
    coordinates: [
      [116.40, 39.96],
      [116.42, 39.96],
      [116.44, 39.96],
    ],
  },
  {
    id: 'road_005',
    name: '中关村大街',
    coordinates: [
      [116.32, 39.98],
      [116.32, 39.97],
      [116.32, 39.96],
      [116.32, 39.95],
    ],
  },
  {
    id: 'road_006',
    name: '复兴门外大街',
    coordinates: [
      [116.34, 39.91],
      [116.35, 39.91],
      [116.36, 39.91],
      [116.37, 39.91],
    ],
  },
];

export const generateCongestionData = (): CongestionData[] => {
  const data: CongestionData[] = [];
  const now = Date.now();

  roadSegments.forEach((segment) => {
    segment.coordinates.forEach((coord, idx) => {
      const baseCongestion = 0.3 + Math.sin(now / 300000) * 0.2;
      const randomCongestion = Math.random() * 0.3;
      const congestionIndex = Math.min(1, Math.max(0, baseCongestion + randomCongestion));

      data.push({
        id: `${segment.id}_${idx}`,
        timestamp: now,
        location: {
          lat: coord[1] + generateRandomOffset(0.005),
          lng: coord[0] + generateRandomOffset(0.005),
        },
        speed: (1 - congestionIndex) * 60,
        congestionIndex,
        roadSegmentId: segment.id,
        vehicleCount: Math.floor(congestionIndex * 100),
      });
    });
  });

  return data;
};

export const trafficLights: TrafficLight[] = [
  {
    id: 'light_001',
    location: { lat: 39.91, lng: 116.40 },
    intersectionId: 'int_001',
    intersectionName: '东单路口',
    currentPhase: 'green',
    timingPlan: { northSouth: 30, eastWest: 45, offset: 0 },
    nextChangeTime: Date.now() + 15000,
    queueLength: { north: 12, south: 8, east: 15, west: 10 },
  },
  {
    id: 'light_002',
    location: { lat: 39.91, lng: 116.42 },
    intersectionId: 'int_002',
    intersectionName: '建国门桥',
    currentPhase: 'red',
    timingPlan: { northSouth: 35, eastWest: 40, offset: 5 },
    nextChangeTime: Date.now() + 8000,
    queueLength: { north: 20, south: 15, east: 5, west: 8 },
  },
  {
    id: 'light_003',
    location: { lat: 39.95, lng: 116.45 },
    intersectionId: 'int_003',
    intersectionName: '三元桥',
    currentPhase: 'yellow',
    timingPlan: { northSouth: 25, eastWest: 50, offset: 10 },
    nextChangeTime: Date.now() + 3000,
    queueLength: { north: 25, south: 22, east: 18, west: 20 },
  },
  {
    id: 'light_004',
    location: { lat: 39.96, lng: 116.42 },
    intersectionId: 'int_004',
    intersectionName: '安贞桥',
    currentPhase: 'green',
    timingPlan: { northSouth: 40, eastWest: 35, offset: 0 },
    nextChangeTime: Date.now() + 22000,
    queueLength: { north: 8, south: 6, east: 12, west: 9 },
  },
  {
    id: 'light_005',
    location: { lat: 39.97, lng: 116.32 },
    intersectionId: 'int_005',
    intersectionName: '中关村',
    currentPhase: 'red',
    timingPlan: { northSouth: 45, eastWest: 30, offset: 15 },
    nextChangeTime: Date.now() + 12000,
    queueLength: { north: 30, south: 28, east: 15, west: 18 },
  },
  {
    id: 'light_006',
    location: { lat: 39.91, lng: 116.36 },
    intersectionId: 'int_006',
    intersectionName: '复兴门',
    currentPhase: 'green',
    timingPlan: { northSouth: 30, eastWest: 45, offset: 0 },
    nextChangeTime: Date.now() + 18000,
    queueLength: { north: 15, south: 12, east: 22, west: 25 },
  },
];

export const generatePredictions = (roadSegmentId: string): PredictionResult[] => {
  const predictions: PredictionResult[] = [];
  const now = Date.now();
  const baseValue = 0.4 + Math.random() * 0.2;

  for (let i = 0; i < 12; i++) {
    const timeVariation = Math.sin(i / 3) * 0.15;
    const randomNoise = (Math.random() - 0.5) * 0.1;
    
    predictions.push({
      timestamp: now + i * 5 * 60 * 1000,
      roadSegmentId,
      predictedIndex: Math.min(1, Math.max(0, baseValue + timeVariation + randomNoise)),
      confidence: 0.75 + Math.random() * 0.2,
    });
  }

  return predictions;
};

export const generateSimulationMetrics = (): SimulationMetrics => {
  const now = Date.now();
  const timeOfDayFactor = Math.sin((now % 86400000) / 43200000 * Math.PI) * 0.3;

  return {
    timestamp: now,
    averageSpeed: 35 + Math.random() * 15 - timeOfDayFactor * 20,
    totalVehicles: 8000 + Math.floor(Math.random() * 4000),
    congestionLevel: 0.3 + Math.random() * 0.3 + timeOfDayFactor,
    waitingTime: 60 + Math.random() * 120,
    throughput: 1200 + Math.floor(Math.random() * 500),
  };
};

export const kafkaTopics = [
  { name: 'floating-car-data', messagesPerSecond: 1250, totalMessages: 1250000, lag: 0 },
  { name: 'sensor-data', messagesPerSecond: 480, totalMessages: 480000, lag: 2 },
  { name: 'camera-data', messagesPerSecond: 120, totalMessages: 120000, lag: 0 },
  { name: 'traffic-light-events', messagesPerSecond: 15, totalMessages: 15000, lag: 0 },
];

export const getCongestionColor = (index: number): [number, number, number, number] => {
  if (index < 0.3) return [16, 185, 129, 180];
  if (index < 0.5) return [234, 179, 8, 180];
  if (index < 0.7) return [249, 115, 22, 200];
  return [239, 68, 68, 220];
};

export const greenWavePlans: GreenWavePlan[] = [
  {
    plan_id: 'gw_00001',
    name: '长安街东西绿波带',
    direction: 'east_west',
    intersections: ['int_001', 'int_002', 'int_003', 'int_004'],
    target_speed: 45,
    cycle_length: 70,
    green_bandwidth: 0.65,
    priority: 1,
    state: 'active',
  },
  {
    plan_id: 'gw_00002',
    name: '东三环南北绿波带',
    direction: 'north_south',
    intersections: ['int_003', 'int_004', 'int_005'],
    target_speed: 50,
    cycle_length: 65,
    green_bandwidth: 0.58,
    priority: 2,
    state: 'inactive',
  },
];

export const signalTimings: SignalTiming[] = [
  { intersection_id: 'int_001', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 0, phase: 0 },
  { intersection_id: 'int_002', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 18, phase: 0 },
  { intersection_id: 'int_003', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 35, phase: 0 },
  { intersection_id: 'int_004', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 52, phase: 0 },
  { intersection_id: 'int_005', north_south_green: 35, east_west_green: 30, yellow_time: 3, offset: 0, phase: 0 },
  { intersection_id: 'int_006', north_south_green: 35, east_west_green: 30, yellow_time: 3, offset: 0, phase: 0 },
];

export const socialMediaEvents: SocialMediaEvent[] = [
  {
    event_id: 'evt_001',
    event_type: 'concert',
    severity: 0.7,
    confidence: 0.85,
    affected_roads: ['东三环', '工体北路'],
    description: '今晚在工体有演唱会，预计东三环将会严重拥堵！',
    expires_in_minutes: 180,
  },
];

export const intersectionNames: Record<string, string> = {
  'int_001': '复兴门',
  'int_002': '西单',
  'int_003': '东单',
  'int_004': '建国门',
  'int_005': '国贸',
  'int_006': '大望路',
};

export const generateSocialMediaEvents = (): SocialMediaEvent[] => {
  const eventTypes = ['concert', 'sports', 'accident', 'construction', 'parade'];
  const events: SocialMediaEvent[] = [];
  
  if (Math.random() < 0.3) {
    const type = eventTypes[Math.floor(Math.random() * eventTypes.length)];
    const roads = roadSegments.slice(0, 3).map(r => r.name);
    events.push({
      event_id: `evt_${Math.floor(Math.random() * 10000)}`,
      event_type: type,
      severity: 0.4 + Math.random() * 0.6,
      confidence: 0.5 + Math.random() * 0.5,
      affected_roads: roads,
      description: `检测到${type}事件，可能影响周边交通`,
      expires_in_minutes: 30 + Math.floor(Math.random() * 120),
    });
  }
  
  return events;
};

export const generateGreenWaveEffectiveness = () => ({
  success: true,
  plan_id: 'gw_00001',
  green_bandwidth_efficiency: 0.6 + Math.random() * 0.2,
  expected_stop_rate: 0.1 + Math.random() * 0.2,
  average_speed_improvement: 10 + Math.random() * 10,
  estimated_travel_time_reduction: 15 + Math.random() * 10,
  cooperation_strength: 0.6 + Math.random() * 0.3,
});
