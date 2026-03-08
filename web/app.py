"""
A股分析Agent - Web可视化界面

提供交互式决策链路展示和命令执行
"""
from flask import Flask, render_template, jsonify, request
import sys
import os
import json
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.databases.methodology_db import MethodologyDatabase
from src.core.methodology_manager import MethodologyManager
from src.core.swing_scanner import SwingScanner
from src.core.real_backtest import RealBacktestEngine, combined_strategy

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False

# 初始化管理器
manager = MethodologyManager(data_dir="data/methodologies")
scanner = SwingScanner() # 初始化扫描器

# ==================== 路由 ====================

@app.route('/api/scanner/swing')
def get_swing_opportunities():
    """获取波段交易机会"""
    try:
        results = scanner.scan_all()
        status = scanner.get_status()
        
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'sectors': results,
            'status': status
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scanner/force_refresh', methods=['POST'])
def force_refresh():
    """强制刷新扫描数据"""
    try:
        # 清除内存缓存
        scanner.cache = None
        # 删除磁盘缓存
        if os.path.exists(scanner.cache_file):
            os.remove(scanner.cache_file)
        
        # 触发扫描
        scanner.trigger_scan()
        
        return jsonify({'status': 'refreshing', 'message': '已触发后台全量刷新'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stock/search')
def search_stock():
    """搜索股票代码"""
    keyword = request.args.get('q', '')
    if not keyword:
        return jsonify({'error': 'Empty query'}), 400
        
    code = scanner.fetcher.search_stock_code(keyword)
    if code:
        return jsonify({'code': code, 'name': keyword})
    return jsonify({'error': 'Not found'}), 404

@app.route('/api/backtest/run_real', methods=['POST'])
def run_real_backtest():
    """运行真实回测"""
    try:
        data = request.json
        symbol = data.get('symbol', '600519')
        start_date = data.get('start_date', '20200101')
        
        # 如果不是纯数字，尝试搜索
        if not symbol.isdigit():
            found_code = scanner.fetcher.search_stock_code(symbol)
            if found_code:
                symbol = found_code
            else:
                return jsonify({'error': f'未找到股票: {symbol}'}), 404
        
        # 目前仅支持默认策略
        engine = RealBacktestEngine()
        result = engine.run(symbol, combined_strategy, start_date=start_date)
        
        if "error" in result:
             return jsonify({'error': result['error']}), 400
             
        # 处理一下数据以便前端展示
        # 将 NaN 替换为 None (JSON不支持NaN)
        equity_curve = [x if x == x else None for x in result['equity_curve']]
        
        return jsonify({
            'symbol': result['symbol'],
            'stats': result['stats'],
            'dates': result['dates'],
            'equity_curve': equity_curve
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/')
def index():
    """主页 - 市场雷达"""
    return render_template('dashboard.html')

@app.route('/backtest_lab')
def backtest_lab_page():
    """策略实验室页面"""
    return render_template('backtest_lab.html')

@app.route('/sector_detail')
def sector_detail_page():
    """赛道详情页"""
    return render_template('sector_detail.html')

@app.route('/index_old')
def index_old():
    """旧主页"""
    return render_template('index.html')


@app.route('/tech')
def tech():
    """科技投资框架"""
    return render_template('tech.html')


@app.route('/api/tech/sectors')
def get_tech_sectors():
    """获取科技细分赛道数据"""
    try:
        import json
        sector_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                   'data', 'methodologies', 'tech_sector_stages_framework.json')
        with open(sector_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tech/valuation')
def get_tech_valuation():
    """获取科技股估值体系"""
    try:
        import json
        valuation_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                      'data', 'methodologies', 'tech_valuation_system.json')
        with open(valuation_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tech/cases')
def get_tech_cases():
    """获取科技股历史案例"""
    try:
        import json
        cases_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                  'data', 'methodologies', 'tech_case_studies.json')
        with open(cases_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tech/sectors-extended')
def get_tech_sectors_extended():
    """获取扩展赛道数据（未来产业+旧赛道）"""
    try:
        sectors_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                    'data', 'methodologies', 'tech_sectors_extended.json')
        with open(sectors_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tech/sector-tracker')
def get_sector_tracker():
    """获取赛道跟踪报告（实时分析）"""
    try:
        from src.core.sector_tracker import SectorTracker
        tracker = SectorTracker()
        report = tracker.generate_report()
        return jsonify(report)
    except Exception as e:
        import traceback
        traceback.print_exc()
        # 返回基础数据作为后备
        sectors_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                    'data', 'methodologies', 'tech_sectors_extended.json')
        with open(sectors_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 转换为简化格式
        sectors_summary = []
        for category in ['future_industries', 'existing_tracks']:
            for sector in data.get('sectors', {}).get(category, {}).get('sectors', []):
                sectors_summary.append({
                    'id': sector['id'],
                    'name': sector['name'],
                    'current_stage': sector.get('current_stage', ''),
                    'n_shaped_position': sector.get('n_shaped_position', ''),
                    'action': sector.get('action', ''),
                    'ceiling_narrative': sector.get('ceiling_narrative', '')
                })

        return jsonify({
            'generated_at': datetime.now().isoformat(),
            'total_sectors': len(sectors_summary),
            'sectors': sectors_summary,
            'note': '实时数据获取失败，返回基础数据'
        })


@app.route('/api/tech/sectors-realtime')
def get_sectors_realtime():
    """获取赛道实时行情数据"""
    try:
        from src.core.sector_tracker import SectorDataCollector
        from src.core.sector_tracker import SectorTracker

        collector = SectorDataCollector()
        tracker = SectorTracker()

        if not collector.ak_available:
            return jsonify({
                'error': 'AKShare不可用',
                'sectors': [],
                'updated_at': datetime.now().isoformat()
            }), 503

        # 获取所有赛道数据
        sectors_data = tracker.sectors_data
        realtime_results = []

        # 跟踪未来产业
        future_sectors = sectors_data.get('sectors', {}).get('future_industries', {}).get('sectors', [])
        for sector in future_sectors:
            performance = get_sector_realtime_performance(collector, sector)
            realtime_results.append({
                'id': sector.get('id'),
                'name': sector.get('name'),
                'current_stage': sector.get('current_stage'),
                'performance': performance
            })

        # 跟踪已有赛道
        existing_sectors = sectors_data.get('sectors', {}).get('existing_tracks', {}).get('sectors', [])
        for sector in existing_sectors:
            performance = get_sector_realtime_performance(collector, sector)
            realtime_results.append({
                'id': sector.get('id'),
                'name': sector.get('name'),
                'current_stage': sector.get('current_stage'),
                'performance': performance
            })

        return jsonify({
            'updated_at': datetime.now().isoformat(),
            'total_sectors': len(realtime_results),
            'sectors': realtime_results
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': str(e),
            'sectors': [],
            'updated_at': datetime.now().isoformat()
        }), 500


def get_sector_realtime_performance(collector, sector):
    """获取单个赛道的实时表现"""
    leading_stocks = sector.get('leading_stocks', {})
    a_shares = leading_stocks.get('a_shares', []) or leading_stocks.get('china', [])

    if not a_shares:
        return {'note': '无成分股数据'}

    performance = collector.get_sector_stocks_performance(a_shares)

    if not performance:
        return {'note': '无法获取实时数据'}

    return performance


@app.route('/api/tech/sector-summary')
def get_sector_summary():
    """获取赛道阶段汇总"""
    try:
        sectors_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                    'data', 'methodologies', 'tech_sectors_extended.json')
        with open(sectors_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        stage_summary = data.get('stage_summary', {})
        investment_strategy = data.get('investment_strategy_by_stage', {})

        return jsonify({
            'stage_summary': stage_summary,
            'investment_strategy': investment_strategy,
            'update_time': data.get('update_time', '')
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tech/integrated-framework')
def get_integrated_framework():
    """获取道术结合框架"""
    try:
        framework_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                      'data', 'methodologies', 'integrated_framework.json')
        with open(framework_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/methodologies', methods=['GET'])
def get_methodologies():
    """获取所有方法论列表"""
    methodologies = manager.db.get_all_methodologies()
    data = [
        {
            'id': m.id,
            'name': m.name,
            'type': m.type.value,
            'quality': m.quality.overall_score,
            'factors': [
                {'name': f.factor_name, 'score': f.relevance_score}
                for f in m.applicable_factors if f.relevance_score > 0.5
            ]
        }
        for m in methodologies
    ]
    return jsonify({'methodologies': data})


@app.route('/api/methodologies/<methodology_id>', methods=['GET'])
def get_methodology_detail(methodology_id):
    """获取方法论详情"""
    methodology = manager.db.get_methodology(methodology_id)
    if not methodology:
        return jsonify({'error': '方法论不存在'}), 404

    return jsonify({
        'id': methodology.id,
        'name': methodology.name,
        'type': methodology.type.value,
        'source': methodology.source,
        'created_at': methodology.created_at,
        'investment_style': methodology.investment_style,
        'time_horizon': methodology.time_horizon,
        'market_cycle_preference': methodology.market_cycle_preference,
        'layers': {
            'philosophy': {
                'core_philosophy': methodology.layers.philosophy,
                'core_beliefs': methodology.layers.core_beliefs
            },
            'strategy': {
                'focus_areas': methodology.layers.strategy_focus,
                'selection_criteria': methodology.layers.selection_criteria
            },
            'execution': {
                'entry_conditions': methodology.layers.entry_conditions,
                'exit_conditions': methodology.layers.exit_conditions,
                'position_sizing': methodology.layers.position_sizing,
                'risk_control': methodology.layers.risk_control
            }
        },
        'factors': [
            {'name': f.factor_name, 'score': f.relevance_score, 'reasoning': f.reasoning}
            for f in methodology.applicable_factors
        ],
        'quality': {
            'completeness': methodology.quality.completeness,
            'operability': methodology.quality.operability,
            'clarity': methodology.quality.clarity,
            'evidence_level': methodology.quality.evidence_level,
            'overall_score': methodology.quality.overall_score
        },
        'case_studies': methodology.case_studies
    })


@app.route('/api/analyze', methods=['POST'])
def analyze_industry():
    """分析行业（带超时保护）"""
    import threading
    import time

    try:
        data = request.json
        industry = data.get('industry', '')
        methodology_ids = data.get('methodology_ids', [])

        if not industry:
            return jsonify({'error': '请输入行业名称'}), 400

        # 使用线程和超时控制
        result = {}
        error = None

        def run_analysis():
            nonlocal result, error
            try:
                if methodology_ids:
                    result = manager.apply_multiple_to_industry(industry, methodology_ids)
                else:
                    result = manager.apply_multiple_to_industry(industry)
            except Exception as e:
                error = e

        thread = threading.Thread(target=run_analysis)
        thread.start()
        thread.join(timeout=120)  # 120秒超时

        if thread.is_alive():
            return jsonify({'error': '分析超时（超过2分钟），请减少方法论数量或稍后重试'}), 408

        if error:
            raise error

        return jsonify(result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'分析失败: {str(e)}'}), 500


@app.route('/api/market-data', methods=['GET'])
def get_market_data():
    """获取市场概览"""
    from src.core.industry_data_fetcher import IndustryDataFetcher
    fetcher = IndustryDataFetcher()
    data = fetcher.get_market_overview()
    return jsonify(data)


@app.route('/api/industry-data', methods=['GET'])
def get_industry_data():
    """获取行业数据（带超时保护）"""
    import signal
    from functools import partial

    industry = request.args.get('industry', '')
    if not industry:
        return jsonify({'error': '请输入行业名称'}), 400

    def timeout_handler(signum, frame):
        raise TimeoutError("数据获取超时")

    # 设置30秒超时
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(30)

    try:
        from src.core.industry_data_fetcher import IndustryDataFetcher
        fetcher = IndustryDataFetcher()
        data = fetcher.get_industry_data(industry)
        signal.alarm(0)  # 取消超时
        return jsonify(data)
    except TimeoutError:
        signal.alarm(0)
        # 返回模拟数据作为后备
        return jsonify({
            'pe_percentile': 50.0,
            'pb_percentile': 50.0,
            'revenue_growth': 15.0,
            'prosperity_index': 60.0,
            'data_source': '模拟数据（超时）',
            'update_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    except Exception as e:
        signal.alarm(0)
        return jsonify({
            'error': str(e),
            'pe_percentile': 50.0,
            'pb_percentile': 50.0,
            'data_source': '模拟数据（错误）'
        })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """获取统计信息"""
    stats = manager.db.get_statistics()
    methodologies = manager.db.get_all_methodologies()

    # 计算因子覆盖
    factor_coverage = manager.db.get_factor_coverage()

    # 按类型统计
    type_count = {}
    for m in methodologies:
        t = m.type.value
        type_count[t] = type_count.get(t, 0) + 1

    return jsonify({
        'total_methodologies': stats.get('total_methodologies', 0),
        'avg_quality': stats.get('avg_quality', 0),
        'type_distribution': type_count,
        'factor_coverage': factor_coverage
    })


@app.route('/api/apply-single', methods=['POST'])
def apply_single_methodology():
    """应用单个方法论到行业"""
    data = request.json
    industry = data.get('industry', '')
    methodology_id = data.get('methodology_id', '')

    if not industry or not methodology_id:
        return jsonify({'error': '请提供行业名称和方法论ID'}), 400

    result = manager.apply_to_industry(industry, methodology_id)
    return jsonify(result)


@app.route('/api/backtest/cases')
def get_backtest_cases():
    """获取所有回测案例"""
    try:
        from src.core.backtesting import BacktestEngine
        engine = BacktestEngine()
        cases = [
            {
                'id': case.id,
                'name': case.name,
                'industry': case.industry,
                'period_start': case.period_start,
                'period_end': case.period_end,
                'description': case.description,
                'stages_count': len(case.stages)
            }
            for case in engine.cases
        ]
        return jsonify({'cases': cases})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/backtest/results')
def get_backtest_results():
    """获取所有回测结果"""
    try:
        from src.core.backtesting import BacktestEngine
        engine = BacktestEngine()
        results = engine.run_all_backtests()

        formatted_results = [
            {
                'case_id': r.case_id,
                'case_name': r.case_name,
                'total_return': round(r.total_return * 100, 2),
                'annual_return': round(r.annual_return * 100, 2),
                'max_drawdown': round(r.max_drawdown * 100, 2),
                'sharpe_ratio': round(r.sharpe_ratio, 2),
                'win_rate': round(r.win_rate * 100, 2),
                'entry_signal': r.entry_signal,
                'exit_signal': r.exit_signal,
                'holding_period': r.holding_period,
                'strategy_explanation': r.strategy_explanation
            }
            for r in results
        ]

        # 计算汇总统计
        summary = {
            'total_cases': len(results),
            'avg_annual_return': round(sum(r.annual_return for r in results) / len(results) * 100, 2),
            'avg_max_drawdown': round(sum(r.max_drawdown for r in results) / len(results) * 100, 2),
            'avg_sharpe_ratio': round(sum(r.sharpe_ratio for r in results) / len(results), 2),
            'winning_cases': sum(1 for r in results if r.total_return > 0),
            'total_win_rate': round(sum(1 for r in results if r.total_return > 0) / len(results) * 100, 2)
        }

        return jsonify({
            'summary': summary,
            'results': formatted_results,
            'generated_at': datetime.now().isoformat()
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/backtest/case/<case_id>')
def get_backtest_case_detail(case_id):
    """获取单个案例详情"""
    try:
        from src.core.backtesting import BacktestEngine
        engine = BacktestEngine()
        case = next((c for c in engine.cases if c.id == case_id), None)

        if not case:
            return jsonify({'error': '案例不存在'}), 404

        result = engine.run_backtest(case_id)

        return jsonify({
            'case': {
                'id': case.id,
                'name': case.name,
                'industry': case.industry,
                'period_start': case.period_start,
                'period_end': case.period_end,
                'description': case.description,
                'actual_stocks': case.actual_stocks
            },
            'stages': [
                {
                    'date': s.date,
                    'stage': s.stage,
                    'price': s.price,
                    'market_cap': s.market_cap,
                    'penetration_rate': s.penetration_rate,
                    'narrative': s.narrative,
                    'signal': s.signal
                }
                for s in case.stages
            ],
            'result': {
                'total_return': round(result.total_return * 100, 2),
                'annual_return': round(result.annual_return * 100, 2),
                'max_drawdown': round(result.max_drawdown * 100, 2),
                'sharpe_ratio': round(result.sharpe_ratio, 2),
                'win_rate': round(result.win_rate * 100, 2),
                'entry_signal': result.entry_signal,
                'exit_signal': result.exit_signal,
                'holding_period': result.holding_period,
                'strategy_explanation': result.strategy_explanation
            },
            'returns': {
                'benchmark': case.benchmark_returns,
                'sector': case.sector_returns
            }
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/backtest/comparison')
def get_backtest_comparison():
    """获取策略对比矩阵"""
    try:
        from src.core.backtesting import BacktestEngine
        engine = BacktestEngine()
        matrix = engine.get_comparison_matrix()
        return jsonify(matrix)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/signals/dashboard')
def get_signals_dashboard():
    """获取信号监控Dashboard数据"""
    try:
        from src.core.signal_monitor import SignalMonitor

        # 获取赛道数据
        sectors_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                    'data', 'methodologies', 'tech_sectors_extended.json')
        with open(sectors_file, 'r', encoding='utf-8') as f:
            sectors_data = json.load(f)

        monitor = SignalMonitor()
        dashboard_data = monitor.generate_dashboard_data(sectors_data)

        return jsonify(dashboard_data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/signals/sector/<sector_id>')
def get_sector_signal(sector_id):
    """获取单个赛道的信号详情"""
    try:
        from src.core.signal_monitor import SignalMonitor

        # 获取赛道数据
        sectors_file = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                    'data', 'methodologies', 'tech_sectors_extended.json')
        with open(sectors_file, 'r', encoding='utf-8') as f:
            sectors_data = json.load(f)

        # 查找赛道
        sector = None
        for category in ['future_industries', 'existing_tracks']:
            for s in sectors_data.get('sectors', {}).get(category, {}).get('sectors', []):
                if s.get('id') == sector_id:
                    sector = s
                    break
            if sector:
                break

        if not sector:
            return jsonify({'error': '赛道不存在'}), 404

        monitor = SignalMonitor()
        signal = monitor.get_sector_signal(
            sector_id,
            sector.get('name', ''),
            sector.get('current_stage', ''),
            sector.get('n_shaped_position', '')
        )

        return jsonify({
            'id': signal.sector_id,
            'name': signal.sector_name,
            'current_stage': signal.current_stage,
            'n_position': signal.n_position,
            # 双策略信号
            'long_term_signal': signal.long_term_signal,
            'short_term_signal': signal.short_term_signal,
            'strategy_advice': signal.strategy_advice,
            'risk_warnings': signal.risk_warning,
            # 渗透率信号
            'penetration': {
                'current_rate': signal.penetration.current_rate,
                'previous_rate': signal.penetration.previous_rate,
                'rate_change': signal.penetration.rate_change,
                'rate_trend': signal.penetration.rate_trend,
                'c_point_distance': signal.penetration.c_point_distance,
                'signal_level': signal.penetration.signal_level,
                'update_time': signal.penetration.update_time
            } if signal.penetration else None,
            # 舆情信号
            'sentiment': {
                'score': signal.sentiment.sentiment_score,
                'news_count_24h': signal.sentiment.news_count_24h,
                'hot_topics': signal.sentiment.hot_topics,
                'key_events': signal.sentiment.key_events,
                'signal_level': signal.sentiment.signal_level,
                'update_time': signal.sentiment.update_time
            } if signal.sentiment else None,
            # 资金流向信号
            'capital': {
                'net_inflow_main': signal.capital.net_inflow_main,
                'net_inflow_retail': signal.capital.net_inflow_retail,
                'turnover_rate': signal.capital.turnover_rate,
                'volume_ratio': signal.capital.volume_ratio,
                'institutional_position': signal.capital.institutional_position,
                'signal_level': signal.capital.signal_level,
                'update_time': signal.capital.update_time
            } if signal.capital else None,
            # 短期交易信号
            'short_term_indicators': {
                'rsi': signal.short_term.rsi,
                'bb_position': signal.short_term.bb_position,
                'turnover_rate': signal.short_term.turnover_rate,
                'volume_ratio': signal.short_term.volume_ratio,
                'sentiment_index': signal.short_term.sentiment_index,
                'oversold': signal.short_term.oversold,
                'overbought': signal.short_term.overbought,
                'signal_level': signal.short_term.signal_level,
                'signal_reason': signal.short_term.signal_reason,
                'update_time': signal.short_term.update_time
            } if signal.short_term else None,
            'update_time': signal.update_time
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("\n" + "="*60)
    print("A股分析Agent - Web界面启动中...")
    print("="*60)
    print("\n请访问: http://localhost:5002")
    print("\n按 Ctrl+C 停止服务\n")
    app.run(debug=False, port=5002, threaded=True)
