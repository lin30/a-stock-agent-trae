"""
方法论提取器

专门用于从研报PDF中提取结构化的投资方法论。
使用新的三层结构提示词（理念层-策略层-执行层）。
"""
import os
import json
from typing import Dict, Any, Literal

from src.models.methodology import (
    Methodology,
    MethodologyType,
    MethodologyLayer,
    FactorExposure,
    MethodologyQuality,
    generate_methodology_id
)
from src.prompts.methodology_extraction import build_extraction_prompt


class MethodologyExtractor:
    """方法论提取器"""

    def __init__(
        self,
        backend: Literal["claude", "ollama"] = None,
        model: str = None,
        api_key: str = None
    ):
        """
        初始化提取器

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

    def extract(
        self,
        report_text: str,
        metadata: Dict[str, str] = None
    ) -> Methodology:
        """
        从研报文本中提炼投资方法论

        Args:
            report_text: 研报文本内容
            metadata: 研报元数据（标题、分析师、机构等）

        Returns:
            方法论对象
        """
        metadata = metadata or {}

        title = metadata.get("title", "")
        source = metadata.get("source", "")
        analyst = metadata.get("analyst", "")

        print(f"  正在提取方法论: {title}")

        # 构建提示词
        prompt = build_extraction_prompt(
            title=title,
            text=report_text,
            source=source,
            analyst=analyst
        )

        # 调用 LLM
        if self.backend == "claude":
            result = self._call_claude(prompt)
        else:
            result = self._call_ollama(prompt)

        # 解析为方法论对象
        return self._parse_methodology(result, metadata)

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

    def _parse_methodology(
        self,
        llm_output: str,
        metadata: Dict[str, str]
    ) -> Methodology:
        """
        解析LLM输出为方法论对象

        Args:
            llm_output: LLM返回的JSON字符串
            metadata: 原始元数据

        Returns:
            Methodology 对象
        """
        # 提取 JSON
        json_str = self._extract_json(llm_output)

        if not json_str:
            raise ValueError("无法从LLM输出中提取有效的JSON")

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON解析失败: {e}")

        # 解析方法论基本信息
        method_data = data.get("methodology", {})
        layers_data = data.get("layers", {})
        factor_data = data.get("factor_exposure", [])
        case_studies = data.get("case_studies", [])
        quality_data = data.get("quality_assessment", {})

        # 解析方法论类型
        type_str = method_data.get("type", "通用类")
        methodology_type = self._parse_methodology_type(type_str)

        # 解析三层结构
        philosophy_data = layers_data.get("philosophy", {})
        strategy_data = layers_data.get("strategy", {})
        execution_data = layers_data.get("execution", {})

        layers = MethodologyLayer(
            philosophy=philosophy_data.get("core_philosophy", ""),
            core_beliefs=philosophy_data.get("core_beliefs", []),
            strategy_focus=strategy_data.get("focus_areas", []),
            allocation_logic=strategy_data.get("allocation_logic", ""),
            selection_criteria=strategy_data.get("selection_criteria", []),
            entry_conditions=execution_data.get("entry_conditions", []),
            exit_conditions=execution_data.get("exit_conditions", []),
            position_sizing=execution_data.get("position_sizing", ""),
            risk_control=execution_data.get("risk_control", [])
        )

        # 解析因子暴露度
        applicable_factors = []
        for f in factor_data:
            applicable_factors.append(FactorExposure(
                factor_name=f.get("factor", ""),
                relevance_score=float(f.get("relevance_score", 0.0)),
                reasoning=f.get("reasoning", "")
            ))

        # 解析质量评估
        quality = MethodologyQuality(
            completeness=float(quality_data.get("completeness", 0.0)),
            operability=float(quality_data.get("operability", 0.0)),
            clarity=float(quality_data.get("clarity", 0.0)),
            evidence_level=float(quality_data.get("evidence_level", 0.0)),
            overall_score=float(quality_data.get("overall_score", 0.0)),
            quality_flags=quality_data.get("quality_flags", []),
            improvement_suggestions=quality_data.get("improvement_suggestions", [])
        )

        # 创建方法论对象
        methodology = Methodology(
            id=generate_methodology_id(),
            name=method_data.get("name", metadata.get("title", "未命名")),
            type=methodology_type,
            source=metadata.get("source", "未知"),
            created_at=metadata.get("date", ""),
            layers=layers,
            applicable_factors=applicable_factors,
            investment_style=method_data.get("investment_style", ""),
            time_horizon=method_data.get("time_horizon", ""),
            market_cycle_preference=method_data.get("market_cycle_preference", ""),
            case_studies=case_studies,
            quality=quality,
            tags=metadata.get("tags", [])
        )

        return methodology

    def _parse_methodology_type(self, type_str: str) -> MethodologyType:
        """解析方法论类型字符串为枚举"""
        type_mapping = {
            "宏观": MethodologyType.MACRO,
            "政策": MethodologyType.POLICY,
            "行业": MethodologyType.INDUSTRY,
            "景气度": MethodologyType.FACTOR_PROSPERITY,
            "景气度因子类": MethodologyType.FACTOR_PROSPERITY,
            "估值": MethodologyType.FACTOR_VALUATION,
            "估值因子类": MethodologyType.FACTOR_VALUATION,
            "成长": MethodologyType.FACTOR_GROWTH,
            "成长因子类": MethodologyType.FACTOR_GROWTH,
            "科技": MethodologyType.FACTOR_TECH,
            "科技因子类": MethodologyType.FACTOR_TECH,
            "择时": MethodologyType.TIMING,
            "通用": MethodologyType.GENERAL,
            "通用类": MethodologyType.GENERAL,
        }

        # 精确匹配
        if type_str in type_mapping:
            return type_mapping[type_str]

        # 模糊匹配
        for key, value in type_mapping.items():
            if key in type_str:
                return value

        return MethodologyType.GENERAL

    def _extract_json(self, text: str) -> str:
        """
        从文本中提取 JSON 代码块

        Args:
            text: 可能包含 JSON 的文本

        Returns:
            提取的 JSON 字符串
        """
        # 尝试直接解析
        try:
            json.loads(text.strip())
            return text.strip()
        except:
            pass

        # 尝试提取 ```json...``` 代码块
        import re
        pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
        matches = re.findall(pattern, text, re.DOTALL)

        if matches:
            return matches[0].strip()

        # 尝试提取 {...} 块
        pattern = r'\{.*\}'
        matches = re.findall(pattern, text, re.DOTALL)

        if matches:
            return matches[0]

        return ""
