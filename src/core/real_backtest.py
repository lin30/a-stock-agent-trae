"""
真实回测引擎 (RealBacktestEngine)
基于真实历史数据的向量化回测框架
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Callable, List, Optional
from src.utils.market_data import MarketDataFetcher

class RealBacktestEngine:
    """
    真实回测引擎
    
    支持传入自定义策略函数，基于akshare历史数据进行回测。
    """
    
    def __init__(self, initial_capital: float = 100000.0, commission: float = 0.0003):
        """
        初始化回测引擎
        
        Args:
            initial_capital: 初始资金
            commission: 交易费率 (默认万三)
        """
        self.initial_capital = initial_capital
        self.commission = commission
        self.data_fetcher = MarketDataFetcher()

    def run(self, 
            symbol: str, 
            strategy_func: Callable[[pd.DataFrame], pd.Series], 
            start_date: str = "20200101", 
            end_date: str = None) -> Dict[str, Any]:
        """
        运行回测
        
        Args:
            symbol: 股票代码
            strategy_func: 策略函数，接收DataFrame，返回信号Series (1买入, -1卖出, 0持有)
            start_date: 开始日期
            end_date: 结束日期
            
        Returns:
            回测结果字典
        """
        # 1. 获取数据
        print(f"正在获取 {symbol} 历史数据...")
        df = self.data_fetcher.get_history_with_indicators(symbol, start_date, end_date)
        
        if df.empty:
            return {"error": "未获取到数据"}
        
        # 2. 生成信号
        # 策略函数返回的是目标持仓信号 (1: 持仓, 0: 空仓)
        # 或者交易信号 (1: 买入, -1: 卖出)
        # 这里约定 strategy_func 返回目标持仓状态 (1: 满仓, 0: 空仓)
        try:
            position_signal = strategy_func(df)
        except Exception as e:
            return {"error": f"策略执行失败: {e}"}
        
        # 对齐索引
        df["position"] = position_signal
        
        # 3. 计算收益
        # 每日收益率
        df["pct_change"] = df["收盘"].pct_change().fillna(0)
        
        # 策略收益率 = 昨天的持仓 * 今天的涨跌幅
        # shift(1)是因为今天的收益是由昨天的持仓决定的
        df["strategy_ret"] = df["position"].shift(1) * df["pct_change"]
        
        # 扣除手续费
        # 交易发生时：持仓发生变化
        df["trade"] = df["position"].diff().abs()
        df["cost"] = df["trade"] * self.commission
        df["strategy_ret_net"] = df["strategy_ret"] - df["cost"]
        
        # 4. 计算资金曲线
        df["equity_curve"] = (1 + df["strategy_ret_net"]).cumprod() * self.initial_capital
        
        # 5. 计算统计指标
        stats = self._calculate_stats(df)
        
        return {
            "symbol": symbol,
            "stats": stats,
            "equity_curve": df["equity_curve"].tolist(),
            "dates": df.index.strftime("%Y-%m-%d").tolist(),
            "data": df
        }

    def _calculate_stats(self, df: pd.DataFrame) -> Dict[str, float]:
        """计算回测统计指标"""
        total_ret = df["equity_curve"].iloc[-1] / self.initial_capital - 1
        
        # 年化收益率
        days = (df.index[-1] - df.index[0]).days
        if days > 0:
            annual_ret = (1 + total_ret) ** (365 / days) - 1
        else:
            annual_ret = 0
            
        # 最大回撤
        roll_max = df["equity_curve"].cummax()
        drawdown = (df["equity_curve"] - roll_max) / roll_max
        max_drawdown = drawdown.min()
        
        # 夏普比率 (假设无风险利率 3%)
        risk_free_rate = 0.03
        excess_ret = df["strategy_ret_net"] - risk_free_rate / 252
        if excess_ret.std() > 0:
            sharpe = (excess_ret.mean() / excess_ret.std()) * (252 ** 0.5)
        else:
            sharpe = 0
            
        # 胜率 (日胜率)
        win_days = len(df[df["strategy_ret_net"] > 0])
        total_days = len(df[df["position"].shift(1) > 0]) # 只统计持仓天数
        win_rate = win_days / total_days if total_days > 0 else 0
        
        return {
            "total_return": total_ret,
            "annual_return": annual_ret,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe,
            "win_rate": win_rate
        }

# ========== 预置策略示例 ==========

def double_ma_strategy(df: pd.DataFrame, short_window=20, long_window=60) -> pd.Series:
    """
    双均线策略
    MA20 > MA60 -> 持仓 (1)
    MA20 < MA60 -> 空仓 (0)
    """
    # 确保有MA数据
    if "MA20" not in df.columns:
        df["MA20"] = df["收盘"].rolling(window=20).mean()
    if "MA60" not in df.columns:
        df["MA60"] = df["收盘"].rolling(window=60).mean()
        
    signal = np.where(df["MA20"] > df["MA60"], 1, 0)
    return pd.Series(signal, index=df.index)

def valuation_strategy(df: pd.DataFrame, pe_threshold=50) -> pd.Series:
    """
    低估值策略
    PE分位 < 50% -> 持仓
    """
    if "pe_percentile" not in df.columns:
        return pd.Series(0, index=df.index)
        
    signal = np.where(df["pe_percentile"] < pe_threshold, 1, 0)
    return pd.Series(signal, index=df.index)

def combined_strategy(df: pd.DataFrame) -> pd.Series:
    """
    组合策略：双均线 + 低估值
    买入：MA20 > MA60 且 PE分位 < 50
    """
    ma_signal = double_ma_strategy(df)
    val_signal = valuation_strategy(df)
    
    # 两个条件都满足才持仓
    signal = ma_signal & val_signal
    return signal
