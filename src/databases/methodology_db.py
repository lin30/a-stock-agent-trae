"""
方法论数据库

管理 Methodology 实体的存储、查询和检索。
"""
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.models.methodology import (
    Methodology,
    MethodologyType,
    FactorExposure,
    MethodologyQuality,
    MethodologyLayer,
    generate_methodology_id
)


class MethodologyDatabase:
    """方法论数据库"""

    def __init__(self, data_dir: str = "data/methodologies"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, Methodology] = {}
        self._load_all()

    def _load_all(self):
        """加载所有方法论到内存缓存"""
        for json_file in self.data_dir.glob("methodology_*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    methodology = Methodology.from_dict(data)
                    self._cache[methodology.id] = methodology
            except Exception as e:
                print(f"⚠️ 加载方法论失败 {json_file.name}: {e}")

    def _get_file_path(self, methodology_id: str) -> Path:
        """获取方法论对应的文件路径"""
        return self.data_dir / f"{methodology_id}.json"

    def add_methodology(self, methodology: Methodology) -> bool:
        """添加方法论"""
        if methodology.id in self._cache:
            print(f"⚠️ 方法论已存在: {methodology.id}")
            return False

        # 保存到文件
        file_path = self._get_file_path(methodology.id)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(methodology.to_dict(), f, ensure_ascii=False, indent=2)
            self._cache[methodology.id] = methodology
            return True
        except Exception as e:
            print(f"❌ 保存方法论失败: {e}")
            return False

    def get_methodology(self, methodology_id: str) -> Optional[Methodology]:
        """获取方法论"""
        return self._cache.get(methodology_id)

    def get_all_methodologies(self) -> List[Methodology]:
        """获取所有方法论"""
        return list(self._cache.values())

    def get_by_type(self, methodology_type: MethodologyType) -> List[Methodology]:
        """按类型获取方法论"""
        return [
            m for m in self._cache.values()
            if m.type == methodology_type
        ]

    def get_by_factor(self, factor_name: str, min_relevance: float = 0.6) -> List[Methodology]:
        """按因子获取方法论"""
        return [
            m for m in self._cache.values()
            if m.is_applicable_to_factor(factor_name, min_relevance)
        ]

    def get_by_style(self, investment_style: str) -> List[Methodology]:
        """按投资风格获取方法论"""
        style_lower = investment_style.lower()
        return [
            m for m in self._cache.values()
            if style_lower in m.investment_style.lower()
        ]

    def search(self, keyword: str) -> List[Methodology]:
        """关键词搜索"""
        keyword_lower = keyword.lower()
        results = []

        for methodology in self._cache.values():
            # 搜索名称
            if keyword_lower in methodology.name.lower():
                results.append(methodology)
                continue

            # 搜索标签
            if any(keyword_lower in tag.lower() for tag in methodology.tags):
                results.append(methodology)
                continue

            # 搜索核心理念
            if keyword_lower in methodology.layers.philosophy.lower():
                results.append(methodology)
                continue

        return results

    def filter_methodologies(
        self,
        type_filter: Optional[MethodologyType] = None,
        factor_filter: Optional[str] = None,
        style_filter: Optional[str] = None,
        min_quality: Optional[float] = None,
        min_factor_relevance: float = 0.6
    ) -> List[Methodology]:
        """
        多维度过滤方法论

        Args:
            type_filter: 方法论类型过滤
            factor_filter: 因子过滤（只返回与该因子相关的）
            style_filter: 投资风格过滤
            min_quality: 最低质量评分
            min_factor_relevance: 最低因子相关性

        Returns:
            符合条件的方法论列表
        """
        results = list(self._cache.values())

        if type_filter:
            results = [m for m in results if m.type == type_filter]

        if factor_filter:
            results = [
                m for m in results
                if m.is_applicable_to_factor(factor_filter, min_factor_relevance)
            ]

        if style_filter:
            style_lower = style_filter.lower()
            results = [
                m for m in results
                if style_lower in m.investment_style.lower()
            ]

        if min_quality is not None:
            results = [m for m in results if m.quality.overall_score >= min_quality]

        return results

    def get_high_quality_methodologies(self, min_score: float = 0.7) -> List[Methodology]:
        """获取高质量的方法论"""
        return [
            m for m in self._cache.values()
            if m.quality.overall_score >= min_score
        ]

    def get_factor_coverage(self) -> Dict[str, Dict[str, Any]]:
        """
        获取因子覆盖情况

        Returns:
            各因子的覆盖统计
            {
                "景气度": {"count": 5, "avg_score": 0.75, "methodologies": [...]},
                "估值": {"count": 3, "avg_score": 0.60, "methodologies": [...]}
            }
        """
        factor_names = [
            "景气度", "估值", "成长", "科技",
            "政策", "周期", "质量", "动量"
        ]

        coverage = {}
        for factor in factor_names:
            methodologies = self.get_by_factor(factor, min_relevance=0.3)

            if methodologies:
                scores = [m.get_factor_score(factor) for m in methodologies]
                coverage[factor] = {
                    "count": len(methodologies),
                    "avg_score": sum(scores) / len(scores),
                    "methodologies": [m.id for m in methodologies]
                }
            else:
                coverage[factor] = {
                    "count": 0,
                    "avg_score": 0.0,
                    "methodologies": []
                }

        return coverage

    def delete_methodology(self, methodology_id: str) -> bool:
        """删除方法论"""
        if methodology_id not in self._cache:
            return False

        # 删除文件
        file_path = self._get_file_path(methodology_id)
        if file_path.exists():
            file_path.unlink()

        # 从缓存移除
        del self._cache[methodology_id]
        return True

    def update_methodology(self, methodology: Methodology) -> bool:
        """更新方法论"""
        if methodology.id not in self._cache:
            return False

        file_path = self._get_file_path(methodology.id)
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(methodology.to_dict(), f, ensure_ascii=False, indent=2)
            self._cache[methodology.id] = methodology
            return True
        except Exception as e:
            print(f"❌ 更新方法论失败: {e}")
            return False

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        methodologies = list(self._cache.values())

        # 按类型统计
        type_count = {}
        for m in methodologies:
            type_count[m.type.value] = type_count.get(m.type.value, 0) + 1

        # 质量统计
        quality_scores = [m.quality.overall_score for m in methodologies]
        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0.0

        return {
            "total_count": len(methodologies),
            "by_type": type_count,
            "avg_quality_score": round(avg_quality, 2),
            "high_quality_count": len([m for m in methodologies if m.quality.overall_score >= 0.7]),
            "factor_coverage": self.get_factor_coverage()
        }

    def list_methodologies(
        self,
        sort_by: str = "created_at",
        descending: bool = True
    ) -> List[Methodology]:
        """
        列出所有方法论

        Args:
            sort_by: 排序字段（created_at, quality, name）
            descending: 是否降序

        Returns:
            排序后的方法论列表
        """
        methodologies = list(self._cache.values())

        if sort_by == "created_at":
            methodologies.sort(key=lambda m: m.created_at, reverse=descending)
        elif sort_by == "quality":
            methodologies.sort(key=lambda m: m.quality.overall_score, reverse=descending)
        elif sort_by == "name":
            methodologies.sort(key=lambda m: m.name, reverse=descending)

        return methodologies

    def reload(self):
        """重新加载数据"""
        self._cache.clear()
        self._load_all()

    def __len__(self) -> int:
        return len(self._cache)

    def __contains__(self, methodology_id: str) -> bool:
        return methodology_id in self._cache
