"""
策略验证脚本
演示如何使用真实数据回测引擎验证策略
"""
import sys
import os
# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.real_backtest import RealBacktestEngine, combined_strategy, double_ma_strategy

def run_verification(symbol: str, name: str):
    print(f"\n{'='*60}")
    print(f"正在验证策略: {name} ({symbol})")
    print(f"{'='*60}")
    
    engine = RealBacktestEngine()
    
    # 运行组合策略 (双均线 + 低估值)
    print("策略逻辑: 当 MA20 > MA60 且 PE分位 < 50% 时持仓")
    result = engine.run(symbol, combined_strategy, start_date="20200101")
    
    if "error" in result:
        print(f"回测失败: {result['error']}")
        return
        
    stats = result["stats"]
    print("\n【回测结果】")
    print(f"  总收益率: {stats['total_return']*100:.2f}%")
    print(f"  年化收益: {stats['annual_return']*100:.2f}%")
    print(f"  最大回撤: {stats['max_drawdown']*100:.2f}%")
    print(f"  夏普比率: {stats['sharpe_ratio']:.2f}")
    print(f"  持仓胜率: {stats['win_rate']*100:.2f}%")
    
    # 对比基准 (简单的买入持有)
    print("\n【基准对比 (买入持有)】")
    df = result["data"]
    benchmark_ret = df["收盘"].iloc[-1] / df["收盘"].iloc[0] - 1
    print(f"  基准收益: {benchmark_ret*100:.2f}%")
    
    if stats['total_return'] > benchmark_ret:
        print("\n✅ 策略跑赢基准")
    else:
        print("\n❌ 策略跑输基准")

if __name__ == "__main__":
    # 验证 贵州茅台
    run_verification("600519", "贵州茅台")
    
    # 验证 宁德时代
    run_verification("300750", "宁德时代")
