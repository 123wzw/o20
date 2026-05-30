import React, { useMemo, useCallback } from 'react';
import DeckGL from '@deck.gl/react';
import { ScatterplotLayer, PathLayer } from '@deck.gl/layers';
import { useTrafficStore } from '../../store/trafficStore';
import { getCongestionColor, roadSegments } from '../../data/mockData';
import { CongestionData, TrafficLight } from '../../types';

const INITIAL_VIEW_STATE = {
  longitude: 116.4074,
  latitude: 39.9042,
  zoom: 12,
  pitch: 30,
  bearing: 0,
};

interface TrafficHeatmapProps {
  onSelectRoad?: (roadId: string) => void;
  onSelectLight?: (lightId: string) => void;
  selectedLightId?: string | null;
}

const TrafficHeatmap: React.FC<TrafficHeatmapProps> = ({ onSelectRoad, onSelectLight, selectedLightId }) => {
  const { congestionData, trafficLights } = useTrafficStore();

  const congestionLayer = useMemo(() => {
    return new ScatterplotLayer<CongestionData>({
      id: 'congestion-scatter',
      data: congestionData,
      getPosition: (d) => [d.location.lng, d.location.lat],
      getRadius: (d) => 50 + d.congestionIndex * 100,
      getFillColor: (d) => getCongestionColor(d.congestionIndex),
      radiusScale: 6,
      radiusMinPixels: 10,
      radiusMaxPixels: 100,
      opacity: 0.8,
      pickable: true,
      onClick: (info) => {
        if (info.object && onSelectRoad) {
          onSelectRoad(info.object.roadSegmentId);
        }
      },
      updateTriggers: {
        getFillColor: congestionData,
        getRadius: congestionData,
      },
    });
  }, [congestionData, onSelectRoad]);

  const roadLayer = useMemo(() => {
    return new PathLayer({
      id: 'road-paths',
      data: roadSegments,
      getPath: (d) => d.coordinates,
      getColor: [100, 116, 139, 100],
      getWidth: 20,
      widthScale: 1,
      widthMinPixels: 2,
      widthMaxPixels: 8,
      capRounded: true,
    });
  }, []);

  const trafficLightLayer = useMemo(() => {
    return new ScatterplotLayer<TrafficLight>({
      id: 'traffic-lights',
      data: trafficLights,
      getPosition: (d) => [d.location.lng, d.location.lat],
      getRadius: (d) => (d.id === selectedLightId ? 150 : 100),
      getFillColor: (d) => {
        switch (d.currentPhase) {
          case 'red': return [239, 68, 68, 255];
          case 'yellow': return [234, 179, 8, 255];
          case 'green': return [16, 185, 129, 255];
          default: return [100, 116, 139, 255];
        }
      },
      getLineColor: [15, 23, 42, 255],
      getLineWidth: 20,
      radiusScale: 6,
      radiusMinPixels: 8,
      radiusMaxPixels: 20,
      lineWidthMinPixels: 1,
      stroked: true,
      pickable: true,
      onClick: (info) => {
        if (info.object && onSelectLight) {
          onSelectLight(info.object.id);
        }
      },
    });
  }, [trafficLights, selectedLightId, onSelectLight]);

  const layers = useMemo(() => [roadLayer, congestionLayer, trafficLightLayer], [roadLayer, congestionLayer, trafficLightLayer]);

  const renderTooltip = useCallback((info: any) => {
    if (!info || !info.object) return null;

    if (info.object.roadSegmentId) {
      const road = roadSegments.find(r => r.id === info.object.roadSegmentId);
      return (
        <div className="bg-bg-secondary/95 backdrop-blur-sm border border-accent-cyan/30 rounded-lg p-3 shadow-xl">
          <div className="text-text-primary font-semibold text-sm mb-1">{road?.name || '未知路段'}</div>
          <div className="text-text-secondary text-xs space-y-1">
            <div>拥堵指数: <span className="text-accent-cyan">{(info.object.congestionIndex * 100).toFixed(1)}%</span></div>
            <div>平均车速: <span className="text-accent-cyan">{info.object.speed.toFixed(1)} km/h</span></div>
            <div>车辆数量: <span className="text-accent-cyan">{info.object.vehicleCount}</span></div>
          </div>
        </div>
      );
    }

    if (info.object.intersectionId) {
      return (
        <div className="bg-bg-secondary/95 backdrop-blur-sm border border-accent-cyan/30 rounded-lg p-3 shadow-xl">
          <div className="text-text-primary font-semibold text-sm mb-1">{info.object.intersectionName}</div>
          <div className="text-text-secondary text-xs space-y-1">
            <div>当前相位: <span className={`font-bold ${
              info.object.currentPhase === 'green' ? 'text-accent-green' : 
              info.object.currentPhase === 'red' ? 'text-accent-red' : 'text-yellow-500'
            }`}>{info.object.currentPhase === 'green' ? '绿灯' : info.object.currentPhase === 'red' ? '红灯' : '黄灯'}</span></div>
            <div>排队车辆: N:{info.object.queueLength.north} S:{info.object.queueLength.south} E:{info.object.queueLength.east} W:{info.object.queueLength.west}</div>
          </div>
        </div>
      );
    }

    return null;
  }, []);

  return (
    <div className="w-full h-full relative">
      <div className="absolute inset-0 bg-gradient-to-br from-bg-primary via-bg-secondary to-bg-primary">
        <div className="absolute inset-0 opacity-20" style={{
          backgroundImage: 'radial-gradient(circle at 2px 2px, rgba(6, 182, 212, 0.3) 1px, transparent 0)',
          backgroundSize: '40px 40px'
        }}></div>
      </div>
      <DeckGL
        initialViewState={INITIAL_VIEW_STATE}
        controller={true}
        layers={layers}
        getTooltip={renderTooltip}
        style={{ width: '100%', height: '100%' }}
      />
      
      <div className="absolute bottom-4 left-4 bg-bg-secondary/90 backdrop-blur-sm border border-accent-cyan/30 rounded-lg p-3">
        <div className="text-text-secondary text-xs mb-2 font-semibold">拥堵指数</div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-accent-green"></div>
            <span className="text-text-muted text-xs">畅通</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
            <span className="text-text-muted text-xs">缓行</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-accent-orange"></div>
            <span className="text-text-muted text-xs">拥堵</span>
          </div>
          <div className="flex items-center gap-1">
            <div className="w-3 h-3 rounded-full bg-accent-red"></div>
            <span className="text-text-muted text-xs">严重</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TrafficHeatmap;
