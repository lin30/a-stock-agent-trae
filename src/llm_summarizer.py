"""
LLM策略总结模块
使用大语言模型总结研报核心观点，形成投资策略
"""
from typing import Dict, List, Optional
import os
import json
from datetime import datetime
import re


class LLMSummarizer:
    """LLM策略总结类"""

    def __init__(self):
        # 这里可以集成各种LLM服务，如OpenAI、Claude、本地模型等
        self.llm_provider = "claude"  # 默认使用Claude
        self.prompt_templates = {
            "investment_strategy": """请分析以下研报内容，总结核心投资策略：

研报内容：
{report_content}

请按照以下格式输出：
1. 核心观点总结（100字以内）
2. 投资逻辑分析
3. 关键风险提示
4. 投资建议

输出格式要求：
- 使用JSON格式
- 每个部分要简洁明了
- 投资建议要具体可行
""",

            "methodology_extraction": """请从以下研报内容中提取投资方法论：

研报内容：
{report_content}

请按照以下格式输出：
1. 投资方法论名称
2. 核心原则
3. 分析框架
4. 适用场景
5. 风险控制措施

输出格式要求：
- 使用JSON格式
- 方法论要具有可操作性
- 分析框架要清晰
""",

            "strategy_refinement": """请优化以下投资策略，使其更加完善：

原始策略：
{original_strategy}

优化要求：
1. 增强策略的可行性
2. 明确具体的操作步骤
3. 添加风险控制措施
4. 适应不同的市场环境

输出格式要求：
- 使用JSON格式
- 保持原有策略的核心思想
- 提供具体的改进建议
"""
        }

    def _format_prompt(self, template_name: str, content: str) -> str:
        """格式化提示词"""
        if template_name not in self.prompt_templates:
            raise ValueError(f"未知的模板: {template_name}")

        return self.prompt_templates[template_name].format(report_content=content)

    def _call_llm(self, prompt: str) -> str:
        """调用LLM服务（这里使用模拟实现）"""
        # 实际项目中这里会调用真实的LLM API
        # 为了演示，我们返回一个模拟的响应
        return self._mock_llm_response(prompt)

    def _mock_llm_response(self, prompt: str) -> str:
        """模拟LLM响应（实际项目中替换为真实API调用）"""
        # 这里只是模拟，实际项目中应该调用真实的LLM服务
        mock_response = {
            "investment_strategy": """{
  "core_summary": "建议关注人工智能和新能源行业，这些行业受益于政策支持和市场需求增长",
  "investment_logic": "从政策面看，国家大力支持新兴产业发展；从基本面看，相关公司业绩增长明确；从技术面看，行业处于上升周期",
  "risk_warnings": "需关注行业竞争加剧和估值过高的风险",
  "investment_recommendation": "建议配置人工智能和新能源行业相关股票，采用分批建仓策略"
}""",

            "methodology_extraction": """{
  "methodology_name": "成长价值结合策略",
  "core_principles": "寻找兼具成长性和估值优势的标的，平衡风险与收益",
  "analysis_framework": "宏观政策分析→行业景气度评估→公司基本面研究→估值合理性判断",
  "applicable_scenarios": "适合牛市和震荡市，不适合熊市",
  "risk_controls": "设置止损位，控制单行业配置比例"
}""",

            "strategy_refinement": """{
  "refined_strategy": "在原有策略基础上，增加了行业轮动机制和动态仓位调整，根据市场环境变化灵活调整配置比例",
  "specific_steps": "1. 每月评估行业景气度 2. 季度调整配置比例 3. 年度全面复盘",
  "enhanced_risk_control": "增加了行业分散度要求，单行业配置不超过20%",
  "environment_adaptation": "牛市提高仓位，熊市降低仓位，震荡市保持中性"
}"""
        }

        # 根据prompt内容选择合适的模拟响应
        if "投资策略" in prompt:
            return mock_response["investment_strategy"]
        elif "方法论" in prompt:
            return mock_response["methodology_extraction"]
        elif "优化" in prompt:
            return mock_response["strategy_refinement"]
        else:
            return mock_response["investment_strategy"]

    def summarize_investment_strategy(self, report_content: str) -> Dict[str, str]:
        """
        总结投资策略

        Args:
            report_content: 研报内容

        Returns:
            投资策略字典
        """
        prompt = self._format_prompt("investment_strategy", report_content)
        response = self._call_llm(prompt)

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._fallback_strategy(report_content)

    def extract_methodology(self, report_content: str) -> Dict[str, str]:
        """
        提取投资方法论

        Args:
            report_content: 研报内容

        Returns:
            方法论字典
        """
        prompt = self._format_prompt("methodology_extraction", report_content)
        response = self._call_llm(prompt)

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._fallback_methodology(report_content)

    def refine_strategy(self, original_strategy: Dict[str, str]) -> Dict[str, str]:
        """
        优化投资策略

        Args:
            original_strategy: 原始策略

        Returns:
            优化后的策略
        """
        prompt = self._format_prompt("strategy_refinement", json.dumps(original_strategy))
        response = self._call_llm(prompt)

        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return original_strategy

    def _fallback_strategy(self, report_content: str) -> Dict[str, str]:
        """备用策略生成（当LLM调用失败时）"""
        # 简单的文本分析作为备用方案
        keywords = ["建议", "推荐", "看好", "关注", "买入", "增持"]
        strategy = {
            "core_summary": "基于研报内容分析，建议关注相关投资机会",
            "investment_logic": "研报提供了有价值的投资观点",
            "risk_warnings": "请注意市场风险",
            "investment_recommendation": "建议深入研究后决策"
        }

        for keyword in keywords:
            if keyword in report_content:
                strategy["investment_recommendation"] = f"建议{keyword}相关标的"

        return strategy

    def _fallback_methodology(self, report_content: str) -> Dict[str, str]:
        """备用方法论生成（当LLM调用失败时）"""
        methodology = {
            "methodology_name": "基础分析策略",
            "core_principles": "基本面分析为主",
            "analysis_framework": "阅读理解→要点提取→策略形成",
            "applicable_scenarios": "通用",
            "risk_controls": "谨慎投资"
        }

        return methodology


def demo_summarizer():
    """演示LLM总结器"""
    summarizer = LLMSummarizer()

    # 模拟研报内容
    sample_report = """# 人工智能行业深度报告

## 核心观点
人工智能行业正处于快速发展期，政策支持力度大，市场需求旺盛。

## 投资逻辑
1. 政策面：国家将人工智能列为重点发展产业
2. 基本面：相关公司业绩增长明确
3. 技术面：技术突破带来新的增长点

## 风险提示
行业竞争加剧，估值较高。

## 投资建议
建议关注人工智能龙头企业，采用分批建仓策略。"""

    print("=== 投资策略总结 ===")
    strategy = summarizer.summarize_investment_strategy(sample_report)
    print(json.dumps(strategy, ensure_ascii=False, indent=2))

    print("\n=== 投资方法论提取 ===")
    methodology = summarizer.extract_methodology(sample_report)
    print(json.dumps(methodology, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    demo_summarizer()