# A股分析Agent实战化改造计划 (Phase 1)

## 目标
将现有的"案例展示型"回测升级为基于真实历史数据的"量化回测引擎"，让用户能验证方法论在真实市场中的有效性。

## 实施步骤

### 1. 数据基础设施升级 (`src/utils/market_data.py`)
- [ ] **增强历史数据获取**: 
    - 增加 `get_history_with_indicators` 方法，一次性合并：
        - 基础行情 (Open/High/Low/Close/Vol)
        - 估值指标 (PE-TTM, PB) - *需通过Akshare接口确认获取方式*
        - 基础技术指标 (MA, RSI - 使用pandas_ta或手动计算)
    - 实现本地数据缓存，避免回测时频繁请求API导致封禁。

### 2. 构建真实回测引擎 (`src/core/real_backtest.py`)
- [ ] **新建 `RealBacktestEngine` 类**:
    - **输入**: 股票代码列表, 回测区间, 初始资金, 交易费率。
    - **策略接口**: 定义 `Strategy` 抽象基类，支持 `next(bar)` 或向量化信号生成。
    - **核心逻辑**:
        - 数据预处理与对齐。
        - 向量化计算买卖信号 (Signal Generation)。
        - 模拟撮合 (Execution Simulation)。
        - 账户结算 (PnL Calculation)。
    - **输出**: 
        - 资金曲线 (Equity Curve)。
        - 核心指标: 总回报、年化回报、最大回撤、夏普比率、胜率。

### 3. 实现"简单双均线+估值"策略演示 (`scripts/verify_strategy.py`)
- [ ] **编写验证脚本**:
    - 选取特定行业龙头（如"贵州茅台"或"宁德时代"）。
    - 运行策略：
        - **买入**: 收盘价 > MA20 且 PE < 历史50分位。
        - **卖出**: 收盘价 < MA20。
    - 打印回测报告，直观展示改造效果。

## 预期交付物
1. 一个可以运行的脚本 `scripts/verify_strategy.py`，输入股票代码即可看到基于真实历史数据的策略表现。
2. 升级后的 `MarketDataFetcher`，具备支持回测的数据获取能力。
