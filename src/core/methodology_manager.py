"""
方法论管理器

负责方法论的核心业务逻辑：
1. 从研报中提取方法论
2. 应用方法论到行业
3. 多方法论对比
"""
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.models.methodology import Methodology, MethodologyType
from src.databases.methodology_db import MethodologyDatabase
from src.extractors.methodology_extractor import MethodologyExtractor
from src.core.methodology_applier import MethodologyApplier


class MethodologyManager:
    """方法论管理器 - 核心业务逻辑"""

    def __init__(
        self,
        data_dir: str = "data/methodologies",
        llm_backend: str = "ollama",
        llm_model: str = None
    ):
        """
        初始化管理器

        Args:
            data_dir: 方法论数据目录
            llm_backend: LLM后端（claude/ollama）
            llm_model: LLM模型名称
        """
        self.db = MethodologyDatabase(data_dir)
        self.extractor = MethodologyExtractor(
            backend=llm_backend,
            model=llm_model
        )
        self.applier = MethodologyApplier()  # 新增：方法论应用器

    def extract_from_report(
        self,
        report_text: str,
        metadata: Dict[str, str] = None,
        save: bool = True
    ) -> Methodology:
        """
        从研报中提取方法论

        Args:
            report_text: 研报文本
            metadata: 元数据（title, source, analyst, date等）
            save: 是否保存到数据库

        Returns:
            提取的方法论对象
        """
        # 提取方法论
        methodology = self.extractor.extract(report_text, metadata)

        # 质量检查
        quality = methodology.quality.overall_score
        if quality < 0.5:
            print(f"⚠️ 方法论质量较低 ({quality:.2f})")
            if methodology.quality.improvement_suggestions:
                print("改进建议:")
                for s in methodology.quality.improvement_suggestions:
                    print(f"  - {s}")

        # 保存到数据库
        if save:
            success = self.db.add_methodology(methodology)
            if success:
                print(f"✓ 方法论已保存: {methodology.id}")
                print(f"  名称: {methodology.name}")
                print(f"  类型: {methodology.type.value}")
                print(f"  质量评分: {methodology.quality.overall_score:.2f}")
            else:
                print(f"⚠️ 方法论保存失败")

        return methodology

    def apply_to_industry(
        self,
        industry: str,
        methodology_id: str,
        market_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        应用单个方法论到行业（使用深度应用器）

        Args:
            industry: 行业名称
            methodology_id: 方法论ID
            market_data: 市场数据（可选，未提供则自动获取）

        Returns:
            详细的分析结果
        """
        methodology = self.db.get_methodology(methodology_id)
        if not methodology:
            return {"error": f"方法论不存在: {methodology_id}"}

        print(f"\n应用方法论: {methodology.name}")
        print(f"行业: {industry}")

        # 使用改进的应用器
        analysis = self.applier.apply_to_industry(methodology, industry)

        return analysis

    def apply_multiple_to_industry(
        self,
        industry: str,
        methodology_ids: List[str] = None,
        factor_filter: List[str] = None,
        min_quality: float = 0.0,
        market_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        应用多个方法论到同一行业

        Args:
            industry: 行业名称
            methodology_ids: 方法论ID列表（None=全部）
            factor_filter: 因子过滤（如["景气度", "成长"]）
            min_quality: 最低质量评分
            market_data: 市场数据

        Returns:
            对比分析结果
        """
        # 获取方法论列表
        if methodology_ids:
            methodologies = [
                self.db.get_methodology(mid) for mid in methodology_ids
            ]
            methodologies = [m for m in methodologies if m is not None]
        else:
            methodologies = self.db.get_all_methodologies()

        # 过滤
        if min_quality > 0:
            methodologies = [
                m for m in methodologies
                if m.quality.overall_score >= min_quality
            ]

        if factor_filter:
            methodologies = [
                m for m in methodologies
                if any(
                    m.is_applicable_to_factor(f, threshold=0.6)
                    for f in factor_filter
                )
            ]

        if not methodologies:
            return {"error": "没有找到匹配的方法论"}

        print(f"\n对比分析 {len(methodologies)} 个方法论")
        print(f"行业: {industry}")

        # 应用每个方法论
        analyses = []
        for m in methodologies:
            analysis = self.apply_to_industry(industry, m.id, market_data)
            analyses.append(analysis)

        # 生成对比报告
        comparison = self._generate_comparison(industry, analyses)

        return comparison

    # 以下方法已被 MethodologyApplier 替代，保留为向后兼容的占位符
    def _analyze_philosophy(self, *args, **kwargs):
        """已废弃：使用 MethodologyApplier._analyze_philosophy"""
        raise NotImplementedError("请使用 MethodologyApplier")

    def _analyze_strategy(self, *args, **kwargs):
        """已废弃：使用 MethodologyApplier._analyze_strategy"""
        raise NotImplementedError("请使用 MethodologyApplier")

    def _analyze_execution(self, *args, **kwargs):
        """已废弃：使用 MethodologyApplier._analyze_execution"""
        raise NotImplementedError("请使用 MethodologyApplier")

    def _generate_rating(self, *args, **kwargs):
        """已废弃：使用 MethodologyApplier._calculate_overall_score"""
        raise NotImplementedError("请使用 MethodologyApplier")

    def _generate_comparison(
        self,
        industry: str,
        analyses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """生成多方法论对比报告"""
        if len(analyses) < 2:
            return {"error": "至少需要2个方法论进行对比"}

        # 评级统计（适配新的数据结构）
        ratings = [a["rating"] for a in analyses]  # 现在是字符串
        scores = [a["overall_score"] for a in analyses]  # 使用 overall_score

        rating_dist = {}
        for r in ratings:
            rating_dist[r] = rating_dist.get(r, 0) + 1

        avg_score = sum(scores) / len(scores)

        # 评估共识水平
        score_range = max(scores) - min(scores)
        if score_range < 10:
            consensus = "高度一致"
        elif score_range < 20:
            consensus = "较为一致"
        else:
            consensus = "分歧较大"

        # 共识观点
        if avg_score >= 70:
            consensus_view = "一致看好"
        elif avg_score >= 50:
            consensus_view = "整体中性偏多"
        elif avg_score >= 30:
            consensus_view = "整体中性偏空"
        else:
            consensus_view = "一致看空"

        return {
            "industry": industry,
            "methodology_count": len(analyses),
            "comparison_date": datetime.now().strftime("%Y-%m-%d"),

            "methodologies": [
                {
                    "id": a["methodology_id"],
                    "name": a["methodology_name"],
                    "type": a["methodology_type"],
                    "rating": a["rating"],
                    "score": a["overall_score"]
                }
                for a in analyses
            ],

            "rating_consensus": {
                "distribution": rating_dist,
                "average_score": round(avg_score, 1),
                "score_range": f"[{round(min(scores), 1)}, {round(max(scores), 1)}]",
                "consensus_level": consensus,
                "consensus_view": consensus_view
            },

            "recommendations": [
                a["methodology_name"] for a in analyses
                if a["rating"] in ["强烈推荐", "推荐"]
            ],

            "note": "完整的多方法论对比需要调用 LLM 进行深度分析"
        }

    # 便捷方法
    def list_methodologies(
        self,
        sort_by: str = "created_at",
        descending: bool = True
    ) -> List[Methodology]:
        """列出所有方法论"""
        return self.db.list_methodologies(sort_by, descending)

    def get_methodology(self, methodology_id: str) -> Optional[Methodology]:
        """获取方法论"""
        return self.db.get_methodology(methodology_id)

    def filter_by_type(self, methodology_type: MethodologyType) -> List[Methodology]:
        """按类型过滤"""
        return self.db.get_by_type(methodology_type)

    def filter_by_factor(self, factor_name: str, min_relevance: float = 0.6) -> List[Methodology]:
        """按因子过滤"""
        return self.db.get_by_factor(factor_name, min_relevance)

    def search(self, keyword: str) -> List[Methodology]:
        """搜索方法论"""
        return self.db.search(keyword)

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return self.db.get_statistics()
