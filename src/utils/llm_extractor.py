"""
增强的LLM研报提炼器
支持方法论、复盘、行业三类研报的差异化提取
"""
import os
import json
import re
from typing import Dict, Any, Literal, Tuple
from datetime import datetime

from src.models.strategy import Strategy, StrategyTarget, QuantitativeData, HistoricalAnalogy, Timeline, generate_strategy_id

# 注意：InvestmentFramework 已移至 src/models/methodology.py
# 这里保留一个兼容性引用，但不再使用
try:
    from src.models.methodology import MethodologyLayer as InvestmentFramework
except ImportError:
    # 如果导入失败，定义一个空类作为占位
    class InvestmentFramework:
        pass


class StrategyExtractor:
    """增强的策略提炼器"""

    def __init__(self,
                 backend: Literal["claude", "ollama"] = None,
                 model: str = None,
                 api_key: str = None):
        """
        初始化提炼器

        Args:
            backend: 后端类型，"claude" 或 "ollama"，默认从环境变量读取
            model: 模型名称
            api_key: API Key（仅 Claude 需要）
        """
        self.backend = backend or os.getenv("LLM_BACKEND", "ollama")
        self.model = model

        if self.backend == "claude":
            self._init_claude(api_key)
        elif self.backend == "ollama":
            self._init_ollama(model)
        else:
            raise ValueError(f"不支持的后端: {self.backend}")

    def _init_claude(self, api_key: str = None):
        """初始化 Claude 客户端"""
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError("请安装 anthropic: pip install anthropic")

        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("请设置 ANTHROPIC_API_KEY 环境变量")

        self.client = Anthropic(api_key=self.api_key)
        self.model = self.model or "claude-sonnet-4-20250514"
        print(f"✓ 使用 Claude 模型: {self.model}")

    def _init_ollama(self, model: str = None):
        """初始化 Ollama 客户端"""
        try:
            from ollama import Client
        except ImportError:
            raise ImportError("请安装 ollama: pip install ollama")

        # Ollama 默认本地地址
        ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.client = Client(host=ollama_host)
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5:14b-instruct")
        print(f"✓ 使用 Ollama 模型: {self.model}")

    def detect_report_type(self, title: str, text: str = "") -> str:
        """
        自动检测研报类型

        Args:
            title: 研报标题
            text: 研报文本内容（可选）

        Returns:
            研报类型：方法论/复盘总结/行业深度
        """
        title_lower = title.lower()

        # 方法论类关键词（高优先级）
        methodology_strong = ["方法论", "经济学", "投资论", "总论", "理论基础"]
        methodology_weak = ["框架", "策略", "模式", "思维", "定价"]

        # 复盘类关键词（高优先级）
        review_strong = ["启示录", "二十年", "历史复盘", "康波", "周期"]
        review_weak = ["复盘", "历史", "回顾", "案例", "经验", "类比"]

        # 行业类关键词（最高优先级 - 如果有明确行业+深度）
        industry_strong = ["行业深度", "公司深度", "企业研究", "专题"]

        # 强行业类：标题中有"行业深度"等明确标识
        if any(kw in title for kw in industry_strong):
            # 但如果同时有方法论强关键词，优先判断为方法论
            if any(kw in title for kw in methodology_strong):
                return "方法论"
            return "行业深度"

        # 强方法论：明确的理论和方法
        if any(kw in title for kw in methodology_strong):
            return "方法论"

        # 强复盘：明确的历史复盘
        if any(kw in title for kw in review_strong):
            return "复盘总结"

        # 弱方法论：包含方法论相关词汇
        if any(kw in title for kw in methodology_weak):
            # 排除行业深度类
            if "行业" not in title and "公司" not in title:
                return "方法论"

        # 弱复盘：包含复盘相关词汇
        if any(kw in title for kw in review_weak):
            # 排除行业深度类
            if "行业深度" not in title and "公司深度" not in title:
                return "复盘总结"

        # 默认为行业深度
        return "行业深度"

    def extract_strategy(self, report_text: str,
                         metadata: Dict[str, str] = None,
                         report_type: str = None) -> Strategy:
        """
        从研报文本中提炼投资策略

        Args:
            report_text: 研报文本内容
            metadata: 研报元数据（标题、分析师、机构等）
            report_type: 研报类型（如果不提供则自动检测）

        Returns:
            策略对象
        """
        metadata = metadata or {}

        # 检测研报类型
        if report_type is None:
            report_type = self.detect_report_type(metadata.get("title", ""), report_text)

        print(f"  研报类型: {report_type}")

        # 构建提示词
        prompt = self._build_prompt(report_text, metadata, report_type)

        # 调用相应的 API
        if self.backend == "claude":
            result = self._call_claude(prompt)
        else:
            result = self._call_ollama(prompt)

        # 解析为策略对象
        return self._parse_strategy(result, metadata, report_type)

    def _call_claude(self, prompt: str) -> str:
        """调用 Claude API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=6000,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )
        return response.content[0].text

    def _call_ollama(self, prompt: str) -> str:
        """调用 Ollama API"""
        response = self.client.chat(
            model=self.model,
            messages=[{
                "role": "user",
                "content": prompt
            }],
            options={
                "temperature": 0.3,
                "num_predict": 6000,
            }
        )
        return response["message"]["content"]

    def _build_prompt(self, report_text: str, metadata: Dict[str, str], report_type: str) -> str:
        """根据研报类型构建差异化的提示词"""

        # 限制文本长度
        max_length = 12000
        if len(report_text) > max_length:
            report_text = report_text[:max_length] + "\n...(文档已截断)"

        # 元数据信息
        meta_info = ""
        if metadata.get("title"):
            meta_info += f"\n研报标题：{metadata['title']}"
        if metadata.get("source"):
            meta_info += f"\n机构名称：{metadata['source']}"
        if metadata.get("analyst"):
            meta_info += f"\n分析师：{metadata['analyst']}"

        # 根据类型选择提示词模板
        if report_type == "方法论":
            return self._build_methodology_prompt(report_text, meta_info, metadata)
        elif report_type == "复盘总结":
            return self._build_review_prompt(report_text, meta_info, metadata)
        else:
            return self._build_industry_prompt(report_text, meta_info, metadata)

    def _build_methodology_prompt(self, report_text: str, meta_info: str, metadata: Dict[str, str]) -> str:
        """构建方法论类研报的提示词"""
        return f"""你是一位专业的投资策略分析师，擅长从投资方法论研报中提炼核心投资框架。

请仔细阅读以下研报内容，提取出结构化的投资方法论框架。

{meta_info}

## 研报内容：

{report_text}

请严格按照以下 JSON 格式输出，重点提取投资方法论的核心框架：

```json
{{
  "core_view": "用一句话概括核心投资哲学",
  "investment_logic": "用2-3句话概括核心投资逻辑",
  "targets": {{
    "sectors": ["适用板块1", "适用板块2"],
    "stocks": ["案例个股1", "案例个股2"]
  }},
  "key_points": [
    "核心原则1（投资理念）",
    "核心原则2（决策逻辑）",
    "核心原则3（执行要点）"
  ],
  "risks": ["方法局限性1", "方法局限性2"],
  "rating": "买入/增持/持有/减持/卖出",
  "confidence": "高/中/低",
  "time_horizon": "短期（1-3个月）/中期（3-12个月）/长期（1年以上）",
  "tags": ["标签1", "标签2"],
  "report_title": "{metadata.get('title', '')}",
  "report_date": "YYYY-MM-DD",

  "framework": {{
    "methodology_name": "方法论名称（如：四阶段投资法、叙事经济学、N字型定价）",
    "core_principles": [
      "核心原则1（详细阐述）",
      "核心原则2（详细阐述）",
      "核心原则3（详细阐述）"
    ],
    "key_indicators": [
      "关键指标1",
      "关键指标2",
      "关键指标3"
    ],
    "decision_points": [
      "决策时点1：如何判断",
      "决策时点2：如何判断"
    ],
    "valuation_method": "估值方法描述",
    "case_study": "典型案例研究（详细描述）"
  }},

  "quantitative": {{
    "market_size": "相关市场规模（如有）",
    "key_metrics": {{
      "指标名": "指标值"
    }}
  }}
}}
```

**重要要求：**
1. framework 部分必须详细提取方法论的核心要素
2. core_principles 要提炼出可执行的投资原则
3. key_indicators 要列出具体可量化的指标
4. case_study 要包含具体的案例说明
5. quantitative 数据必须来自研报原文，不要编造
"""

    def _build_review_prompt(self, report_text: str, meta_info: str, metadata: Dict[str, str]) -> str:
        """构建复盘类研报的提示词"""
        return f"""你是一位专业的投资策略分析师，擅长从历史复盘研报中提炼可复用的投资经验。

请仔细阅读以下研报内容，提取出结构化的历史经验和应用指导。

{meta_info}

## 研报内容：

{report_text}

请严格按照以下 JSON 格式输出，重点提取历史经验和当前应用：

```json
{{
  "core_view": "用一句话概括核心启示",
  "investment_logic": "用2-3句话概括如何将历史经验应用到当前",
  "targets": {{
    "sectors": ["相关板块1", "相关板块2"],
    "stocks": ["相关个股1", "相关个股2"]
  }},
  "key_points": [
    "核心发现1",
    "核心发现2",
    "核心发现3"
  ],
  "risks": ["历史差异风险1", "历史差异风险2"],
  "rating": "买入/增持/持有/减持/卖出",
  "confidence": "高/中/低",
  "time_horizon": "短期（1-3个月）/中期（3-12个月）/长期（1年以上）",
  "tags": ["标签1", "标签2"],
  "report_title": "{metadata.get('title', '')}",
  "report_date": "YYYY-MM-DD",

  "analogy": {{
    "reference_period": "参考时期（如：2019-2021年）",
    "similar_context": "当时的市场背景/环境",
    "key_drivers": [
      "驱动因素1（详细说明）",
      "驱动因素2（详细说明）",
      "驱动因素3（详细说明）"
    ],
    "market_performance": "当时的市场表现（具体数据）",
    "lessons_learned": [
      "经验1（可复用到当前）",
      "经验2（可复用到当前）",
      "教训1（需要避免）"
    ],
    "current_similarity": "当前市场与当时的相似度分析",
    "application_advice": "如何将历史经验应用到当前投资（具体操作建议）"
  }},

  "timeline": {{
    "current_stage": "当前所处阶段（对比当时的时间点）",
    "key_milestones": [
      "关键节点1（时间 + 事件）",
      "关键节点2（时间 + 事件）"
    ],
    "expected_timeline": "预期的演进路径"
  }}
}}
```

**重要要求：**
1. analogy 部分要详细对比历史与当前的异同
2. key_drivers 要找出推动行情的核心因素
3. lessons_learned 要提炼出可复用的经验
4. application_advice 要给出具体的当前操作建议
5. 所有数据必须来自研报原文，不要编造历史数据
"""

    def _build_industry_prompt(self, report_text: str, meta_info: str, metadata: Dict[str, str]) -> str:
        """构建行业类研报的提示词"""
        return f"""你是一位专业的投资策略分析师，擅长从行业深度研报中提炼投资机会。

请仔细阅读以下研报内容，提取出结构化的投资策略。

{meta_info}

## 研报内容：

{report_text}

请严格按照以下 JSON 格式输出：

```json
{{
  "core_view": "用一句话概括核心观点",
  "investment_logic": "用2-3句话概括投资逻辑",
  "targets": {{
    "sectors": ["板块1", "板块2"],
    "stocks": ["个股1", "个股2"]
  }},
  "key_points": [
    "关键论点1（行业趋势/数据支撑）",
    "关键论点2（政策/催化因素）",
    "关键论点3（估值/安全边际）"
  ],
  "risks": ["风险因素1", "风险因素2"],
  "rating": "买入/增持/持有/减持/卖出",
  "confidence": "高/中/低",
  "time_horizon": "短期（1-3个月）/中期（3-12个月）/长期（1年以上）",
  "tags": ["标签1", "标签2"],
  "report_title": "{metadata.get('title', '')}",
  "report_date": "YYYY-MM-DD",

  "quantitative": {{
    "market_size": "市场规模预测（仅在文中明确提到时填写）",
    "penetration_rate": "渗透率（仅在文中明确提到时填写）",
    "growth_rate": "增长率（仅在文中明确提到时填写）",
    "cagr": "复合增长率（仅在文中明确提到时填写）",
    "key_metrics": {{
      "指标名称": "数值（仅使用文中明确提到的数据）"
    }}
  }},

  "timeline": {{
    "current_stage": "当前发展阶段",
    "key_milestones": [
      "里程碑1（时间）",
      "里程碑2（时间）"
    ],
    "expected_timeline": "预期发展路径"
  }}
}}
```

**重要要求：**
1. quantitative 部分只能提取文中明确提到的具体数据，如果文中没有就留空或写null，绝对不要编造数据
2. 提取板块和个股时，优先使用文中明确提到的名称
3. timeline 要反映行业发展的关键节点
4. 如果数据不确定，宁可留空也不要编造
5. 关键指标必须是研报原文中的原始数据，不要推算或估算
"""

    def _parse_strategy(self, llm_output: str, metadata: Dict[str, str], report_type: str) -> Strategy:
        """解析 LLM 输出为策略对象"""
        # 尝试提取 JSON
        json_match = re.search(r'```json\s*(.*?)\s*```', llm_output, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            json_str = llm_output.strip()

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"⚠ JSON 解析失败: {e}")
            print(f"原始输出前500字符: {llm_output[:500]}")
            return self._create_default_strategy(llm_output, metadata, report_type)

        try:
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

            # 解析投资框架（方法论类）
            fw_data = data.get("framework", {})
            framework = InvestmentFramework(
                methodology_name=fw_data.get("methodology_name", ""),
                core_principles=fw_data.get("core_principles", []),
                key_indicators=fw_data.get("key_indicators", []),
                decision_points=fw_data.get("decision_points", []),
                valuation_method=fw_data.get("valuation_method", ""),
                case_study=fw_data.get("case_study", "")
            )

            # 解析历史类比（复盘类）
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

            # 创建策略对象
            strategy = Strategy(
                id=generate_strategy_id(),
                analyst=metadata.get("analyst", data.get("analyst", "未知")),
                source=metadata.get("source", data.get("source", "未知机构")),
                upload_time=datetime.now().isoformat(),
                report_title=data.get("report_title", metadata.get("title", "未知标题")),
                report_date=data.get("report_date", datetime.now().strftime("%Y-%m-%d")),
                report_type=report_type,
                core_view=data.get("core_view", ""),
                investment_logic=data.get("investment_logic", ""),
                targets=StrategyTarget(
                    sectors=data.get("targets", {}).get("sectors", []),
                    stocks=data.get("targets", {}).get("stocks", [])
                ),
                key_points=data.get("key_points", []),
                risks=data.get("risks", []),
                rating=data.get("rating", "持有"),
                confidence=data.get("confidence", "中"),
                time_horizon=data.get("time_horizon", "中期（3-12个月）"),
                tags=data.get("tags", []),
                raw_summary=llm_output,
                quantitative=quantitative,
                framework=framework,
                analogy=analogy,
                timeline=timeline
            )
            return strategy
        except Exception as e:
            print(f"⚠ 策略对象创建失败: {e}")
            import traceback
            traceback.print_exc()
            return self._create_default_strategy(llm_output, metadata, report_type)

    def _create_default_strategy(self, raw_output: str, metadata: Dict[str, str], report_type: str) -> Strategy:
        """创建默认策略（解析失败时使用）"""
        return Strategy(
            id=generate_strategy_id(),
            analyst=metadata.get("analyst", "未知"),
            source=metadata.get("source", "未知机构"),
            upload_time=datetime.now().isoformat(),
            report_title=metadata.get("title", "未知标题"),
            report_date=datetime.now().strftime("%Y-%m-%d"),
            report_type=report_type,
            core_view=raw_output[:200] if raw_output else "解析失败",
            investment_logic="请查看原始提炼结果",
            targets=StrategyTarget(),
            key_points=[],
            risks=[],
            rating="持有",
            confidence="低",
            time_horizon="中期（3-12个月）",
            tags=[],
            raw_summary=raw_output
        )


def demo_extract():
    """演示提炼功能"""
    extractor = StrategyExtractor(backend="ollama", model="qwen2.5:14b-instruct")

    # 测试类型检测
    print("测试研报类型检测：")
    print(f"  '叙事经济学' -> {extractor.detect_report_type('叙事经济学')}")
    print(f"  'A股二十年主线复盘' -> {extractor.detect_report_type('A股二十年主线复盘')}")
    print(f"  '人形机器人行业深度' -> {extractor.detect_report_type('人形机器人行业深度')}")


if __name__ == "__main__":
    demo_extract()
