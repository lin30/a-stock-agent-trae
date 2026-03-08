"""
策略数据模型（重构版）

移除了 InvestmentFramework（已独立为 Methodology 类），
Strategy 现在专注于存储行业深度分析和复盘总结类研报。
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
import json


class Rating(Enum):
    """评级"""
    BUY = "买入"
    OVERWEIGHT = "增持"
    HOLD = "持有"
    UNDERWEIGHT = "减持"
    SELL = "卖出"


class Confidence(Enum):
    """信心水平"""
    HIGH = "高"
    MEDIUM = "中"
    LOW = "低"


class TimeHorizon(Enum):
    """时间周期"""
    SHORT = "短期（1-3个月）"
    MEDIUM = "中期（3-12个月）"
    LONG = "长期（1年以上）"


class ReportType(Enum):
    """研报类型"""
    REVIEW = "复盘总结"         # 历史复盘、案例分析
    INDUSTRY = "行业深度"       # 行业研究、公司分析
    # 注意：已移除 "方法论" 类型，方法论现在由独立的 Methodology 类管理


@dataclass
class QuantitativeData:
    """量化数据"""
    market_size: Optional[str] = None       # 市场规模
    penetration_rate: Optional[str] = None  # 渗透率
    growth_rate: Optional[str] = None       # 增长率
    cagr: Optional[str] = None              # 复合增长率
    target_price: Optional[str] = None      # 目标价
    pe_ratio: Optional[str] = None          # PE估值
    key_metrics: Dict[str, str] = field(default_factory=dict)  # 其他关键指标


@dataclass
class HistoricalAnalogy:
    """历史类比（复盘类）"""
    reference_period: str = ""               # 参考时期
    similar_context: str = ""                # 相似背景
    key_drivers: List[str] = field(default_factory=list)     # 驱动因素
    market_performance: str = ""             # 市场表现
    lessons_learned: List[str] = field(default_factory=list) # 经验教训
    current_similarity: str = ""             # 当前相似度
    application_advice: str = ""             # 应用建议


@dataclass
class Timeline:
    """时间线"""
    current_stage: str = ""                  # 当前阶段
    key_milestones: List[str] = field(default_factory=list)  # 关键里程碑
    expected_timeline: str = ""              # 预期时间线


@dataclass
class StrategyTarget:
    """策略标的"""
    sectors: List[str] = field(default_factory=list)  # 关注板块
    stocks: List[str] = field(default_factory=list)   # 关注个股


@dataclass
class Strategy:
    """
    投资策略（重构版）

    现在专注于存储：
    1. 行业深度分析（INDUSTRY）
    2. 复盘总结（REVIEW）

    方法论内容已独立为 Methodology 类，通过 related_methodology_ids 关联。
    """

    # 基本信息（无默认值的）
    id: str
    analyst: str
    source: str
    upload_time: str
    report_title: str
    report_date: str
    core_view: str
    investment_logic: str
    targets: StrategyTarget

    # 有默认值的（必须放在后面）
    report_type: str = "行业深度"
    key_points: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    rating: str = "持有"
    confidence: str = "中"
    time_horizon: str = "中期（3-12个月）"
    tags: List[str] = field(default_factory=list)
    raw_summary: str = ""

    # 数据类型特定字段
    quantitative: QuantitativeData = field(default_factory=QuantitativeData)
    analogy: HistoricalAnalogy = field(default_factory=HistoricalAnalogy)
    timeline: Timeline = field(default_factory=Timeline)

    # 关联的方法论ID列表（用于追溯）
    # 如果该研报提炼出了方法论，可以通过这里找到对应的方法论
    related_methodology_ids: List[str] = field(default_factory=list)

    # 数据质量标记
    data_quality: Dict[str, bool] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "analyst": self.analyst,
            "source": self.source,
            "upload_time": self.upload_time,
            "report_title": self.report_title,
            "report_date": self.report_date,
            "report_type": self.report_type,
            "core_view": self.core_view,
            "investment_logic": self.investment_logic,
            "targets": {
                "sectors": self.targets.sectors,
                "stocks": self.targets.stocks
            },
            "key_points": self.key_points,
            "risks": self.risks,
            "rating": self.rating,
            "confidence": self.confidence,
            "time_horizon": self.time_horizon,
            "tags": self.tags,
            "quantitative": {
                "market_size": self.quantitative.market_size,
                "penetration_rate": self.quantitative.penetration_rate,
                "growth_rate": self.quantitative.growth_rate,
                "cagr": self.quantitative.cagr,
                "target_price": self.quantitative.target_price,
                "pe_ratio": self.quantitative.pe_ratio,
                "key_metrics": self.quantitative.key_metrics
            },
            "analogy": {
                "reference_period": self.analogy.reference_period,
                "similar_context": self.analogy.similar_context,
                "key_drivers": self.analogy.key_drivers,
                "market_performance": self.analogy.market_performance,
                "lessons_learned": self.analogy.lessons_learned,
                "current_similarity": self.analogy.current_similarity,
                "application_advice": self.analogy.application_advice
            },
            "timeline": {
                "current_stage": self.timeline.current_stage,
                "key_milestones": self.timeline.key_milestones,
                "expected_timeline": self.timeline.expected_timeline
            },
            "raw_summary": self.raw_summary,
            "related_methodology_ids": self.related_methodology_ids
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Strategy':
        """从字典创建"""
        targets = StrategyTarget(
            sectors=data.get("targets", {}).get("sectors", []),
            stocks=data.get("targets", {}).get("stocks", [])
        )

        # 解析量化数据
        quant_data = data.get("quantitative", {})
        quantitative = QuantitativeData(
            market_size=quant_data.get("market_size"),
            penetration_rate=quant_data.get("penetration_rate"),
            growth_rate=quant_data.get("growth_rate"),
            cagr=quant_data.get("cagr"),
            target_price=quant_data.get("target_price"),
            pe_ratio=quant_data.get("pe_ratio"),
            key_metrics=quant_data.get("key_metrics", {})
        )

        # 解析历史类比
        analogy_data = data.get("analogy", {})
        analogy = HistoricalAnalogy(
            reference_period=analogy_data.get("reference_period", ""),
            similar_context=analogy_data.get("similar_context", ""),
            key_drivers=analogy_data.get("key_drivers", []),
            market_performance=analogy_data.get("market_performance", ""),
            lessons_learned=analogy_data.get("lessons_learned", []),
            current_similarity=analogy_data.get("current_similarity", ""),
            application_advice=analogy_data.get("application_advice", "")
        )

        # 解析时间线
        timeline_data = data.get("timeline", {})
        timeline = Timeline(
            current_stage=timeline_data.get("current_stage", ""),
            key_milestones=timeline_data.get("key_milestones", []),
            expected_timeline=timeline_data.get("expected_timeline", "")
        )

        return cls(
            id=data["id"],
            analyst=data["analyst"],
            source=data["source"],
            upload_time=data["upload_time"],
            report_title=data["report_title"],
            report_date=data["report_date"],
            report_type=data.get("report_type", "行业深度"),
            core_view=data["core_view"],
            investment_logic=data["investment_logic"],
            targets=targets,
            key_points=data.get("key_points", []),
            risks=data.get("risks", []),
            rating=data.get("rating", "持有"),
            confidence=data.get("confidence", "中"),
            time_horizon=data.get("time_horizon", "中期（3-12个月）"),
            tags=data.get("tags", []),
            raw_summary=data.get("raw_summary", ""),
            quantitative=quantitative,
            analogy=analogy,
            timeline=timeline,
            related_methodology_ids=data.get("related_methodology_ids", [])
        )

    def to_json(self) -> str:
        """转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> 'Strategy':
        """从 JSON 字符串创建"""
        return cls.from_dict(json.loads(json_str))

    def has_methodology_ref(self) -> bool:
        """是否有关联的方法论"""
        return len(self.related_methodology_ids) > 0

    def get_sectors_str(self) -> str:
        """获取板块字符串"""
        return ", ".join(self.targets.sectors) if self.targets.sectors else "未指定"

    def get_stocks_str(self) -> str:
        """获取个股字符串"""
        return ", ".join(self.targets.stocks) if self.targets.stocks else "未指定"


def generate_strategy_id() -> str:
    """生成策略 ID"""
    return f"strategy_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
