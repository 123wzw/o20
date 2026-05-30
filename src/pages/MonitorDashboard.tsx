import React, { useEffect, useState } from 'react';
import { useTrafficStore } from '../store/trafficStore';
import TrafficHeatmap from '../components/Heatmap/TrafficHeatmap';
import TrafficLightPanel from '../components/TrafficLight/TrafficLightPanel';
import PredictionChart from '../components/PredictionChart/PredictionChart';
import StatsDashboard from '../components/Dashboard/StatsCard';
import KafkaStatus from '../components/Dashboard/KafkaStatus';
import GreenWavePanel from '../components/GreenWave/GreenWavePanel';
import { Map, Brain, Cpu, Activity, Settings, GitBranch, Sparkles } from 'lucide-react';

const MonitorDashboard: React.FC = () => {
  const [rightPanelTab, setRightPanelTab] = useState<'prediction' | 'greenwave'>('greenwave');
  const {
    updateCongestionData,
    updateTrafficLights,
    updateSimulationMetrics,
    isSimulationRunning,
    selectedTrafficLight,
    setSelectedTrafficLight,
    selectedRoadSegment,
    setSelectedRoadSegment,
  } = useTrafficStore();

  useEffect(() => {
    if (!isSimulationRunning) return;

    const congestionInterval = setInterval(() => {
      updateCongestionData();
    }, 1000);

    const lightsInterval = setInterval(() => {
      updateTrafficLights();
    }, 500);

    const metricsInterval = setInterval(() => {
      updateSimulationMetrics();
    }, 2000);

    return () => {
      clearInterval(congestionInterval);
      clearInterval(lightsInterval);
      clearInterval(metricsInterval);
    };
  }, [isSimulationRunning, updateCongestionData, updateTrafficLights, updateSimulationMetrics]);

  return (
    <div className="h-screen w-screen bg-bg-primary flex flex-col overflow-hidden">
      <header className="h-14 bg-bg-secondary/80 backdrop-blur-md border-b border-accent-cyan/20 flex items-center justify-between px-6 flex-shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-accent-cyan to-accent-green flex items-center justify-center">
            <Map className="text-white" size={18} />
          </div>
          <div>
            <h1 className="text-text-primary font-bold text-lg">智能交通调控平台</h1>
            <p className="text-text-muted text-xs">Traffic Congestion Prediction & Control System</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 bg-bg-tertiary/50 rounded-lg">
            <Brain size={14} className="text-accent-cyan" />
            <span className="text-text-secondary text-xs">GCN-Transformer</span>
            <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 bg-bg-tertiary/50 rounded-lg">
            <Sparkles size={14} className="text-purple-400" />
            <span className="text-text-secondary text-xs">元学习 MAML</span>
            <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 bg-bg-tertiary/50 rounded-lg">
            <GitBranch size={14} className="text-accent-orange" />
            <span className="text-text-secondary text-xs">MARL QMIX</span>
            <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 bg-bg-tertiary/50 rounded-lg">
            <Activity size={14} className="text-accent-green" />
            <span className="text-text-secondary text-xs">在线学习</span>
            <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
          </div>
          <div className="flex items-center gap-2 px-3 py-1.5 bg-bg-tertiary/50 rounded-lg">
            <Cpu size={14} className="text-emerald-400" />
            <span className="text-text-secondary text-xs">绿波带 MAS</span>
            <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
          </div>
          <button className="p-2 rounded-lg hover:bg-bg-tertiary/50 transition-colors">
            <Settings size={18} className="text-text-muted" />
          </button>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        <aside className="w-72 border-r border-accent-cyan/20 flex-shrink-0 overflow-hidden">
          <TrafficLightPanel />
        </aside>

        <main className="flex-1 flex flex-col overflow-hidden">
          <div className="p-4 pb-0 flex-shrink-0">
            <StatsDashboard />
          </div>

          <div className="flex-1 flex gap-4 p-4 min-h-0">
            <div className="flex-1 bg-bg-secondary/30 rounded-lg border border-accent-cyan/20 overflow-hidden min-h-0">
              <TrafficHeatmap
                selectedLightId={selectedTrafficLight}
                onSelectLight={setSelectedTrafficLight}
                onSelectRoad={setSelectedRoadSegment}
              />
            </div>

            <div className="w-80 flex flex-col gap-4 flex-shrink-0">
              <div className="flex gap-2">
                <button
                  onClick={() => setRightPanelTab('prediction')}
                  className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-all ${
                    rightPanelTab === 'prediction'
                      ? 'bg-cyan-600 text-white shadow-lg shadow-cyan-500/30'
                      : 'bg-slate-700/50 text-gray-400 hover:bg-slate-700'
                  }`}
                >
                  预测图表
                </button>
                <button
                  onClick={() => setRightPanelTab('greenwave')}
                  className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-all ${
                    rightPanelTab === 'greenwave'
                      ? 'bg-emerald-600 text-white shadow-lg shadow-emerald-500/30'
                      : 'bg-slate-700/50 text-gray-400 hover:bg-slate-700'
                  }`}
                >
                  🌿 绿波带
                </button>
              </div>
              
              {rightPanelTab === 'prediction' ? (
                <>
                  <div className="flex-1 min-h-0">
                    <PredictionChart />
                  </div>
                  <KafkaStatus />
                </>
              ) : (
                <div className="flex-1 min-h-0 overflow-y-auto">
                  <GreenWavePanel />
                </div>
              )}
            </div>
          </div>
        </main>
      </div>

      <footer className="h-8 bg-bg-secondary/50 border-t border-accent-cyan/20 flex items-center justify-between px-6 text-xs text-text-muted flex-shrink-0">
        <div className="flex items-center gap-4">
          <span>实时交通拥堵预测与智能调控平台 v3.0</span>
          <span className="text-accent-cyan">|</span>
          <span>数据更新: 1Hz</span>
        </div>
        <div className="flex items-center gap-4">
          <span>GCN-Transformer: 已加载</span>
          <span className="text-accent-cyan">|</span>
          <span>MAML元学习: 已就绪</span>
          <span className="text-accent-cyan">|</span>
          <span>QMIX多智能体: 协同中</span>
          <span className="text-accent-cyan">|</span>
          <span>在线学习: 监听中</span>
          <span className="text-accent-cyan">|</span>
          <span>绿波带MAS: 运行中</span>
        </div>
      </footer>
    </div>
  );
};

export default MonitorDashboard;
