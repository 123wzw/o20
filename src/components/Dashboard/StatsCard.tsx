import React, { useMemo } from 'react';
import { useTrafficStore } from '../../store/trafficStore';
import { Gauge, Users, Timer, Zap, Database, Activity } from 'lucide-react';

interface StatCardProps {
  icon: React.ReactNode;
  label: string;
  value: string;
  unit?: string;
  trend?: 'up' | 'down' | 'stable';
  color: string;
}

const StatCard: React.FC<StatCardProps> = ({ icon, label, value, unit, trend, color }) => (
  <div className="bg-bg-secondary/50 backdrop-blur-sm rounded-lg border border-accent-cyan/20 p-4">
    <div className="flex items-start justify-between mb-2">
      <div className={`p-2 rounded-lg ${color}`}>{icon}</div>
      {trend && (
        <span className={`text-xs px-2 py-0.5 rounded ${
          trend === 'up' ? 'bg-accent-red/20 text-accent-red' :
          trend === 'down' ? 'bg-accent-green/20 text-accent-green' :
          'bg-text-muted/20 text-text-muted'
        }`}>
          {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→'}
        </span>
      )}
    </div>
    <div className="text-text-muted text-xs mb-1">{label}</div>
    <div className="flex items-baseline gap-1">
      <span className="text-text-primary text-2xl font-bold font-mono">{value}</span>
      {unit && <span className="text-text-muted text-sm">{unit}</span>}
    </div>
  </div>
);

const StatsDashboard: React.FC = () => {
  const { simulationMetrics, congestionData, trafficLights, lastUpdate } = useTrafficStore();

  const avgCongestion = useMemo(() => {
    if (congestionData.length === 0) return 0;
    return congestionData.reduce((sum, d) => sum + d.congestionIndex, 0) / congestionData.length;
  }, [congestionData]);

  const totalQueuedVehicles = useMemo(() => {
    return trafficLights.reduce((sum, light) => {
      return sum + light.queueLength.north + light.queueLength.south + light.queueLength.east + light.queueLength.west;
    }, 0);
  }, [trafficLights]);

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <StatCard
        icon={<Gauge className="text-accent-cyan" size={20} />}
        label="平均拥堵指数"
        value={(avgCongestion * 100).toFixed(1)}
        unit="%"
        trend={avgCongestion > 0.5 ? 'up' : avgCongestion < 0.3 ? 'down' : 'stable'}
        color="bg-accent-cyan/20"
      />
      <StatCard
        icon={<Users className="text-accent-green" size={20} />}
        label="在线车辆"
        value={simulationMetrics?.totalVehicles.toLocaleString() || '0'}
        unit="辆"
        trend="stable"
        color="bg-accent-green/20"
      />
      <StatCard
        icon={<Timer className="text-accent-orange" size={20} />}
        label="平均等待时间"
        value={simulationMetrics?.waitingTime.toFixed(0) || '0'}
        unit="秒"
        trend="up"
        color="bg-accent-orange/20"
      />
      <StatCard
        icon={<Zap className="text-accent-cyan" size={20} />}
        label="路口吞吐量"
        value={simulationMetrics?.throughput.toLocaleString() || '0'}
        unit="辆/小时"
        trend="stable"
        color="bg-accent-cyan/20"
      />
      <StatCard
        icon={<Database className="text-text-primary" size={20} />}
        label="排队车辆总数"
        value={totalQueuedVehicles.toString()}
        unit="辆"
        trend="up"
        color="bg-text-muted/20"
      />
      <StatCard
        icon={<Activity className="text-accent-green" size={20} />}
        label="平均车速"
        value={simulationMetrics?.averageSpeed.toFixed(1) || '0'}
        unit="km/h"
        trend="down"
        color="bg-accent-green/20"
      />
      <StatCard
        icon={<Gauge className="text-accent-orange" size={20} />}
        label="信号灯数量"
        value={trafficLights.length.toString()}
        unit="个"
        trend="stable"
        color="bg-accent-orange/20"
      />
      <StatCard
        icon={<Zap className="text-accent-cyan" size={20} />}
        label="数据更新频率"
        value="1"
        unit="秒"
        trend="stable"
        color="bg-accent-cyan/20"
      />
    </div>
  );
};

export default StatsDashboard;
