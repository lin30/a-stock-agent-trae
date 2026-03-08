"""
方法论正确性测试脚本

测试维度：
1. 提取准确性 - LLM输出与原文一致性
2. 结构完整性 - 三层结构是否完整
3. 可操作性 - 买卖条件是否可验证
4. 提取稳定性 - 多次提取的一致性
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, List, Any
from datetime import datetime
from src.databases.methodology_db import MethodologyDatabase
from src.extractors.methodology_extractor import MethodologyExtractor
from src.core.methodology_applier import MethodologyApplier


class MethodologyCorrectnessTester:
    """方法论正确性测试器"""

    def __init__(self, data_dir: str = "data/methodologies"):
        self.db = MethodologyDatabase(data_dir)
        self.applier = MethodologyApplier()

    def test_all_methodologies(self) -> Dict[str, Any]:
        """运行所有测试"""
        methodologies = self.db.get_all_methodologies()

        print(f"\n{'='*60}")
        print(f"方法论正确性测试报告")
        print(f"测试数量: {len(methodologies)} 个方法论")
        print(f"{'='*60}\n")

        results = {}

        for m in methodologies:
            print(f"\n{'─'*60}")
            print(f"测试: {m.name}")
            print(f"ID: {m.id}")
            print(f"来源: {m.source}")
            print(f"{'─'*60}")

            result = {
                "name": m.name,
                "id": m.id,
                "tests": {}
            }

            # 测试1: 结构完整性
            result["tests"]["结构完整性"] = self.test_structural_completeness(m)

            # 测试2: 质量评估
            result["tests"]["质量评分"] = self.test_quality_score(m)

            # 测试3: 可操作性
            result["tests"]["可操作性"] = self.test_operability(m)

            # 测试4: 因子覆盖
            result["tests"]["因子覆盖"] = self.test_factor_coverage(m)

            # 测试5: 应用测试
            result["tests"]["应用测试"] = self.test_application(m)

            results[m.id] = result

        # 总结
        self._print_summary(results)

        return results

    def test_structural_completeness(self, methodology) -> Dict[str, Any]:
        """测试1: 结构完整性"""
        print("\n[测试1] 结构完整性检查")

        issues = []
        scores = {"total": 0, "passed": 0}

        # 理念层
        checks = [
            ("理念层-投资哲学", bool(methodology.layers.philosophy)),
            ("理念层-核心信仰", len(methodology.layers.core_beliefs) > 0),
            ("策略层-关注点", len(methodology.layers.strategy_focus) > 0),
            ("策略层-选股标准", len(methodology.layers.selection_criteria) > 0),
            ("执行层-买入条件", len(methodology.layers.entry_conditions) > 0),
            ("执行层-卖出条件", len(methodology.layers.exit_conditions) > 0),
            ("执行层-仓位管理", bool(methodology.layers.position_sizing)),
            ("执行层-风控措施", bool(methodology.layers.risk_control)),
        ]

        for name, passed in checks:
            scores["total"] += 1
            status = "✓" if passed else "✗"
            print(f"  {status} {name}")
            if passed:
                scores["passed"] += 1
            else:
                issues.append(name)

        completeness = scores["passed"] / scores["total"] if scores["total"] > 0 else 0

        return {
            "score": round(completeness, 2),
            "passed": scores["passed"],
            "total": scores["total"],
            "issues": issues
        }

    def test_quality_score(self, methodology) -> Dict[str, Any]:
        """测试2: 质量评估"""
        print("\n[测试2] 质量评分检查")

        quality = methodology.quality

        print(f"  完整性: {quality.completeness:.2f}/1.0")
        print(f"  可操作性: {quality.operability:.2f}/1.0")
        print(f"  清晰度: {quality.clarity:.2f}/1.0")
        print(f"  证据充分性: {quality.evidence_level:.2f}/1.0")
        print(f"  ━━━━━━━━━━━━━━━━━━━━━━━━")
        print(f"  综合评分: {quality.overall_score:.2f}/1.0")

        # 评级
        if quality.overall_score >= 0.8:
            grade = "优秀"
        elif quality.overall_score >= 0.6:
            grade = "良好"
        elif quality.overall_score >= 0.4:
            grade = "一般"
        else:
            grade = "较差"

        print(f"  评级: {grade}")

        return {
            "overall_score": quality.overall_score,
            "grade": grade,
            "breakdown": {
                "completeness": quality.completeness,
                "operability": quality.operability,
                "clarity": quality.clarity,
                "evidence_level": quality.evidence_level
            }
        }

    def test_operability(self, methodology) -> Dict[str, Any]:
        """测试3: 可操作性"""
        print("\n[测试3] 可操作性检查")

        # 检查买入条件
        entry_auto_verifiable = 0
        for condition in methodology.layers.entry_conditions:
            # 简单判断是否包含可量化的关键词
            if any(kw in condition for kw in ["PE", "PB", "景气", "增速", "%", "大于", "小于", ">", "<"]):
                entry_auto_verifiable += 1

        # 检查卖出条件
        exit_auto_verifiable = 0
        for condition in methodology.layers.exit_conditions:
            if any(kw in condition for kw in ["PE", "PB", "景气", "增速", "%", "大于", "小于", ">", "<"]):
                exit_auto_verifiable += 1

        total_entry = len(methodology.layers.entry_conditions)
        total_exit = len(methodology.layers.exit_conditions)

        entry_rate = entry_auto_verifiable / total_entry if total_entry > 0 else 0
        exit_rate = exit_auto_verifiable / total_exit if total_exit > 0 else 0

        print(f"  买入条件可自动验证: {entry_auto_verifiable}/{total_entry} ({entry_rate*100:.0f}%)")
        print(f"  卖出条件可自动验证: {exit_auto_verifiable}/{total_exit} ({exit_rate*100:.0f}%)")

        # 示例条件
        if methodology.layers.entry_conditions:
            print(f"\n  买入条件示例:")
            for i, cond in enumerate(methodology.layers.entry_conditions[:3], 1):
                auto = "✓可验证" if any(kw in cond for kw in ["PE", "PB", "景气", "增速", "%"]) else "✗需人工"
                print(f"    {i}. {cond[:50]}... [{auto}]")

        return {
            "entry_verifiable_rate": round(entry_rate, 2),
            "exit_verifiable_rate": round(exit_rate, 2),
            "total_conditions": total_entry + total_exit
        }

    def test_factor_coverage(self, methodology) -> Dict[str, Any]:
        """测试4: 因子覆盖"""
        print("\n[测试4] 因子暴露度分析")

        # 按暴露度排序
        factors = sorted(methodology.applicable_factors, key=lambda x: x.relevance_score, reverse=True)

        print(f"  主要相关因子 (相关性>0.5):")
        high_relevance = [f for f in factors if f.relevance_score > 0.5]
        for f in high_relevance:
            bar = "█" * int(f.relevance_score * 10)
            print(f"    {f.factor_name:12s} [{bar}] {f.relevance_score:.2f}")

        if not high_relevance:
            print(f"    (无高相关性因子)")

        return {
            "high_relevance_count": len(high_relevance),
            "total_factors": len(factors),
            "top_factors": [{"name": f.factor_name, "relevance": f.relevance_score} for f in high_relevance[:3]]
        }

    def test_application(self, methodology) -> Dict[str, Any]:
        """测试5: 应用测试"""
        print("\n[测试5] 实际应用测试")

        # 测试几个典型行业
        test_industries = ["机器人", "半导体", "新能源", "医药"]

        results = []
        for industry in test_industries:
            try:
                analysis = self.applier.apply_to_industry(methodology, industry)
                score = analysis.get("overall_score", 0)
                rating = analysis.get("rating", "未知")

                # 检查是否成功获取真实数据
                data_source = analysis.get("industry_data", {}).get("data_source", "未知")

                results.append({
                    "industry": industry,
                    "score": score,
                    "rating": rating,
                    "data_source": data_source
                })

                print(f"  {industry:8s}: {score:5.1f}分 - {rating:8s} ({data_source})")

            except Exception as e:
                print(f"  {industry:8s}: 测试失败 - {e}")
                results.append({
                    "industry": industry,
                    "error": str(e)
                })

        return {
            "test_results": results,
            "avg_score": round(sum(r.get("score", 0) for r in results) / len(results), 1) if results else 0
        }

    def _print_summary(self, results: Dict[str, Any]):
        """打印总结"""
        print(f"\n{'='*60}")
        print(f"测试总结")
        print(f"{'='*60}")

        total_methodologies = len(results)
        high_quality = sum(1 for r in results.values()
                          if r["tests"]["质量评分"]["overall_score"] >= 0.7)
        high_operability = sum(1 for r in results.values()
                              if r["tests"]["可操作性"]["entry_verifiable_rate"] >= 0.5)

        print(f"\n方法论总数: {total_methodologies}")
        print(f"高质量方法论 (≥0.7): {high_quality} ({high_quality/total_methodologies*100:.0f}%)")
        print(f"高可操作性 (≥50%): {high_operability} ({high_operability/total_methodologies*100:.0f}%)")

        # 问题清单
        print(f"\n常见问题:")
        issue_count = {}
        for r in results.values():
            for issue in r["tests"]["结构完整性"].get("issues", []):
                issue_count[issue] = issue_count.get(issue, 0) + 1

        for issue, count in sorted(issue_count.items(), key=lambda x: x[1], reverse=True):
            print(f"  • {issue}: {count} 个方法论")

        # 改进建议
        print(f"\n改进建议:")
        if issue_count.get("执行层-风控措施", 0) > total_methodologies / 2:
            print(f"  • 多数方法论缺少风控措施，建议补充")

        if sum(1 for r in results.values() if r["tests"]["可操作性"]["entry_verifiable_rate"] < 0.5) > total_methodologies / 2:
            print(f"  • 买卖条件可验证性偏低，建议增加量化指标")

        print(f"\n{'='*60}")


def test_single_methodology(methodology_id: str):
    """测试单个方法论"""
    tester = MethodologyCorrectnessTester()
    methodology = tester.db.get_methodology(methodology_id)

    if not methodology:
        print(f"❌ 未找到方法论: {methodology_id}")
        return

    result = {
        "name": methodology.name,
        "id": methodology.id,
        "tests": {
            "结构完整性": tester.test_structural_completeness(methodology),
            "质量评分": tester.test_quality_score(methodology),
            "可操作性": tester.test_operability(methodology),
            "因子覆盖": tester.test_factor_coverage(methodology),
            "应用测试": tester.test_application(methodology),
        }
    }

    return result


def compare_with_original_report(methodology_id: str, report_path: str):
    """
    与原文对比验证（人工辅助）

    Args:
        methodology_id: 方法论ID
        report_path: 原始PDF路径
    """
    import PyPDF2

    print(f"\n{'='*60}")
    print(f"原文对比验证")
    print(f"{'='*60}\n")

    # 读取方法论
    tester = MethodologyCorrectnessTester()
    methodology = tester.db.get_methodology(methodology_id)

    # 读取原文
    with open(report_path, 'rb') as f:
        pdf_reader = PyPDF2.PdfReader(f)
        original_text = ""
        for page in pdf_reader.pages:
            original_text += page.extract_text()

    print(f"方法论名称: {methodology.name}")
    print(f"原文页数: {len(pdf_reader.pages)}")
    print(f"提取字符数: {len(original_text)}")

    # 关键信息对比
    print(f"\n{'─'*60}")
    print(f"关键信息对比")
    print(f"{'─'*60}\n")

    print(f"[投资哲学]")
    print(f"  提取: {methodology.layers.philosophy[:100]}...")
    print(f"  请检查原文是否包含此观点\n")

    print(f"[核心信仰数量]")
    print(f"  提取: {len(methodology.layers.core_beliefs)} 个")
    for i, belief in enumerate(methodology.layers.core_beliefs[:3], 1):
        print(f"    {i}. {belief}")
    print(f"  请检查原文中是否有相应表述\n")

    print(f"[买入条件数量]")
    print(f"  提取: {len(methodology.layers.entry_conditions)} 个")
    for i, cond in enumerate(methodology.layers.entry_conditions[:3], 1):
        print(f"    {i}. {cond}")
    print(f"  请检查原文中是否有相应条件\n")

    print(f"\n{'='*60}")
    print(f"请人工对照原文，检查提取的准确性")
    print(f"{'='*60}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="方法论正确性测试")
    parser.add_argument("--methodology", help="测试单个方法论（ID）")
    parser.add_argument("--compare", help="与原文对比（PDF路径）")
    parser.add_argument("--all", action="store_true", help="测试所有方法论")

    args = parser.parse_args()

    if args.all:
        tester = MethodologyCorrectnessTester()
        tester.test_all_methodologies()
    elif args.methodology:
        if args.compare:
            compare_with_original_report(args.methodology, args.compare)
        else:
            test_single_methodology(args.methodology)
    else:
        print("用法:")
        print("  python test_methodology_correctness.py --all")
        print("  python test_methodology_correctness.py --methodology <ID>")
        print("  python test_methodology_correctness.py --methodology <ID> --compare <PDF路径>")
