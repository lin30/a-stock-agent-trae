"""
多方法论对比器

对多个方法论进行深度对比分析，使用LLM生成详细的对比报告。
"""
import os
from typing import List, Dict, Any, Literal
from datetime import datetime

from src.prompts.multi_methodology_comparison import build_comparison_prompt


class MultiMethodologyComparator:
    """多方法论对比器"""

    def __init__(
        self,
        backend: Literal["claude", "ollama"] = None,
        model: str = None,
        api_key: str = None
    ):
        """
        初始化对比器

        Args:
            backend: LLM后端（claude/ollama）
            model: 模型名称
            api_key: API Key（仅Claude需要）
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

    def _init_ollama(self, model: str = None):
        """初始化 Ollama 客户端"""
        try:
            from ollama import Client
        except ImportError:
            raise ImportError("请安装 ollama: pip install ollama")

        ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.client = Client(host=ollama_host)
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5:14b-instruct")

    def compare(
        self,
        industry: str,
        methodology_analyses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        对比多个方法论的分析结果

        Args:
            industry: 行业名称
            methodology_analyses: 各方法论的分析结果列表

        Returns:
            对比分析结果
        """
        if len(methodology_analyses) < 2:
            return {"error": "至少需要2个方法论进行对比"}

        # 构建方法论列表字符串
        methodologies_list = self._build_methodologies_list(methodology_analyses)

        # 构建分析结果字符串
        analyses_str = self._build_analyses_string(methodology_analyses)

        # 构建提示词
        prompt = build_comparison_prompt(
            industry=industry,
            methodologies_list=methodologies_list,
            methodology_analyses=analyses_str
        )

        print(f"  正在进行多方法论对比分析...")

        # 调用 LLM
        if self.backend == "claude":
            result = self._call_claude(prompt)
        else:
            result = self._call_ollama(prompt)

        # 解析结果
        return self._parse_comparison_result(result, industry)

    def _call_claude(self, prompt: str) -> str:
        """调用 Claude API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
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
                "num_predict": 8000,
            }
        )
        return response["message"]["content"]

    def _build_methodologies_list(self, analyses: List[Dict]) -> str:
        """构建方法论列表字符串"""
        lines = []
        for i, a in enumerate(analyses, 1):
            lines.append(f"{i}. {a['methodology_name']} ({a['methodology_type']})")
        return "\n".join(lines)

    def _build_analyses_string(self, analyses: List[Dict]) -> str:
        """构建分析结果字符串"""
        lines = []
        for a in analyses:
            lines.append(f"\n## {a['methodology_name']}")
            lines.append(f"类型: {a['methodology_type']}")
            lines.append(f"评级: {a['rating']['rating']} (评分: {a['rating']['score']})")
            lines.append(f"\n理念层:")
            lines.append(f"  {a['philosophy_analysis'].get('core_philosophy', 'N/A')}")
            lines.append(f"\n策略层:")
            for focus in a['strategy_analysis'].get('strategy_focus', [])[:3]:
                lines.append(f"  - {focus}")
            lines.append(f"\n执行层:")
            for cond in a['execution_analysis'].get('entry_conditions', [])[:3]:
                lines.append(f"  买入: {cond}")
        return "\n".join(lines)

    def _parse_comparison_result(
        self,
        llm_output: str,
        industry: str
    ) -> Dict[str, Any]:
        """解析LLM输出的对比结果"""
        import json
        import re

        # 提取 JSON
        json_str = self._extract_json(llm_output)

        if json_str:
            try:
                data = json.loads(json_str)
                # 添加元数据
                data["industry"] = industry
                data["comparison_timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                return data
            except json.JSONDecodeError:
                pass

        # 如果解析失败，返回原始文本
        return {
            "industry": industry,
            "comparison_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "raw_output": llm_output,
            "note": "JSON解析失败，返回原始输出"
        }

    def _extract_json(self, text: str) -> str:
        """从文本中提取 JSON"""
        # 尝试直接解析
        try:
            json.loads(text.strip())
            return text.strip()
        except:
            pass

        # 尝试提取 ```json...``` 代码块
        pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        matches = re.findall(pattern, text, re.DOTALL)

        if matches:
            return matches[0].strip()

        # 尝试提取 {...} 块
        pattern = r'\{.*\}'
        matches = re.findall(pattern, text, re.DOTALL)

        if matches:
            # 返回最大的匹配
            return max(matches, key=len)

        return ""

    def compare_without_llm(
        self,
        industry: str,
        methodology_analyses: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        不使用LLM的简单对比（用于快速对比）

        Args:
            industry: 行业名称
            methodology_analyses: 各方法论的分析结果列表

        Returns:
            简化的对比结果
        """
        if len(methodology_analyses) < 2:
            return {"error": "至少需要2个方法论进行对比"}

        # 评级统计
        ratings = [a["rating"]["rating"] for a in methodology_analyses]
        scores = [a["rating"]["score"] for a in methodology_analyses]

        rating_dist = {}
        for r in ratings:
            rating_dist[r] = rating_dist.get(r, 0) + 1

        avg_score = sum(scores) / len(scores)
        score_range = max(scores) - min(scores)

        # 共识评估
        if len(set(ratings)) == 1:
            consensus = "完全一致"
        elif score_range < 15:
            consensus = "高度一致"
        elif score_range < 30:
            consensus = "基本一致"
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

        # 提取共同主题
        all_focus = []
        for a in methodology_analyses:
            all_focus.extend(a.get("strategy_analysis", {}).get("strategy_focus", []))

        # 简单的词频统计找共同主题
        from collections import Counter
        focus_counts = Counter(all_focus)
        common_themes = [f for f, c in focus_counts.most_common(5) if c > 1]

        return {
            "industry": industry,
            "comparison_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "methodology_count": len(methodology_analyses),

            "methodologies": [
                {
                    "id": a["methodology_id"],
                    "name": a["methodology_name"],
                    "type": a["methodology_type"],
                    "rating": a["rating"]["rating"],
                    "score": a["rating"]["score"]
                }
                for a in methodology_analyses
            ],

            "rating_consensus": {
                "distribution": rating_dist,
                "average_score": round(avg_score, 1),
                "score_range": [round(min(scores), 1), round(max(scores), 1)],
                "consensus_level": consensus,
                "consensus_view": consensus_view
            },

            "investment_logic_comparison": {
                "common_themes": common_themes,
                "differences_count": len(set(all_focus)) - len(common_themes)
            },

            "recommendations": [
                a["methodology_name"]
                for a in methodology_analyses
                if a["rating"]["rating"] in ["强烈推荐", "推荐"]
            ],

            "note": "简化对比结果。使用 compare() 方法可获得 LLM 深度分析。"
        }
