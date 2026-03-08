# 方法论正确性测试方案

## 一、测试结果总结

### 当前状态（优化前）

| 指标 | 结果 | 状态 |
|------|------|------|
| 方法论总数 | 6个 | - |
| 结构完整性 | 100% (8/8项) | ✅ 优秀 |
| 质量评分 | 100% (≥0.7) | ✅ 优秀 |
| **可操作性** | **0% (≥50%)** | ❌ **需改进** |

### 核心问题

提取的买卖条件多为定性描述，无法自动验证：

```
❌ "识别到行业周期变化的关键拐点"     // 无法自动验证
❌ "市场尚未完全定价该变化"            // 无法自动验证
❌ "关键指标出现明显改善或突破"        // 无法自动验证
```

---

## 二、已完成的优化

### 1. 提示词优化

**文件**: `src/prompts/methodology_extraction.py`

**修改内容**:
- 在执行层说明中强调"**必须包含可量化的指标**"
- 更新Few-Shot示例，展示量化条件
- 添加"特别强调：量化要求"章节

**修改前**:
```python
- **买入条件**：具体的买入触发条件（可量化或明确判断）
```

**修改后**:
```python
- **买入条件**：具体的买入触发条件（**必须包含可量化的指标**，
  如PE<30、景气指数>60、营收增速>20%）
```

### 2. Few-Shot示例更新

**叙事经济学示例**:
```json
// 修改前
"entry_conditions": [
  "识别到叙事逻辑变化（如技术突破、政策转向）",     // 定性
  "市场尚未完全定价该变化",                          // 定性
  "关键指标出现拐点（如渗透率加速）"                  // 半定性
]

// 修改后
"entry_conditions": [
  "PE-TTM < 30（估值合理）",                         // ✅ 量化
  "行业渗透率在5%-15%之间（加速增长前夜）",           // ✅ 量化
  "营收增速 > 20%且环比提升"                         // ✅ 量化
]
```

**景气度投资法示例**:
```json
// 修改前
"entry_conditions": [
  "行业景气度指数触底回升",                           // 定性
  "关键产品价格企稳反弹",                             // 定性
  "产能利用率开始提升"                                // 定性
]

// 修改后
"entry_conditions": [
  "景气度指数 >= 60（进入景气区间）",                 // ✅ 量化
  "景气度环比提升 >= 5个百分点（上升趋势确认）",      // ✅ 量化
  "产品价格同比 > 0%（价格企稳反弹）"                 // ✅ 量化
]
```

---

## 三、验证优化效果

### 步骤1: 重新提取方法论

```bash
# 删除旧的方法论
rm -rf data/methodologies/*.json

# 重新导入PDF
python3 main.py --extract-methodology reports/叙事经济学.pdf
python3 main.py --extract-methodology reports/景气度投资.pdf
python3 main.py --extract-methodology reports/行业周期.pdf
# ... 其他研报
```

### 步骤2: 运行测试

```bash
# 测试所有方法论
python3 scripts/test_methodology_correctness.py --all
```

### 步骤3: 对比结果

| 指标 | 优化前 | 优化后（预期） |
|------|--------|----------------|
| 可操作性达标率 | 0% | ≥60% |
| 买入条件可验证比例 | <20% | ≥50% |
| 卖出条件可验证比例 | <20% | ≥50% |

---

## 四、测试命令汇总

### 快速测试

```bash
# 测试所有方法论
python3 scripts/test_methodology_correctness.py --all

# 测试单个方法论
python3 scripts/test_methodology_correctness.py --methodology <ID>

# 与原文PDF对比
python3 scripts/test_methodology_correctness.py \
  --methodology <ID> \
  --compare reports/xxx.pdf
```

### 查看方法论文档

```bash
# 列出所有方法论
python3 main.py --list-methodologies

# 查看方法论详情
python3 main.py --show-methodology <ID>

# 查看方法论统计
python3 main.py --methodology-stats
```

### 应用测试

```bash
# 应用方法论到行业
python3 main.py --compare-methodologies 机器人

# 按因子过滤方法论
python3 main.py --filter-methodologies --factor 景气度

# 按类型过滤方法论
python3 main.py --filter-methodologies --type 景气度因子类
```

---

## 五、质量验收标准

| 等级 | 结构完整性 | 质量评分 | 可操作性 | 建议 |
|------|-----------|---------|----------|------|
| 优秀 | 8/8 | ≥0.8 | ≥70% | 直接使用 |
| 良好 | ≥6/8 | ≥0.6 | ≥50% | 可用 |
| 一般 | ≥5/8 | ≥0.4 | ≥30% | 需优化 |
| 较差 | <5/8 | <0.4 | <30% | 需重新提取 |

---

## 六、人工验证清单

当自动化测试发现问题后，进行人工验证：

### 与原文对照检查

```bash
python3 scripts/test_methodology_correctness.py \
  --methodology <ID> \
  --compare reports/xxx.pdf
```

### 检查清单

- [ ] **投资哲学**是否准确概括原文核心观点
- [ ] **核心信仰**是否遗漏重要原则
- [ ] **买卖条件**是否与原文一致
- [ ] **量化标准**是否合理（原文没有时，转化是否合理）
- [ ] **风控措施**是否完整
- [ ] **案例研究**是否准确

---

## 七、常见问题处理

### 问题1: 可操作性仍然不足

**症状**: 重新提取后，可操作性仍 < 50%

**可能原因**:
1. 原文本身是定性方法论
2. LLM未按提示词要求提取

**处理方法**:
1. 检查原文是否有量化标准
2. 如果有但未提取，考虑人工修改JSON
3. 如果原文本身就没有，标记为"定性方法论"

### 问题2: 量化标准不合理

**症状**: 条件如"PE < 5"过于严格，几乎无法触发

**处理方法**:
1. 检查原文实际数值
2. 参考行业基准调整
3. 人工编辑JSON文件修正

### 问题3: 结构不完整

**症状**: 某些层级为空

**处理方法**:
1. 使用 `--compare` 与原文对照
2. 如果原文有但未提取，考虑优化提示词
3. 如果原文确实没有，标注为"未提及"

---

## 八、测试最佳实践

### 新研报导入流程

```bash
# 1. 提取方法论
python3 main.py --extract-methodology reports/new_report.pdf

# 2. 单独测试新提取的方法论
python3 scripts/test_methodology_correctness.py \
  --methodology <新提取的ID>

# 3. 如果有问题，与原文对照
python3 scripts/test_methodology_correctness.py \
  --methodology <新提取的ID> \
  --compare reports/new_report.pdf

# 4. 实际应用测试
python3 main.py --compare-methodologies 机器人 \
  --methodology-ids <新提取的ID>
```

### 批量导入流程

```bash
# 1. 批量提取
for file in reports/*.pdf; do
  python3 main.py --extract-methodology "$file"
done

# 2. 整体测试
python3 scripts/test_methodology_correctness.py --all

# 3. 根据测试结果处理问题方法论
```

---

## 九、持续改进

### 优化循环

```
提取 → 测试 → 发现问题 → 优化提示词 → 重新提取 → 验证效果
```

### 监控指标

每次重新提取后，关注以下指标变化：

1. **平均质量评分** - 目标 ≥ 0.7
2. **平均可操作性** - 目标 ≥ 60%
3. **结构完整性** - 目标 100%
4. **应用成功率** - 目标 ≥ 95%

---

## 十、快速参考

### 关键文件位置

| 文件 | 路径 | 说明 |
|------|------|------|
| 提示词 | `src/prompts/methodology_extraction.py` | 提取提示词 |
| 测试脚本 | `scripts/test_methodology_correctness.py` | 测试工具 |
| 方法论数据 | `data/methodologies/*.json` | 存储位置 |
| 源PDF | `reports/*.pdf` | 原始研报 |

### 常用命令

```bash
# 查看帮助
python3 main.py --help

# 列出方法论
python3 main.py --list-methodologies

# 测试所有方法论
python3 scripts/test_methodology_correctness.py --all
```
