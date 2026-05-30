import React, { useMemo } from 'react';
import ReactECharts from 'echarts-for-react';
import { useTrafficStore } from '../../store/trafficStore';
import { roadSegments } from '../../data/mockData';
import { TrendingUp, Activity } from 'lucide-react';

const PredictionChart: React.FC = () => {
  const { predictions, selectedRoadSegment, setSelectedRoadSegment } = useTrafficStore();

  const selectedRoad = roadSegments.find((r) => r.id === selectedRoadSegment);
  const predictionData = selectedRoadSegment ? predictions[selectedRoadSegment] : null;

  const chartOption = useMemo(() => {
    if (!predictionData || predictionData.length === 0) {
      return {
        title: {
          text: '请选择路段查看预测',
          left: 'center',
          top: 'center',
          textStyle: { color: '#64748B', fontSize: 14 },
        },
      };
    }

    const times = predictionData.map((p) => {
      const date = new Date(p.timestamp);
      return `${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`;
    });

    const values = predictionData.map((p) => (p.predictedIndex * 100).toFixed(1));
    const confidences = predictionData.map((p) => p.confidence);

    return {
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(30, 41, 59, 0.95)',
        borderColor: 'rgba(6, 182, 212, 0.3)',
        textStyle: { color: '#F8FAFC' },
        formatter: (params: any) => {
          const data = params[0];
          const confidence = confidences[data.dataIndex];
          return `
            <div style="padding: 8px;">
              <div style="font-weight: bold; margin-bottom: 4px;">${data.axisValue}</div>
              <div>拥堵指数: <span style="color: #06B6D4; font-weight: bold;">${data.value}%</span></div>
              <div>置信度: <span style="color: #10B981;">${(confidence * 100).toFixed(0)}%</span></div>
            </div>
          `;
        },
      },
      grid: {
        left: '8%',
        right: '5%',
        top: '10%',
        bottom: '15%',
      },
      xAxis: {
        type: 'category',
        data: times,
        axisLine: { lineStyle: { color: '#334155' } },
        axisLabel: { color: '#94A3B8', fontSize: 10 },
        splitLine: { show: false },
      },
      yAxis: {
        type: 'value',
        max: 100,
        min: 0,
        axisLine: { lineStyle: { color: '#334155' } },
        axisLabel: {
          color: '#94A3B8',
          fontSize: 10,
          formatter: '{value}%',
        },
        splitLine: { lineStyle: { color: '#1E293B', type: 'dashed' } },
      },
      series: [
        {
          name: '拥堵指数预测',
          type: 'line',
          data: values,
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: {
            color: '#06B6D4',
            width: 2,
            shadowColor: '#06B6D4',
            shadowBlur: 10,
          },
          itemStyle: {
            color: '#06B6D4',
            borderColor: '#0F172A',
            borderWidth: 2,
          },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0,
              y: 0,
              x2: 0,
              y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(6, 182, 212, 0.4)' },
                { offset: 1, color: 'rgba(6, 182, 212, 0)' },
              ],
            },
          },
          markLine: {
            silent: true,
            lineStyle: { color: '#F97316', type: 'dashed' },
            data: [{ yAxis: 70, label: { formatter: '拥堵阈值', color: '#F97316' } }],
          },
        },
      ],
    };
  }, [predictionData]);

  const avgCongestion = useMemo(() => {
    if (!predictionData || predictionData.length === 0) return 0;
    return predictionData.reduce((sum, p) => sum + p.predictedIndex, 0) / predictionData.length;
  }, [predictionData]);

  const maxCongestion = useMemo(() => {
    if (!predictionData || predictionData.length === 0) return 0;
    return Math.max(...predictionData.map((p) => p.predictedIndex));
  }, [predictionData]);

  return (
    <div className="h-full flex flex-col bg-bg-secondary/30 backdrop-blur-sm rounded-lg border border-accent-cyan/20">
      <div className="p-4 border-b border-accent-cyan/20">
        <div className="flex items-center gap-2 mb-3">
          <TrendingUp className="text-accent-cyan" size={18} />
          <h3 className="text-text-primary font-bold">拥堵预测</h3>
        </div>

        <div className="mb-3">
          <select
            value={selectedRoadSegment || ''}
            onChange={(e) => setSelectedRoadSegment(e.target.value || null)}
            className="w-full bg-bg-tertiary text-text-primary text-sm px-3 py-2 rounded-lg border border-accent-cyan/30 focus:outline-none focus:border-accent-cyan"
          >
            <option value="">选择路段...</option>
            {roadSegments.map((road) => (
              <option key={road.id} value={road.id}>
                {road.name}
              </option>
            ))}
          </select>
        </div>

        {selectedRoad && predictionData && (
          <div className="grid grid-cols-2 gap-2">
            <div className="bg-bg-tertiary/50 rounded-lg p-2">
              <div className="text-text-muted text-xs mb-1">平均拥堵</div>
              <div className="text-accent-cyan font-mono text-lg font-bold">
                {(avgCongestion * 100).toFixed(1)}%
              </div>
            </div>
            <div className="bg-bg-tertiary/50 rounded-lg p-2">
              <div className="text-text-muted text-xs mb-1">峰值预测</div>
              <div className="text-accent-orange font-mono text-lg font-bold">
                {(maxCongestion * 100).toFixed(1)}%
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="flex-1 p-3">
        <ReactECharts
          option={chartOption}
          style={{ height: '100%', width: '100%' }}
          opts={ { renderer: 'canvas' }}
        />
      </div>

      <div className="px-4 py-3 border-t border-accent-cyan/20">
        <div className="flex items-center gap-2 text-xs text-text-muted">
          <Activity size={12} className="text-accent-green" />
          <span>Transformer 模型预测 · 未来1小时 · 每5分钟更新</span>
        </div>
      </div>
    </div>
  );
};

export default PredictionChart;
