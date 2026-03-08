"""
信号监控系统

实时监控赛道的关键信号：
1. 渗透率数据监控
2. 新闻舆情监控
3. 资金流向分析
"""
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import akshare as ak
import pandas as pd


@dataclass
class PenetrationRateSignal:
    """渗透率信号"""
    sector_id: str
    sector_name: str
    current_rate: float
    previous_rate: float
    rate_change: float
    rate_trend: str  # 上升/下降/平稳
    c_point_distance: float  # 距离C点渗透率的差距
    signal_level: str  # 强烈买入/买入/观望/卖出/强烈卖出
    update_time: str
    data_source: str


@dataclass
class NewsSentimentSignal:
    """新闻舆情信号"""
    sector_id: str
    sector_name: str
    sentiment_score: float  # -1到1，-1最负面，1最正面
    news_count_24h: int
    hot_topics: List[str]
    key_events: List[str]
    signal_level: str
    update_time: str


@dataclass
class CapitalFlowSignal:
    """资金流向信号"""
    sector_id: str
    sector_name: str
    net_inflow_main: float  # 主力净流入（亿元）
    net_inflow_retail: float  # 散户净流入（亿元）
    turnover_rate: float  # 换手率
    volume_ratio: float  # 量比
    institutional_position: float  # 机构持仓比例
    signal_level: str
    update_time: str


@dataclass
class ShortTermSignals:
    """短线交易信号"""
    sector_id: str
    sector_name: str
    rsi: float  # RSI指标 0-100
    bb_position: float  # 布林带位置 -1到1（-1下轨，0中轨，1上轨）
    turnover_rate: float  # 换手率
    volume_ratio: float  # 量比
    sentiment_index: float  # 情绪指数 0-100（0极度恐慌，100极度贪婪）
    oversold: bool  # 是否超卖
    overbought: bool  # 是否超买
    signal_level: str  # 买入/卖出/观望/高风险博弈
    signal_reason: str  # 信号原因说明
    update_time: str


@dataclass
class IntegratedSignal:
    """综合信号"""
    sector_id: str
    sector_name: str
    current_stage: str
    n_position: str
    penetration: Optional[PenetrationRateSignal]
    sentiment: Optional[NewsSentimentSignal]
    capital: Optional[CapitalFlowSignal]
    short_term: Optional[ShortTermSignals]  # 短期交易信号
    long_term_signal: str  # 长期趋势信号等级
    short_term_signal: str  # 短期交易信号等级
    strategy_advice: str  # 策略建议
    risk_warning: List[str]  # 风险提示
    update_time: str


class PenetrationRateMonitor:
    """渗透率监控器"""

    def __init__(self, data_dir: str = "data/methodologies"):
        self.data_dir = data_dir
        self.c_point_rates = {
            # 各赛道的C点渗透率参考值（基于历史经验）
            "fusion_energy": 5.0,
            "quantum_computing": 5.0,
            "brain_computer_interface": 5.0,
            "commercial_spaceflight": 8.0,
            "solid_state_battery": 10.0,
            "low_altitude_economy": 15.0,
            "autonomous_driving": 10.0,
            "lidar": 12.0,
            "edge_ai": 20.0,
            "aiot": 25.0,
            "hbm": 15.0,
            "advanced_packaging": 18.0,
            "energy_storage": 15.0,
            "semiconductor_equipment": 20.0,
            "medical_device": 25.0,
            "photovoltaic": 35.0,
            "wind_power": 30.0,
            "innovative_drug": 20.0,
            "cxo": 40.0
        }
        self.current_rates = self._load_current_rates()

    def _load_current_rates(self) -> Dict[str, float]:
        """加载当前渗透率数据（模拟数据，实际需要从数据源获取）"""
        rates = {
            "fusion_energy": 0.1,
            "quantum_computing": 0.5,
            "brain_computer_interface": 1.0,
            "commercial_spaceflight": 2.0,
            "solid_state_battery": 3.0,
            "low_altitude_economy": 5.0,
            "autonomous_driving": 4.0,
            "lidar": 6.0,
            "edge_ai": 12.0,
            "aiot": 18.0,
            "hbm": 8.0,
            "advanced_packaging": 15.0,
            "energy_storage": 12.0,
            "semiconductor_equipment": 18.0,
            "medical_device": 22.0,
            "photovoltaic": 85.0,  # 更新到真实数据
            "wind_power": 32.0,
            "innovative_drug": 15.0,
            "cxo": 45.0
        }
        return rates

    def get_signal(self, sector_id: str, sector_name: str) -> PenetrationRateSignal:
        """获取渗透率信号"""
        current_rate = self.current_rates.get(sector_id, 0)
        c_point_rate = self.c_point_rates.get(sector_id, 10)

        # 计算距离C点的差距
        c_distance = ((current_rate - c_point_rate) / c_point_rate) * 100 if c_point_rate > 0 else 0

        # 判断趋势（这里简化处理，实际应该用历史数据计算）
        if c_distance < -50:
            trend = "快速上升"
            signal_level = "观察"
        elif c_distance < -20:
            trend = "上升"
            signal_level = "试探性买入"
        elif c_distance < 10:
            trend = "接近C点"
            signal_level = "强烈买入"
        elif c_distance < 50:
            trend = "突破C点"
            signal_level = "持有"
        else:
            trend = "远超C点"
            signal_level = "回避"  # 改为回避

        return PenetrationRateSignal(
            sector_id=sector_id,
            sector_name=sector_name,
            current_rate=current_rate,
            previous_rate=current_rate * 0.95,  # 模拟上月数据
            rate_change=current_rate * 0.05,
            rate_trend=trend,
            c_point_distance=c_distance,
            signal_level=signal_level,
            update_time=datetime.now().isoformat(),
            data_source="综合统计数据"
        )


class NewsSentimentMonitor:
    """新闻舆情监控器"""

    def __init__(self):
        # 模拟各赛道的当前舆情状态
        self.sentiment_data = {
            "fusion_energy": {"score": 0.6, "topics": ["技术突破", "政策支持"], "events": ["ITER进展顺利"]},
            "quantum_computing": {"score": 0.7, "topics": ["量子霸权", "商业化"], "events": ["IBM发布新量子处理器"]},
            "brain_computer_interface": {"score": 0.5, "topics": ["临床试验", "伦理讨论"], "events": ["Neuralink人体试验"]},
            "commercial_spaceflight": {"score": 0.4, "topics": ["成本降低", "安全疑虑"], "events": ["民营火箭发射成功"]},
            "solid_state_battery": {"score": 0.8, "topics": ["量产突破", "车企合作"], "events": ["宁德时代固态电池量产"]},
            "low_altitude_economy": {"score": 0.7, "topics": ["政策放开", "应用场景"], "events": ["低空空域改革试点"]},
            "autonomous_driving": {"score": 0.6, "topics": ["L3落地", "Robotaxi"], "events": ["北京无人驾驶出租车扩大"]},
            "lidar": {"score": 0.5, "topics": ["成本下降", "前装量产"], "events": ["激光雷达价格跌破2000元"]},
            "edge_ai": {"score": 0.7, "topics": ["NPU", "端侧大模型"], "events": ["手机端侧AI芯片发布"]},
            "aiot": {"score": 0.4, "topics": ["智能家居", "万物互联"], "events": ["Matter协议普及"]},
            "hbm": {"score": 0.9, "topics": ["供不应求", "涨价"], "events": ["HBM3E产能满载"]},
            "advanced_packaging": {"score": 0.8, "topics": ["CoWoS", "产能扩张"], "events": ["台积电扩产CoWoS"]},
            "energy_storage": {"score": 0.3, "topics": ["产能过剩", "价格战"], "events": ["储能系统价格持续下跌"]},
            "semiconductor_equipment": {"score": 0.7, "topics": ["国产替代", "订单饱满"], "events": ["设备商订单创历史新高"]},
            "medical_device": {"score": 0.5, "topics": ["集采影响", "高端替代"], "events": ["医疗器械集采扩围"]},
            "photovoltaic": {"score": -0.2, "topics": ["产能过剩", "内卷"], "events": ["光伏企业亏损加剧"]},
            "wind_power": {"score": -0.1, "topics": ["海风停滞", "招标减少"], "events": ["海上风电项目延期"]},
            "innovative_drug": {"score": 0.6, "topics": ["创新药审批", "出海"], "events": ["国产创新药FDA批准"]},
            "cxo": {"score": -0.3, "topics": ["海外制裁", "业绩下滑"], "events": ["美国《生物安全法案》影响"]}
        }

    def get_signal(self, sector_id: str, sector_name: str) -> NewsSentimentSignal:
        """获取新闻舆情信号"""
        data = self.sentiment_data.get(sector_id, {"score": 0, "topics": [], "events": []})
        score = data.get("score", 0)
        topics = data.get("topics", [])
        events = data.get("events", [])

        # 根据情感评分判断信号等级
        if score >= 0.7:
            signal_level = "强烈积极"
        elif score >= 0.3:
            signal_level = "积极"
        elif score >= -0.3:
            signal_level = "中性"
        elif score >= -0.6:
            signal_level = "消极"
        else:
            signal_level = "强烈消极"

        return NewsSentimentSignal(
            sector_id=sector_id,
            sector_name=sector_name,
            sentiment_score=score,
            news_count_24h=len(events) * 3 + 5,  # 模拟新闻数量
            hot_topics=topics,
            key_events=events,
            signal_level=signal_level,
            update_time=datetime.now().isoformat()
        )


class CapitalFlowMonitor:
    """资金流向监控器"""

    def __init__(self):
        # 模拟各赛道的资金流向数据
        self.flow_data = {
            "fusion_energy": {"main": 0.5, "retail": 0.3, "turnover": 3.2, "volume": 1.2, "institution": 15},
            "quantum_computing": {"main": 1.2, "retail": 0.8, "turnover": 4.5, "volume": 1.5, "institution": 20},
            "brain_computer_interface": {"main": 0.8, "retail": 1.2, "turnover": 5.1, "volume": 1.8, "institution": 12},
            "commercial_spaceflight": {"main": -0.3, "retail": 0.5, "turnover": 2.8, "volume": 0.9, "institution": 10},
            "solid_state_battery": {"main": 5.2, "retail": 3.5, "turnover": 8.5, "volume": 2.3, "institution": 35},
            "low_altitude_economy": {"main": 3.5, "retail": 2.8, "turnover": 7.2, "volume": 2.0, "institution": 28},
            "autonomous_driving": {"main": 4.8, "retail": 3.2, "turnover": 8.0, "volume": 2.2, "institution": 32},
            "lidar": {"main": 2.5, "retail": 2.0, "turnover": 6.5, "volume": 1.8, "institution": 25},
            "edge_ai": {"main": 6.5, "retail": 4.2, "turnover": 9.2, "volume": 2.5, "institution": 40},
            "aiot": {"main": 1.8, "retail": 1.5, "turnover": 5.5, "volume": 1.5, "institution": 22},
            "hbm": {"main": 12.5, "retail": 5.5, "turnover": 12.0, "volume": 3.5, "institution": 55},
            "advanced_packaging": {"main": 8.5, "retail": 4.0, "turnover": 10.5, "volume": 2.8, "institution": 45},
            "energy_storage": {"main": -5.5, "retail": -2.0, "turnover": 4.5, "volume": 0.7, "institution": 18},
            "semiconductor_equipment": {"main": 7.5, "retail": 3.5, "turnover": 9.5, "volume": 2.5, "institution": 50},
            "medical_device": {"main": 1.5, "retail": 0.8, "turnover": 4.2, "volume": 1.2, "institution": 20},
            "photovoltaic": {"main": -15.5, "retail": -8.0, "turnover": 6.0, "volume": 1.8, "institution": 15},
            "wind_power": {"main": -8.5, "retail": -4.5, "turnover": 5.0, "volume": 1.2, "institution": 12},
            "innovative_drug": {"main": 3.5, "retail": 2.5, "turnover": 7.0, "volume": 1.8, "institution": 30},
            "cxo": {"main": -6.5, "retail": -3.5, "turnover": 5.5, "volume": 1.3, "institution": 10}
        }

    def get_signal(self, sector_id: str, sector_name: str) -> CapitalFlowSignal:
        """获取资金流向信号"""
        data = self.flow_data.get(sector_id, {
            "main": 0, "retail": 0, "turnover": 3, "volume": 1, "institution": 15
        })

        main_inflow = data["main"]
        retail_inflow = data["retail"]
        turnover = data["turnover"]
        volume = data["volume"]
        institution = data["institution"]

        # 综合判断信号等级
        if main_inflow > 5 and institution > 40:
            signal_level = "主力大举买入"
        elif main_inflow > 2:
            signal_level = "主力流入"
        elif main_inflow > -2:
            signal_level = "资金平衡"
        elif main_inflow > -5:
            signal_level = "主力流出"
        else:
            signal_level = "主力大幅流出"

        return CapitalFlowSignal(
            sector_id=sector_id,
            sector_name=sector_name,
            net_inflow_main=main_inflow,
            net_inflow_retail=retail_inflow,
            turnover_rate=turnover,
            volume_ratio=volume,
            institutional_position=institution,
            signal_level=signal_level,
            update_time=datetime.now().isoformat()
        )


class ShortTermSignalMonitor:
    """短线交易信号监控器"""

    def __init__(self):
        # 模拟各赛道的短线技术指标数据
        # 实际应该从AKShare获取历史价格计算RSI、布林带等
        self.indicators_data = {
            "fusion_energy": {"rsi": 45, "bb_position": -0.3, "turnover": 3.0, "volume": 1.0},
            "quantum_computing": {"rsi": 50, "bb_position": -0.2, "turnover": 4.0, "volume": 1.2},
            "brain_computer_interface": {"rsi": 48, "bb_position": -0.4, "turnover": 3.5, "volume": 1.1},
            "commercial_spaceflight": {"rsi": 42, "bb_position": -0.5, "turnover": 2.8, "volume": 0.9},
            "solid_state_battery": {"rsi": 75, "bb_position": 0.6, "turnover": 8.5, "volume": 2.3},
            "low_altitude_economy": {"rsi": 70, "bb_position": 0.5, "turnover": 7.2, "volume": 2.0},
            "autonomous_driving": {"rsi": 65, "bb_position": 0.4, "turnover": 8.0, "volume": 2.2},
            "lidar": {"rsi": 62, "bb_position": 0.3, "turnover": 6.5, "volume": 1.8},
            "edge_ai": {"rsi": 78, "bb_position": 0.7, "turnover": 9.2, "volume": 2.5},
            "aiot": {"rsi": 55, "bb_position": 0.1, "turnover": 5.5, "volume": 1.5},
            "hbm": {"rsi": 85, "bb_position": 0.9, "turnover": 12.0, "volume": 3.5},
            "advanced_packaging": {"rsi": 80, "bb_position": 0.8, "turnover": 10.5, "volume": 2.8},
            "energy_storage": {"rsi": 30, "bb_position": -0.7, "turnover": 4.5, "volume": 0.7},
            "semiconductor_equipment": {"rsi": 72, "bb_position": 0.6, "turnover": 9.5, "volume": 2.5},
            "medical_device": {"rsi": 52, "bb_position": 0.0, "turnover": 4.2, "volume": 1.2},
            "photovoltaic": {"rsi": 20, "bb_position": -0.9, "turnover": 6.0, "volume": 1.8},
            "wind_power": {"rsi": 25, "bb_position": -0.8, "turnover": 5.0, "volume": 1.2},
            "innovative_drug": {"rsi": 58, "bb_position": 0.2, "turnover": 7.0, "volume": 1.8},
            "cxo": {"rsi": 22, "bb_position": -0.85, "turnover": 5.5, "volume": 1.3},
            "robotics": {"rsi": 50, "bb_position": 0.0, "turnover": 3.0, "volume": 1.0},
            "bci": {"rsi": 50, "bb_position": 0.0, "turnover": 3.0, "volume": 1.0}
        }

    def get_signal(self, sector_id: str, sector_name: str,
                   price_change_pct: float = 0) -> ShortTermSignals:
        """获取短线交易信号"""
        data = self.indicators_data.get(sector_id, {
            "rsi": 50, "bb_position": 0.0, "turnover": 3.0, "volume": 1.0
        })

        rsi = data["rsi"]
        bb_position = data["bb_position"]
        turnover = data["turnover"]
        volume = data["volume"]

        # 判断超买超卖
        oversold = rsi < 30 or bb_position < -0.8
        overbought = rsi > 70 or bb_position > 0.8

        # 计算情绪指数（0-100，0极度恐慌，100极度贪婪）
        # 基于RSI、换手率、涨跌幅综合计算
        sentiment_base = 50 + (rsi - 50) * 0.5  # RSI影响
        sentiment_base += (turnover - 5) * 2  # 换手率影响（5为正常值）
        sentiment_base += price_change_pct * 2  # 涨跌幅影响
        sentiment_index = max(0, min(100, sentiment_base))

        # 综合判断短线信号
        signal_level, signal_reason = self._calculate_short_term_signal(
            rsi, bb_position, turnover, volume, oversold, overbought, sentiment_index
        )

        return ShortTermSignals(
            sector_id=sector_id,
            sector_name=sector_name,
            rsi=rsi,
            bb_position=bb_position,
            turnover_rate=turnover,
            volume_ratio=volume,
            sentiment_index=sentiment_index,
            oversold=oversold,
            overbought=overbought,
            signal_level=signal_level,
            signal_reason=signal_reason,
            update_time=datetime.now().isoformat()
        )

    def _calculate_short_term_signal(self, rsi, bb_position, turnover, volume,
                                     oversold, overbought, sentiment_index):
        """计算短线交易信号"""

        # 判断信号等级
        if oversold:
            if sentiment_index < 20:
                return "高风险博弈", "极度超卖+恐慌，可博弈反弹"
            else:
                return "博弈买入", "超卖反弹机会"
        elif overbought:
            if sentiment_index > 80:
                return "卖出", "极度超买+贪婪，注意风险"
            else:
                return "观望", "超买谨慎"
        elif rsi > 60 and bb_position > 0.5:
            return "观望", "技术位置偏高"
        elif rsi < 40 and bb_position < -0.5:
            return "观望", "技术位置偏低，等待信号"
        elif turnover > 10 and volume > 2:
            return "观望", "放量剧烈，观望"
        else:
            return "观望", "无明显短线信号"


class SignalMonitor:
    """综合信号监控器"""

    def __init__(self):
        self.penetration_monitor = PenetrationRateMonitor()
        self.sentiment_monitor = NewsSentimentMonitor()
        self.capital_monitor = CapitalFlowMonitor()
        self.short_term_monitor = ShortTermSignalMonitor()

    def get_sector_signal(self, sector_id: str, sector_name: str,
                          current_stage: str = "", n_position: str = "",
                          price_change_pct: float = 0) -> IntegratedSignal:
        """获取单个赛道的综合信号"""

        # 获取各类信号
        penetration = self.penetration_monitor.get_signal(sector_id, sector_name)
        sentiment = self.sentiment_monitor.get_signal(sector_id, sector_name)
        capital = self.capital_monitor.get_signal(sector_id, sector_name)
        short_term = self.short_term_monitor.get_signal(sector_id, sector_name, price_change_pct)

        # 计算长期趋势信号
        long_term_signal = self._calculate_long_term_signal(
            penetration, sentiment, capital, current_stage, n_position
        )

        # 计算短期交易信号
        short_term_signal = short_term.signal_level

        # 生成策略建议
        strategy_advice = self._generate_strategy_advice(
            long_term_signal, short_term_signal, current_stage, n_position,
            penetration, capital, short_term
        )

        # 风险提示
        risk_warnings = self._generate_risk_warnings(
            penetration, sentiment, capital, short_term, current_stage, n_position
        )

        return IntegratedSignal(
            sector_id=sector_id,
            sector_name=sector_name,
            current_stage=current_stage,
            n_position=n_position,
            penetration=penetration,
            sentiment=sentiment,
            capital=capital,
            short_term=short_term,
            long_term_signal=long_term_signal,
            short_term_signal=short_term_signal,
            strategy_advice=strategy_advice,
            risk_warning=risk_warnings,
            update_time=datetime.now().isoformat()
        )

    def _calculate_long_term_signal(self, penetration, sentiment, capital,
                                    current_stage, n_position):
        """计算长期趋势信号"""
        signals = []
        confidence = 0.5

        # 渗透率信号权重
        if "强烈买入" in penetration.signal_level:
            signals.append("买入")
            confidence += 0.2
        elif "回避" in penetration.signal_level:
            signals.append("卖出")
            confidence += 0.25
        elif "持有" in penetration.signal_level:
            signals.append("持有")
            confidence += 0.1

        # 舆情信号权重
        if "强烈积极" in sentiment.signal_level:
            signals.append("买入")
            confidence += 0.15
        elif "强烈消极" in sentiment.signal_level:
            signals.append("卖出")
            confidence += 0.15
        elif "积极" in sentiment.signal_level:
            confidence += 0.1

        # 资金信号权重
        if "大举买入" in capital.signal_level:
            signals.append("买入")
            confidence += 0.15
        elif "大幅流出" in capital.signal_level:
            signals.append("卖出")
            confidence += 0.15
        elif "流入" in capital.signal_level:
            signals.append("买入")
            confidence += 0.1
        elif "流出" in capital.signal_level:
            signals.append("卖出")
            confidence += 0.1

        # 统计信号
        buy_count = signals.count("买入")
        sell_count = signals.count("卖出")
        hold_count = signals.count("持有")

        # D点阶段强制回避
        if "第四阶段" in current_stage or "成熟期" in current_stage or "D点" in n_position:
            return "回避"
        # 综合信号判断
        elif buy_count >= 2:
            return "强烈买入"
        elif buy_count == 1 and sell_count == 0:
            return "买入"
        elif hold_count >= 1:
            return "持有"
        elif sell_count == 1 and buy_count == 0:
            return "减仓"
        elif sell_count >= 2:
            return "回避"
        else:
            return "观望"

    def _generate_strategy_advice(self, long_term_signal, short_term_signal,
                                 current_stage, n_position, penetration, capital, short_term):
        """生成策略建议"""
        stage_is_d_point = "第四阶段" in current_stage or "成熟期" in current_stage or "D点" in n_position

        if stage_is_d_point:
            if "博弈" in short_term_signal:
                if "高风险" in short_term_signal:
                    return "⚠️ D点阶段：长线回避，短线极度超卖可高风险博弈，严格止损"
                else:
                    return "⚠️ D点阶段：长线回避，短线可博弈反弹，快进快出"
            elif "卖出" in short_term_signal:
                return "🚫 D点阶段+技术面走弱：长线回避，短线也不建议参与"
            else:
                return "⚠️ D点阶段：长线回避，短线观望"
        elif long_term_signal == "强烈买入":
            if "买入" in short_term_signal:
                return "🔥 长短共振：重仓配置，长线持有"
            else:
                return "📈 长期机会：等待短线回调后入场"
        elif long_term_signal == "买入":
            if "买入" in short_term_signal:
                return "📈 可配置：按计划建仓"
            else:
                return "⏳ 观望：等待更好入场时机"
        elif long_term_signal == "回避":
            if "博弈" in short_term_signal:
                return "⚠️ 长线回避，短线可博弈反弹，严格止损"
            else:
                return "🚫 建议：回避或清仓"
        else:
            return "👀 观望：保持关注，等待明确信号"

    def _generate_risk_warnings(self, penetration, sentiment, capital, short_term,
                               current_stage, n_position):
        """生成风险提示"""
        risk_warnings = []
        if penetration.c_point_distance > 50:
            risk_warnings.append("渗透率远超C点，注意见顶风险")
        if sentiment.sentiment_score < -0.3:
            risk_warnings.append("舆情偏负面，关注利空因素")
        if capital.net_inflow_main < -5:
            risk_warnings.append("主力资金大幅流出")
        if capital.turnover_rate > 10:
            risk_warnings.append("换手率过高，警惕投机风险")
        if short_term.oversold:
            risk_warnings.append("技术面超卖，可能有反弹")
        if short_term.overbought:
            risk_warnings.append("技术面超买，注意回调风险")
        if "第四阶段" in current_stage or "成熟期" in current_stage or "D点" in n_position:
            risk_warnings.append("处于D点阶段，注意投资风险")

        if not risk_warnings:
            risk_warnings.append("暂无明显风险")

        return risk_warnings

    def get_all_signals(self, sectors_data: dict) -> List[IntegratedSignal]:
        """获取所有赛道的信号"""
        signals = []

        # 处理未来产业
        future_sectors = sectors_data.get("sectors", {}).get("future_industries", {}).get("sectors", [])
        for sector in future_sectors:
            signal = self.get_sector_signal(
                sector.get("id", ""),
                sector.get("name", ""),
                sector.get("current_stage", ""),
                sector.get("n_shaped_position", "")
            )
            signals.append(signal)

        # 处理已有赛道
        existing_sectors = sectors_data.get("sectors", {}).get("existing_tracks", {}).get("sectors", [])
        for sector in existing_sectors:
            signal = self.get_sector_signal(
                sector.get("id", ""),
                sector.get("name", ""),
                sector.get("current_stage", ""),
                sector.get("n_shaped_position", "")
            )
            signals.append(signal)

        return signals

    def generate_dashboard_data(self, sectors_data: dict) -> dict:
        """生成Dashboard数据（双策略版本）"""
        signals = self.get_all_signals(sectors_data)

        # 统计长期信号数量
        long_term_counts = {
            "强烈买入": 0,
            "买入": 0,
            "持有": 0,
            "观望": 0,
            "回避": 0
        }

        # 统计短期信号数量
        short_term_counts = {
            "买入": 0,
            "卖出": 0,
            "观望": 0,
            "博弈买入": 0,
            "高风险博弈": 0
        }

        for signal in signals:
            long_term_counts[signal.long_term_signal] = long_term_counts.get(signal.long_term_signal, 0) + 1
            short_term_counts[signal.short_term_signal] = short_term_counts.get(signal.short_term_signal, 0) + 1

        # 找出最值得关注的赛道（强烈买入或回避、或博弈买入）
        attention_sectors = [
            s for s in signals
            if s.long_term_signal in ["强烈买入", "回避"] or "博弈" in s.short_term_signal
        ][:5]

        return {
            "generated_at": datetime.now().isoformat(),
            "total_sectors": len(signals),
            "long_term_distribution": long_term_counts,
            "short_term_distribution": short_term_counts,
            "attention_sectors": [
                {
                    "id": s.sector_id,
                    "name": s.sector_name,
                    "long_term_signal": s.long_term_signal,
                    "short_term_signal": s.short_term_signal,
                    "strategy_advice": s.strategy_advice
                }
                for s in attention_sectors
            ],
            "signals": [
                {
                    "id": s.sector_id,
                    "name": s.sector_name,
                    "current_stage": s.current_stage,
                    "n_position": s.n_position,
                    "long_term_signal": s.long_term_signal,
                    "short_term_signal": s.short_term_signal,
                    "strategy_advice": s.strategy_advice,
                    "risk_warnings": s.risk_warning,
                    "penetration": {
                        "current_rate": s.penetration.current_rate,
                        "signal_level": s.penetration.signal_level,
                        "c_distance": s.penetration.c_point_distance
                    } if s.penetration else None,
                    "sentiment": {
                        "score": s.sentiment.sentiment_score,
                        "signal_level": s.sentiment.signal_level,
                        "hot_topics": s.sentiment.hot_topics
                    } if s.sentiment else None,
                    "capital": {
                        "main_inflow": s.capital.net_inflow_main,
                        "signal_level": s.capital.signal_level,
                        "turnover": s.capital.turnover_rate
                    } if s.capital else None,
                    "short_term": {
                        "rsi": s.short_term.rsi,
                        "bb_position": s.short_term.bb_position,
                        "sentiment_index": s.short_term.sentiment_index,
                        "signal_level": s.short_term.signal_level,
                        "oversold": s.short_term.oversold,
                        "overbought": s.short_term.overbought
                    } if s.short_term else None,
                    "update_time": s.update_time
                }
                for s in signals
            ]
        }


if __name__ == "__main__":
    # 测试信号监控
    monitor = SignalMonitor()

    # 测试单个赛道信号
    signal = monitor.get_sector_signal("hbm", "HBM（高带宽内存）", "1-100成长期", "B-C阶段")
    print(f"\n【{signal.sector_name}】")
    print(f"综合信号: {signal.overall_signal} (置信度: {signal.confidence:.2f})")
    print(f"操作建议: {signal.action_advice}")
    print(f"风险提示: {', '.join(signal.risk_warning)}")
    print(f"\n渗透率: {signal.penetration.current_rate}% (C点距离: {signal.penetration.c_point_distance:.1f}%)")
    print(f"舆情: {signal.sentiment.signal_level} (评分: {signal.sentiment.sentiment_score:.2f})")
    print(f"资金: {signal.capital.signal_level} (主力净流入: {signal.capital.net_inflow_main}亿元)")
