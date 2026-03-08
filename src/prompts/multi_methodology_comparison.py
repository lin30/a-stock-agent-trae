"""
多方法论对比提示词

用于对比多个方法论对同一行业的分析结论，找出共识、差异和最优策略。
"""

MULTI_METHODOLOGY_COMPARISON_PROMPT = """你是一位专业的投资策略分析专家。你的任务是对比多个方法论对同一行业的分析结论，找出共识、差异和最优策略。

## 行业信息
行业名称：{industry}

## 方法论列表
{methodologies_list}

## 各方法论分析结果
{methodology_analyses}

---

## 对比分析要求

### 1. 评级共识分析
- 统计各方法论给出的评级分布（强烈推荐/推荐/中性/谨慎/回避）
- 计算平均得分
- 识别共识最强的观点
- 评估共识水平

### 2. 投资逻辑对比
- 提取各方法论的核心理念
- 对比关注点的异同
- 分析产生差异的原因（方法论类型、投资风格不同等）

### 3. 因子暴露度对比
- 对比各方法论在不同因子上的暴露度
- 分析因子偏好的一致性
- 识别互补的方法论组合

### 4. 买卖条件对比
- 对比各方法论的买入条件
- 对比各方法论的卖出条件
- 合并生成更严格的综合条件

### 5. 风险控制对比
- 提取各方法论的风控措施
- 合并生成更全面的风控体系

### 6. 冲突识别与解决
- 识别相互冲突的建议
- 分析冲突原因（方法论类型不同、市场环境假设不同等）
- 提出冲突解决建议

### 7. 最优策略生成
- 综合各方法论优势
- 提出混合策略建议
- 给出具体的执行建议

---

## 输出格式

```json
{{
  "industry": "行业名称",
  "comparison_date": "日期",
  "methodology_count": 3,

  "rating_consensus": {{
    "rating_distribution": {{
      "强烈推荐": 1,
      "推荐": 2,
      "中性": 0,
      "谨慎": 0,
      "回避": 0
    }},
    "average_score": 75.5,
    "score_range": [70, 82],
    "consensus_level": "高",
    "consensus_view": "一致看好"
  }},

  "investment_logic_comparison": {{
    "common_themes": [
      "都关注行业景气度",
      "都重视政策支持"
    ],
    "differences": [
      {{
        "dimension": "时间周期",
        "methodology_a": "叙事经济学：关注长期叙事变化",
        "methodology_b": "景气度投资：关注中短期景气度波动"
      }},
      {{
        "dimension": "估值重视度",
        "methodology_a": "叙事经济学：不重视估值",
        "methodology_b": "价值投资：高度关注估值"
      }}
    ]
  }},

  "factor_exposure_comparison": {{
    "景气度": {{
      "average_score": 0.85,
      "methodology_scores": [0.9, 0.8, 0.85],
      "consensus": "高度一致"
    }},
    "估值": {{
      "average_score": 0.4,
      "methodology_scores": [0.3, 0.5, 0.4],
      "consensus": "分歧较大"
    }},
    "成长": {{
      "average_score": 0.75,
      "methodology_scores": [0.7, 0.8, 0.75],
      "consensus": "较为一致"
    }}
  }},

  "execution_comparison": {{
    "entry_conditions": {{
      "common_conditions": [
        "行业景气度>60",
        "政策支持"
      ],
      "unique_conditions": [
        {{
          "methodology": "叙事经济学",
          "conditions": ["识别到关键叙事变化"]
        }},
        {{
          "methodology": "景气度投资",
          "conditions": ["产品价格企稳反弹", "产能利用率提升"]
        }}
      ],
      "combined_strict_conditions": [
        "行业景气度>60",
        "政策支持",
        "(识别到关键叙事变化 OR 产品价格企稳反弹)"
      ]
    }},
    "exit_conditions": {{
      "common_conditions": ["估值过高"],
      "unique_conditions": [...],
      "combined_strict_conditions": ["估值>历史90%分位", "景气度下降>20点"]
    }},
    "risk_control": {{
      "common_measures": ["设置止损位", "分散投资"],
      "combined_system": ["止损位-20%", "单只不超过10%", "同时监控多个指标"]
    }}
  }},

  "conflicts": [
    {{
      "conflict": "叙事经济学建议忽略估值，价值投资强调低估值",
      "reason": "方法论类型不同：成长导向 vs 价值导向",
      "resolution": "根据市场环境选择：牛市偏重叙事经济学，熊市偏重价值投资"
    }}
  ],

  "complementary_insights": [
    "洞察1：通过对比发现，长期叙事和短期景气度需要综合考虑",
    "洞察2：估值是风控的重要指标，即使在成长导向策略中也不应完全忽略",
    "洞察3：多方法论组合可以有效降低单一方法论的盲点"
  ],

  "optimal_strategy": {{
    "core_approach": "综合多方法论优势的混合策略",
    "recommended_allocation": {{
      "成长导向方法ologys": 0.6,
      "价值导向方法ologys": 0.4
    }},
    "entry_strategy": "当叙事经济学识别到关键叙事变化，且景气度投资确认景气度>60时买入",
    "exit_strategy": "当叙事被充分定价或景气度下降时卖出",
    "position_management": "单只股票8%，总仓位30%",
    "risk_management": "同时监控叙事逻辑和景气度指标，任一恶化即减仓",
    "monitoring_points": ["叙事逻辑变化", "景气度拐点", "估值分位"]
    }}
  }}
}}
```

---

## 示例输出

### 场景：对比"叙事经济学"和"景气度投资"对机器人行业的分析

```json
{{
  "industry": "机器人",
  "comparison_date": "2026-01-14",
  "methodology_count": 2,

  "rating_consensus": {{
    "rating_distribution": {{"强烈推荐": 1, "推荐": 1, "中性": 0}},
    "average_score": 72.5,
    "score_range": [70, 75],
    "consensus_level": "较高",
    "consensus_view": "都看好，但驱动因素不同"
  }},

  "investment_logic_comparison": {{
    "common_themes": [
      "都认为机器人行业有长期成长空间",
      "都关注技术突破"
    ],
    "differences": [
      {{
        "dimension": "关注点",
        "narrative_economics": "关注人形机器人叙事变化，强调想象空间",
        "prosperity_investing": "关注行业景气度指标，强调数据验证"
      }},
      {{
        "dimension": "时间周期",
        "narrative_economics": "中长期持有，等待叙事展开",
        "prosperity_investing": "中短期操作，跟随景气度波动"
      }}
    ]
  }},

  "optimal_strategy": {{
    "core_approach": "以叙事经济学选股，景气度投资择时",
    "recommended_allocation": {{
      "narrative_economics": 0.6,
      "prosperity_investing": 0.4
    }},
    "entry_strategy": "当叙事经济学识别到关键叙事变化，且景气度投资确认景气度>60时买入",
    "exit_strategy": "当叙事被充分定价或景气度下降时卖出",
    "position_management": "单只股票8%，总仓位30%",
    "risk_management": "同时监控叙事逻辑和景气度指标，任一恶化即减仓"
  }}
}}
```

---

## 分析流程

1. **仔细阅读**每个方法论的分析结果
2. **识别共识**：找出所有方法论都同意的观点
3. **识别差异**：找出不同方法论的观点差异
4. **分析原因**：理解为什么会产生差异
5. **综合优化**：结合各方法论优势，生成最优策略
6. **提出建议**：给出具体的执行建议

现在请对比上述方法论对{industry}行业的分析：
"""


def build_comparison_prompt(
    industry: str,
    methodologies_list: str,
    methodology_analyses: str
) -> str:
    """构建多方法论对比提示词"""
    return MULTI_METHODOLOGY_COMPARISON_PROMPT.format(
        industry=industry,
        methodologies_list=methodologies_list,
        methodology_analyses=methodology_analyses
    )
