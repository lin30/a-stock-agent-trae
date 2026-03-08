"""
数据迁移脚本

将现有 Strategy 中的 framework 字段提取为独立的 Methodology 对象。
"""
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.strategy import Strategy
from src.models.methodology import (
    Methodology,
    MethodologyType,
    MethodologyLayer,
    FactorExposure,
    MethodologyQuality,
    generate_methodology_id
)
from src.databases.methodology_db import MethodologyDatabase


def infer_methodology_type(name: str, framework: Dict) -> MethodologyType:
    """推断方法论类型"""
    principles = " ".join(framework.get("core_principles", []))

    if "景气" in name or "景气" in principles:
        return MethodologyType.FACTOR_PROSPERITY
    elif "估值" in name or "估值" in principles:
        return MethodologyType.FACTOR_VALUATION
    elif "成长" in name or "成长" in principles:
        return MethodologyType.FACTOR_GROWTH
    elif "科技" in name or "技术" in principles:
        return MethodologyType.FACTOR_TECH
    elif "宏观" in name or "周期" in principles:
        return MethodologyType.MACRO
    elif "政策" in name or "政策" in principles:
        return MethodologyType.POLICY
    else:
        return MethodologyType.GENERAL


def infer_factor_exposure(framework: Dict) -> List[FactorExposure]:
    """推断因子暴露度"""
    principles = " ".join(framework.get("core_principles", []))
    indicators = " ".join(framework.get("key_indicators", []))
    text = principles + " " + indicators

    factors = []

    # 景气度因子
    if "景气" in text:
        factors.append(FactorExposure(
            factor_name="景气度",
            relevance_score=0.8,
            reasoning="方法论中明确提及景气度"
        ))
    else:
        factors.append(FactorExposure(
            factor_name="景气度",
            relevance_score=0.3,
            reasoning="未明确提及景气度"
        ))

    # 估值因子
    if "估值" in text or "PE" in text or "PB" in text:
        factors.append(FactorExposure(
            factor_name="估值",
            relevance_score=0.7,
            reasoning="方法论中提及估值指标"
        ))
    else:
        factors.append(FactorExposure(
            factor_name="估值",
            relevance_score=0.2,
            reasoning="未明确提及估值"
        ))

    # 成长因子
    if "成长" in text or "增速" in text or "增长" in text:
        factors.append(FactorExposure(
            factor_name="成长",
            relevance_score=0.8,
            reasoning="方法论中关注成长性"
        ))
    else:
        factors.append(FactorExposure(
            factor_name="成长",
            relevance_score=0.4,
            reasoning="未明确强调成长性"
        ))

    # 科技因子
    if "科技" in text or "技术" in text or "创新" in text:
        factors.append(FactorExposure(
            factor_name="科技",
            relevance_score=0.7,
            reasoning="方法论中关注技术创新"
        ))
    else:
        factors.append(FactorExposure(
            factor_name="科技",
            relevance_score=0.2,
            reasoning="未明确关注技术因素"
        ))

    # 政策因子
    if "政策" in text:
        factors.append(FactorExposure(
            factor_name="政策",
            relevance_score=0.6,
            reasoning="方法论中关注政策因素"
        ))
    else:
        factors.append(FactorExposure(
            factor_name="政策",
            relevance_score=0.3,
            reasoning="未明确提及政策"
        ))

    return factors


def assess_framework_quality(framework: Dict) -> MethodologyQuality:
    """评估框架质量"""
    # 完整性
    has_name = bool(framework.get("methodology_name"))
    has_principles = len(framework.get("core_principles", [])) >= 3
    has_indicators = len(framework.get("key_indicators", [])) >= 2
    has_decision_points = len(framework.get("decision_points", [])) >= 1
    has_case = bool(framework.get("case_study"))

    completeness = sum([has_name, has_principles, has_indicators, has_decision_points, has_case]) / 5

    # 可操作性
    operability = 0.6 if has_decision_points else 0.3

    # 清晰度
    clarity = 0.7 if has_principles else 0.4

    # 证据充分性
    evidence_level = 0.8 if has_case else 0.4

    # 综合评分
    overall_score = (completeness + operability + clarity + evidence_level) / 4

    # 质量标记
    quality_flags = []
    if completeness > 0.8:
        quality_flags.append("信息完整")
    if has_case:
        quality_flags.append("有案例支撑")
    if not has_decision_points:
        quality_flags.append("缺少决策时点")

    # 改进建议
    improvement_suggestions = []
    if not has_principles:
        improvement_suggestions.append("补充核心原则")
    if not has_case:
        improvement_suggestions.append("添加典型案例")
    if not has_decision_points:
        improvement_suggestions.append("明确买卖决策点")

    return MethodologyQuality(
        completeness=completeness,
        operability=operability,
        clarity=clarity,
        evidence_level=evidence_level,
        overall_score=overall_score,
        quality_flags=quality_flags,
        improvement_suggestions=improvement_suggestions
    )


def migrate_framework_to_methodology(
    strategy_id: str,
    strategy_data: Dict[str, Any]
) -> Methodology:
    """将 Strategy 的 framework 字段转换为 Methodology"""
    framework = strategy_data.get("framework", {})

    # 提取方法论名称
    methodology_name = framework.get("methodology_name", "")
    if not methodology_name:
        methodology_name = strategy_data.get("report_title", "未命名")

    # 推断方法论类型
    methodology_type = infer_methodology_type(methodology_name, framework)

    # 构建三层结构
    layers = MethodologyLayer(
        philosophy=strategy_data.get("core_view", "") + " " + strategy_data.get("investment_logic", ""),
        core_beliefs=framework.get("core_principles", []),
        strategy_focus=framework.get("key_indicators", []),
        allocation_logic="",
        selection_criteria=[],
        entry_conditions=framework.get("decision_points", []),
        exit_conditions=[],
        position_sizing="",
        risk_control=[]
    )

    # 构建因子暴露度
    applicable_factors = infer_factor_exposure(framework)

    # 质量评估
    quality = assess_framework_quality(framework)

    # 创建方法论
    methodology = Methodology(
        id=generate_methodology_id(),
        name=methodology_name,
        type=methodology_type,
        source=strategy_data.get("source", "未知"),
        created_at=strategy_data.get("upload_time", ""),
        layers=layers,
        applicable_factors=applicable_factors,
        investment_style="混合",
        time_horizon=strategy_data.get("time_horizon", ""),
        market_cycle_preference="全周期",
        case_studies=[framework.get("case_study", "")] if framework.get("case_study") else [],
        quality=quality,
        original_report_id=strategy_id,
        tags=strategy_data.get("tags", [])
    )

    return methodology


def run_migration():
    """执行迁移"""
    import json

    strategies_dir = Path("data/strategies")
    if not strategies_dir.exists():
        print(f"❌ 策略目录不存在: {strategies_dir}")
        return

    # 初始化方法论数据库
    methodology_db = MethodologyDatabase("data/methodologies")

    # 获取所有策略文件
    strategy_files = list(strategies_dir.glob("strategy_*.json"))
    print(f"找到 {len(strategy_files)} 个策略文件")

    migrated_count = 0
    skipped_count = 0
    error_count = 0

    for strategy_file in strategy_files:
        try:
            # 读取策略
            with open(strategy_file, 'r', encoding='utf-8') as f:
                strategy_data = json.load(f)

            # 检查是否有framework字段且不为空
            framework = strategy_data.get("framework", {})
            methodology_name = framework.get("methodology_name", "")

            if not methodology_name:
                skipped_count += 1
                continue

            # 检查report_type
            report_type = strategy_data.get("report_type", "")
            if report_type == "方法论" or report_type == "复盘总结":
                # 转换为方法论
                methodology = migrate_framework_to_methodology(
                    strategy_data["id"],
                    strategy_data
                )

                # 保存方法论
                success = methodology_db.add_methodology(methodology)
                if success:
                    migrated_count += 1
                    print(f"✓ 迁移成功: {strategy_data['report_title']} -> {methodology.name}")
                    print(f"  方法论ID: {methodology.id}")
                    print(f"  质量评分: {methodology.quality.overall_score:.2f}")

                    # 更新策略文件的related_methodology_ids
                    strategy_data["related_methodology_ids"] = [methodology.id]

                    # 保存更新后的策略文件
                    with open(strategy_file, 'w', encoding='utf-8') as f:
                        json.dump(strategy_data, f, ensure_ascii=False, indent=2)

                    # 可选：删除framework字段
                    # del strategy_data["framework"]
                    # with open(strategy_file, 'w', encoding='utf-8') as f:
                    #     json.dump(strategy_data, f, ensure_ascii=False, indent=2)
                else:
                    print(f"⚠️ 保存失败: {methodology.name}")
                    error_count += 1

        except Exception as e:
            error_count += 1
            print(f"❌ 迁移失败: {strategy_file.name}, 错误: {e}")

    print(f"\n迁移完成:")
    print(f"  成功: {migrated_count}")
    print(f"  跳过: {skipped_count}")
    print(f"  失败: {error_count}")

    # 打印统计信息
    stats = methodology_db.get_statistics()
    print(f"\n方法论数据库统计:")
    print(f"  总数: {stats['total_count']}")
    print(f"  按类型: {stats['by_type']}")
    print(f"  平均质量: {stats['avg_quality_score']}")
    print(f"  高质量: {stats['high_quality_count']}")


if __name__ == "__main__":
    print("=" * 60)
    print("策略到方法论的迁移脚本")
    print("=" * 60)
    print()

    # 确认
    response = input("这将读取 data/strategies/ 中的策略文件并创建方法论。\n是否继续？(yes/no): ")
    if response.lower() in ["yes", "y"]:
        run_migration()
    else:
        print("已取消")
