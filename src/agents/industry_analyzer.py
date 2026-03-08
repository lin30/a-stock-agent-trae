"""
行业投资分析系统
结合方法论框架 + 实时数据 → 生成详细行业投资报告
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.agents.methodology_framework import (
    MacroIndicators, PolicyIndicators, IndustryFundamentals,
    InvestmentMethodology, MarketCycle, InvestmentStyle
)
from src.utils.market_data import MarketDataFetcher
from src.utils.strategy_db import StrategyDatabase
from typing import Dict, List, Any, Optional
import json


class IndustryAnalyzer:
    """行业投资分析器"""

    def __init__(self):
        self.data_fetcher = MarketDataFetcher()
        self.strategy_db = StrategyDatabase()
        self._update_policies()

    def _update_policies(self):
        """更新当前政策环境（可配置）"""
        self.current_policies = PolicyIndicators(
            fiscal_stance="积极",
            monetary_stance="稳健偏宽松",
            supported_industries=[
                "人工智能", "机器人", "新能源", "半导体",
                "生物医药", "高端制造", "新材料",
                "数字经济", "低空经济", "量子科技"
            ],
            restricted_industries=[
                "房地产", "教培"
            ],
            major_policies=[
                {"type": "产业政策", "content": "新质生产力发展"},
                {"type": "产业政策", "content": "设备更新改造"},
                {"type": "货币政策", "content": "降准降息空间"}
            ]
        )

    def get_macro_data(self) -> MacroIndicators:
        """获取实时宏观数据"""
        raw_data = self.data_fetcher.get_macro_indicators()

        return MacroIndicators(
            gdp_growth=raw_data.get('gdp_growth'),
            pmi_manufacturing=raw_data.get('pmi_manufacturing'),
            cpi=raw_data.get('cpi'),
            ppi=raw_data.get('ppi'),
            interest_rate=raw_data.get('interest_rate'),
            m2_growth=raw_data.get('m2_growth'),
            usdcny=raw_data.get('usdcny')
        )

    def get_industry_fundamentals(self, industry: str) -> IndustryFundamentals:
        """
        获取行业基本面数据

        结合策略库中的研报数据 + 实时行情数据 + 历史数据
        """
        # 1. 从策略库获取行业分析
        strategies = self.strategy_db.query_by_sector(industry)
        industry_strategies = [s for s in strategies if s.report_type == "行业深度"]

        # 2. 获取成分股数据
        stocks = self.data_fetcher.get_industry_stocks(industry)

        # 3. 聚合基本面数据
        fundamentals = IndustryFundamentals(
            revenue_growth=0,
            profit_growth=0,
            roe=0,
            gross_margin=0,
            pe_percentile=50,
            pb_percentile=50,
            prosperity_index=50,
            capacity_utilization=0,
            demand_growth=0,
            supply_growth=0
        )

        if not stocks:
            # 如果没有成分股数据，使用默认值
            return fundamentals

        # 获取成分股实时数据
        stock_details = []
        for stock in stocks[:20]:  # 限制查询数量
            info = self.data_fetcher.get_stock_info(stock['code'])
            if info and info.get('price'):
                stock_details.append(info)

        if not stock_details:
            return fundamentals

        # 计算行业平均值
        pes = [s['pe'] for s in stock_details if s.get('pe')]
        pbs = [s['pb'] for s in stock_details if s.get('pb')]
        roes = [s.get('roe', 0) for s in stock_details if s.get('roe')]
        gross_margins = [s.get('gross_margin', 0) for s in stock_details if s.get('gross_margin')]
        market_caps = [s['market_cap'] for s in stock_details if s.get('market_cap')]

        # 估值分位数（更精确的计算）
        if pes:
            avg_pe = sum(pes) / len(pes)
            # 计算PE历史分位数（简化：根据当前PE水平判断）
            if avg_pe < 20:
                fundamentals.pe_percentile = 25
            elif avg_pe < 30:
                fundamentals.pe_percentile = 40
            elif avg_pe < 40:
                fundamentals.pe_percentile = 60
            else:
                fundamentals.pe_percentile = 80

        if pbs:
            avg_pb = sum(pbs) / len(pbs)
            if avg_pb < 2:
                fundamentals.pb_percentile = 25
            elif avg_pb < 3:
                fundamentals.pb_percentile = 50
            else:
                fundamentals.pb_percentile = 75

        if roes:
            avg_roe = sum(roes) / len(roes)
            fundamentals.roe = avg_roe

        if gross_margins:
            avg_gross_margin = sum(gross_margins) / len(gross_margins)
            fundamentals.gross_margin = avg_gross_margin

        # 从研报中提取数据
        if industry_strategies:
            for s in industry_strategies:
                if s.quantitative.growth_rate:
                    fundamentals.revenue_growth = max(fundamentals.revenue_growth, s.quantitative.growth_rate)
                if s.quantitative.cagr:
                    fundamentals.revenue_growth = max(fundamentals.revenue_growth, s.quantitative.cagr)
                if s.quantitative.profit_growth:
                    fundamentals.profit_growth = max(fundamentals.profit_growth, s.quantitative.profit_growth)

                # 景气指数判断
                if s.confidence == "高" and s.rating == "买入":
                    fundamentals.prosperity_index = max(fundamentals.prosperity_index, 75)
                elif s.confidence == "中" and s.rating in ["买入", "增持"]:
                    fundamentals.prosperity_index = max(fundamentals.prosperity_index, 60)
                elif s.confidence == "低" and s.rating in ["卖出", "减持"]:
                    fundamentals.prosperity_index = min(fundamentals.prosperity_index, 40)

        # 根据市场情绪调整
        overview = self.data_fetcher.get_market_overview()
        sentiment = overview.get('market_sentiment', '中性')

        if sentiment == '强势':
            fundamentals.prosperity_index = min(100, fundamentals.prosperity_index + 10)
        elif sentiment == '弱势':
            fundamentals.prosperity_index = max(0, fundamentals.prosperity_index - 10)

        # 添加供需分析（简化）
        fundamentals.demand_growth = fundamentals.revenue_growth
        fundamentals.supply_growth = 0  # 简化处理

        return fundamentals

    def analyze_industry(self, industry: str) -> Dict[str, Any]:
        """
        综合分析行业

        Args:
            industry: 行业名称

        Returns:
            详细的投资分析报告
        """
        # 1. 获取宏观数据
        macro = self.get_macro_data()

        # 2. 获取基本面数据
        fundamentals = self.get_industry_fundamentals(industry)

        # 3. 使用方法论框架分析
        analysis = InvestmentMethodology.analyze_industry(
            industry,
            macro,
            self.current_policies,
            fundamentals
        )

        # 4. 补充策略库中的研报观点
        strategies = self.strategy_db.query_by_sector(industry)
        industry_strategies = [s for s in strategies if s.report_type == "行业深度"]
        methodology_strategies = [s for s in strategies if s.report_type in ["方法论", "复盘总结"]]

        # 5. 获取方法论指导
        methodology_guidance = self._extract_methodology_guidance(industry, methodology_strategies)

        # 6. 获取成分股
        stocks = self.data_fetcher.get_industry_stocks(industry)
        stock_analysis = self._analyze_stocks(stocks[:10])  # 分析前10只

        # 7. 生成最终报告
        report = {
            **analysis,

            # 研报观点
            "research_views": {
                "total_reports": len(industry_strategies),
                "latest_views": [
                    {
                        "title": s.report_title,
                        "source": s.source,
                        "rating": s.rating,
                        "core_view": s.core_view,
                        "key_stocks": s.targets.stocks
                    }
                    for s in industry_strategies[:3]
                ] if industry_strategies else []
            },

            # 方法论指导
            "methodology_guidance": methodology_guidance,

            # 个股分析
            "top_stocks": stock_analysis,

            # 投资操作建议
            "action_plan": self._generate_action_plan(analysis, stock_analysis)
        }

        return report

    def _extract_methodology_guidance(self, industry: str, methodologies: list) -> Dict[str, Any]:
        """提取方法论指导"""
        guidance = {
            "applicable_frameworks": [],
            "key_principles": [],
            "decision_points": [],
            "historical_lessons": []
        }

        for m in methodologies:
            if m.framework.methodology_name:
                guidance["applicable_frameworks"].append({
                    "name": m.framework.methodology_name,
                    "source": m.source,
                    "core_view": m.core_view
                })

            guidance["key_principles"].extend(m.framework.core_principles)
            guidance["decision_points"].extend(m.framework.decision_points)

            if m.analogy.lessons_learned:
                guidance["historical_lessons"].extend([
                    {"source": m.report_title, "lesson": l}
                    for l in m.analogy.lessons_learned
                ])

        # 限制数量
        guidance["key_principles"] = guidance["key_principles"][:5]
        guidance["decision_points"] = guidance["decision_points"][:3]
        guidance["historical_lessons"] = guidance["historical_lessons"][:3]

        return guidance

    def _analyze_stocks(self, stocks: List[Dict]) -> List[Dict]:
        """分析个股"""
        analyzed = []

        for stock in stocks:
            info = self.data_fetcher.get_stock_info(stock['code'])
            if info and info.get('price'):
                # 计算评分
                score = 50
                if info.get('pe') and info['pe'] < 20:
                    score += 20
                elif info.get('pe') and info['pe'] > 50:
                    score -= 20

                if info.get('change_pct', 0) > 0:
                    score += 10

                analyzed.append({
                    "code": info['code'],
                    "name": info['name'],
                    "price": info['price'],
                    "change_pct": info.get('change_pct', 0),
                    "pe": info.get('pe'),
                    "pb": info.get('pb'),
                    "market_cap": info.get('market_cap'),
                    "score": min(100, max(0, score))
                })

        # 按评分排序
        analyzed.sort(key=lambda x: x['score'], reverse=True)
        return analyzed[:5]

    def _generate_action_plan(self, analysis: Dict, stocks: List[Dict]) -> Dict[str, Any]:
        """生成具体操作计划"""
        recommendation = analysis['recommendation']
        total_score = analysis['total_score']
        fundamentals = analysis['fundamentals_analysis']
        policy = analysis['policy_analysis']
        market_cycle = analysis['market_cycle']

        plan = {
            "overall_advice": recommendation,
            "timing": analysis['investment_suggestion']['timing'],
            "position": analysis['investment_suggestion']['position'],
            "holding_period": analysis['investment_suggestion']['holding_period'],

            "buy_criteria": [],
            "sell_criteria": [],
            "risk_control": [],
            "watch_list": [],
            "position_management": [],
            "stop_profit": []
        }

        # 根据评分级别设置不同的买入条件
        if total_score >= 70:
            # 强烈推荐
            plan["buy_criteria"] = [
                f"行业{policy['support_level']}状态持续",
                f"PE分位数 < {fundamentals['pe_percentile']}",
                "市场环境改善（如PMI > 50）",
                "行业景气指数 > 60",
                "营收增速 > 15%"
            ]
            plan["position_management"] = [
                "可考虑重仓配置",
                "分批建仓，首次建仓30%",
                "达到目标后加仓至50%"
            ]
        elif total_score >= 55:
            # 推荐
            plan["buy_criteria"] = [
                f"行业{policy['support_level']}状态持续",
                f"PE分位数 < {fundamentals['pe_percentile'] + 10}",
                "市场环境稳定",
                "行业景气指数 > 50"
            ]
            plan["position_management"] = [
                "中等仓位配置",
                "分批建仓，首次建仓20%",
                "达到目标后加仓至30%"
            ]
        elif total_score >= 40:
            # 中性
            plan["buy_criteria"] = [
                "行业政策无明显转向",
                "估值处于合理区间",
                "行业景气指数 > 40"
            ]
            plan["position_management"] = [
                "轻仓配置",
                "分批建仓，首次建仓10%",
                "观察后再决定是否加仓"
            ]

        # 卖出条件
        plan["sell_criteria"] = [
            "行业政策转向（从支持变为限制）",
            "估值超过历史90%分位",
            "行业景气指数下降超过20点",
            "持仓股涨幅超过50%可考虑减仓",
            "市场进入熊市周期"
        ]

        # 风险控制
        plan["risk_control"] = [
            "单只股票不超过5%仓位",
            "设置8%止损位",
            "分批建仓，避免追高",
            "定期审视持仓，每月至少一次",
            "设置止盈目标（如30%）"
        ]

        # 止盈策略
        plan["stop_profit"] = [
            "达到目标收益后分批止盈",
            "根据市场环境调整止盈目标",
            "牛市可提高止盈目标，熊市降低止盈目标"
        ]

        # 关注标的
        plan["watch_list"] = [
            {
                "code": s['code'],
                "name": s['name'],
                "current_price": s.get('price'),
                "target_price": round(s.get('price', 0) * 1.3, 2) if s.get('price') else None,
                "stop_loss": round(s.get('price', 0) * 0.92, 2) if s.get('price') else None,
                "pe": s.get('pe'),
                "score": s.get('score')
            }
            for s in stocks[:5]  # 增加到前5只
        ]

        # 根据市场周期调整策略
        if market_cycle == "熊市":
            plan["risk_control"].append("熊市期间降低仓位至30%以下")
            plan["position_management"] = ["熊市期间以防御为主，轻仓配置"]
        elif market_cycle == "牛市":
            plan["position_management"].append("牛市期间可适当提高仓位")

        return plan

    def screen_industries(self, industries: List[str] = None, min_score: float = 40) -> List[Dict]:
        """
        筛选行业

        Args:
            industries: 要筛选的行业列表，默认为常见行业
            min_score: 最低筛选分数

        Returns:
            按得分排序的行业列表
        """
        if industries is None:
            industries = [
                "机器人", "人工智能", "半导体", "新能源", "汽车",
                "医药生物", "电子", "计算机", "通信", "电力设备",
                "银行", "非银金融", "房地产", "建筑装饰", "建筑材料",
                "家用电器", "食品饮料", "纺织服饰", "轻工制造", "医药生物",
                "公用事业", "交通运输", "汽车", "机械设备", "电气设备",
                "国防军工", "计算机", "通信", "电子", "传媒",
                "钢铁", "有色金属", "化工", "采掘", "农林牧渔",
                "商业贸易", "休闲服务", "综合", "机器人", "人工智能",
                "新能源", "半导体", "光伏", "锂电池"
            ]

        results = []

        for industry in industries:
            try:
                analysis = self.analyze_industry(industry)
                # 只保留达到最低分数的行业
                if analysis['total_score'] >= min_score:
                    results.append({
                        "industry": industry,
                        "score": analysis['total_score'],
                        "recommendation": analysis['recommendation'],
                        "policy_support": analysis['policy_support'],
                        "fundamentals_score": analysis['fundamentals_score'],
                        "market_cycle": analysis['market_cycle'],
                        "recommended_style": analysis['recommended_style']
                    })
            except Exception as e:
                print(f"分析行业 {industry} 失败: {e}")

        # 按得分排序
        results.sort(key=lambda x: x['score'], reverse=True)
        return results

    def get_top_industries(self, top_n: int = 5, min_score: float = 40) -> List[Dict]:
        """
        获取排名前N的行业

        Args:
            top_n: 返回的行业数量
            min_score: 最低筛选分数

        Returns:
            排名前N的行业列表
        """
        all_industries = self.screen_industries(min_score=min_score)
        return all_industries[:top_n]

    def get_industry_rankings(self, categories: List[str] = None) -> Dict[str, List[Dict]]:
        """
        按类别获取行业排名

        Args:
            categories: 行业类别列表

        Returns:
            按类别分组的行业排名
        """
        if categories is None:
            categories = ["科技", "周期", "消费", "金融", "医药"]

        rankings = {}
        for category in categories:
            # 根据类别筛选行业
            category_industries = self._get_industries_by_category(category)
            ranked = self.screen_industries(industries=category_industries)
            rankings[category] = ranked

        return rankings

    def _get_industries_by_category(self, category: str) -> List[str]:
        """根据类别获取行业列表"""
        category_mapping = {
            "科技": ["机器人", "人工智能", "半导体", "电子", "计算机", "通信", "传媒"],
            "周期": ["钢铁", "有色金属", "化工", "采掘", "汽车", "机械设备", "电气设备"],
            "消费": ["家用电器", "食品饮料", "纺织服饰", "轻工制造", "医药生物", "商业贸易", "休闲服务"],
            "金融": ["银行", "非银金融"],
            "医药": ["医药生物"]
        }
        return category_mapping.get(category, [])

    def get_industry_recommendations(self, industries: List[str] = None, top_n: int = 5) -> Dict[str, Any]:
        """
        获取行业投资建议（统一接口）

        Args:
            industries: 要分析的行业列表，默认为常见行业
            top_n: 返回前N个推荐行业

        Returns:
            行业投资建议字典
        """
        if industries is None:
            industries = self._get_industries_by_category("科技") + \
                         self._get_industries_by_category("周期") + \
                         self._get_industries_by_category("消费") + \
                         self._get_industries_by_category("金融")

        # 获取行业排名
        ranked_industries = self.screen_industries(industries=industries)

        # 获取前N个行业的详细分析
        top_industries = ranked_industries[:top_n]
        detailed_analysis = []

        for industry_info in top_industries:
            industry = industry_info['industry']
            try:
                analysis = self.analyze_industry(industry)
                detailed_analysis.append(analysis)
            except Exception as e:
                print(f"分析行业 {industry} 失败: {e}")

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_analyzed": len(ranked_industries),
            "top_recommendations": top_industries,
            "detailed_analysis": detailed_analysis,
            "market_overview": self.data_fetcher.get_market_overview()
        }

    def get_category_recommendations(self, categories: List[str] = None) -> Dict[str, Any]:
        """
        按类别获取行业投资建议

        Args:
            categories: 行业类别列表

        Returns:
            按类别分组的行业投资建议
        """
        if categories is None:
            categories = ["科技", "周期", "消费", "金融", "医药"]

        recommendations = {}
        for category in categories:
            category_industries = self._get_industries_by_category(category)
            ranked = self.screen_industries(industries=category_industries)
            recommendations[category] = ranked

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "categories": categories,
            "recommendations": recommendations,
            "market_overview": self.data_fetcher.get_market_overview()
        }

    def demo_analyzer():
        """演示分析器"""
        analyzer = IndustryAnalyzer()

        print("=" * 70)
        print("机器人行业投资分析报告")
        print("=" * 70)

        report = analyzer.analyze_industry("机器人")

        print(f"\n【投资评级】{report['recommendation']} (综合得分: {report['total_score']})")
        print(f"【市场周期】{report['market_cycle']}")
        print(f"【推荐风格】{report['recommended_style']}")
        print(f"【政策支持】{report['policy_analysis']['support_level']}")

        print(f"\n【基本面分析】")
        fa = report['fundamentals_analysis']
        print(f"  营收增速: {fa['revenue_growth']}%")
        print(f"  PE分位: {fa['pe_percentile']}%")
        print(f"  景气指数: {fa['prosperity_index']}")

        print(f"\n【投资建议】")
        sug = report['investment_suggestion']
        print(f"  买入时机: {sug['timing']}")
        print(f"  建议仓位: {sug['position']}")
        print(f"  持有周期: {sug['holding_period']}")

        print(f"\n【操作计划】")
        action = report['action_plan']
        print(f"  买入条件: {', '.join(action['buy_criteria'][:2])}")
        print(f"  风险控制: {', '.join(action['risk_control'][:2])}")

        if action['watch_list']:
            print(f"\n【关注标的】")
            for stock in action['watch_list']:
                print(f"  {stock['name']} ({stock['code']}): "
                      f"现价={stock.get('target_price', 'N/A')}, "
                      f"止损={stock.get('stop_loss', 'N/A')}")


if __name__ == "__main__":
    demo_analyzer()
