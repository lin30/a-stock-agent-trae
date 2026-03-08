"""
投资方法论数据模型

独立的Methodology类，包含三层结构（理念层-策略层-执行层），
支持因子暴露度、质量评估和多方法论对比。
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
from datetime import datetime


class MethodologyType(Enum):
    """方法论类型"""
    MACRO = "宏观"                    # 宏观经济分析方法论
    POLICY = "政策"                   # 政策分析方法论
    INDUSTRY = "行业"                 # 行业分析方法论
    FACTOR_PROSPERITY = "景气度"      # 景气度因子方法论
    FACTOR_VALUATION = "估值"         # 估值因子方法论
    FACTOR_GROWTH = "成长"            # 成长因子方法论
    FACTOR_TECH = "科技"              # 科技因子方法论
    TIMING = "择时"                   # 择时方法论
    GENERAL = "通用"                  # 通用方法论


class InvestmentLayer(Enum):
    """投资决策层次"""
    PHILOSOPHY = "理念层"             # 投资哲学、核心理念
    STRATEGY = "策略层"               # 投资策略、配置方向
    EXECUTION = "执行层"              # 具体执行、买卖时点


@dataclass
class FactorExposure:
    """因子暴露度 - 方法论与各投资因子的相关性"""
    factor_name: str                  # 因子名称（景气度、估值、成长、科技、政策等）
    relevance_score: float            # 相关性评分（0-1）
    reasoning: str = ""               # 相关性说明


@dataclass
class MethodologyQuality:
    """方法论质量评估"""
    completeness: float = 0.0         # 完整性评分（0-1）
    operability: float = 0.0          # 可操作性评分（0-1）
    clarity: float = 0.0              # 清晰度评分（0-1）
    evidence_level: float = 0.0       # 证据充分性（0-1）
    overall_score: float = 0.0        # 综合评分（0-1）

    # 质量标记和建议
    quality_flags: List[str] = field(default_factory=list)           # 质量标记（如"三层结构完整"）
    improvement_suggestions: List[str] = field(default_factory=list)  # 改进建议


@dataclass
class MethodologyLayer:
    """方法论分层结构 - 理念层-策略层-执行层"""

    # 理念层：投资哲学
    philosophy: str = ""                      # 投资理念描述
    core_beliefs: List[str] = field(default_factory=list)  # 核心信仰（3-5条）

    # 策略层：投资策略
    strategy_focus: List[str] = field(default_factory=list)     # 策略关注点
    allocation_logic: str = ""                                       # 配置逻辑
    selection_criteria: List[str] = field(default_factory=list)    # 选股标准

    # 执行层：具体执行
    entry_conditions: List[str] = field(default_factory=list)      # 买入条件
    exit_conditions: List[str] = field(default_factory=list)       # 卖出条件
    position_sizing: str = ""                                       # 仓位管理
    risk_control: List[str] = field(default_factory=list)          # 风控措施


@dataclass
class Methodology:
    """独立的投资方法论实体"""

    # 基本信息
    id: str                                    # 唯一标识（如 methodology_20260114_120000）
    name: str                                  # 方法论名称（如"叙事经济学"）
    type: MethodologyType                      # 方法论类型
    source: str                                # 来源（分析师/机构/书籍）
    created_at: str                            # 创建时间

    # 分层结构
    layers: MethodologyLayer                   # 三层结构（理念-策略-执行）

    # 元数据
    applicable_factors: List[FactorExposure] = field(default_factory=list)  # 适用因子
    investment_style: str = ""                 # 投资风格（成长/价值/周期/防御/混合）
    time_horizon: str = ""                     # 时间周期偏好（短期/中期/长期）
    market_cycle_preference: str = ""          # 市场周期偏好（牛市/熊市/震荡市/全周期）

    # 案例和验证
    case_studies: List[str] = field(default_factory=list)  # 成功案例
    backtest_results: Dict[str, Any] = field(default_factory=dict)  # 回测结果（可选）

    # 质量评估
    quality: MethodologyQuality = field(default_factory=MethodologyQuality)

    # 关联信息
    original_report_id: Optional[str] = None   # 原始研报ID（如果有）
    tags: List[str] = field(default_factory=list)  # 标签

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "source": self.source,
            "created_at": self.created_at,
            "layers": {
                "philosophy": self.layers.philosophy,
                "core_beliefs": self.layers.core_beliefs,
                "strategy_focus": self.layers.strategy_focus,
                "allocation_logic": self.layers.allocation_logic,
                "selection_criteria": self.layers.selection_criteria,
                "entry_conditions": self.layers.entry_conditions,
                "exit_conditions": self.layers.exit_conditions,
                "position_sizing": self.layers.position_sizing,
                "risk_control": self.layers.risk_control
            },
            "applicable_factors": [
                {
                    "factor_name": f.factor_name,
                    "relevance_score": f.relevance_score,
                    "reasoning": f.reasoning
                }
                for f in self.applicable_factors
            ],
            "investment_style": self.investment_style,
            "time_horizon": self.time_horizon,
            "market_cycle_preference": self.market_cycle_preference,
            "case_studies": self.case_studies,
            "backtest_results": self.backtest_results,
            "quality": {
                "completeness": self.quality.completeness,
                "operability": self.quality.operability,
                "clarity": self.quality.clarity,
                "evidence_level": self.quality.evidence_level,
                "overall_score": self.quality.overall_score,
                "quality_flags": self.quality.quality_flags,
                "improvement_suggestions": self.quality.improvement_suggestions
            },
            "original_report_id": self.original_report_id,
            "tags": self.tags
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Methodology':
        """从字典反序列化"""
        layers = MethodologyLayer(
            philosophy=data.get("layers", {}).get("philosophy", ""),
            core_beliefs=data.get("layers", {}).get("core_beliefs", []),
            strategy_focus=data.get("layers", {}).get("strategy_focus", []),
            allocation_logic=data.get("layers", {}).get("allocation_logic", ""),
            selection_criteria=data.get("layers", {}).get("selection_criteria", []),
            entry_conditions=data.get("layers", {}).get("entry_conditions", []),
            exit_conditions=data.get("layers", {}).get("exit_conditions", []),
            position_sizing=data.get("layers", {}).get("position_sizing", ""),
            risk_control=data.get("layers", {}).get("risk_control", [])
        )

        applicable_factors = [
            FactorExposure(
                factor_name=f["factor_name"],
                relevance_score=f["relevance_score"],
                reasoning=f.get("reasoning", "")
            )
            for f in data.get("applicable_factors", [])
        ]

        quality_data = data.get("quality", {})
        quality = MethodologyQuality(
            completeness=quality_data.get("completeness", 0.0),
            operability=quality_data.get("operability", 0.0),
            clarity=quality_data.get("clarity", 0.0),
            evidence_level=quality_data.get("evidence_level", 0.0),
            overall_score=quality_data.get("overall_score", 0.0),
            quality_flags=quality_data.get("quality_flags", []),
            improvement_suggestions=quality_data.get("improvement_suggestions", [])
        )

        return cls(
            id=data["id"],
            name=data["name"],
            type=MethodologyType(data["type"]),
            source=data["source"],
            created_at=data["created_at"],
            layers=layers,
            applicable_factors=applicable_factors,
            investment_style=data.get("investment_style", ""),
            time_horizon=data.get("time_horizon", ""),
            market_cycle_preference=data.get("market_cycle_preference", ""),
            case_studies=data.get("case_studies", []),
            backtest_results=data.get("backtest_results", {}),
            quality=quality,
            original_report_id=data.get("original_report_id"),
            tags=data.get("tags", [])
        )

    def get_factor_score(self, factor_name: str) -> float:
        """获取指定因子的相关性评分"""
        for fe in self.applicable_factors:
            if fe.factor_name == factor_name:
                return fe.relevance_score
        return 0.0

    def is_applicable_to_factor(self, factor_name: str, threshold: float = 0.6) -> bool:
        """判断方法论是否适用于指定因子"""
        return self.get_factor_score(factor_name) >= threshold

    def get_summary(self) -> str:
        """获取方法论摘要"""
        summary = [
            f"【{self.name}】({self.type.value})",
            f"来源：{self.source}",
            f"投资风格：{self.investment_style}",
            f"质量评分：{self.quality.overall_score:.2f}",
            "",
            "理念层：",
            f"  {self.layers.philosophy}",
        ]

        if self.layers.core_beliefs:
            summary.append("核心信仰：")
            for belief in self.layers.core_beliefs[:3]:
                summary.append(f"  - {belief}")

        if self.applicable_factors:
            summary.append("\n因子暴露：")
            for fe in self.applicable_factors:
                if fe.relevance_score > 0.5:
                    summary.append(f"  - {fe.factor_name}: {fe.relevance_score:.1f}")

        return "\n".join(summary)


def generate_methodology_id() -> str:
    """生成方法论ID"""
    return f"methodology_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def get_all_factor_names() -> List[str]:
    """获取所有可用的因子名称"""
    return [
        "景气度",
        "估值",
        "成长",
        "科技",
        "政策",
        "周期",
        "质量",
        "动量"
    ]
