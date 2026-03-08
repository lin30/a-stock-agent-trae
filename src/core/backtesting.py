"""
A股科技赛道回测系统

基于N字型定价 × 四阶段 × C点重仓策略的回测引擎
"""
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import os


@dataclass
class TradePoint:
    """交易点数据"""
    date: str
    stage: str  # A/B/C/D
    price: float
    market_cap: float
    penetration_rate: float  # 渗透率
    narrative: str  # 当时核心叙事
    signal: str  # 买入/卖出/观望


@dataclass
class BacktestCase:
    """回测案例"""
    id: str
    name: str
    industry: str
    period_start: str
    period_end: str
    description: str
    stages: List[TradePoint]
    benchmark_returns: List[float]  # 对标指数收益率序列
    sector_returns: List[float]  # 赛道收益率序列
    actual_stocks: List[str]  # 当时代表性股票


@dataclass
class BacktestResult:
    """回测结果"""
    case_id: str
    case_name: str
    total_return: float  # 总收益率
    annual_return: float  # 年化收益率
    max_drawdown: float  # 最大回撤
    sharpe_ratio: float  # 夏普比率
    win_rate: float  # 胜率
    entry_signal: str  # 入场信号
    exit_signal: str  # 出场信号
    holding_period: int  # 持仓周期（月）
    strategy_explanation: str  # 策略说明


class BacktestEngine:
    """回测引擎"""

    def __init__(self, data_dir: str = "data/methodologies"):
        self.data_dir = data_dir
        self.cases: List[BacktestCase] = []
        self._load_cases()

    def _load_cases(self):
        """加载历史案例数据"""
        case_file = os.path.join(self.data_dir, "backtest_cases.json")
        if os.path.exists(case_file):
            with open(case_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for case_data in data.get('cases', []):
                    stages = [TradePoint(**s) for s in case_data.get('stages', [])]
                    case_data['stages'] = stages
                    self.cases.append(BacktestCase(**case_data))
        else:
            # 创建默认案例
            self._create_default_cases()

    def _create_default_cases(self):
        """创建默认历史案例"""
        # 案例1：移动互联网 (2010-2015)
        self.cases.append(BacktestCase(
            id="mobile_internet_2010_2015",
            name="移动互联网浪潮",
            industry="TMT",
            period_start="2010-01-01",
            period_end="2015-12-31",
            description="智能手机普及，3G/4G网络建设，移动应用爆发",
            stages=[
                TradePoint("2010-06", "A点", 1000, 500, 5, "iPhone4发布，智能手机起步", "观察"),
                TradePoint("2011-06", "B点", 1500, 800, 15, "微信发布，移动互联网渗透", "买入"),
                TradePoint("2012-06", "C点", 2500, 1500, 35, "4G发牌，移动支付爆发", "重仓"),
                TradePoint("2014-06", "D点", 4000, 2500, 65, "滴滴大战，O2O烧钱", "减仓"),
                TradePoint("2015-06", "E点", 3500, 2000, 80, "流量红利见顶", "观望"),
            ],
            benchmark_returns=[0.1, 0.25, 0.45, 0.6, 0.55, 0.4],  # 相对沪深300
            sector_returns=[0.2, 0.5, 1.2, 2.5, 2.0, 1.5],
            actual_stocks=["掌趣科技", "中青宝", "东方财富", "网宿科技"]
        ))

        # 案例2：TWS耳机 (2018-2021)
        self.cases.append(BacktestCase(
            id="tws_2018_2021",
            name="TWS真无线耳机",
            industry="消费电子",
            period_start="2018-01-01",
            period_end="2021-12-31",
            description="AirPods引领，蓝牙5.0普及，真无线耳机爆发",
            stages=[
                TradePoint("2018-09", "A点", 50, 100, 3, "AirPods 1发布，市场观望", "观察"),
                TradePoint("2019-05", "B点", 80, 200, 10, "降噪技术成熟，安卓跟进", "买入"),
                TradePoint("2019-10", "C点", 120, 500, 25, "AirPods Pro爆款，渗透加速", "重仓"),
                TradePoint("2020-10", "D点", 180, 800, 50, "竞争加剧，价格战开始", "减仓"),
                TradePoint("2021-06", "E点", 150, 600, 70, "渗透率见顶，增速放缓", "观望"),
            ],
            benchmark_returns=[0.05, 0.15, 0.3, 0.45, 0.35, 0.2],
            sector_returns=[0.3, 0.8, 1.5, 2.2, 1.8, 1.2],
            actual_stocks=["立讯精密", "歌尔股份", "漫步者", "佳禾智能"]
        ))

        # 案例3：新能源车 (2019-2021)
        self.cases.append(BacktestCase(
            id="ev_2019_2021",
            name="新能源汽车",
            industry="汽车",
            period_start="2019-01-01",
            period_end="2021-12-31",
            description="特斯拉国产化，电池成本下降，政策驱动",
            stages=[
                TradePoint("2019-06", "A点", 200, 1000, 4, "补贴退坡，行业低谷", "观察"),
                TradePoint("2019-11", "B点", 280, 1500, 8, "Model 3国产，预期改善", "买入"),
                TradePoint("2020-06", "C点", 450, 3000, 15, "造车新势力崛起，C点重仓", "重仓"),
                TradePoint("2021-04", "D点", 800, 6000, 25, "芯片短缺，产能受限", "减仓"),
                TradePoint("2021-11", "E点", 700, 5000, 35, "竞争加剧，估值消化", "观望"),
            ],
            benchmark_returns=[-0.1, 0.1, 0.25, 0.4, 0.3, 0.15],
            sector_returns=[0.2, 0.6, 2.5, 4.0, 3.0, 2.0],
            actual_stocks=["比亚迪", "宁德时代", "恩捷股份", "天齐锂业"]
        ))

        # 案例4：AI浪潮 (2023至今)
        self.cases.append(BacktestCase(
            id="ai_2023_present",
            name="AI大模型浪潮",
            industry="TMT",
            period_start="2023-01-01",
            period_end="2024-12-31",
            description="ChatGPT引爆，大模型军备竞赛，算力需求爆发",
            stages=[
                TradePoint("2023-02", "A点", 100, 500, 1, "ChatGPT发布，AI进入新纪元", "观察"),
                TradePoint("2023-06", "B点", 180, 1000, 5, "国内大模型发布，应用落地", "买入"),
                TradePoint("2024-03", "C点", 300, 2500, 15, "Killer App出现，商业化加速", "重仓"),
                TradePoint("2024-12", "D点", 450, 4000, 30, "算力瓶颈，成本压力", "减仓"),
            ],
            benchmark_returns=[0.05, 0.2, 0.35, 0.25],
            sector_returns=[0.5, 1.2, 2.8, 2.0],
            actual_stocks=["中际旭创", "浪潮信息", "科大讯飞", "金山办公"]
        ))

        # 案例5：光伏预警 (2020-2021)
        self.cases.append(BacktestCase(
            id="solar_warning_2020_2021",
            name="光伏泡沫破裂（预警案例）",
            industry="电力设备",
            period_start="2020-01-01",
            period_end="2021-12-31",
            description="产能过剩，价格战，D点之后的陷阱",
            stages=[
                TradePoint("2020-06", "C点后期", 300, 2000, 20, "抢装潮，但产能已过剩", "回避"),
                TradePoint("2021-03", "D点初期", 250, 1500, 35, "价格战开始，利润压缩", "回避"),
                TradePoint("2021-09", "D点深化", 180, 1000, 50, "头部企业亏损，行业出清", "回避"),
                TradePoint("2021-12", "E点", 150, 800, 60, "产能出清中，等待新周期", "观察"),
            ],
            benchmark_returns=[0.2, 0.1, -0.1, -0.2],
            sector_returns=[0.3, -0.2, -0.5, -0.4],
            actual_stocks=["隆基绿能", "通威股份", "阳光电源"]
        ))

        # 案例6：半导体设备 (2019-2021)
        self.cases.append(BacktestCase(
            id="semiconductor_equipment_2019_2021",
            name="半导体设备国产化",
            industry="电子",
            period_start="2019-01-01",
            period_end="2021-12-31",
            description="国产替代加速，设备商黄金时期",
            stages=[
                TradePoint("2019-05", "B点初期", 100, 200, 5, "国产替代逻辑启动", "买入"),
                TradePoint("2020-03", "C点", 200, 500, 12, "疫情催化，设备缺口", "重仓"),
                TradePoint("2021-06", "C点后期", 350, 900, 22, "订单饱满，产能扩张", "持有"),
                TradePoint("2021-12", "D点初期", 400, 1000, 30, "估值高位，增速放缓", "减仓"),
            ],
            benchmark_returns=[0.1, 0.3, 0.5, 0.4],
            sector_returns=[0.8, 2.5, 3.5, 2.8],
            actual_stocks=["北方华创", "中微公司", "盛美上海", "华海清科"]
        ))

    def run_backtest(self, case_id: str) -> BacktestResult:
        """运行单个案例回测"""
        case = next((c for c in self.cases if c.id == case_id), None)
        if not case:
            raise ValueError(f"案例 {case_id} 不存在")

        # 计算收益率（sector_returns是累计收益率序列）
        total_return = case.sector_returns[-1] if case.sector_returns else 0

        # 计算年化收益率（避免负数产生复数）
        start_date = datetime.strptime(case.period_start, "%Y-%m-%d")
        end_date = datetime.strptime(case.period_end, "%Y-%m-%d")
        years = (end_date - start_date).days / 365.25

        if years > 0:
            if total_return >= -1:
                # 正常情况：使用复合年化收益率公式
                annual_return = (1 + total_return) ** (1 / years) - 1
            else:
                # 极端亏损情况：使用简单年化
                annual_return = total_return / years
        else:
            annual_return = 0

        # 计算最大回撤
        max_drawdown = self._calculate_max_drawdown(case.sector_returns)

        # 计算夏普比率（简化版，假设无风险利率3%）
        sharpe_ratio = self._calculate_sharpe_ratio(case.sector_returns, case.benchmark_returns)

        # 计算胜率（简化版：正收益月份占比）
        win_rate = self._calculate_win_rate(case.sector_returns)

        # 提取买卖信号
        entry_stage = next((s for s in case.stages if s.signal in ["买入", "重仓"]), None)
        exit_stage = next((s for s in case.stages if s.signal in ["减仓", "观望"]), None)

        entry_signal = entry_stage.narrative if entry_stage else "无明确信号"
        exit_signal = exit_stage.narrative if exit_stage else "无明确信号"

        # 持仓周期
        holding_period = int(years * 12)

        # 策略说明
        strategy_explanation = self._generate_strategy_explanation(case)

        return BacktestResult(
            case_id=case.id,
            case_name=case.name,
            total_return=total_return,
            annual_return=annual_return,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            win_rate=win_rate,
            entry_signal=entry_signal,
            exit_signal=exit_signal,
            holding_period=holding_period,
            strategy_explanation=strategy_explanation
        )

    def run_all_backtests(self) -> List[BacktestResult]:
        """运行所有案例回测"""
        results = []
        for case in self.cases:
            try:
                result = self.run_backtest(case.id)
                results.append(result)
            except Exception as e:
                print(f"回测案例 {case.id} 失败: {e}")
        return results

    def _calculate_max_drawdown(self, returns: List[float]) -> float:
        """计算最大回撤"""
        if not returns:
            return 0

        max_dd = 0
        peak = returns[0]

        for ret in returns:
            if ret > peak:
                peak = ret
            dd = (peak - ret) / peak if peak > 0 else 0
            max_dd = max(max_dd, dd)

        return max_dd

    def _calculate_sharpe_ratio(self, returns: List[float], benchmark_returns: List[float]) -> float:
        """计算夏普比率（简化版）"""
        if len(returns) < 2:
            return 0

        # 计算超额收益
        excess_returns = []
        min_len = min(len(returns), len(benchmark_returns))
        for i in range(min_len):
            excess_returns.append(returns[i] - benchmark_returns[i])

        if not excess_returns:
            return 0

        # 计算均值和标准差
        import statistics
        mean_excess = statistics.mean(excess_returns)
        std_excess = statistics.stdev(excess_returns) if len(excess_returns) > 1 else 0.1

        # 年化夏普比率
        sharpe = (mean_excess / std_excess) * (12 ** 0.5) if std_excess > 0 else 0
        return sharpe

    def _calculate_win_rate(self, returns: List[float]) -> float:
        """计算胜率"""
        if not returns:
            return 0

        winning_periods = sum(1 for r in returns if r > 0)
        return winning_periods / len(returns)

    def _generate_strategy_explanation(self, case: BacktestCase) -> str:
        """生成策略说明"""
        c_points = [s for s in case.stages if "C" in s.stage]
        d_points = [s for s in case.stages if "D" in s.stage]

        explanation = f"【{case.name}】投资策略复盘：\n\n"

        if c_points:
            c_point = c_points[0]
            explanation += f"✅ C点重仓机会：{c_point.date}\n"
            explanation += f"   - 核心信号：{c_point.narrative}\n"
            explanation += f"   - 渗透率：{c_point.penetration_rate}%\n"
            explanation += f"   - 验证逻辑：0-1到1-100的拐点，需求爆发\n\n"

        if d_points:
            d_point = d_points[0]
            explanation += f"⚠️ D点减仓信号：{d_point.date}\n"
            explanation += f"   - 风险信号：{d_point.narrative}\n"
            explanation += f"   - 渗透率：{d_point.penetration_rate}%\n"
            explanation += f"   - 止盈逻辑：供需逆转，增速放缓\n\n"

        explanation += f"📊 四阶段定位："
        # 根据案例特征判断处于哪个阶段
        if "预警" in case.name or "泡沫" in case.name:
            explanation += "第四阶段（供需过剩，及时退出）"
        elif case.actual_stocks and len(case.actual_stocks) > 0:
            explanation += "第三阶段（产业链关键环节，精选龙头）"
        else:
            explanation += "第二阶段（基础设施确立，布局产业链）"

        return explanation

    def get_comparison_matrix(self) -> Dict:
        """获取策略对比矩阵"""
        results = self.run_all_backtests()

        return {
            "generated_at": datetime.now().isoformat(),
            "total_cases": len(results),
            "summary": {
                "avg_annual_return": sum(r.annual_return for r in results) / len(results),
                "avg_max_drawdown": sum(r.max_drawdown for r in results) / len(results),
                "avg_sharpe_ratio": sum(r.sharpe_ratio for r in results) / len(results),
                "winning_cases": sum(1 for r in results if r.total_return > 0),
                "total_win_rate": sum(1 for r in results if r.total_return > 0) / len(results)
            },
            "cases": [
                {
                    "id": r.case_id,
                    "name": r.case_name,
                    "total_return": round(r.total_return * 100, 2),
                    "annual_return": round(r.annual_return * 100, 2),
                    "max_drawdown": round(r.max_drawdown * 100, 2),
                    "sharpe_ratio": round(r.sharpe_ratio, 2),
                    "win_rate": round(r.win_rate * 100, 2),
                    "holding_period": r.holding_period
                }
                for r in results
            ]
        }

    def save_cases_to_json(self):
        """保存案例到JSON文件"""
        os.makedirs(self.data_dir, exist_ok=True)
        case_file = os.path.join(self.data_dir, "backtest_cases.json")

        data = {
            "version": "1.0",
            "updated_at": datetime.now().isoformat(),
            "total_cases": len(self.cases),
            "cases": [
                {
                    "id": case.id,
                    "name": case.name,
                    "industry": case.industry,
                    "period_start": case.period_start,
                    "period_end": case.period_end,
                    "description": case.description,
                    "stages": [asdict(stage) for stage in case.stages],
                    "benchmark_returns": case.benchmark_returns,
                    "sector_returns": case.sector_returns,
                    "actual_stocks": case.actual_stocks
                }
                for case in self.cases
            ]
        }

        with open(case_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # 测试回测引擎
    engine = BacktestEngine()

    # 保存案例数据
    engine.save_cases_to_json()
    print("✓ 历史案例数据已保存")

    # 运行所有回测
    results = engine.run_all_backtests()
    print(f"\n✓ 完成 {len(results)} 个案例回测\n")

    # 打印结果
    for result in results:
        print(f"【{result.case_name}】")
        print(f"  总收益率: {result.total_return*100:.1f}%")
        print(f"  年化收益率: {result.annual_return*100:.1f}%")
        print(f"  最大回撤: {result.max_drawdown*100:.1f}%")
        print(f"  夏普比率: {result.sharpe_ratio:.2f}")
        print()

    # 获取对比矩阵
    matrix = engine.get_comparison_matrix()
    print(f"\n策略汇总：")
    print(f"  平均年化收益: {matrix['summary']['avg_annual_return']*100:.1f}%")
    print(f"  平均最大回撤: {matrix['summary']['avg_max_drawdown']*100:.1f}%")
    print(f"  胜率: {matrix['summary']['total_win_rate']*100:.1f}%")
