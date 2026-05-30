import { create } from 'zustand';
import { CongestionData, TrafficLight, PredictionResult, SimulationMetrics, GreenWavePlan, SignalTiming, SocialMediaEvent } from '../types';
import { generateCongestionData, trafficLights, generatePredictions, generateSimulationMetrics, roadSegments, greenWavePlans, signalTimings, socialMediaEvents, generateGreenWaveEffectiveness, generateSocialMediaEvents } from '../data/mockData';

interface TrafficState {
  congestionData: CongestionData[];
  trafficLights: TrafficLight[];
  predictions: Record<string, PredictionResult[]>;
  simulationMetrics: SimulationMetrics | null;
  selectedRoadSegment: string | null;
  selectedTrafficLight: string | null;
  isSimulationRunning: boolean;
  lastUpdate: number;
  
  greenWavePlans: GreenWavePlan[];
  signalTimings: SignalTiming[];
  socialMediaEvents: SocialMediaEvent[];
  selectedGreenWavePlan: GreenWavePlan | null;
  
  updateCongestionData: () => void;
  updateTrafficLights: () => void;
  updatePredictions: (roadSegmentId: string) => void;
  updateSimulationMetrics: () => void;
  setSelectedRoadSegment: (id: string | null) => void;
  setSelectedTrafficLight: (id: string | null) => void;
  toggleSimulation: () => void;
  adjustTrafficLightTiming: (lightId: string, phase: string, delta: number) => void;
  
  activateGreenWavePlan: (planId: string) => void;
  deactivateGreenWavePlan: (planId: string) => void;
  setSelectedGreenWavePlan: (plan: GreenWavePlan | null) => void;
  addSocialMediaEvent: (event: SocialMediaEvent) => void;
}

export const useTrafficStore = create<TrafficState>((set, get) => ({
  congestionData: generateCongestionData(),
  trafficLights: trafficLights,
  predictions: {},
  simulationMetrics: generateSimulationMetrics(),
  selectedRoadSegment: null,
  selectedTrafficLight: null,
  isSimulationRunning: true,
  lastUpdate: Date.now(),
  
  greenWavePlans: greenWavePlans,
  signalTimings: signalTimings,
  socialMediaEvents: socialMediaEvents,
  selectedGreenWavePlan: greenWavePlans[0],

  updateCongestionData: () => {
    set({
      congestionData: generateCongestionData(),
      lastUpdate: Date.now(),
    });
  },

  updateTrafficLights: () => {
    const now = Date.now();
    set((state) => ({
      trafficLights: state.trafficLights.map((light) => {
        if (now >= light.nextChangeTime) {
          const phases: Array<'red' | 'yellow' | 'green'> = ['green', 'yellow', 'red'];
          const currentIdx = phases.indexOf(light.currentPhase);
          const nextPhase = phases[(currentIdx + 1) % 3];
          const duration = nextPhase === 'yellow' ? 3 : (nextPhase === 'green' ? light.timingPlan.eastWest : light.timingPlan.northSouth);
          
          return {
            ...light,
            currentPhase: nextPhase,
            nextChangeTime: now + duration * 1000,
            queueLength: {
              north: Math.max(0, light.queueLength.north + Math.floor((Math.random() - 0.5) * 5)),
              south: Math.max(0, light.queueLength.south + Math.floor((Math.random() - 0.5) * 5)),
              east: Math.max(0, light.queueLength.east + Math.floor((Math.random() - 0.5) * 5)),
              west: Math.max(0, light.queueLength.west + Math.floor((Math.random() - 0.5) * 5)),
            },
          };
        }
        return light;
      }),
    }));
  },

  updatePredictions: (roadSegmentId: string) => {
    set((state) => ({
      predictions: {
        ...state.predictions,
        [roadSegmentId]: generatePredictions(roadSegmentId),
      },
    }));
  },

  updateSimulationMetrics: () => {
    set({
      simulationMetrics: generateSimulationMetrics(),
    });
  },

  setSelectedRoadSegment: (id: string | null) => {
    set({ selectedRoadSegment: id });
    if (id) {
      get().updatePredictions(id);
    }
  },

  setSelectedTrafficLight: (id: string | null) => {
    set({ selectedTrafficLight: id });
  },

  toggleSimulation: () => {
    set((state) => ({ isSimulationRunning: !state.isSimulationRunning }));
  },

  adjustTrafficLightTiming: (lightId: string, phase: string, delta: number) => {
    set((state) => ({
      trafficLights: state.trafficLights.map((light) => {
        if (light.id === lightId) {
          const key = phase === 'northSouth' ? 'northSouth' : 'eastWest';
          return {
            ...light,
            timingPlan: {
              ...light.timingPlan,
              [key]: Math.max(10, Math.min(120, light.timingPlan[key] + delta)),
            },
          };
        }
        return light;
      }),
    }));
  },
  
  activateGreenWavePlan: (planId: string) => {
    set((state) => ({
      greenWavePlans: state.greenWavePlans.map(plan =>
        plan.plan_id === planId ? { ...plan, state: 'active' } : plan
      ),
    }));
  },
  
  deactivateGreenWavePlan: (planId: string) => {
    set((state) => ({
      greenWavePlans: state.greenWavePlans.map(plan =>
        plan.plan_id === planId ? { ...plan, state: 'inactive' } : plan
      ),
    }));
  },
  
  setSelectedGreenWavePlan: (plan: GreenWavePlan | null) => {
    set({ selectedGreenWavePlan: plan });
  },
  
  addSocialMediaEvent: (event: SocialMediaEvent) => {
    set((state) => ({
      socialMediaEvents: [...state.socialMediaEvents, event],
    }));
  },
}));

roadSegments.forEach((segment) => {
  useTrafficStore.getState().updatePredictions(segment.id);
});
