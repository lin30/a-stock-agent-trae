"""
波段交易扫描仪 (Swing Trading Scanner)
核心理念：看长做短 —— 战略看基本面，战术做波段
"""
import sys
import os
import pandas as pd
from typing import List, Dict

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.market_data import MarketDataFetcher

# 热门科技赛道成分股 (示例)
# 实际生产中应从数据库或行业指数接口获取
SECTORS = {
    "光通信 (AI硬件)": ["300308", "300502", "300394"], # 中际旭创, 新易盛, 天孚通信
    "AI服务器 (算力)": ["601138", "002230", "000977"], # 工业富联, 科大讯飞, 浪潮信息
    "半导体设备 (国产替代)": ["603986", "002371", "688981"], # 兆易创新, 北方华创, 中芯国际
    "游戏传媒 (AI应用)": ["300418", "002555", "002602"], # 昆仑万维, 三七互娱, 世纪华通
    "新能源电池 (权重)": ["300750", "002594", "601633"], # 宁德时代, 比亚迪, 长城汽车
}

def analyze_sector(fetcher: MarketDataFetcher, sector_name: str, stock_codes: List[str]):
    """分析单个板块"""
    print(f"\n正在扫描板块: {sector_name} ...")
    
    # 构造标准格式供 MarketDataFetcher 使用
    stock_list = [{"code": code, "name": code} for code in stock_codes]
    
    # 1. 战略层：基本面体检
    fundamentals = fetcher.get_sector_fundamentals_proxy(stock_list)
    avg_growth = fundamentals.get("avg_revenue_growth", 0)
    avg_pe = fundamentals.get("avg_pe", 0)
    
    # 评级逻辑
    strategy_score = 0
    if avg_growth > 20: strategy_score += 2
    elif avg_growth > 10: strategy_score += 1
    
    if 0 < avg_pe < 40: strategy_score += 2 # 估值合理
    elif 40 <= avg_pe < 80: strategy_score += 1 # 估值略高
    
    print(f"  [战略数据] 平均营收增速: {avg_growth:.1f}%, 平均PE: {avg_pe:.1f}")
    
    # 2. 战术层：个股波段信号
    print("  [战术信号]")
    for code in stock_codes:
        # 获取个股名称
        info = fetcher.get_stock_info(code)
        name = info.get("name", code)
        price = info.get("price", 0)
        
        # 获取技术指标
        df = fetcher.get_history_with_indicators(code)
        if df.empty:
            continue
            
        last_bar = df.iloc[-1]
        ma20 = last_bar.get("MA20", 0)
        ma60 = last_bar.get("MA60", 0)
        rsi = last_bar.get("RSI14", 50)
        
        # 信号判断
        signal = "⚪ 观望"
        
        # 长期趋势判断
        trend = "↘️"
        if price > ma60: trend = "↗️"
        
        # 买点逻辑 (C点): 趋势向上 + 回踩均线 + RSI不高
        if price > ma60 and (price < ma20 * 1.05) and (price > ma60 * 0.95) and rsi < 55:
            signal = "✅ 【C点买入】 回踩企稳"
            
        # 卖点逻辑: 严重超买 或 乖离过大
        elif rsi > 80 or (price > ma20 * 1.2):
            signal = "⚠️ 【高抛预警】 情绪过热"
            
        elif price < ma60 * 0.9:
            signal = "❌ 【止损/回避】 趋势走坏"
            
        print(f"    - {name} ({code}): {trend} 现价{price:.2f} | MA20:{ma20:.2f} | RSI:{rsi:.1f} | {signal}")

def main():
    print(f"{'='*60}")
    print("🚀 '看长做短' 波段交易扫描仪启动")
    print(f"{'='*60}")
    
    fetcher = MarketDataFetcher()
    
    for sector, codes in SECTORS.items():
        try:
            analyze_sector(fetcher, sector, codes)
        except Exception as e:
            print(f"扫描板块 {sector} 出错: {e}")
            
    print(f"\n{'='*60}")
    print("扫描完成。请结合个股实际基本面进行最终决策。")

if __name__ == "__main__":
    main()
