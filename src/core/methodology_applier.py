"""
改进的方法论应用器

深度应用方法论框架，验证买卖条件，生成综合评分。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import re

from src.models.methodology import Methodology
from src.core.industry_data_fetcher import IndustryDataFetcher


class MethodologyApplier:
    """方法论应用器 - 深度应用方法论框架"""

    def __init__(self):
        """初始化应用器"""
        self.data_fetcher = IndustryDataFetcher()

    def apply_to_industry(
        self,
        methodology: Methodology,
        industry: str
    ) -> Dict[str, Any]:
        """
        深度应用方法论到行业

        Args:
            methodology: 方法论对象
            industry: 行业名称

        Returns:
            详细的应用分析结果
        """
        # 获取行业数据
        industry_data = self.data_fetcher.get_industry_data(industry)

        # 应用三层结构分析
        analysis = {
            "methodology_id": methodology.id,
            "methodology_name": methodology.name,
            "methodology_type": methodology.type.value,
            "industry": industry,
            "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

            # 行业数据
            "industry_data": industry_data,

            # 三层结构分析
            "philosophy_analysis": self._analyze_philosophy(methodology, industry_data),
            "strategy_analysis": self._analyze_strategy(methodology, industry_data),
            "execution_analysis": self._analyze_execution(methodology, industry_data),

            # 综合评分
            "overall_score": 0.0,
            "rating": "",
            "recommendation": ""
        }

        # 计算综合评分
        overall = self._calculate_overall_score(
            methodology,
            industry_data,
            analysis["philosophy_analysis"],
            analysis["strategy_analysis"],
            analysis["execution_analysis"]
        )

        analysis["overall_score"] = overall["score"]
        analysis["rating"] = overall["rating"]
        analysis["recommendation"] = overall["recommendation"]

        return analysis

    def _analyze_philosophy(
        self,
        methodology: Methodology,
        industry_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        分析理念层适用性

        检查方法论的投资哲学是否与当前行业环境匹配
        """
        philosophy = methodology.layers.philosophy
        beliefs = methodology.layers.core_beliefs

        # 分析每个核心信仰的适用性
        belief_analysis = []
        applicable_count = 0

        for belief in beliefs:
            applicable, reasoning, confidence = self._check_belief_applicability(
                belief, industry_data
            )
            belief_analysis.append({
                "belief": belief,
                "applicable": applicable,
                "reasoning": reasoning,
                "confidence": confidence  # 高/中/低
            })
            if applicable:
                applicable_count += 1

        # 计算理念层适配度
        philosophy_fit = applicable_count / len(beliefs) if beliefs else 0.5

        return {
            "core_philosophy": philosophy,
            "belief_analysis": belief_analysis,
            "philosophy_fit_score": round(philosophy_fit, 2),
            "fit_assessment": self._get_fit_assessment(philosophy_fit)
        }

    def _check_belief_applicability(
        self,
        belief: str,
        industry_data: Dict[str, Any]
    ) -> tuple:
        """
        检查单个信仰的适用性

        Returns:
            (是否适用, 原因, 置信度)
        """
        belief_lower = belief.lower()
        pe_pct = industry_data.get("pe_percentile", 50)
        pb_pct = industry_data.get("pb_percentile", 50)
        revenue_growth = industry_data.get("revenue_growth", 0)
        prosperity = industry_data.get("prosperity_index", 50)

        # 成长相关
        if any(kw in belief_lower for kw in ["成长", "增长", "空间", "天花板"]):
            if revenue_growth > 15:
                return True, f"行业营收增速{revenue_growth}%，符合成长理念", "高"
            elif revenue_growth > 8:
                return True, f"行业营收增速{revenue_growth}%，较为符合", "中"
            else:
                return False, f"行业营收增速仅{revenue_growth}%，不符合理念", "中"

        # 估值相关
        if any(kw in belief_lower for kw in ["估值", "便宜", "安全边际"]):
            if pe_pct < 30:
                return True, f"PE分位{pe_pct}%，估值合理", "高"
            elif pe_pct < 50:
                return True, f"PE分位{pe_pct}%，估值中性", "中"
            else:
                return False, f"PE分位{pe_pct}%，估值偏高", "中"

        # 景气度相关
        if any(kw in belief_lower for kw in ["景气", "周期", "供需"]):
            if prosperity > 60:
                return True, f"景气指数{prosperity}，处于景气区间", "高"
            elif prosperity > 40:
                return True, f"景气指数{prosperity}，景气度中性", "中"
            else:
                return False, f"景气指数{prosperity}，景气度偏低", "中"

        # 默认：认为适用，但置信度低
        return True, "需结合具体情况判断", "低"

    def _analyze_strategy(
        self,
        methodology: Methodology,
        industry_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        分析策略层

        评估策略关注点是否与行业特征匹配
        """
        focus_areas = methodology.layers.strategy_focus
        selection_criteria = methodology.layers.selection_criteria

        # 分析策略关注点的相关性
        focus_analysis = []
        for focus in focus_areas:
            relevant, score = self._assess_focus_relevance(focus, industry_data)
            focus_analysis.append({
                "focus": focus,
                "relevant": relevant,
                "relevance_score": score  # 0-1
            })

        # 验证选股标准
        criteria_validation = []
        for criteria in selection_criteria:
            satisfied, detail = self._validate_selection_criteria(criteria, industry_data)
            criteria_validation.append({
                "criteria": criteria,
                "satisfied": satisfied,
                "detail": detail
            })

        # 计算策略层得分
        avg_relevance = sum(f["relevance_score"] for f in focus_analysis) / len(focus_analysis) if focus_analysis else 0.5
        satisfied_ratio = sum(1 for c in criteria_validation if c["satisfied"]) / len(criteria_validation) if criteria_validation else 0.5

        strategy_score = (avg_relevance * 0.6 + satisfied_ratio * 0.4)

        return {
            "focus_areas": focus_areas,
            "focus_analysis": focus_analysis,
            "selection_criteria": selection_criteria,
            "criteria_validation": criteria_validation,
            "strategy_fit_score": round(strategy_score, 2)
        }

    def _assess_focus_relevance(self, focus: str, industry_data: Dict) -> tuple:
        """评估策略关注点的相关性"""
        focus_lower = focus.lower()

        # 景气度
        if "景气" in focus_lower:
            prosperity = industry_data.get("prosperity_index", 50)
            return True, min(1.0, prosperity / 100 * 1.5)

        # 估值
        if "估值" in focus_lower:
            pe = industry_data.get("pe_percentile", 50)
            if pe < 30:
                return True, 0.9
            elif pe < 50:
                return True, 0.6
            else:
                return True, 0.3

        # 成长
        if "成长" in focus_lower or "增长" in focus_lower:
            growth = industry_data.get("revenue_growth", 0)
            return True, min(1.0, growth / 30)

        # 默认中等相关性
        return True, 0.5

    def _validate_selection_criteria(self, criteria: str, industry_data: Dict) -> tuple:
        """验证选股标准"""
        criteria_lower = criteria.lower()

        # PE相关
        if "pe" in criteria_lower:
            pe_pct = industry_data.get("pe_percentile", 50)
            # 提取PE阈值
            match = re.search(r'pe\s*[<<=]\s*(\d+)', criteria_lower)
            if match:
                threshold = int(match.group(1))
                # 转换为分位数阈值（简化）
                pct_threshold = self._pe_to_percentile(threshold)
                satisfied = pe_pct < pct_threshold
                return satisfied, f"PE分位{pe_pct}% {'<' if satisfied else '>='}{pct_threshold}%"

        # 景气度相关
        if "景气" in criteria_lower:
            prosperity = industry_data.get("prosperity_index", 50)
            match = re.search(r'(\d+)', criteria)
            if match:
                threshold = int(match.group(1))
                satisfied = prosperity >= threshold
                return satisfied, f"景气指数{prosperity} {'>=' if satisfied else '<'}{threshold}"

        # 增速相关
        if "增速" in criteria_lower or "增长" in criteria_lower:
            growth = industry_data.get("revenue_growth", 0)
            match = re.search(r'(\d+)', criteria)
            if match:
                threshold = int(match.group(1))
                satisfied = growth >= threshold
                return satisfied, f"营收增速{growth}% {'>=' if satisfied else '<'}{threshold}%"

        # 无法自动验证
        return None, "需人工判断"

    def _pe_to_percentile(self, pe: float) -> float:
        """PE值转换为分位数（简化）"""
        if pe < 15:
            return 10 + (pe / 15) * 40
        elif pe < 25:
            return 50 + ((pe - 15) / 10) * 30
        else:
            return 80 + min(20, (pe - 25) / 25 * 20)

    def _analyze_execution(
        self,
        methodology: Methodology,
        industry_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        分析执行层

        验证买卖条件是否满足
        """
        entry_conditions = methodology.layers.entry_conditions
        exit_conditions = methodology.layers.exit_conditions

        # 验证买入条件
        entry_validation = []
        for condition in entry_conditions:
            satisfied, detail = self._validate_condition(condition, industry_data)
            entry_validation.append({
                "condition": condition,
                "satisfied": satisfied,
                "detail": detail,
                "auto_validated": satisfied is not None
            })

        # 验证卖出条件
        exit_validation = []
        for condition in exit_conditions:
            satisfied, detail = self._validate_condition(condition, industry_data)
            exit_validation.append({
                "condition": condition,
                "satisfied": satisfied,
                "detail": detail,
                "auto_validated": satisfied is not None
            })

        # 统计满足条件
        auto_validated_entry = [e for e in entry_validation if e["auto_validated"]]
        satisfied_entry = sum(1 for e in auto_validated_entry if e["satisfied"])

        entry_signal = self._get_entry_signal(satisfied_entry, len(auto_validated_entry))

        return {
            "entry_conditions": entry_conditions,
            "entry_validation": entry_validation,
            "entry_signal": entry_signal,
            "satisfied_entry_count": satisfied_entry,
            "total_entry_count": len(auto_validated_entry),
            "exit_conditions": exit_conditions,
            "exit_validation": exit_validation,
            "position_sizing": methodology.layers.position_sizing,
            "risk_control": methodology.layers.risk_control
        }

    def _validate_condition(self, condition: str, industry_data: Dict) -> tuple:
        """验证单个条件"""
        condition_lower = condition.lower()

        # PE条件
        if "pe" in condition_lower or "估值" in condition_lower:
            pe_pct = industry_data.get("pe_percentile", 50)
            # 低估值信号
            if any(kw in condition_lower for kw in ["低", "便宜", "合理"]):
                satisfied = pe_pct < 50
                return satisfied, f"PE分位{pe_pct}% {'<' if satisfied else '>='}50%"

        # 景气度条件
        if "景气" in condition_lower:
            prosperity = industry_data.get("prosperity_index", 50)
            match = re.search(r'(\d+)', condition)
            threshold = int(match.group(1)) if match else 60
            satisfied = prosperity >= threshold
            return satisfied, f"景气指数{prosperity} {'>=' if satisfied else '<'}{threshold}"

        # 政策条件
        if "政策" in condition_lower:
            policy = industry_data.get("policy_support", 0)
            satisfied = policy > 0
            return satisfied, f"政策支持度{'为正' if satisfied else '为负或零'}"

        # 增长条件
        if "增长" in condition_lower or "增速" in condition_lower:
            growth = industry_data.get("revenue_growth", 0)
            satisfied = growth > 10
            return satisfied, f"营收增速{growth}% {'>' if satisfied else '<='}10%"

        # 无法自动验证
        return None, "需人工判断"

    def _get_entry_signal(self, satisfied: int, total: int) -> str:
        """获取买入信号"""
        if total == 0:
            return "无法判断"

        ratio = satisfied / total

        if ratio >= 0.7:
            return "强烈买入信号"
        elif ratio >= 0.5:
            return "买入信号"
        elif ratio >= 0.3:
            return "观望"
        else:
            return "不适合买入"

    def _calculate_overall_score(
        self,
        methodology: Methodology,
        industry_data: Dict,
        philosophy_analysis: Dict,
        strategy_analysis: Dict,
        execution_analysis: Dict
    ) -> Dict[str, Any]:
        """
        计算综合评分

        评分维度：
        - 方法论质量 (20%)
        - 理念层适配度 (25%)
        - 策略层得分 (25%)
        - 执行层信号 (30%)
        """
        # 1. 方法论质量
        quality_score = methodology.quality.overall_score * 100

        # 2. 理念层适配度
        philosophy_score = philosophy_analysis["philosophy_fit_score"] * 100

        # 3. 策略层得分
        strategy_score = strategy_analysis["strategy_fit_score"] * 100

        # 4. 执行层信号
        entry_signal = execution_analysis["entry_signal"]
        if "强烈买入" in entry_signal:
            execution_score = 90
        elif "买入" in entry_signal:
            execution_score = 75
        elif "观望" in entry_signal:
            execution_score = 50
        else:
            execution_score = 25

        # 综合评分
        overall_score = (
            quality_score * 0.2 +
            philosophy_score * 0.25 +
            strategy_score * 0.25 +
            execution_score * 0.3
        )

        # 转换为评级
        if overall_score >= 75:
            rating = "强烈推荐"
            recommendation = "建议积极配置"
        elif overall_score >= 60:
            rating = "推荐"
            recommendation = "建议适当配置"
        elif overall_score >= 45:
            rating = "中性"
            recommendation = "可少量配置或观望"
        elif overall_score >= 30:
            rating = "谨慎"
            recommendation = "建议观望或减仓"
        else:
            rating = "回避"
            recommendation = "建议回避"

        return {
            "score": round(overall_score, 1),
            "rating": rating,
            "recommendation": recommendation,
            "score_breakdown": {
                "方法论质量": round(quality_score, 1),
                "理念层适配": round(philosophy_score, 1),
                "策略层得分": round(strategy_score, 1),
                "执行层信号": execution_score
            }
        }

    def _get_fit_assessment(self, fit_score: float) -> str:
        """获取适配度评估"""
        if fit_score >= 0.7:
            return "高度适配"
        elif fit_score >= 0.5:
            return "较为适配"
        elif fit_score >= 0.3:
            return "部分适配"
        else:
            return "不适配"
