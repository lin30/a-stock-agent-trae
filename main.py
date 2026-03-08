"""
A股分析 Agent - 主程序入口
"""
import argparse
import sys
import os
from pathlib import Path

from src.utils.pdf_parser import PDFParser
from src.utils.llm_extractor import StrategyExtractor
from src.utils.strategy_db import StrategyDatabase
from src.agents.industry_analyzer import IndustryAnalyzer

# 新增：方法论相关模块
from src.core.methodology_manager import MethodologyManager
from src.models.methodology import MethodologyType


def batch_import_reports():
    """批量导入 data/reports/ 下的所有研报"""
    reports_dir = Path("data/reports")
    if not reports_dir.exists():
        print(f"错误: 研报目录不存在: {reports_dir}")
        return

    pdf_files = list(reports_dir.glob("*.pdf"))
    if not pdf_files:
        print("错误: 未找到任何 PDF 文件")
        return

    print(f"\n找到 {len(pdf_files)} 个研报文件")
    print("=" * 60)

    success_count = 0
    failed_files = []

    for pdf_file in sorted(pdf_files):
        # 从文件名推断元数据
        filename = pdf_file.stem  # 去掉 .pdf 后缀

        # 尝试解析文件名获取信息
        metadata = {"title": filename}

        # 查找机构名称
        sources = ["国投证券", "招商证券", "开源证券", "中泰证券", "慧博智能投研", "中信证券", "华泰证券"]
        for source in sources:
            if source in filename:
                metadata["source"] = source
                break

        # 查找分析师
        if "邹佩轩" in filename:
            metadata["analyst"] = "邹佩轩"
        elif "笃慧" in filename:
            metadata["analyst"] = "笃慧"

        print(f"\n{'='*60}")
        print(f"正在处理: {pdf_file.name}")
        print(f"{'='*60}")

        try:
            import_single_report(str(pdf_file), metadata)
            success_count += 1
        except Exception as e:
            print(f"✗ 导入失败: {e}")
            failed_files.append(pdf_file.name)

    print(f"\n{'='*60}")
    print("批量导入完成")
    print(f"{'='*60}")
    print(f"成功: {success_count}/{len(pdf_files)}")
    if failed_files:
        print(f"失败: {len(failed_files)}")
        for f in failed_files:
            print(f"  - {f}")


def import_single_report(pdf_path: str, metadata: dict = None, verbose: bool = True):
    """
    导入研报并提炼策略

    Args:
        pdf_path: PDF 文件路径
        metadata: 可选的元数据（analyst, source, title）
        verbose: 是否输出详细信息
    """
    if verbose:
        print(f"\n{'='*60}")
        print(f"开始处理研报: {pdf_path}")
        print(f"{'='*60}\n")

    # 初始化组件
    parser = PDFParser()
    db = StrategyDatabase()

    # 检查 LLM 配置
    backend = os.getenv("LLM_BACKEND", "ollama")
    if backend == "claude" and not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("使用 Claude 需要设置 ANTHROPIC_API_KEY 环境变量")

    try:
        # 步骤1: 解析 PDF
        if verbose:
            print("[1/3] 正在解析 PDF...")
        result = parser.parse(pdf_path)
        if verbose:
            print(f"✓ 解析完成，提取了 {len(result['text_content'])} 个字符")

        # 自动提取元数据（如果未提供）
        if not metadata:
            if verbose:
                print("[2/3] 正在识别研报基本信息...")
            auto_metadata = parser.parse_report_info(pdf_path)
            metadata = {
                "title": auto_metadata.get("title") or "未知标题",
                "analyst": auto_metadata.get("analyst") or "未知分析师",
                "source": auto_metadata.get("source") or "未知机构"
            }
        if verbose:
            print(f"  标题: {metadata.get('title')}")
            print(f"  机构: {metadata.get('source')}")
            print(f"  分析师: {metadata.get('analyst')}")

        # 步骤2: LLM 提炼
        backend_name = "Claude" if backend == "claude" else "Ollama"
        if verbose:
            print(f"\n[2/3] 正在使用 {backend_name} 提炼投资策略...")
        extractor = StrategyExtractor()
        strategy = extractor.extract_strategy(result['text_content'], metadata)
        if verbose:
            print(f"✓ 提炼完成")

        # 步骤3: 保存到数据库
        if verbose:
            print("\n[3/3] 正在保存策略到数据库...")
        success = db.add_strategy(strategy)
        if success:
            if verbose:
                print(f"✓ 策略已保存 (ID: {strategy.id})")
        else:
            raise RuntimeError("保存策略失败")

        # 显示提炼结果
        if verbose:
            print(f"\n{'='*60}")
            print("策略提炼结果")
            print(f"{'='*60}")
            print(f"\n类型: {strategy.report_type}")
            print(f"核心观点: {strategy.core_view}")
            print(f"投资逻辑: {strategy.investment_logic}")
            print(f"\n关注板块: {', '.join(strategy.targets.sectors) or '无'}")
            print(f"关注个股: {', '.join(strategy.targets.stocks) or '无'}")
            print(f"\n评级: {strategy.rating} | 信心: {strategy.confidence} | 周期: {strategy.time_horizon}")
            print(f"\n关键论点:")
            for i, point in enumerate(strategy.key_points, 1):
                print(f"  {i}. {point}")
            if strategy.risks:
                print(f"\n风险提示:")
                for i, risk in enumerate(strategy.risks, 1):
                    print(f"  {i}. {risk}")
            print(f"\n标签: {', '.join(strategy.tags)}")
            print(f"\n{'='*60}\n")

        return strategy

    except FileNotFoundError as e:
        raise
    except Exception as e:
        raise RuntimeError(f"处理失败: {e}")


def import_report(pdf_path: str, metadata: dict = None):
    """导入研报（兼容接口，详细输出）"""
    import_single_report(pdf_path, metadata, verbose=True)


def query_strategy(keyword: str):
    """
    查询策略

    Args:
        keyword: 查询关键词（板块/个股/分析师/机构）
    """
    print(f"\n查询策略: {keyword}\n")
    print("=" * 60)

    db = StrategyDatabase()

    # 多维度搜索
    results = []
    results.extend(db.query_by_sector(keyword))
    results.extend(db.query_by_stock(keyword))
    results.extend(db.query_by_analyst(keyword))
    results.extend(db.query_by_source(keyword))
    results.extend(db.query_by_keyword(keyword))

    # 去重
    seen = set()
    unique_results = []
    for s in results:
        if s.id not in seen:
            seen.add(s.id)
            unique_results.append(s)

    if not unique_results:
        print("未找到相关策略\n")
        return

    print(f"找到 {len(unique_results)} 条相关策略\n")

    for strategy in unique_results:
        print(f"\n[{strategy.id}]")
        print(f"标题: {strategy.report_title}")
        print(f"来源: {strategy.source} | 分析师: {strategy.analyst}")
        print(f"时间: {strategy.report_date}")
        print(f"核心观点: {strategy.core_view}")
        print(f"评级: {strategy.rating} | 信心: {strategy.confidence}")
        print(f"板块: {', '.join(strategy.targets.sectors)}")
        print(f"个股: {', '.join(strategy.targets.stocks)}")


def show_consensus(query: str = ""):
    """
    显示市场共识

    Args:
        query: 可选的查询条件
    """
    print(f"\n市场共识分析\n")
    print("=" * 60)

    db = StrategyDatabase()
    consensus = db.get_consensus(query)

    if "message" in consensus:
        print(consensus["message"])
        return

    print(f"\n相关策略总数: {consensus['total_strategies']}\n")

    print("评级分布:")
    for rating, count in consensus['rating_distribution'].items():
        print(f"  {rating}: {count}")

    print("\n热门板块:")
    for sector, count in consensus['top_sectors']:
        print(f"  {sector}: {count} 次")

    print("\n热门个股:")
    for stock, count in consensus['top_stocks']:
        print(f"  {stock}: {count} 次")

    print("\n最新策略:")
    for s in consensus['recent_strategies']:
        print(f"  [{s.report_date}] {s.report_title} - {s.core_view}")


def list_strategies():
    """列出所有策略"""
    db = StrategyDatabase()
    strategies = db.get_all_strategies()

    if not strategies:
        print("\n暂无策略\n")
        return

    print(f"\n共有 {len(strategies)} 条策略\n")
    print("=" * 60)

    for s in sorted(strategies, key=lambda x: x.upload_time, reverse=True):
        print(f"\n[{s.id}]")
        print(f"标题: {s.report_title}")
        print(f"来源: {s.source} | 分析师: {s.analyst}")
        print(f"时间: {s.report_date} | 上传: {s.upload_time}")
        print(f"评级: {s.rating} | {s.time_horizon}")
        print(f"核心观点: {s.core_view}")


def show_stats():
    """显示数据库统计"""
    db = StrategyDatabase()
    stats = db.get_stats()

    print("\n策略库统计")
    print("=" * 60)
    print(f"总策略数: {stats['total_strategies']}")

    # 分类统计
    methodologies = db.get_methodologies()
    industry_strategies = db.get_industry_strategies()
    print(f"  方法论/复盘类: {len(methodologies)}")
    print(f"  行业深度类: {len(industry_strategies)}")

    print(f"机构数: {stats['total_sources']}")
    print(f"分析师数: {stats['total_analysts']}")
    print(f"\n机构列表: {', '.join(stats['sources'])}")
    print(f"\n分析师列表: {', '.join(stats['analysts'][:20])}")
    if len(stats['analysts']) > 20:
        print(f"  ... 等 {len(stats['analysts'])} 位")


# ============================================================
# 新增：方法论相关命令
# ============================================================

def extract_methodology(pdf_path: str, metadata: dict = None):
    """
    从研报PDF中提取方法论

    Args:
        pdf_path: PDF文件路径
        metadata: 可选的元数据（title, analyst, source）
    """
    print(f"\n{'='*60}")
    print(f"从研报提取方法论: {pdf_path}")
    print(f"{'='*60}\n")

    # 初始化组件
    parser = PDFParser()
    manager = MethodologyManager()

    # 解析PDF
    print("[1/2] 正在解析 PDF...")
    result = parser.parse(pdf_path)
    print(f"✓ 解析完成，提取了 {len(result['text_content'])} 个字符")

    # 自动提取元数据
    if not metadata:
        print("[2/2] 正在识别研报基本信息...")
        auto_metadata = parser.parse_report_info(pdf_path)
        metadata = {
            "title": auto_metadata.get("title") or "未知标题",
            "analyst": auto_metadata.get("analyst") or "未知分析师",
            "source": auto_metadata.get("source") or "未知机构",
            "date": auto_metadata.get("date") or ""
        }
    else:
        metadata["date"] = metadata.get("date", "")

    print(f"  标题: {metadata.get('title')}")
    print(f"  机构: {metadata.get('source')}")
    print(f"  分析师: {metadata.get('analyst')}")

    # 提取方法论
    print(f"\n[2/2] 正在提取方法论...")
    methodology = manager.extract_from_report(
        result['text_content'],
        metadata,
        save=True
    )

    # 显示提取结果
    print(f"\n{'='*60}")
    print("方法论提取结果")
    print(f"{'='*60}")
    print(f"\n名称: {methodology.name}")
    print(f"类型: {methodology.type.value}")
    print(f"来源: {methodology.source}")
    print(f"投资风格: {methodology.investment_style}")
    print(f"质量评分: {methodology.quality.overall_score:.2f}")
    print(f"\n核心理念:")
    print(f"  {methodology.layers.philosophy}")
    if methodology.layers.core_beliefs:
        print(f"\n核心信仰:")
        for belief in methodology.layers.core_beliefs[:3]:
            print(f"  - {belief}")
    if methodology.applicable_factors:
        print(f"\n因子暴露:")
        for fe in methodology.applicable_factors:
            if fe.relevance_score > 0.5:
                print(f"  - {fe.factor_name}: {fe.relevance_score:.1f} ({fe.reasoning})")
    print(f"\n{'='*60}\n")


def list_methodologies(sort_by: str = "created_at"):
    """列出所有方法论"""
    print("\n投资方法论库")
    print("=" * 60)

    manager = MethodologyManager()
    methodologies = manager.list_methodologies(sort_by=sort_by, descending=True)

    if not methodologies:
        print("\n暂无方法论\n")
        return

    print(f"\n共有 {len(methodologies)} 个方法论\n")
    print("=" * 60)

    for m in methodologies:
        print(f"\n[{m.id}]")
        print(f"名称: {m.name}")
        print(f"类型: {m.type.value} | 风格: {m.investment_style}")
        print(f"来源: {m.source} | 时间: {m.created_at}")
        print(f"质量评分: {m.quality.overall_score:.2f}")
        print(f"核心理念: {m.layers.philosophy[:80]}...")
        if m.applicable_factors:
            factors = [f"{f.factor_name}:{f.relevance_score:.1f}"
                       for f in m.applicable_factors if f.relevance_score > 0.5]
            print(f"主要因子: {', '.join(factors)}")


def show_methodology(methodology_id: str):
    """显示单个方法论的详细信息"""
    print(f"\n方法论详情: {methodology_id}")
    print("=" * 60)

    manager = MethodologyManager()
    methodology = manager.get_methodology(methodology_id)

    if not methodology:
        print(f"\n未找到方法论: {methodology_id}\n")
        return

    print(f"\n名称: {methodology.name}")
    print(f"类型: {methodology.type.value}")
    print(f"来源: {methodology.source}")
    print(f"创建时间: {methodology.created_at}")
    print(f"\n属性:")
    print(f"  投资风格: {methodology.investment_style}")
    print(f"  时间周期: {methodology.time_horizon}")
    print(f"  市场周期: {methodology.market_cycle_preference}")
    print(f"  质量评分: {methodology.quality.overall_score:.2f}")

    # 理念层
    print(f"\n{'─'*60}")
    print("理念层（投资哲学）")
    print(f"{'─'*60}")
    print(f"\n{methodology.layers.philosophy}")
    if methodology.layers.core_beliefs:
        print(f"\n核心信仰:")
        for i, belief in enumerate(methodology.layers.core_beliefs, 1):
            print(f"  {i}. {belief}")

    # 策略层
    if methodology.layers.strategy_focus:
        print(f"\n{'─'*60}")
        print("策略层（投资策略）")
        print(f"{'─'*60}")
        print(f"\n策略关注点:")
        for focus in methodology.layers.strategy_focus:
            print(f"  - {focus}")
        if methodology.layers.allocation_logic:
            print(f"\n配置逻辑: {methodology.layers.allocation_logic}")
        if methodology.layers.selection_criteria:
            print(f"\n选股标准:")
            for criteria in methodology.layers.selection_criteria:
                print(f"  - {criteria}")

    # 执行层
    if methodology.layers.entry_conditions or methodology.layers.exit_conditions:
        print(f"\n{'─'*60}")
        print("执行层（具体执行）")
        print(f"{'─'*60}")
        if methodology.layers.entry_conditions:
            print(f"\n买入条件:")
            for cond in methodology.layers.entry_conditions:
                print(f"  - {cond}")
        if methodology.layers.exit_conditions:
            print(f"\n卖出条件:")
            for cond in methodology.layers.exit_conditions:
                print(f"  - {cond}")
        if methodology.layers.position_sizing:
            print(f"\n仓位管理: {methodology.layers.position_sizing}")
        if methodology.layers.risk_control:
            print(f"\n风控措施:")
            for risk in methodology.layers.risk_control:
                print(f"  - {risk}")

    # 因子暴露度
    if methodology.applicable_factors:
        print(f"\n{'─'*60}")
        print("因子暴露度")
        print(f"{'─'*60}")
        for fe in methodology.applicable_factors:
            bar = "█" * int(fe.relevance_score * 10)
            print(f"\n{fe.factor_name}: {fe.relevance_score:.1f} {bar}")
            print(f"  {fe.reasoning}")

    # 案例研究
    if methodology.case_studies:
        print(f"\n{'─'*60}")
        print("案例研究")
        print(f"{'─'*60}")
        for i, case in enumerate(methodology.case_studies, 1):
            print(f"\n案例{i}:")
            print(f"  {case}")

    # 质量评估
    print(f"\n{'─'*60}")
    print("质量评估")
    print(f"{'─'*60}")
    q = methodology.quality
    print(f"\n完整性: {q.completeness:.2f}")
    print(f"可操作性: {q.operability:.2f}")
    print(f"清晰度: {q.clarity:.2f}")
    print(f"证据充分性: {q.evidence_level:.2f}")
    print(f"综合评分: {q.overall_score:.2f}")
    if q.quality_flags:
        print(f"\n质量标记:")
        for flag in q.quality_flags:
            print(f"  ✓ {flag}")
    if q.improvement_suggestions:
        print(f"\n改进建议:")
        for s in q.improvement_suggestions:
            print(f"  - {s}")

    print(f"\n{'='*60}\n")


def filter_methodologies(methodology_type: str = None, factor: str = None, min_quality: float = None):
    """过滤方法论"""
    print("\n方法论筛选")
    print("=" * 60)

    manager = MethodologyManager()

    # 解析类型
    type_enum = None
    if methodology_type:
        try:
            type_enum = MethodologyType(methodology_type)
        except ValueError:
            print(f"无效的方法论类型: {methodology_type}")
            print(f"有效类型: {[t.value for t in MethodologyType]}")
            return

    # 解析质量分数
    min_score = float(min_quality) if min_quality else None

    # 过滤
    results = manager.db.filter_methodologies(
        type_filter=type_enum,
        factor_filter=factor,
        min_quality=min_score
    )

    if not results:
        print("\n未找到符合条件的方法论\n")
        return

    filters = []
    if type_enum:
        filters.append(f"类型={type_enum.value}")
    if factor:
        filters.append(f"因子={factor}")
    if min_score:
        filters.append(f"质量>={min_score}")

    print(f"\n筛选条件: {', '.join(filters) if filters else '无'}")
    print(f"找到 {len(results)} 个方法论\n")

    for m in results:
        print(f"\n[{m.id}]")
        print(f"名称: {m.name}")
        print(f"类型: {m.type.value} | 质量: {m.quality.overall_score:.2f}")
        print(f"核心理念: {m.layers.philosophy[:60]}...")


def compare_methodologies(industry: str, methodology_ids: str = None, factor_filter: str = None):
    """
    多方法论对比分析

    Args:
        industry: 行业名称
        methodology_ids: 逗号分隔的方法论ID列表
        factor_filter: 逗号分隔的因子名称列表
    """
    print(f"\n{'='*60}")
    print(f"多方法论对比分析: {industry}")
    print(f"{'='*60}\n")

    manager = MethodologyManager()

    # 解析方法论ID列表
    ids = None
    if methodology_ids:
        ids = [id.strip() for id in methodology_ids.split(",")]
        print(f"指定方法论: {len(ids)} 个")
        for id in ids[:3]:
            m = manager.get_methodology(id)
            if m:
                print(f"  - {m.name}")
        if len(ids) > 3:
            print(f"  ... 等 {len(ids)} 个")

    # 解析因子过滤
    factors = None
    if factor_filter:
        factors = [f.strip() for f in factor_filter.split(",")]
        print(f"\n因子过滤: {', '.join(factors)}")

    print()

    # 执行对比分析
    result = manager.apply_multiple_to_industry(
        industry=industry,
        methodology_ids=ids,
        factor_filter=factors
    )

    # 显示结果
    if "error" in result:
        print(f"错误: {result['error']}\n")
        return

    print(f"\n{'='*60}")
    print("对比分析结果")
    print(f"{'='*60}\n")

    # 方法论列表
    print(f"参与对比的方法论: {result['methodology_count']} 个\n")
    for m in result['methodologies']:
        print(f"  - {m['name']} ({m['type']})")
        print(f"    评级: {m['rating']} (评分: {m['score']})")

    # 评级共识
    consensus = result.get('rating_consensus', {})
    if consensus:
        print(f"\n{'─'*60}")
        print("评级共识")
        print(f"{'─'*60}")
        print(f"\n评级分布:")
        for rating, count in consensus.get('distribution', {}).items():
            print(f"  {rating}: {count}")
        print(f"\n平均分: {consensus.get('average_score', 'N/A')}")
        print(f"分数范围: {consensus.get('score_range', 'N/A')}")
        print(f"共识水平: {consensus.get('consensus_level', 'N/A')}")
        print(f"共识观点: {consensus.get('consensus_view', 'N/A')}")

    # 推荐
    recommendations = result.get('recommendations', [])
    if recommendations:
        print(f"\n{'─'*60}")
        print("推荐方法论")
        print(f"{'─'*60}")
        for r in recommendations:
            print(f"  - {r}")

    print(f"\n{'='*60}\n")


def show_methodology_stats():
    """显示方法论库统计"""
    print("\n方法论库统计")
    print("=" * 60)

    manager = MethodologyManager()
    stats = manager.get_statistics()

    print(f"\n总数: {stats['total_count']}")
    print(f"平均质量: {stats['avg_quality_score']}")
    print(f"高质量: {stats['high_quality_count']} 个")

    print(f"\n按类型分布:")
    for type_name, count in stats['by_type'].items():
        print(f"  {type_name}: {count}")

    print(f"\n因子覆盖:")
    for factor, info in stats['factor_coverage'].items():
        if info['count'] > 0:
            print(f"  {factor}: {info['count']} 个, 平均相关度 {info['avg_score']:.2f}")


def show_methodology():
    """显示综合方法论"""
    print("\n综合投资方法论")
    print("=" * 60)

    db = StrategyDatabase()
    result = db.synthesize_methodology()

    if "message" in result:
        print(result["message"])
        return

    print(f"\n总计 {result['total_methodologies']} 篇方法论研报\n")

    print("方法论列表:")
    for m in result["methodology_list"]:
        method_name = m['methodology_name'] or "未命名"
        print(f"  - [{method_name}] {m['title']}")
        print(f"    来源: {m['source']}")
        print(f"    核心观点: {m['core_view']}")

    print(f"\n{'='*60}")
    print("综合框架")
    print(f"{'='*60}\n")

    framework = result["synthesized_framework"]

    print("核心原则:")
    for item in framework["core_principles"]:
        print(f"  - {item['principle']}")
        print(f"    来源: {item['source']}")

    print("\n关键指标:")
    for item in framework["key_indicators"]:
        print(f"  - {item['indicator']}")
        print(f"    来源: {item['source']}")

    print("\n决策时点:")
    for item in framework["decision_points"]:
        print(f"  - {item['point']}")
        print(f"    来源: {item['source']}")

    print("\n历史经验:")
    for item in framework["historical_lessons"]:
        print(f"  - {item['lesson']}")
        print(f"    来源: {item['source']}")


def apply_methodology(industry: str):
    """将方法论应用到行业"""
    print(f"\n将方法论应用到行业: {industry}")
    print("=" * 60)

    db = StrategyDatabase()
    result = db.apply_methodology_to_industry(industry)

    if "message" in result:
        print(result["message"])
        return

    print(f"\n行业策略: {len(result['industry_strategies'])} 篇\n")
    for s in result["industry_strategies"]:
        print(f"  - {s['title']}")
        print(f"    核心观点: {s['core_view']}")
        print(f"    评级: {s['rating']} | 信心: {s['confidence']}")

    print(f"\n{'='*60}")
    print("方法论指导")
    print(f"{'='*60}\n")

    for m in result["methodology_guidance"]:
        print(f"【{m['methodology_name']}】")
        print(f"来源: {m['source']}")
        print(f"核心观点: {m['core_view']}")

        if m['applicable_principles']:
            print("\n适用原则:")
            for p in m['applicable_principles']:
                print(f"  - {p}")

        if m['key_indicators']:
            print("\n关键指标:")
            for i in m['key_indicators']:
                print(f"  - {i}")

        if m['decision_points']:
            print("\n决策时点:")
            for d in m['decision_points']:
                print(f"  - {d}")

        if m['lessons_to_apply']:
            print("\n可应用经验:")
            for l in m['lessons_to_apply']:
                print(f"  - {l}")

        print()


def decision_support(industry: str):
    """获取投资决策支持"""
    print(f"\n投资决策支持报告: {industry}")
    print("=" * 60)

    db = StrategyDatabase()
    result = db.get_investment_decision_support(industry)

    if "message" in result:
        print(result["message"])
        return

    print(f"\n摘要")
    print("-" * 60)
    summary = result["summary"]
    print(f"策略数量: {summary['total_strategies']}")
    print(f"评级共识: {summary['rating_consensus']}")
    print(f"相关板块: {', '.join(summary['related_sectors'])}")
    print(f"关注个股: {', '.join(summary['watch_stocks'])}")

    print(f"\n{'='*60}")
    print("行业分析")
    print(f"{'='*60}\n")

    for s in result["industry_analysis"]:
        print(f"【{s['title']}】")
        print(f"来源: {s['source']}")
        print(f"核心观点: {s['core_view']}")
        print(f"评级: {s['rating']} | 信心: {s['confidence']}")

        if s['key_points']:
            print("\n关键论点:")
            for p in s['key_points']:
                print(f"  - {p}")

        if s['risks']:
            print("\n风险提示:")
            for r in s['risks']:
                print(f"  - {r}")

        print()

    print(f"{'='*60}")
    print("方法论指导")
    print(f"{'='*60}\n")

    for m in result["methodology_guidance"]:
        print(f"【{m['name']}】")
        print(f"来源: {m['source']}")

        if m['core_principles']:
            print("\n核心原则:")
            for p in m['core_principles']:
                print(f"  - {p}")

        if m['key_indicators']:
            print("\n关键指标:")
            for i in m['key_indicators']:
                print(f"  - {i}")

        if m['decision_points']:
            print("\n决策时点:")
            for d in m['decision_points']:
                print(f"  - {d}")

        print()

    if result["actionable_insights"]:
        print(f"{'='*60}")
        print("可操作洞察")
        print(f"{'='*60}\n")
        for insight in result["actionable_insights"]:
            print(f"  {insight}")


def analyze_industry(industry: str, full_report: bool = False):
    """
    生成行业投资分析报告（结合方法论 + 实时数据）

    Args:
        industry: 行业名称
        full_report: 是否输出完整报告
    """
    print(f"\n{'='*70}")
    print(f"行业投资分析报告: {industry}")
    print(f"{'='*70}\n")

    analyzer = IndustryAnalyzer()
    report = analyzer.analyze_industry(industry)

    # 核心结论
    print(f"【投资评级】{report['recommendation']} (综合得分: {report['total_score']}/100)")
    print(f"【市场周期】{report['market_cycle']}")
    print(f"【推荐风格】{report['recommended_style']}")
    print(f"【政策支持】{report['policy_analysis']['support_level']}")

    # 基本面
    print(f"\n【基本面分析】")
    fa = report['fundamentals_analysis']
    print(f"  营收增速: {fa['revenue_growth']}%")
    print(f"  利润增速: {fa['profit_growth']}%")
    print(f"  ROE: {fa['roe']}%")
    print(f"  PE分位: {fa['pe_percentile']}%")
    print(f"  景气指数: {fa['prosperity_index']}")

    # 投资建议
    print(f"\n【投资建议】")
    sug = report['investment_suggestion']
    print(f"  买入时机: {sug['timing']}")
    print(f"  建议仓位: {sug['position']}")
    print(f"  持有周期: {sug['holding_period']}")

    # 宏观分析
    if full_report:
        print(f"\n【宏观环境】")
        macro_signals = report['macro_analysis']['signals']
        if macro_signals['trend']:
            print(f"  趋势: {', '.join(macro_signals['trend'])}")
        if macro_signals['opportunities']:
            print(f"  机会: {', '.join(macro_signals['opportunities'])}")
        if macro_signals['risks']:
            print(f"  风险: {', '.join(macro_signals['risks'])}")

    # 政策分析
    print(f"\n【政策分析】")
    pa = report['policy_analysis']
    if pa['positive_factors']:
        print(f"  利好: {', '.join(pa['positive_factors'])}")
    if pa['negative_factors']:
        print(f"  利空: {', '.join(pa['negative_factors'])}")

    # 研报观点
    if report['research_views']['latest_views']:
        print(f"\n【研报观点】(共{report['research_views']['total_reports']}篇)")
        for view in report['research_views']['latest_views']:
            print(f"  - {view['source']}: {view['core_view']}")
            print(f"    评级: {view['rating']}")

    # 操作计划
    print(f"\n【操作计划】")
    action = report['action_plan']
    print(f"  整体建议: {action['overall_advice']}")
    print(f"  买入时机: {action['timing']}")
    print(f"  建议仓位: {action['position']}")
    if action['buy_criteria']:
        print(f"  买入条件:")
        for criteria in action['buy_criteria'][:3]:
            print(f"    - {criteria}")
    if action['risk_control']:
        print(f"  风险控制:")
        for risk in action['risk_control'][:3]:
            print(f"    - {risk}")

    # 关注标的
    if action['watch_list']:
        print(f"\n【关注标的】")
        for stock in action['watch_list']:
            print(f"  {stock['name']} ({stock['code']}): "
                  f"现价≈{stock.get('target_price', 'N/A')}, "
                  f"止损≈{stock.get('stop_loss', 'N/A')}")

    print(f"\n{'='*70}\n")


def screen_industries():
    """筛选最佳投资行业"""
    print(f"\n{'='*70}")
    print("行业筛选报告")
    print(f"{'='*70}\n")

    analyzer = IndustryAnalyzer()
    results = analyzer.screen_industries()

    print(f"{'行业':<15} {'得分':<8} {'评级':<12} {'政策支持':<12}")
    print("-" * 70)

    for r in results[:10]:
        print(f"{r['industry']:<15} {r['score']:<8.1f} {r['recommendation']:<12} {r['policy_support']:<12}")

    print(f"\n{'='*70}")
    print(f"\n推荐关注: {results[0]['industry']} (得分: {results[0]['score']})")
    print(f"理由: {results[0]['recommendation']}, {results[0]['policy_support']}\n")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="A股分析 Agent - 研报解析与策略管理",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 导入研报
  python main.py --import-report data/reports/sample.pdf

  # 查询策略
  python main.py --query "机器人"

  # 显示统计
  python main.py --stats

  # 【方法论】从研报提取方法论
  python main.py --extract-methodology data/reports/sample.pdf

  # 【方法论】列出所有方法论
  python main.py --list-methodologies

  # 【方法论】查看方法论详情
  python main.py --show-methodology methodology_20260114_120000

  # 【方法论】过滤方法论
  python main.py --filter-methodologies --type 景气度
  python main.py --filter-methodologies --factor 成长 --min-quality 0.7

  # 【方法论】多方法论对比
  python main.py --compare-methodologies 机器人
  python main.py --compare-methodologies 机器人 --methodology-classes id1,id2,id3
  python main.py --compare-methodologies 机器人 --factor-filter 景气度,成长

  # 【方法论】显示方法论统计
  python main.py --methodology-stats
        """
    )

    # 原有命令
    parser.add_argument("--import-report", metavar="PDF_PATH",
                       help="导入研报 PDF 并提炼策略")
    parser.add_argument("--batch-import", action="store_true",
                       help="批量导入 data/reports/ 下所有研报")
    parser.add_argument("--query", metavar="KEYWORD",
                       help="查询策略（板块/个股/分析师）")
    parser.add_argument("--consensus", metavar="QUERY", nargs="?", const="",
                       help="显示市场共识（可选指定查询条件）")
    parser.add_argument("--methodology", action="store_true",
                       help="显示综合投资方法论（旧版）")
    parser.add_argument("--apply-methodology", metavar="INDUSTRY",
                       help="将方法论应用到指定行业（旧版）")
    parser.add_argument("--decision-support", metavar="INDUSTRY",
                       help="获取投资决策支持报告")
    parser.add_argument("--analyze-industry", metavar="INDUSTRY",
                       help="生成行业投资分析报告（方法论+实时数据）")
    parser.add_argument("--screen-industries", action="store_true",
                       help="筛选最佳投资行业")
    parser.add_argument("--list", action="store_true",
                       help="列出所有策略")
    parser.add_argument("--stats", action="store_true",
                       help="显示数据库统计")

    # 新增：方法论相关命令
    parser.add_argument("--extract-methodology", metavar="PDF_PATH",
                       help="从研报PDF中提取方法论")
    parser.add_argument("--list-methodologies", action="store_true",
                       help="列出所有方法论")
    parser.add_argument("--show-methodology", metavar="ID",
                       help="显示指定方法论的详细信息")
    parser.add_argument("--filter-methodologies", action="store_true",
                       help="过滤方法论（配合 --type, --factor, --min-quality 使用）")
    parser.add_argument("--compare-methodologies", metavar="INDUSTRY",
                       help="多方法论对比分析")
    parser.add_argument("--methodology-stats", action="store_true",
                       help="显示方法论库统计")

    # 过滤参数
    parser.add_argument("--type", metavar="TYPE",
                       help="方法论类型（如：景气度、估值、成长等）")
    parser.add_argument("--factor", metavar="FACTOR",
                       help="因子名称（如：景气度、估值、成长等）")
    parser.add_argument("--min-quality", metavar="SCORE",
                       help="最低质量评分（0-1）")
    parser.add_argument("--methodology-ids", metavar="IDS",
                       help="逗号分隔的方法论ID列表")
    parser.add_argument("--factor-filter", metavar="FACTORS",
                       help="逗号分隔的因子名称列表")

    # 可选的元数据参数
    parser.add_argument("--analyst", metavar="NAME", help="分析师姓名")
    parser.add_argument("--source", metavar="NAME", help="机构名称")
    parser.add_argument("--title", metavar="TITLE", help="研报标题")
    parser.add_argument("--full", action="store_true",
                       help="显示完整报告（配合 --analyze-industry 使用）")

    args = parser.parse_args()

    # 执行相应命令
    if args.extract_methodology:
        # 提取方法论
        metadata = {}
        if args.analyst:
            metadata["analyst"] = args.analyst
        if args.source:
            metadata["source"] = args.source
        if args.title:
            metadata["title"] = args.title
        extract_methodology(args.extract_methodology, metadata)

    elif args.list_methodologies:
        # 列出所有方法论
        list_methodologies()

    elif args.show_methodology:
        # 显示方法论详情
        show_methodology(args.show_methodology)

    elif args.filter_methodologies:
        # 过滤方法论
        filter_methodologies(
            methodology_type=args.type,
            factor=args.factor,
            min_quality=args.min_quality
        )

    elif args.compare_methodologies:
        # 多方法论对比
        compare_methodologies(
            industry=args.compare_methodologies,
            methodology_ids=args.methodology_ids,
            factor_filter=args.factor_filter
        )

    elif args.methodology_stats:
        # 方法论统计
        show_methodology_stats()

    elif args.import_report:
        metadata = {}
        if args.analyst:
            metadata["analyst"] = args.analyst
        if args.source:
            metadata["source"] = args.source
        if args.title:
            metadata["title"] = args.title
        import_report(args.import_report, metadata)

    elif args.batch_import:
        batch_import_reports()

    elif args.query:
        query_strategy(args.query)

    elif args.consensus is not None:
        show_consensus(args.consensus)

    elif args.methodology:
        show_methodology()

    elif args.apply_methodology:
        apply_methodology(args.apply_methodology)

    elif args.decision_support:
        decision_support(args.decision_support)

    elif args.analyze_industry:
        analyze_industry(args.analyze_industry, full_report=args.full)

    elif args.screen_industries:
        screen_industries()

    elif args.list:
        list_strategies()

    elif args.stats:
        show_stats()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
