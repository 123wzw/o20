import React from 'react';
import { useTrafficStore } from '../../store/trafficStore';
import { X, Clock, Car, Play, Pause, RefreshCw } from 'lucide-react';

const TrafficLightPanel: React.FC = () => {
  const {
    trafficLights,
    selectedTrafficLight,
    setSelectedTrafficLight,
    isSimulationRunning,
    toggleSimulation,
    adjustTrafficLightTiming,
  } = useTrafficStore();

  const selectedLight = trafficLights.find((l) => l.id === selectedTrafficLight);

  const getPhaseColor = (phase: string) => {
    switch (phase) {
      case 'green':
        return 'bg-accent-green';
      case 'yellow':
        return 'bg-yellow-500';
      case 'red':
        return 'bg-accent-red';
      default:
        return 'bg-gray-500';
    }
  };

  const getPhaseText = (phase: string) => {
    switch (phase) {
      case 'green':
        return '绿灯';
      case 'yellow':
        return '黄灯';
      case 'red':
        return '红灯';
      default:
        return '未知';
    }
  };

  return (
    <div className="h-full flex flex-col bg-bg-secondary/50 backdrop-blur-sm">
      <div className="p-4 border-b border-accent-cyan/20">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-text-primary font-bold text-lg">信号灯控制</h3>
          <button
            onClick={toggleSimulation}
            className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              isSimulationRunning
                ? 'bg-accent-green/20 text-accent-green border border-accent-green/30'
                : 'bg-accent-red/20 text-accent-red border border-accent-red/30'
            }`}
          >
            {isSimulationRunning ? <Play size={14} /> : <Pause size={14} />}
            {isSimulationRunning ? '运行中' : '已暂停'}
          </button>
        </div>
        <div className="text-text-muted text-xs">共 {trafficLights.length} 个路口信号灯</div>
      </div>

      <div className="flex-1 overflow-auto p-3">
        <div className="space-y-2">
          {trafficLights.map((light) => (
            <div
              key={light.id}
              onClick={() => setSelectedTrafficLight(selectedTrafficLight === light.id ? null : light.id)}
              className={`p-3 rounded-lg cursor-pointer transition-all border ${
                selectedTrafficLight === light.id
                  ? 'bg-accent-cyan/20 border-accent-cyan/50'
                  : 'bg-bg-tertiary/30 border-transparent hover:bg-bg-tertiary/50 hover:border-accent-cyan/20'
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-text-primary text-sm font-medium">{light.intersectionName}</span>
                <div className={`w-3 h-3 rounded-full ${getPhaseColor(light.currentPhase)} animate-pulse`} />
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="text-text-muted">{getPhaseText(light.currentPhase)}</span>
                <span className="text-text-secondary font-mono">
                  <Clock size={10} className="inline mr-1" />
                  {Math.max(0, Math.ceil((light.nextChangeTime - Date.now()) / 1000))}s
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {selectedLight && (
        <div className="border-t border-accent-cyan/20 p-4 bg-bg-tertiary/30">
          <div className="flex items-center justify-between mb-4">
            <h4 className="text-text-primary font-semibold">{selectedLight.intersectionName}</h4>
            <button
              onClick={() => setSelectedTrafficLight(null)}
              className="text-text-muted hover:text-text-primary"
            >
              <X size={16} />
            </button>
          </div>

          <div className="space-y-4">
            <div>
              <div className="text-text-muted text-xs mb-2">当前相位</div>
              <div className="flex items-center gap-2">
                <div className={`w-4 h-4 rounded-full ${getPhaseColor(selectedLight.currentPhase)}`} />
                <span className="text-text-primary font-mono">{getPhaseText(selectedLight.currentPhase)}</span>
              </div>
            </div>

            <div>
              <div className="text-text-muted text-xs mb-2">排队长度</div>
              <div className="grid grid-cols-4 gap-2">
                {['north', 'south', 'east', 'west'].map((dir) => (
                  <div key={dir} className="text-center">
                    <div className="text-text-muted text-xs">{dir === 'north' ? '北' : dir === 'south' ? '南' : dir === 'east' ? '东' : '西'}</div>
                    <div className="text-accent-cyan font-mono text-lg font-bold">
                      {selectedLight.queueLength[dir as keyof typeof selectedLight.queueLength]}
                    </div>
                    <div className="text-text-muted text-xs"><Car size={10} className="inline" /></div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <div className="text-text-muted text-xs mb-2">配时方案调整</div>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-text-secondary text-sm">南北方向</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        adjustTrafficLightTiming(selectedLight.id, 'northSouth', -5);
                      }}
                      className="w-6 h-6 rounded bg-bg-tertiary text-text-primary hover:bg-accent-cyan/20 hover:text-accent-cyan transition-all"
                    >
                      -
                    </button>
                    <span className="text-accent-cyan font-mono w-12 text-center">
                      {selectedLight.timingPlan.northSouth}s
                    </span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        adjustTrafficLightTiming(selectedLight.id, 'northSouth', 5);
                      }}
                      className="w-6 h-6 rounded bg-bg-tertiary text-text-primary hover:bg-accent-cyan/20 hover:text-accent-cyan transition-all"
                    >
                      +
                    </button>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-text-secondary text-sm">东西方向</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        adjustTrafficLightTiming(selectedLight.id, 'eastWest', -5);
                      }}
                      className="w-6 h-6 rounded bg-bg-tertiary text-text-primary hover:bg-accent-cyan/20 hover:text-accent-cyan transition-all"
                    >
                      -
                    </button>
                    <span className="text-accent-cyan font-mono w-12 text-center">
                      {selectedLight.timingPlan.eastWest}s
                    </span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        adjustTrafficLightTiming(selectedLight.id, 'eastWest', 5);
                      }}
                      className="w-6 h-6 rounded bg-bg-tertiary text-text-primary hover:bg-accent-cyan/20 hover:text-accent-cyan transition-all"
                    >
                      +
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <button className="w-full py-2 bg-accent-cyan/20 text-accent-cyan rounded-lg border border-accent-cyan/30 hover:bg-accent-cyan/30 transition-all flex items-center justify-center gap-2">
              <RefreshCw size={14} />
              应用 DQN 推荐配时
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default TrafficLightPanel;
