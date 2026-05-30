import React from 'react';
import { kafkaTopics } from '../../data/mockData';
import { Database, Activity, Server } from 'lucide-react';

const KafkaStatus: React.FC = () => {
  const totalMessagesPerSecond = kafkaTopics.reduce((sum, t) => sum + t.messagesPerSecond, 0);
  const totalLag = kafkaTopics.reduce((sum, t) => sum + t.lag, 0);

  return (
    <div className="bg-bg-secondary/30 backdrop-blur-sm rounded-lg border border-accent-cyan/20 p-4">
      <div className="flex items-center gap-2 mb-4">
        <Server className="text-accent-cyan" size={18} />
        <h3 className="text-text-primary font-bold">Kafka 数据流</h3>
      </div>

      <div className="grid grid-cols-2 gap-3 mb-4">
        <div className="bg-bg-tertiary/50 rounded-lg p-3 text-center">
          <div className="text-text-muted text-xs mb-1">消息速率</div>
          <div className="text-accent-cyan font-mono text-xl font-bold">
            {totalMessagesPerSecond.toLocaleString()}
            <span className="text-sm text-text-muted ml-1">msg/s</span>
          </div>
        </div>
        <div className="bg-bg-tertiary/50 rounded-lg p-3 text-center">
          <div className="text-text-muted text-xs mb-1">消费延迟</div>
          <div className={`font-mono text-xl font-bold ${totalLag === 0 ? 'text-accent-green' : 'text-accent-orange'}`}>
            {totalLag}
            <span className="text-sm text-text-muted ml-1">msgs</span>
          </div>
        </div>
      </div>

      <div className="space-y-2">
        {kafkaTopics.map((topic) => (
          <div key={topic.name} className="bg-bg-tertiary/30 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <Database size={12} className="text-text-muted" />
                <span className="text-text-secondary text-xs font-mono truncate max-w-32">{topic.name}</span>
              </div>
              <div className={`w-2 h-2 rounded-full ${topic.lag === 0 ? 'bg-accent-green' : 'bg-accent-orange'} animate-pulse`} />
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div>
                <span className="text-text-muted">速率: </span>
                <span className="text-accent-cyan font-mono">{topic.messagesPerSecond}/s</span>
              </div>
              <div>
                <span className="text-text-muted">总数: </span>
                <span className="text-text-secondary font-mono">{(topic.totalMessages / 1000).toFixed(0)}k</span>
              </div>
            </div>
            <div className="mt-2 h-1 bg-bg-tertiary rounded-full overflow-hidden">
              <div 
                className="h-full bg-gradient-to-r from-accent-cyan to-accent-green transition-all"
                style={{ width: `${Math.min(100, topic.messagesPerSecond / 15)}%` }}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="mt-4 flex items-center gap-2 text-xs text-text-muted">
        <Activity size={12} className="text-accent-green animate-pulse" />
        <span>4 topics · 12 partitions · 3 brokers</span>
      </div>
    </div>
  );
};

export default KafkaStatus;
