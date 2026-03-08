"""
策略数据库管理（本地文件 + 内存加载）
"""
import os
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from src.models.strategy import Strategy


class StrategyDatabase:
    """策略数据库"""

    def __init__(self, data_dir: str = "data/strategies"):
        """
        初始化数据库

        Args:
            data_dir: 策略文件存储目录
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 内存中的策略缓存
        self._strategies: Dict[str, Strategy] = {}

        # 启动时加载所有策略
        self.load_all()

    def load_all(self):
        """加载所有策略到内存"""
        self._strategies.clear()
        for file_path in self.data_dir.glob("*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    strategy = Strategy.from_dict(data)
                    self._strategies[strategy.id] = strategy
            except Exception as e:
                print(f"加载策略失败 {file_path}: {e}")

        print(f"已加载 {len(self._strategies)} 条策略")

    def add_strategy(self, strategy: Strategy) -> bool:
        """
        添加策略

        Args:
            strategy: 策略对象

        Returns:
            是否添加成功
        """
        try:
            # 保存到文件
            file_path = self.data_dir / f"{strategy.id}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(strategy.to_json())

            # 更新内存缓存
            self._strategies[strategy.id] = strategy

            print(f"策略已保存: {strategy.id}")
            return True
        except Exception as e:
            print(f"保存策略失败: {e}")
            return False

    def get_strategy(self, strategy_id: str) -> Optional[Strategy]:
        """获取指定策略"""
        return self._strategies.get(strategy_id)

    def get_all_strategies(self) -> List[Strategy]:
        """获取所有策略"""
        return list(self._strategies.values())

    def query_by_analyst(self, analyst: str) -> List[Strategy]:
        """按分析师查询"""
        return [s for s in self._strategies.values() if analyst in s.analyst]

    def query_by_source(self, source: str) -> List[Strategy]:
        """按机构查询"""
        return [s for s in self._strategies.values() if source in s.source]

    def query_by_sector(self, sector: str) -> List[Strategy]:
        """按板块查询"""
        results = []
        for s in self._strategies.values():
            if any(sector in sec for sec in s.targets.sectors):
                results.append(s)
            # 同时检查标签
            if any(sector in tag for tag in s.tags):
                if s not in results:
                    results.append(s)
        return results

    def query_by_stock(self, stock: str) -> List[Strategy]:
        """按个股查询"""
        return [s for s in self._strategies.values()
                if any(stock in stk for stk in s.targets.stocks)]

    def query_by_keyword(self, keyword: str) -> List[Strategy]:
        """全文关键词搜索"""
        results = []
        keyword_lower = keyword.lower()
        for s in self._strategies.values():
            # 搜索标题、核心观点、投资逻辑
            text = (s.report_title + s.core_view + s.investment_logic +
                   " ".join(s.key_points)).lower()
            if keyword_lower in text:
                results.append(s)
        return results

    def query_by_rating(self, rating: str) -> List[Strategy]:
        """按评级查询"""
        return [s for s in self._strategies.values() if rating in s.rating]

    def get_recent_strategies(self, days: int = 30) -> List[Strategy]:
        """获取最近 N 天的策略"""
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(days=days)
        results = []
        for s in self._strategies.values():
            try:
                upload_time = datetime.fromisoformat(s.upload_time)
                if upload_time >= cutoff:
                    results.append(s)
            except:
                pass
        return results

    def get_consensus(self, query: str = "") -> Dict[str, Any]:
        """
        获取市场共识

        Args:
            query: 可选的查询条件（板块/个股）

        Returns:
            共识统计信息
        """
        # 根据查询条件筛选策略
        if query:
            strategies = (self.query_by_sector(query) +
                         self.query_by_stock(query) +
                         self.query_by_keyword(query))
        else:
            strategies = self.get_all_strategies()

        if not strategies:
            return {"message": "未找到相关策略"}

        # 统计评级分布
        rating_count = {}
        for s in strategies:
            rating_count[s.rating] = rating_count.get(s.rating, 0) + 1

        # 统计关注板块
        sector_count = {}
        for s in strategies:
            for sector in s.targets.sectors:
                sector_count[sector] = sector_count.get(sector, 0) + 1

        # 统计关注个股
        stock_count = {}
        for s in strategies:
            for stock in s.targets.stocks:
                stock_count[stock] = stock_count.get(stock, 0) + 1

        return {
            "total_strategies": len(strategies),
            "rating_distribution": rating_count,
            "top_sectors": sorted(sector_count.items(),
                                 key=lambda x: x[1], reverse=True)[:5],
            "top_stocks": sorted(stock_count.items(),
                               key=lambda x: x[1], reverse=True)[:10],
            "recent_strategies": sorted(strategies,
                                      key=lambda x: x.upload_time, reverse=True)[:3]
        }

    def delete_strategy(self, strategy_id: str) -> bool:
        """删除策略"""
        if strategy_id not in self._strategies:
            return False

        try:
            # 删除文件
            file_path = self.data_dir / f"{strategy_id}.json"
            if file_path.exists():
                file_path.unlink()

            # 从内存删除
            del self._strategies[strategy_id]
            return True
        except Exception as e:
            print(f"删除策略失败: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """获取数据库统计信息"""
        strategies = self.get_all_strategies()
        sources = set(s.source for s in strategies)
        analysts = set(s.analyst for s in strategies)

        return {
            "total_strategies": len(strategies),
            "total_sources": len(sources),
            "total_analysts": len(analysts),
            "sources": list(sources),
            "analysts": list(analysts)
        }

    # ========== 方法论相关功能 ==========

    def get_methodologies(self) -> List[Strategy]:
        """获取所有方法论类策略"""
        return [s for s in self._strategies.values()
                if s.report_type in ["方法论", "复盘总结"]]

    def get_industry_strategies(self) -> List[Strategy]:
        """获取所有行业深度类策略"""
        return [s for s in self._strategies.values()
                if s.report_type == "行业深度"]

    def synthesize_methodology(self) -> Dict[str, Any]:
        """
        汇总所有方法论研报，形成综合投资方法论

        Returns:
            综合方法论框架
        """
        methodologies = self.get_methodologies()

        if not methodologies:
            return {"message": "暂无方法论类策略"}

        # 提取所有方法论的核心要素
        all_principles = []
        all_indicators = []
        all_decision_points = []
        all_lessons = []

        for m in methodologies:
            # 投资框架
            if m.framework.core_principles:
                all_principles.extend([
                    {"source": m.report_title, "principle": p}
                    for p in m.framework.core_principles
                ])
            if m.framework.key_indicators:
                all_indicators.extend([
                    {"source": m.report_title, "indicator": i}
                    for i in m.framework.key_indicators
                ])
            if m.framework.decision_points:
                all_decision_points.extend([
                    {"source": m.report_title, "point": d}
                    for d in m.framework.decision_points
                ])

            # 历史经验
            if m.analogy.lessons_learned:
                all_lessons.extend([
                    {"source": m.report_title, "lesson": l}
                    for l in m.analogy.lessons_learned
                ])

        return {
            "total_methodologies": len(methodologies),
            "methodology_list": [
                {
                    "id": m.id,
                    "title": m.report_title,
                    "source": m.source,
                    "methodology_name": m.framework.methodology_name,
                    "core_view": m.core_view
                }
                for m in methodologies
            ],
            "synthesized_framework": {
                "core_principles": all_principles,
                "key_indicators": all_indicators,
                "decision_points": all_decision_points,
                "historical_lessons": all_lessons
            }
        }

    def apply_methodology_to_industry(self, industry_keyword: str) -> Dict[str, Any]:
        """
        将方法论应用到指定行业，生成受方法论指导的投资策略

        Args:
            industry_keyword: 行业关键词

        Returns:
            受方法论指导的行业投资分析
        """
        # 获取方法论
        methodologies = self.get_methodologies()
        # 获取行业策略
        industry_strategies = self.query_by_sector(industry_keyword)
        industry_strategies.extend(self.query_by_keyword(industry_keyword))

        # 去重
        seen = set()
        unique_industry = []
        for s in industry_strategies:
            if s.id not in seen:
                seen.add(s.id)
                if s.report_type == "行业深度":
                    unique_industry.append(s)

        if not unique_industry:
            return {"message": f"未找到行业 '{industry_keyword}' 的深度策略"}

        # 应用方法论指导
        guidance = {
            "industry": industry_keyword,
            "industry_strategies": [
                {
                    "id": s.id,
                    "title": s.report_title,
                    "core_view": s.core_view,
                    "rating": s.rating,
                    "confidence": s.confidence
                }
                for s in unique_industry
            ],
            "methodology_guidance": []
        }

        # 从方法论中提取可应用的指导
        for m in methodologies:
            applicable_guidance = []

            # 检查方法论是否适用于该行业
            applicable = False
            if not m.targets.sectors:  # 如果没有指定板块，则通用
                applicable = True
            else:
                # 检查是否有相关板块
                for sector in m.targets.sectors:
                    if sector.lower() in industry_keyword.lower() or industry_keyword.lower() in sector.lower():
                        applicable = True
                        break

            if applicable:
                guidance_item = {
                    "methodology_id": m.id,
                    "methodology_name": m.framework.methodology_name or m.report_title,
                    "source": m.source,
                    "core_view": m.core_view,
                    "applicable_principles": m.framework.core_principles,
                    "key_indicators": m.framework.key_indicators,
                    "decision_points": m.framework.decision_points,
                    "historical_reference": m.analogy.reference_period or "",
                    "lessons_to_apply": m.analogy.lessons_learned if m.analogy.lessons_learned else []
                }
                guidance["methodology_guidance"].append(guidance_item)

        return guidance

    def get_investment_decision_support(self, industry: str) -> Dict[str, Any]:
        """
        获取投资决策支持报告

        结合行业分析和方法论指导，生成可操作的投资决策建议

        Args:
            industry: 行业名称

        Returns:
            决策支持报告
        """
        # 获取行业策略
        industry_strategies = self.query_by_sector(industry)
        industry_strategies.extend([s for s in self.get_industry_strategies()
                                   if industry.lower() in s.report_title.lower()])

        # 去重
        seen = set()
        unique_industry = []
        for s in industry_strategies:
            if s.id not in seen:
                seen.add(s.id)
                unique_industry.append(s)

        if not unique_industry:
            return {"message": f"未找到行业 '{industry}' 的相关策略"}

        # 获取方法论
        methodologies = self.get_methodologies()

        # 聚合行业信息
        sectors = set()
        stocks = set()
        ratings = {}
        key_points = []

        for s in unique_industry:
            for sector in s.targets.sectors:
                sectors.add(sector)
            for stock in s.targets.stocks:
                stocks.add(stock)
            ratings[s.rating] = ratings.get(s.rating, 0) + 1
            key_points.extend(s.key_points)

        # 生成决策建议
        decision_support = {
            "industry": industry,
            "summary": {
                "total_strategies": len(unique_industry),
                "rating_consensus": max(ratings.items(), key=lambda x: x[1])[0] if ratings else "无",
                "related_sectors": list(sectors),
                "watch_stocks": list(stocks)
            },
            "industry_analysis": [
                {
                    "title": s.report_title,
                    "source": s.source,
                    "core_view": s.core_view,
                    "rating": s.rating,
                    "confidence": s.confidence,
                    "key_points": s.key_points[:3],  # 取前3个关键点
                    "risks": s.risks[:2] if s.risks else []  # 取前2个风险
                }
                for s in unique_industry
            ],
            "methodology_guidance": self._extract_applicable_methodology(industry, methodologies),
            "actionable_insights": self._generate_actionable_insights(unique_industry, methodologies)
        }

        return decision_support

    def _extract_applicable_methodology(self, industry: str, methodologies: List[Strategy]) -> List[Dict]:
        """提取适用的方法论指导"""
        applicable = []

        for m in methodologies:
            guidance = {
                "name": m.framework.methodology_name or m.report_title,
                "source": m.source,
                "core_principles": m.framework.core_principles[:2],  # 取前2个原则
                "key_indicators": m.framework.key_indicators[:3],  # 取前3个指标
                "decision_points": m.framework.decision_points[:2]  # 取前2个决策点
            }
            applicable.append(guidance)

        return applicable

    def _generate_actionable_insights(self, industry_strategies: List[Strategy],
                                     methodologies: List[Strategy]) -> List[str]:
        """生成可操作的洞察"""
        insights = []

        # 从行业分析中提取
        for s in industry_strategies:
            if s.timeline.current_stage:
                insights.append(f"【当前阶段】{s.timeline.current_stage}")
            if s.timeline.expected_timeline:
                insights.append(f"【预期路径】{s.timeline.expected_timeline}")

        # 从方法论中提取
        for m in methodologies:
            if m.framework.case_study:
                insights.append(f"【案例参考】{m.framework.case_study[:100]}...")

        return insights[:10]  # 限制数量
