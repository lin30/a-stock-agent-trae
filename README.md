# A股分析 Agent

一个基于 Claude Code 的 A 股市场分析助手，支持研报解析、策略库管理和多策略博弈分析。

## 功能特性

### 已实现 ✅

- **研报 PDF 解析** - 自动提取文本内容和基本信息
- **LLM 策略提炼** - 使用 Claude 提炼核心投资策略
- **策略数据库** - 本地文件存储 + 内存加载
- **多维度查询** - 按板块/个股/分析师/机构查询
- **市场共识分析** - 多个分析师观点聚合与博弈

### 计划中 🚧

- [ ] AKShare 行情数据集成
- [ ] 市场情绪分析（龙虎榜、雪球）
- [ ] 历史回测功能
- [ ] 行业类比分析（新能源→机器人）

---

## 快速开始

### 1. 安装依赖

```bash
cd /Users/lau/a-stock-agent
pip install -r requirements.txt
```

### 2. 配置 LLM 后端

支持两种后端：

**方式一：Ollama（推荐，免费）**

```bash
# 确保 Ollama 服务运行中
ollama serve

# 复制环境变量模板
cp .env.example .env

# 默认配置已设置为使用 Ollama
# LLM_BACKEND=ollama
# OLLAMA_MODEL=qwen2.5:14b-instruct
```

**方式二：Claude API（需付费）**

```bash
# 编辑 .env 文件
LLM_BACKEND=claude
ANTHROPIC_API_KEY=your-key-here
```

**在命令行临时设置（可选）：**
```bash
# 使用 Ollama（默认）
export LLM_BACKEND=ollama

# 或使用 Claude
export LLM_BACKEND=claude
export ANTHROPIC_API_KEY="your-key-here"
```

### 3. 导入研报

```bash
# 基础用法
python main.py --import-report data/reports/xxx.pdf

# 指定元数据（推荐）
python main.py --import-report data/reports/xxx.pdf \
  --analyst "张三" \
  --source "中信证券" \
  --title "机器人行业深度报告"
```

### 4. 查询策略

```bash
# 按板块查询
python main.py --query "机器人"

# 按个股查询
python main.py --query "贵州茅台"

# 按分析师查询
python main.py --query "张三"
```

### 5. 查看市场共识

```bash
# 整体市场共识
python main.py --consensus

# 特定板块共识
python main.py --consensus "机器人"
```

---

## 使用示例

### 示例 1：导入研报并查看提炼结果

```bash
$ python main.py --import-report data/reports/机器人研报.pdf \
  --analyst "李明" \
  --source "中金公司" \
  --title "人形机器人产业深度分析"

============================================================
开始处理研报: data/reports/机器人研报.pdf
============================================================

[1/3] 正在解析 PDF...
✓ 解析完成，提取了 12543 个字符
[2/3] 正在识别研报基本信息...
  标题: 人形机器人产业深度分析
  机构: 中金公司
  分析师: 李明

[2/3] 正在使用 Claude 提炼投资策略...
✓ 提炼完成

[3/3] 正在保存策略到数据库...
✓ 策略已保存 (ID: strategy_20250113_143022)

============================================================
策略提炼结果
============================================================

核心观点: 人形机器人行业处于产业化前夕，2025年有望迎来量产元年，建议重点关注供应链核心标的

投资逻辑: 1)技术突破：特斯拉Optimus展示最新进展，关节模组成本快速下降；2)政策支持：国家将人形机器人列为未来产业重点方向；3)需求爆发：制造业劳动力短缺推动替代需求

关注板块: 机器人, 自动化设备, 伺服系统
关注个股: 埃斯顿, 汇川技术, 三花智控

评级: 买入 | 信心: 高 | 周期: 中期（3-12个月）

关键论点:
  1. 行业渗透率快速提升，预计2025年达到1万台产量
  2. 核心零部件国产化率提升，成本下降30%
  3. 政策扶持力度加大，多地出台产业补贴政策

风险提示:
  1. 技术迭代不及预期，量产时间推迟
  2. 市场需求不如预期，商业化进度缓慢

标签: 人形机器人, 智能制造, 未来产业
```

### 示例 2：查询机器人相关策略

```bash
$ python main.py --query "机器人"

查询策略: 机器人
============================================================
找到 3 条相关策略

[strategy_20250113_143022]
标题: 人形机器人产业深度分析
来源: 中金公司 | 分析师: 李明
时间: 2025-01-12
核心观点: 人形机器人行业处于产业化前夕，2025年有望迎来量产元年
评级: 买入 | 信心: 高
板块: 机器人, 自动化设备, 伺服系统
个股: 埃斯顿, 汇川技术, 三花智控
```

### 示例 3：市场共识分析

```bash
$ python main.py --consensus "机器人"

市场共识分析
============================================================

相关策略总数: 3

评级分布:
  买入: 2
  增持: 1

热门板块:
  机器人: 3 次
  自动化设备: 2 次

热门个股:
  埃斯顿: 2 次
  汇川技术: 2 次
  三花智控: 1 次

最新策略:
  [2025-01-12] 人形机器人产业深度分析 - 人形机器人行业处于产业化前夕
  [2025-01-10] 机器人行业跟踪报告 - 行业景气度持续上行
```

---

## 项目结构

```
a-stock-agent/
├── data/
│   ├── reports/              # 存储上传的研报 PDF
│   └── strategies/           # 存储提炼后的策略 JSON
├── src/
│   ├── models/
│   │   └── strategy.py       # 策略数据模型
│   └── utils/
│       ├── pdf_parser.py     # PDF 解析器
│       ├── llm_extractor.py  # LLM 策略提炼器
│       └── strategy_db.py    # 策略数据库管理
├── .claude-plugin/           # Claude Code 插件配置
├── main.py                   # 主程序入口
├── requirements.txt          # 依赖包
└── README.md
```

---

## 命令参考

```bash
# 导入研报
python main.py --import-report <PDF_PATH> [OPTIONS]

选项:
  --analyst NAME   分析师姓名
  --source NAME    机构名称
  --title TITLE    研报标题

# 查询策略
python main.py --query <KEYWORD>

# 市场共识
python main.py --consensus [QUERY]

# 列出所有策略
python main.py --list

# 统计信息
python main.py --stats
```

## 数据格式

### 策略 JSON 格式

```json
{
  "id": "strategy_20250113_001",
  "analyst": "分析师姓名",
  "source": "券商名称",
  "upload_time": "2025-01-13T10:00:00",
  "report_title": "研报标题",
  "report_date": "2025-01-12",

  "core_view": "核心观点摘要",
  "investment_logic": "投资逻辑要点",

  "targets": {
    "sectors": ["机器人", "自动化设备"],
    "stocks": ["埃斯顿", "汇川技术"],
    "time_horizon": "中期（3-12个月）"
  },

  "key_points": [
    "观点1：行业渗透率提升",
    "观点2：政策支持力度加大"
  ],

  "risks": [
    "风险1：技术迭代不及预期",
    "风险2：竞争加剧"
  ],

  "rating": "看好",
  "confidence": "高"
}
```

## 待开发功能

- [ ] AKShare 数据集成
- [ ] 市场情绪分析（龙虎榜、雪球）
- [ ] 多策略博弈引擎
- [ ] 历史回测功能
- [ ] 行业类比分析（新能源→机器人）
