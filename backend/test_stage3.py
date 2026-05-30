import sys
sys.path.insert(0, '.')

print('=' * 60)
print('  第三阶段模块测试 - 在线学习与绿波带控制')
print('=' * 60)

try:
    print('\n[1/6] 测试在线学习模块导入...')
    from models.online_learning import OnlineLearningSystem, SocialMediaProcessor, IncrementalLearner
    print('✓ 在线学习模块导入成功')
except Exception as e:
    print(f'✗ 失败: {e}')
    sys.exit(1)

try:
    print('\n[2/6] 测试绿波带模块导入...')
    from models.green_wave import GreenWaveSystem, GreenWaveOptimizer, PlatoonPredictor, MASCoordinator
    print('✓ 绿波带模块导入成功')
except Exception as e:
    print(f'✗ 失败: {e}')
    sys.exit(1)

try:
    print('\n[3/6] 测试绿波带系统创建...')
    gw_system = GreenWaveSystem(num_intersections=6)
    print('✓ GreenWaveSystem 创建成功')
except Exception as e:
    print(f'✗ 失败: {e}')
    sys.exit(1)

try:
    print('\n[4/6] 测试绿波带计划创建...')
    plan = gw_system.create_green_wave_plan(
        name='测试绿波带',
        intersection_ids=['int_001', 'int_002', 'int_003'],
        target_speed=45,
        direction='east_west',
        priority=1
    )
    print(f'✓ 计划创建成功: {plan.plan_id}')
    
    created_plans = gw_system.get_created_plans()
    print(f'✓ 已创建计划列表: {len(created_plans)} 个')
except Exception as e:
    print(f'✗ 失败: {e}')
    sys.exit(1)

try:
    print('\n[5/6] 测试社交媒体事件处理...')
    processor = SocialMediaProcessor()
    posts = [
        '今晚在工体有演唱会，交通会很拥堵',
        '东三环发生交通事故，请绕行'
    ]
    events = processor.process_posts(posts)
    print(f'✓ 检测到事件: {len(events)} 个')
    for event in events:
        print(f'  - {event.event_type}: {event.description}')
except Exception as e:
    print(f'✗ 失败: {e}')
    sys.exit(1)

try:
    print('\n[6/6] 测试事件驱动权重调整...')
    import numpy as np
    online_system = OnlineLearningSystem()
    base_preds = np.array([0.3, 0.4, 0.5])
    adjusted = online_system.weight_adjuster.adjust_predictions(base_preds)
    print(f'✓ 基础预测: {base_preds}')
    print(f'✓ 调整后预测: {adjusted}')
    
    active_events = online_system.get_active_events()
    print(f'✓ 活跃事件数: {len(active_events)}')
except Exception as e:
    print(f'✗ 失败: {e}')
    sys.exit(1)

print('\n' + '=' * 60)
print('  🎉 所有第三阶段模块测试通过！')
print('=' * 60)
print('\n新增功能总结:')
print('  • 在线学习模块: 社交媒体事件解析、增量学习、动态权重调整')
print('  • 绿波带控制: MAS多智能体协调、车队预测、相位差优化')
print('  • API接口: 在线学习5个 + 绿波带7个，共12个新端点')
print('  • 前端: 绿波带控制面板，支持创建/激活/效果监控')
