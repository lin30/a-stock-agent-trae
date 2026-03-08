"""
通用投资方法论框架
自上而下的分析体系：宏观 → 政策 → 行业 → 个股
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class MarketCycle(Enum):
    """市场周期"""
    BULL = "牛市"
    BEAR = "熊市"
    CONSOLIDATION = "震荡市"
    TRANSITION = "转换期"


class InvestmentStyle(Enum):
    """投资风格"""
    GROWTH = "成长"
    VALUE = "价值"
    CYCLICAL = "周期"
    DEFENSIVE = "防御"


@dataclass
class MacroIndicators:
    """宏观经济指标"""
    # 经济增长
    gdp_growth: Optional[float] = None       # GDP增长率
    pmi_manufacturing: Optional[float] = None  # 制造业PMI
    pmi_service: Optional[float] = None      # 服务业PMI

    # 通胀
    cpi: Optional[float] = None              # CPI同比
    ppi: Optional[float] = None              # PPI同比

    # 货币政策
    interest_rate: Optional[float] = None    # LPR利率
    reserve_ratio: Optional[float] = None    # 存准率
    shibor: Optional[float] = None           # SHIBOR

    # 流动性
    m2_growth: Optional[float] = None        # M2增速
    social_financing: Optional[float] = None  # 社融增速

    # 汇率
    usdcny: Optional[float] = None           # 美元兑人民币

    def assess_economy(self) -> Dict[str, Any]:
        """评估经济状况"""
        signals = {
            "trend": [],
            "risks": [],
            "opportunities": []
        }

        # 经济增长判断
        if self.gdp_growth and self.gdp_growth > 6:
            signals["trend"].append("经济快速增长")
            signals["opportunities"].append("周期性行业受益")
        elif self.gdp_growth and self.gdp_growth < 5:
            signals["trend"].append("经济增速放缓")
            signals["risks"].append("企业盈利压力")

        # PMI判断
        if self.pmi_manufacturing:
            if self.pmi_manufacturing > 50:
                signals["opportunities"].append("制造业景气扩张")
            else:
                signals["risks"].append("制造业景气收缩")

        # 通胀判断
        if self.cpi:
            if self.cpi > 3:
                signals["risks"].append("通胀压力，政策收紧风险")
            elif self.cpi < 1:
                signals["risks"].append("通缩风险")
                signals["opportunities"].append("宽松货币政策预期")

        # 流动性判断
        if self.m2_growth and self.m2_growth > 10:
            signals["opportunities"].append("流动性充裕，利好股市")
        elif self.m2_growth and self.m2_growth < 8:
            signals["risks"].append("流动性偏紧")

        return signals

    def determine_market_cycle(self) -> MarketCycle:
        """判断市场周期"""
        # 简化判断逻辑
        bull_signals = 0
        bear_signals = 0

        if self.pmi_manufacturing and self.pmi_manufacturing > 51:
            bull_signals += 1
        elif self.pmi_manufacturing and self.pmi_manufacturing < 49:
            bear_signals += 1

        if self.m2_growth and self.m2_growth > 10:
            bull_signals += 1
        elif self.m2_growth and self.m2_growth < 8:
            bear_signals += 1

        if bull_signals > bear_signals:
            return MarketCycle.BULL
        elif bear_signals > bull_signals:
            return MarketCycle.BEAR
        else:
            return MarketCycle.CONSOLIDATION

    def recommend_investment_style(self) -> InvestmentStyle:
        """推荐投资风格"""
        cycle = self.determine_market_cycle()

        if cycle == MarketCycle.BULL:
            # 牛市：偏好成长
            return InvestmentStyle.GROWTH
        elif cycle == MarketCycle.BEAR:
            # 熊市：偏好防御
            return InvestmentStyle.DEFENSIVE
        elif cycle == MarketCycle.CONSOLIDATION:
            # 震荡市：偏好价值
            return InvestmentStyle.VALUE
        else:
            return InvestmentStyle.CYCLICAL


@dataclass
class PolicyIndicators:
    """政策指标"""
    # 财政政策
    fiscal_stance: str = ""                 # 财政政策立场：积极/稳健/紧缩
    infrastructure_investment: float = 0    # 基建投资增速
    tax_policy: str = ""                    # 税收政策动向

    # 货币政策
    monetary_stance: str = ""                # 货币政策立场：宽松/中性/收紧
    key_policy_changes: List[str] = field(default_factory=list)

    # 产业政策
    supported_industries: List[str] = field(default_factory=list)  # 支持产业
    restricted_industries: List[str] = field(default_factory=list) # 限制产业

    # 重大政策
    major_policies: List[Dict[str, str]] = field(default_factory=list)

    def analyze_policy_impact(self, industry: str) -> Dict[str, Any]:
        """分析政策对特定行业的影响"""
        impact = {
            "support_level": "中性",
            "positive_factors": [],
            "negative_factors": [],
            "key_policies": []
        }

        # 检查是否是支持产业
        for supported in self.supported_industries:
            if supported.lower() in industry.lower() or industry.lower() in supported.lower():
                impact["support_level"] = "强支持"
                impact["positive_factors"].append(f"纳入国家产业支持目录：{supported}")

        # 检查是否是限制产业
        for restricted in self.restricted_industries:
            if restricted.lower() in industry.lower() or industry.lower() in restricted.lower():
                impact["support_level"] = "限制"
                impact["negative_factors"].append(f"纳入监管限制目录：{restricted}")

        return impact


@dataclass
class IndustryFundamentals:
    """行业基本面"""
    # 盈利能力
    revenue_growth: float = 0               # 营收增速
    profit_growth: float = 0                # 利润增速
    roe: float = 0                          # ROE
    gross_margin: float = 0                 # 毛利率

    # 估值
    pe_percentile: float = 0                # PE历史分位数
    pb_percentile: float = 0                # PB历史分位数

    # 景气度
    prosperity_index: float = 0             # 景气指数 (0-100)
    capacity_utilization: float = 0         # 产能利用率

    # 供需
    demand_growth: float = 0                # 需求增速
    supply_growth: float = 0                # 供给增速

    def calculate_score(self, style: InvestmentStyle) -> float:
        """根据投资风格计算行业得分"""
        score = 50  # 基础分

        if style == InvestmentStyle.GROWTH:
            # 成长风格：看重增速
            score += (self.revenue_growth * 5)
            score += (self.profit_growth * 3)
            score += (self.prosperity_index / 2)
            score -= (self.pe_percentile / 5)  # 估值越低越好

        elif style == InvestmentStyle.VALUE:
            # 价值风格：看重估值
            score += (100 - self.pe_percentile) / 2
            score += (100 - self.pb_percentile) / 2
            score += (self.roe * 2)
            score += (self.gross_margin / 2)

        elif style == InvestmentStyle.CYCLICAL:
            # 周期风格：看重景气度
            score += (self.prosperity_index)
            score += (self.capacity_utilization * 0.5)
            score += (self.demand_growth - self.supply_growth) * 10

        elif style == InvestmentStyle.DEFENSIVE:
            # 防御风格：看重稳定性
            score += (self.roe * 3)
            score += (self.gross_margin)
            score -= (self.pe_percentile / 10)
            score += (100 - self.pe_percentile) / 3

        return max(0, min(100, score))  # 限制在0-100


@dataclass
class InvestmentMethodology:
    """投资方法论框架"""

    @staticmethod
    def analyze_industry(
        industry: str,
        macro: MacroIndicators,
        policy: PolicyIndicators,
        fundamentals: IndustryFundamentals
    ) -> Dict[str, Any]:
        """
        综合分析行业投资价值

        Args:
            industry: 行业名称
            macro: 宏观经济指标
            policy: 政策指标
            fundamentals: 行业基本面

        Returns:
            分析报告
        """
        # 1. 宏观分析
        macro_signals = macro.assess_economy()
        market_cycle = macro.determine_market_cycle()
        recommended_style = macro.recommend_investment_style()

        # 2. 政策分析
        policy_impact = policy.analyze_policy_impact(industry)

        # 3. 基本面评分
        fundamentals_score = fundamentals.calculate_score(recommended_style)

        # 4. 综合评分
        total_score = fundamentals_score

        # 政策加分/减分
        if policy_impact["support_level"] == "强支持":
            total_score += 15
        elif policy_impact["support_level"] == "支持":
            total_score += 8
        elif policy_impact["support_level"] == "限制":
            total_score -= 20

        # 宏观加分/减分
        if market_cycle == MarketCycle.BULL:
            total_score += 5
        elif market_cycle == MarketCycle.BEAR:
            total_score -= 5

        # 5. 生成建议
        if total_score >= 70:
            recommendation = "强烈推荐"
        elif total_score >= 55:
            recommendation = "推荐"
        elif total_score >= 40:
            recommendation = "中性"
        elif total_score >= 25:
            recommendation = "谨慎"
        else:
            recommendation = "回避"

        return {
            "industry": industry,
            "market_cycle": market_cycle.value,
            "recommended_style": recommended_style.value,
            "fundamentals_score": round(fundamentals_score, 1),
            "policy_support": policy_impact["support_level"],
            "total_score": round(max(0, min(100, total_score)), 1),
            "recommendation": recommendation,

            "macro_analysis": {
                "signals": macro_signals,
                "current_cycle": market_cycle.value
            },

            "policy_analysis": {
                "support_level": policy_impact["support_level"],
                "positive_factors": policy_impact["positive_factors"],
                "negative_factors": policy_impact["negative_factors"]
            },

            "fundamentals_analysis": {
                "revenue_growth": fundamentals.revenue_growth,
                "profit_growth": fundamentals.profit_growth,
                "roe": fundamentals.roe,
                "pe_percentile": fundamentals.pe_percentile,
                "prosperity_index": fundamentals.prosperity_index
            },

            "investment_suggestion": {
                "timing": InvestmentMethodology._assess_timing(market_cycle, fundamentals),
                "position": InvestmentMethodology._suggest_position(total_score),
                "holding_period": InvestmentMethodology._suggest_period(recommended_style)
            }
        }

    @staticmethod
    def _assess_timing(cycle: MarketCycle, fundamentals: IndustryFundamentals) -> str:
        """评估买入时机"""
        if cycle == MarketCycle.BULL and fundamentals.prosperity_index > 60:
            return "适宜立即买入"
        elif cycle == MarketCycle.BEAR and fundamentals.pe_percentile < 20:
            return "左侧布局机会"
        elif cycle == MarketCycle.CONSOLIDATION:
            return "逢低分批买入"
        else:
            return "观望等待"

    @staticmethod
    def _suggest_position(score: float) -> str:
        """建议仓位"""
        if score >= 70:
            return "重仓 (20-30%)"
        elif score >= 55:
            return "标配 (10-15%)"
        elif score >= 40:
            return "轻仓 (5-10%)"
        else:
            return "空仓或微量 (0-3%)"

    @staticmethod
    def _suggest_period(style: InvestmentStyle) -> str:
        """建议持有周期"""
        if style == InvestmentStyle.GROWTH:
            return "中长期 (6-18个月)"
        elif style == InvestmentStyle.VALUE:
            return "中长期 (12-24个月)"
        elif style == InvestmentStyle.CYCLICAL:
            return "中短期 (3-9个月)"
        else:  # DEFENSIVE
            return "长期 (18-36个月)"


def demo_framework():
    """演示框架使用"""
    # 模拟数据
    macro = MacroIndicators(
        gdp_growth=5.2,
        pmi_manufacturing=50.2,
        cpi=0.5,
        m2_growth=8.5,
        interest_rate=3.45
    )

    policy = PolicyIndicators(
        fiscal_stance="积极",
        monetary_stance="稳健偏宽松",
        supported_industries=["新能源", "人工智能", "高端制造", "机器人"],
        major_policies=[
            {"type": "产业政策", "content": "人形机器人创新发展指导意见"},
            {"type": "财政政策", "content": "设备更新改造专项再贷款"}
        ]
    )

    fundamentals = IndustryFundamentals(
        revenue_growth=25,
        profit_growth=35,
        roe=15,
        pe_percentile=45,
        prosperity_index=75
    )

    # 分析机器人行业
    result = InvestmentMethodology.analyze_industry(
        "机器人",
        macro,
        policy,
        fundamentals
    )

    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    demo_framework()
