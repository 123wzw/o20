import React, { useState, useEffect } from 'react';
import { GreenWavePlan, SignalTiming, SocialMediaEvent, GreenWaveEffectiveness } from '../../types';

const mockGreenWavePlans: GreenWavePlan[] = [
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

const mockTimings: SignalTiming[] = [
  { intersection_id: 'int_001', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 0, phase: 0 },
  { intersection_id: 'int_002', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 18, phase: 0 },
  { intersection_id: 'int_003', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 35, phase: 0 },
  { intersection_id: 'int_004', north_south_green: 30, east_west_green: 35, yellow_time: 3, offset: 52, phase: 0 },
  { intersection_id: 'int_005', north_south_green: 35, east_west_green: 30, yellow_time: 3, offset: 0, phase: 0 },
  { intersection_id: 'int_006', north_south_green: 35, east_west_green: 30, yellow_time: 3, offset: 0, phase: 0 },
];

const mockEvents: SocialMediaEvent[] = [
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

const mockEffectiveness: GreenWaveEffectiveness = {
  success: true,
  plan_id: 'gw_00001',
  green_bandwidth_efficiency: 0.65,
  expected_stop_rate: 0.15,
  average_speed_improvement: 15.0,
  estimated_travel_time_reduction: 19.5,
  cooperation_strength: 0.72,
};

const eventTypeNames: Record<string, string> = {
  concert: '演唱会',
  sports: '体育赛事',
  accident: '交通事故',
  construction: '道路施工',
  parade: '游行庆典',
  rush_hour: '高峰时段',
  weather: '恶劣天气',
};

const directionNames: Record<string, string> = {
  east_west: '东西向',
  north_south: '南北向',
};

const stateColors: Record<string, string> = {
  inactive: 'bg-gray-600',
  activating: 'bg-yellow-500',
  active: 'bg-emerald-500',
  deactivating: 'bg-orange-500',
};

const stateNames: Record<string, string> = {
  inactive: '未激活',
  activating: '激活中',
  active: '运行中',
  deactivating: '关闭中',
};

const intersectionNames: Record<string, string> = {
  'int_001': '复兴门',
  'int_002': '西单',
  'int_003': '东单',
  'int_004': '建国门',
  'int_005': '国贸',
  'int_006': '大望路',
};

const GreenWavePanel: React.FC = () => {
  const [plans, setPlans] = useState<GreenWavePlan[]>(mockGreenWavePlans);
  const [timings, setTimings] = useState<SignalTiming[]>(mockTimings);
  const [events, setEvents] = useState<SocialMediaEvent[]>(mockEvents);
  const [selectedPlan, setSelectedPlan] = useState<GreenWavePlan | null>(null);
  const [effectiveness, setEffectiveness] = useState<GreenWaveEffectiveness>(mockEffectiveness);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newPlan, setNewPlan] = useState({
    name: '',
    direction: 'east_west' as 'east_west' | 'north_south',
    intersections: [] as string[],
    target_speed: 45,
    priority: 1,
  });

  useEffect(() => {
    const interval = setInterval(() => {
      setEvents(prev => prev.map(e => ({
        ...e,
        expires_in_minutes: Math.max(0, e.expires_in_minutes - 1),
      })).filter(e => e.expires_in_minutes > 0));
    }, 60000);

    return () => clearInterval(interval);
  }, []);

  const handleActivatePlan = (planId: string) => {
    setPlans(prev => prev.map(p =>
      p.plan_id === planId ? { ...p, state: 'active' } : p
    ));
  };

  const handleDeactivatePlan = (planId: string) => {
    setPlans(prev => prev.map(p =>
      p.plan_id === planId ? { ...p, state: 'inactive' } : p
    ));
  };

  const handleCreatePlan = () => {
    if (!newPlan.name || newPlan.intersections.length < 2) return;

    const plan: GreenWavePlan = {
      plan_id: `gw_${Math.floor(Math.random() * 10000).toString().padStart(5, '0')}`,
      name: newPlan.name,
      direction: newPlan.direction,
      intersections: newPlan.intersections,
      target_speed: newPlan.target_speed,
      cycle_length: 60 + Math.floor(Math.random() * 30),
      green_bandwidth: 0.5 + Math.random() * 0.3,
      priority: newPlan.priority,
      state: 'inactive',
    };

    setPlans(prev => [...prev, plan]);
    setShowCreateModal(false);
    setNewPlan({ name: '', direction: 'east_west', intersections: [], target_speed: 45, priority: 1 });
  };

  const toggleIntersection = (intId: string) => {
    setNewPlan(prev => ({
      ...prev,
      intersections: prev.intersections.includes(intId)
        ? prev.intersections.filter(id => id !== intId)
        : [...prev.intersections, intId],
    }));
  };

  return (
    <div className="bg-slate-800/90 backdrop-blur-sm rounded-xl p-4 border border-cyan-500/20 shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-bold text-cyan-400 flex items-center gap-2">
          <span className="text-2xl">🌿</span>
          绿波带控制系统
        </h2>
        <button
          onClick={() => setShowCreateModal(true)}
          className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-sm font-medium transition-all hover:shadow-lg hover:shadow-cyan-500/30"
        >
          + 创建绿波带
        </button>
      </div>

      <div className="mb-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3 flex items-center gap-2">
          <span className="text-orange-400">⚠️</span>
          活跃事件
        </h3>
        {events.length === 0 ? (
          <div className="text-gray-500 text-sm py-4 text-center">暂无活跃事件</div>
        ) : (
          <div className="space-y-2 max-h-40 overflow-y-auto">
            {events.map(event => (
              <div
                key={event.event_id}
                className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-3"
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-orange-400 font-semibold text-sm">
                    {eventTypeNames[event.event_type] || event.event_type}
                  </span>
                  <span className="text-xs text-gray-400">
                    {event.expires_in_minutes}分钟后过期
                  </span>
                </div>
                <p className="text-gray-300 text-xs mb-2">{event.description}</p>
                <div className="flex items-center gap-3 text-xs">
                  <span className="text-cyan-400">
                    置信度: {(event.confidence * 100).toFixed(0)}%
                  </span>
                  <span className="text-yellow-400">
                    影响: {(event.severity * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="mb-6">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">绿波带计划</h3>
        <div className="space-y-3 max-h-64 overflow-y-auto">
          {plans.map(plan => (
            <div
              key={plan.plan_id}
              className={`p-3 rounded-lg border transition-all cursor-pointer ${
                selectedPlan?.plan_id === plan.plan_id
                  ? 'bg-cyan-500/20 border-cyan-500/50'
                  : 'bg-slate-700/50 border-slate-600 hover:border-cyan-500/30'
              }`}
              onClick={() => setSelectedPlan(plan)}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="font-semibold text-white text-sm">{plan.name}</span>
                <span className={`px-2 py-0.5 rounded-full text-xs text-white ${stateColors[plan.state]}`}>
                  {stateNames[plan.state]}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs text-gray-400">
                <span>方向: {directionNames[plan.direction]}</span>
                <span>路口: {plan.intersections.length}个</span>
                <span>速度: {plan.target_speed} km/h</span>
                <span>周期: {plan.cycle_length}s</span>
              </div>
              <div className="mt-2 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-slate-600 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-emerald-500 rounded-full transition-all"
                      style={{ width: `${plan.green_bandwidth * 100}%` }}
                    />
                  </div>
                  <span className="text-xs text-emerald-400">
                    带宽: {(plan.green_bandwidth * 100).toFixed(0)}%
                  </span>
                </div>
                {plan.state === 'active' ? (
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDeactivatePlan(plan.plan_id); }}
                    className="px-2 py-1 bg-red-600 hover:bg-red-500 text-white text-xs rounded transition-colors"
                  >
                    关闭
                  </button>
                ) : (
                  <button
                    onClick={(e) => { e.stopPropagation(); handleActivatePlan(plan.plan_id); }}
                    className="px-2 py-1 bg-emerald-600 hover:bg-emerald-500 text-white text-xs rounded transition-colors"
                  >
                    激活
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {selectedPlan && selectedPlan.state === 'active' && (
        <div className="mb-6 p-4 bg-slate-700/50 rounded-lg border border-cyan-500/20">
          <h3 className="text-sm font-semibold text-cyan-400 mb-3">
            「{selectedPlan.name}」运行效果
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-slate-800/50 rounded-lg p-3">
              <div className="text-gray-400 text-xs mb-1">通行效率</div>
              <div className="text-2xl font-bold text-emerald-400">
                {(effectiveness.green_bandwidth_efficiency * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <div className="text-gray-400 text-xs mb-1">预计停车率</div>
              <div className="text-2xl font-bold text-yellow-400">
                {(effectiveness.expected_stop_rate * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <div className="text-gray-400 text-xs mb-1">车速提升</div>
              <div className="text-2xl font-bold text-cyan-400">
                +{effectiveness.average_speed_improvement.toFixed(1)} km/h
              </div>
            </div>
            <div className="bg-slate-800/50 rounded-lg p-3">
              <div className="text-gray-400 text-xs mb-1">时间节省</div>
              <div className="text-2xl font-bold text-purple-400">
                -{effectiveness.estimated_travel_time_reduction.toFixed(1)}%
              </div>
            </div>
          </div>
          <div className="mt-3">
            <div className="text-xs text-gray-400 mb-1">路口协同强度</div>
            <div className="w-full h-2 bg-slate-600 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-cyan-500 to-purple-500 rounded-full transition-all"
                style={{ width: `${effectiveness.cooperation_strength * 100}%` }}
              />
            </div>
          </div>
        </div>
      )}

      <div>
        <h3 className="text-sm font-semibold text-gray-300 mb-3">信号灯配时</h3>
        <div className="space-y-2 max-h-48 overflow-y-auto">
          {timings.map(timing => (
            <div
              key={timing.intersection_id}
              className="flex items-center justify-between p-2 bg-slate-700/30 rounded-lg text-sm"
            >
              <span className="text-white font-medium">
                {intersectionNames[timing.intersection_id] || timing.intersection_id}
              </span>
              <div className="flex items-center gap-3 text-xs">
                <div className="flex items-center gap-1">
                  <div className="w-3 h-3 rounded bg-red-500" />
                  <span className="text-gray-400">南北</span>
                  <span className="text-white font-mono">{timing.north_south_green}s</span>
                </div>
                <div className="flex items-center gap-1">
                  <div className="w-3 h-3 rounded bg-emerald-500" />
                  <span className="text-gray-400">东西</span>
                  <span className="text-white font-mono">{timing.east_west_green}s</span>
                </div>
                <span className="text-cyan-400 font-mono">offset: {timing.offset}s</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {showCreateModal && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-slate-800 rounded-2xl p-6 w-full max-w-lg border border-cyan-500/30 shadow-2xl">
            <h3 className="text-xl font-bold text-cyan-400 mb-4">创建绿波带计划</h3>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm text-gray-300 mb-1">计划名称</label>
                <input
                  type="text"
                  value={newPlan.name}
                  onChange={(e) => setNewPlan(prev => ({ ...prev, name: e.target.value }))}
                  className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:border-cyan-500 focus:outline-none"
                  placeholder="如：长安街东西绿波带"
                />
              </div>

              <div>
                <label className="block text-sm text-gray-300 mb-1">方向</label>
                <div className="flex gap-4">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="direction"
                      value="east_west"
                      checked={newPlan.direction === 'east_west'}
                      onChange={(e) => setNewPlan(prev => ({ ...prev, direction: e.target.value as 'east_west' | 'north_south' }))}
                      className="text-cyan-500"
                    />
                    <span className="text-white">东西向</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="direction"
                      value="north_south"
                      checked={newPlan.direction === 'north_south'}
                      onChange={(e) => setNewPlan(prev => ({ ...prev, direction: e.target.value as 'east_west' | 'north_south' }))}
                      className="text-cyan-500"
                    />
                    <span className="text-white">南北向</span>
                  </label>
                </div>
              </div>

              <div>
                <label className="block text-sm text-gray-300 mb-2">选择路口 (至少2个)</label>
                <div className="grid grid-cols-3 gap-2">
                  {Object.entries(intersectionNames).map(([id, name]) => (
                    <button
                      key={id}
                      onClick={() => toggleIntersection(id)}
                      className={`p-2 rounded-lg text-sm transition-all ${
                        newPlan.intersections.includes(id)
                          ? 'bg-cyan-600 text-white'
                          : 'bg-slate-700 text-gray-300 hover:bg-slate-600'
                      }`}
                    >
                      {name}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm text-gray-300 mb-1">目标车速 (km/h)</label>
                  <input
                    type="number"
                    value={newPlan.target_speed}
                    onChange={(e) => setNewPlan(prev => ({ ...prev, target_speed: Number(e.target.value) }))}
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:border-cyan-500 focus:outline-none"
                    min="20"
                    max="80"
                  />
                </div>
                <div>
                  <label className="block text-sm text-gray-300 mb-1">优先级</label>
                  <select
                    value={newPlan.priority}
                    onChange={(e) => setNewPlan(prev => ({ ...prev, priority: Number(e.target.value) }))}
                    className="w-full px-3 py-2 bg-slate-700 border border-slate-600 rounded-lg text-white focus:border-cyan-500 focus:outline-none"
                  >
                    <option value={1}>1 - 低</option>
                    <option value={2}>2 - 中</option>
                    <option value={3}>3 - 高</option>
                  </select>
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setShowCreateModal(false)}
                className="px-4 py-2 bg-slate-600 hover:bg-slate-500 text-white rounded-lg transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleCreatePlan}
                disabled={!newPlan.name || newPlan.intersections.length < 2}
                className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
              >
                创建
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default GreenWavePanel;
