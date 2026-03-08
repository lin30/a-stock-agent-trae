#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
科技赛道实时跟踪模块
通过AKShare等数据源实时捕捉赛道状态
"""

import akshare as ak
import pandas as pd
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import requests
import time


@dataclass
class SectorSignal:
    """赛道信号"""
    signal_type: str  # breakout, breakout_confirm, correction, peak, crash
    strength: float   # 0-1, 信号强度
    description: str
    timestamp: str
    source: str


@dataclass
class SectorStatus:
    """赛道状态"""
    sector_id: str
    sector_name: str
    current_stage: str  # 四阶段
    n_shaped_position: str  # A-B-C-D位置

    # 实时指标
    valuation_level: float  # 估值水平（0-1，1=极度高估）
    sentiment_score: float  # 情绪得分（0-1）
    fund_flow: float  # 资金流向（正数流入，负数流出）
    news_heat: float  # 新闻热度（0-1）

    # 关键信号
    signals: List[SectorSignal]

    # 投资建议
    action: str  # buy, hold, sell, avoid
    position: str  # 建议仓位
    reasoning: str

    # 更新时间
    updated_at: str


class SectorDataCollector:
    """赛道数据采集器"""

    def __init__(self):
        self.ak_available = self._check_akshare()
        self.concept_map = self._load_concept_mapping()

    def _check_akshare(self) -> bool:
        """检查AKShare是否可用"""
        try:
            import akshare as ak
            ak.stock_zh_a_spot_df()
            return True
        except Exception as e:
            print(f"AKShare不可用: {e}")
            return False

    def _load_concept_mapping(self) -> Dict[str, str]:
        """加载概念板块映射"""
        return {
            # AI相关
            "ai": "人工智能",
            "ai_chip": "AI芯片",
            "cpo": "CPO概念",
            "robot": "机器人概念",
            "humanoid_robot": "人形机器人",

            # 新能源
            "photovoltaic": "光伏",
            "energy_storage": "储能",
            "solid_state_battery": "固态电池",
            "wind_power": "风电",
            "ev": "新能源汽车",
            "lithium": "锂矿",

            # 未来产业
            "bci": "脑机接口",
            "fusion": "可控核聚变",
            "quantum": "量子科技",
            "commercial_space": "商业航天",
            "low_altitude": "低空经济",

            # 半导体
            "semiconductor": "半导体",
            "semi_equipment": "半导体设备",
            "semi_material": "半导体材料",

            # 通信
            "5g": "5G",
            "6g": "6G",
            "satellite": "卫星互联网"
        }

    def get_concept_stocks(self, concept_name: str) -> pd.DataFrame:
        """获取概念板块成分股"""
        if not self.ak_available:
            return pd.DataFrame()

        try:
            # 尝试多种方式获取概念股
            methods = [
                lambda: ak.stock_board_concept_cons_em(symbol=concept_name),
                lambda: ak.stock_board_concept_name_em(),
            ]

            for method in methods:
                try:
                    df = method()
                    if df is not None and not df.empty:
                        return df
                except Exception:
                    continue

            return pd.DataFrame()
        except Exception as e:
            print(f"获取概念股失败 {concept_name}: {e}")
            return pd.DataFrame()

    def get_concept_performance(self, concept_name: str) -> Dict:
        """获取概念板块表现"""
        if not self.ak_available:
            return {}

        try:
            # 获取概念板块实时行情
            df = ak.stock_board_concept_name_em()
            if df is not None and not df.empty:
                concept_row = df[df['板块名称'].str.contains(concept_name, na=False)]
                if not concept_row.empty:
                    row = concept_row.iloc[0]
                    return {
                        'name': row.get('板块名称', ''),
                        'latest_price': row.get('最新价', 0),
                        'change_pct': row.get('涨跌幅', 0),
                        'volume': row.get('成交量', 0),
                        'amount': row.get('成交额', 0),
                        'pe_ratio': row.get('市盈率', 0),
                    }
        except Exception as e:
            print(f"获取概念表现失败 {concept_name}: {e}")

        return {}

    def get_sector_stocks_performance(self, stock_list: List[str]) -> Dict:
        """获取赛道成分股表现"""
        if not self.ak_available:
            return {}

        try:
            # 获取A股实时行情
            df = ak.stock_zh_a_spot_df()
            if df is None or df.empty:
                return {}

            # 过滤指定股票
            sector_df = df[df['代码'].isin(stock_list)]

            if sector_df.empty:
                return {}

            # 计算赛道整体指标
            avg_change = sector_df['涨跌幅'].mean()
            avg_pe = sector_df['市盈率-动态'].mean()
            total_amount = sector_df['成交额'].sum()
            up_count = len(sector_df[sector_df['涨跌幅'] > 0])
            down_count = len(sector_df[sector_df['涨跌幅'] < 0])

            return {
                'avg_change_pct': float(avg_change) if pd.notna(avg_change) else 0,
                'avg_pe': float(avg_pe) if pd.notna(avg_pe) else 0,
                'total_amount': float(total_amount) if pd.notna(total_amount) else 0,
                'up_count': int(up_count),
                'down_count': int(down_count),
                'stock_count': len(sector_df),
                'strong_stocks': sector_df.nlargest(5, '涨跌幅')[['代码', '名称', '涨跌幅']].to_dict('records')
            }
        except Exception as e:
            print(f"获取成分股表现失败: {e}")
            return {}

    def get_news_heat(self, keywords: List[str], days: int = 7) -> float:
        """获取新闻热度（简化版，实际需要新闻API）"""
        # 这里简化处理，实际可以接入新闻API
        # 返回模拟热度分数
        return 0.5


class SectorStageAnalyzer:
    """赛道阶段分析器"""

    def __init__(self, methodology_path: str = None):
        self.methodology = self._load_methodology(methodology_path)

    def _load_methodology(self, path: str) -> Dict:
        """加载投资方法论"""
        if path:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载方法论失败: {e}")

        # 默认方法论
        return {
            "four_stages": {
                "stage_1": {"name": "巨头阶段", "signals": ["爆款出现", "巨头入局"]},
                "stage_2": {"name": "基础设施", "signals": ["资本开支", "产能扩张"]},
                "stage_3": {"name": "产业链", "signals": ["供应链形成", "技术扩散"]},
                "stage_4": {"name": "供需缺口", "signals": ["产能瓶颈", "价格上涨"]}
            },
            "n_shaped": {
                "A": {"name": "起点", "signals": ["0-1突破"]},
                "B": {"name": "第一拐点", "signals": ["估值见顶", "分歧出现"]},
                "C": {"name": "关键点", "signals": ["业绩释放", "估值调整结束"]},
                "D": {"name": "终点", "signals": ["共识极端", "估值透支"]}
            }
        }

    def analyze_stage(self, sector_data: Dict, performance: Dict, news_heat: float) -> Tuple[str, str]:
        """分析赛道所处阶段"""
        # 渗透率判断
        penetration = sector_data.get('penetration_rate', '0%')
        penetration_num = self._parse_percentage(penetration)

        # 估值判断
        avg_pe = performance.get('avg_pe', 0)

        # 涨跌幅判断
        avg_change = performance.get('avg_change_pct', 0)

        # 成交量判断
        total_amount = performance.get('total_amount', 0)

        # 四阶段判断
        if penetration_num < 1:
            four_stage = "第一阶段（巨头）"
        elif penetration_num < 5:
            four_stage = "第二阶段（基础设施）"
        elif penetration_num < 20:
            four_stage = "第三阶段（产业链）"
        else:
            four_stage = "第四阶段（供需缺口）"

        # N字型判断
        if avg_pe > 50 and avg_change > 5:
            n_position = "A点附近（拔估值）"
        elif avg_pe > 30 and avg_change < -5:
            n_position = "B-C阶段（杀估值）"
        elif avg_pe < 30 and avg_change > 3:
            n_position = "C点附近（业绩释放）"
        elif avg_pe < 20 and avg_change < 0:
            n_position = "D点附近（估值透支）"
        else:
            n_position = "无法判断"

        return four_stage, n_position

    def _parse_percentage(self, pct_str: str) -> float:
        """解析百分比字符串"""
        try:
            return float(pct_str.replace('%', ''))
        except:
            return 0.0


class SectorTracker:
    """赛道跟踪器主类"""

    def __init__(self, data_path: str = None):
        self.data_path = data_path or "data/methodologies/tech_sectors_extended.json"
        self.collector = SectorDataCollector()
        self.analyzer = SectorStageAnalyzer()
        self.sectors_data = self._load_sectors_data()

    def _load_sectors_data(self) -> Dict:
        """加载赛道数据"""
        try:
            with open(self.data_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载赛道数据失败: {e}")
            return {}

    def track_sector(self, sector_id: str, sector_info: Dict) -> SectorStatus:
        """跟踪单个赛道"""
        print(f"\n=== 跟踪赛道: {sector_info.get('name', sector_id)} ===")

        # 获取成分股表现
        leading_stocks = sector_info.get('leading_stocks', {})
        a_shares = leading_stocks.get('a_shares', [])
        a_shares_related = leading_stocks.get('a_shares_related', [])
        all_stocks = a_shares + a_shares_related

        performance = {}
        if all_stocks:
            # 提取股票代码（简化处理，实际需要更复杂的映射）
            performance = self.collector.get_sector_stocks_performance(all_stocks)

        # 分析阶段
        four_stage, n_position = self.analyzer.analyze_stage(
            sector_info, performance, news_heat=0.5
        )

        # 判断投资建议
        action, position, reasoning = self._generate_advice(
            sector_info, four_stage, n_position, performance
        )

        # 收集信号
        signals = self._collect_signals(sector_info, performance)

        return SectorStatus(
            sector_id=sector_id,
            sector_name=sector_info.get('name', ''),
            current_stage=four_stage,
            n_shaped_position=n_position,
            valuation_level=self._calculate_valuation_level(performance),
            sentiment_score=self._calculate_sentiment(performance),
            fund_flow=performance.get('avg_change_pct', 0) / 100,
            news_heat=0.5,
            signals=signals,
            action=action,
            position=position,
            reasoning=reasoning,
            updated_at=datetime.now().isoformat()
        )

    def _generate_advice(self, sector_info: Dict, stage: str, n_pos: str, perf: Dict) -> Tuple[str, str, str]:
        """生成投资建议"""
        current_action = sector_info.get('action', '')

        # 根据N字型位置判断
        if 'C点' in n_pos:
            return 'buy', '30-50%', 'C点确认，业绩释放开始，敢于重仓'
        elif 'A点' in n_pos:
            return 'hold', '5-10%', '爆款出现，小仓位试水'
        elif 'B-C' in n_pos:
            return 'hold', '10-20%', '估值回调，坚守核心，等待C点'
        elif 'D点' in n_pos:
            return 'sell', '0-5%', '估值透支，逐步减仓'
        else:
            # 根据赛道当前状态
            if '观察' in current_action:
                return 'avoid', '0%', '观察为主，等待突破信号'
            elif '配置' in current_action:
                return 'buy', '10-20%', current_action
            else:
                return 'hold', '10%', '持续观察'

    def _collect_signals(self, sector_info: Dict, performance: Dict) -> List[SectorSignal]:
        """收集信号"""
        signals = []
        avg_change = performance.get('avg_change_pct', 0)

        # 涨跌幅信号
        if avg_change > 5:
            signals.append(SectorSignal(
                signal_type='breakout',
                strength=min(avg_change / 10, 1),
                description=f'板块大涨{avg_change:.2f}%，可能有突破',
                timestamp=datetime.now().isoformat(),
                source='price_action'
            ))
        elif avg_change < -5:
            signals.append(SectorSignal(
                signal_type='correction',
                strength=min(abs(avg_change) / 10, 1),
                description=f'板块大跌{avg_change:.2f}%，注意风险',
                timestamp=datetime.now().isoformat(),
                source='price_action'
            ))

        return signals

    def _calculate_valuation_level(self, performance: Dict) -> float:
        """计算估值水平"""
        pe = performance.get('avg_pe', 0)
        if pe <= 0:
            return 0.5
        # PE越高，估值水平越高
        return min(max(pe / 100, 0), 1)

    def _calculate_sentiment(self, performance: Dict) -> float:
        """计算情绪得分"""
        up_count = performance.get('up_count', 0)
        down_count = performance.get('down_count', 0)
        total = up_count + down_count
        if total == 0:
            return 0.5
        return up_count / total

    def track_all_sectors(self) -> List[SectorStatus]:
        """跟踪所有赛道"""
        results = []

        # 跟踪未来产业
        future_sectors = self.sectors_data.get('sectors', {}).get('future_industries', {}).get('sectors', [])
        for sector in future_sectors:
            status = self.track_sector(sector['id'], sector)
            results.append(status)

        # 跟踪已有赛道
        existing_sectors = self.sectors_data.get('sectors', {}).get('existing_tracks', {}).get('sectors', [])
        for sector in existing_sectors:
            status = self.track_sector(sector['id'], sector)
            results.append(status)

        return results

    def generate_report(self) -> Dict:
        """生成跟踪报告"""
        print("\n" + "="*60)
        print("科技赛道跟踪报告")
        print("="*60)

        statuses = self.track_all_sectors()

        report = {
            'generated_at': datetime.now().isoformat(),
            'total_sectors': len(statuses),
            'sectors': []
        }

        for status in statuses:
            sector_report = {
                'name': status.sector_name,
                'stage': status.current_stage,
                'n_position': status.n_shaped_position,
                'action': status.action,
                'position': status.position,
                'reasoning': status.reasoning,
                'valuation_level': status.valuation_level,
                'sentiment_score': status.sentiment_score,
                'signals': [asdict(s) for s in status.signals]
            }
            report['sectors'].append(sector_report)

            # 打印摘要
            print(f"\n【{status.sector_name}】")
            print(f"  阶段: {status.current_stage}")
            print(f"  N位置: {status.n_shaped_position}")
            print(f"  建议: {status.action} ({status.position})")
            print(f"  理由: {status.reasoning}")

        return report


def main():
    """主函数"""
    tracker = SectorTracker()
    report = tracker.generate_report()

    # 保存报告
    output_path = f"data/sector_tracker_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n报告已保存至: {output_path}")

    return report


if __name__ == '__main__':
    main()
