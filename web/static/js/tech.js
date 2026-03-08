// ==================== 页面切换 ====================
document.addEventListener('DOMContentLoaded', function() {
    // 导航切换
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', function() {
            const page = this.getAttribute('data-page');

            // 更新导航状态
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            this.classList.add('active');

            // 更新页面显示
            document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
            const targetPage = document.getElementById('page-' + page);
            if (targetPage) targetPage.classList.add('active');

            // 页面特定逻辑
            if (page === 'tracker') {
                loadTrackerData();
            } else if (page === 'backtest') {
                loadBacktestData();
            } else if (page === 'signals') {
                loadSignalsData();
            }
        });
    });

    // 加载赛道跟踪数据
    loadTrackerData();
});

// ==================== 估值计算 ====================
function calculateValuation() {
    const stage = document.getElementById('devStage').value;
    const marketCap = parseFloat(document.getElementById('marketCap').value);
    const revenue = parseFloat(document.getElementById('revenue').value);
    const profit = parseFloat(document.getElementById('profit').value);
    const growth = parseFloat(document.getElementById('growth').value);

    if (!marketCap && !revenue) {
        return;
    }

    let result = { metrics: [], advice: '' };
    const ps = (marketCap && revenue) ? marketCap / revenue : null;
    const pe = (profit && marketCap) ? marketCap / profit : null;
    const peg = (pe && growth) ? (pe / growth) : null;

    switch(stage) {
        case '0-1-early':
            if (ps) {
                result.metrics.push({ name: 'PS（市销率）', value: ps.toFixed(2) + 'x', range: '5-20x合理' });
                if (ps > 20) result.advice = '⚠️ PS过高，注意风险';
                else if (ps < 5) result.advice = '✅ PS合理，可关注';
                else result.advice = '⚡ PS适中';
            }
            break;

        case '0-1-late':
            if (ps && growth) {
                const psg = ps / growth;
                result.metrics.push({ name: 'PSG', value: psg.toFixed(2), range: '<1合理' });
                result.metrics.push({ name: 'PS', value: ps.toFixed(2) + 'x' });
                if (psg < 1) result.advice = '✅ PSG合理';
                else result.advice = '⚠️ PSG过高';
            }
            break;

        case '1-100-early':
            if (pe && growth) {
                result.metrics.push({ name: 'PE', value: pe.toFixed(2) + 'x', range: '30-50x' });
                result.metrics.push({ name: 'PEG', value: peg.toFixed(2), range: '0.8-1.5' });
                if (peg < 0.8) result.advice = '✅ PEG较低';
                else if (peg > 1.5) result.advice = '⚠️ PEG过高';
                else result.advice = '⚡ PEG适中';
            } else {
                result.metrics.push({ name: 'PS', value: ps ? ps.toFixed(2) + 'x' : 'N/A' });
                result.advice = '📊 暂无盈利，用PS估值';
            }
            break;

        case '1-100-middle':
            if (pe) {
                result.metrics.push({ name: 'PE', value: pe.toFixed(2) + 'x', range: '20-50x' });
                if (pe < 20) result.advice = '✅ PE较低';
                else if (pe > 50) result.advice = '⚠️ PE过高';
                else result.advice = '⚡ PE适中';
            }
            if (growth && pe) {
                const overhangYears = calculateOverhangYears(pe, growth);
                result.metrics.push({ name: 'PE透支年数', value: overhangYears.toFixed(1) + '年', range: '<3年' });
                if (overhangYears > 5) result.advice = '🚨 透支超过5年';
                else if (overhangYears > 3) result.advice = '⚠️ 透支超过3年';
            }
            break;

        case 'mature':
            if (pe) {
                result.metrics.push({ name: 'PE', value: pe.toFixed(2) + 'x', range: '10-20x' });
                if (pe < 10) result.advice = '✅ PE较低，价值型';
                else if (pe > 20) result.advice = '⚠️ PE较高';
                else result.advice = '⚡ PE合理';
            }
            break;
    }

    const metricsDiv = document.getElementById('resultMetrics');
    const adviceDiv = document.getElementById('resultAdvice');
    const resultDiv = document.getElementById('valuationResult');

    if (metricsDiv && adviceDiv && resultDiv) {
        metricsDiv.innerHTML = result.metrics.map(m => `
            <div class="result-metric">
                <span class="metric-name">${m.name}</span>
                <span class="metric-value">${m.value}</span>
                <span class="metric-range">${m.range || ''}</span>
            </div>
        `).join('');
        adviceDiv.textContent = result.advice;
        resultDiv.style.display = 'block';
    }
}

function calculateOverhangYears(pe, growthRate) {
    const g = growthRate / 100;
    for (let n = 1; n <= 10; n++) {
        if (pe / Math.pow(1 + g, n) < 20) return n;
    }
    return 10;
}

// ==================== 赛道跟踪 ====================
let trackerData = null;

async function loadTrackerData() {
    try {
        const response = await fetch('/api/tech/sectors-extended');
        trackerData = await response.json();
        renderTrackerPage();
    } catch (error) {
        console.error('加载赛道数据失败:', error);
        renderDefaultTracker();
    }
}

function renderTrackerPage() {
    if (!trackerData) return;
    renderStageSummary();
    renderInvestmentStrategy();
}

function renderFutureSectors() {
    const container = document.getElementById('future-sectors');
    if (!container || !trackerData) return;

    const sectors = trackerData.sectors?.future_industries?.sectors || [];
    container.innerHTML = sectors.map(s => {
        const riskClass = getRiskClass(s.risk_level);
        return `
        <div class="sector-card future">
            <div class="sector-header">
                <h3>${s.name}</h3>
                <span class="sector-stage">${s.current_stage}</span>
            </div>
            <div class="sector-body">
                <p class="ceiling">${s.ceiling_narrative}</p>
                <div class="sector-info">
                    <div class="info-item">
                        <span class="info-label">阶段位置</span>
                        <span class="info-value">${s.n_shaped_position}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">风险等级</span>
                        <span class="info-value ${riskClass}">${s.risk_level}</span>
                    </div>
                </div>
                <div class="sector-action">
                    <strong>建议：</strong>${s.action}
                </div>
                ${s.leading_stocks?.a_shares?.length ? `
                    <div class="sector-stocks">
                        <strong>A股标的：</strong>${s.leading_stocks.a_shares.join('、')}
                    </div>
                ` : ''}
            </div>
        </div>
    `}).join('');
}

function getRiskClass(riskLevel) {
    const riskMap = {
        '极高': 'risk-extreme',
        '高': 'risk-high',
        '中高': 'risk-medium-high',
        '中': 'risk-medium',
        '中低': 'risk-medium-low'
    };
    return riskMap[riskLevel] || '';
}

function renderExistingSectors() {
    const container = document.getElementById('existing-sectors');
    if (!container || !trackerData) return;

    const sectors = trackerData.sectors?.existing_tracks?.sectors || [];
    container.innerHTML = sectors.map(s => {
        const stageClass = s.current_stage.includes('成熟') ? 'mature' :
                          s.current_stage.includes('成长') ? 'growth' : 'early';
        const actionClass = s.action.includes('等待') || s.action.includes('不') ? 'avoid' :
                           s.action.includes('配置') ? 'buy' : 'hold';
        const riskClass = getRiskClass(s.risk_level);

        return `
        <div class="sector-card ${stageClass}">
            <div class="sector-header">
                <h3>${s.name}</h3>
                <span class="sector-stage action-${actionClass}">${s.current_stage}</span>
            </div>
            <div class="sector-body">
                <p class="ceiling">${s.ceiling_narrative}</p>
                <div class="sector-info">
                    <div class="info-item">
                        <span class="info-label">N位置</span>
                        <span class="info-value">${s.n_shaped_position}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">风险等级</span>
                        <span class="info-value ${riskClass}">${s.risk_level || 'N/A'}</span>
                    </div>
                </div>
                <div class="sector-action action-${actionClass}">
                    <strong>建议：</strong>${s.action}
                </div>
                ${s.leading_stocks?.china?.length ? `
                    <div class="sector-stocks">
                        <strong>龙头股：</strong>${s.leading_stocks.china.slice(0, 4).join('、')}
                    </div>
                ` : ''}
            </div>
        </div>
    `}).join('');
}

function renderStageSummary() {
    const container = document.getElementById('stage-summary');
    if (!container || !trackerData) return;

    const summary = trackerData.stage_summary || {};

    // 统一的6阶段顺序
    const stageOrder = [
        { key: '0_1_pre_stage', name: '0-1前夜（观察期）' },
        { key: '0_1_breakthrough', name: '0-1突破期（试探期）' },
        { key: '0_1_to_1_100', name: '0-1到1-100过渡（验证期）' },
        { key: '1_100_growth', name: '1-100成长期（重仓期/C点）' },
        { key: '1_100_mature', name: 'C-D阶段（减仓期）' },
        { key: 'decline', name: 'D点之后（回避期）' }
    ];

    container.innerHTML = stageOrder.map(stage => {
        const sectors = summary[stage.key] || [];
        return `
            <div class="summary-card">
                <h4>${stage.name}</h4>
                <div class="summary-sectors">
                    ${Array.isArray(sectors) && sectors.length > 0
                        ? sectors.map(s => `<span class="sector-tag">${s}</span>`).join('')
                        : '<span style="color: var(--text-muted);">暂无</span>'
                    }
                </div>
            </div>
        `;
    }).join('');
}

function renderInvestmentStrategy() {
    const container = document.getElementById('strategy-cards');
    if (!container || !trackerData) return;

    const strategies = trackerData.investment_strategy_by_stage || {};

    // 统一的6阶段顺序（与renderStageSummary一致）
    const stageOrder = ['stage_1', 'stage_2', 'stage_3', 'stage_4', 'stage_5', 'stage_6'];

    const colors = {
        '0-1前夜（观察期）': '#6c757d',
        '0-1突破期（试探期）': '#17a2b8',
        '0-1到1-100过渡（验证期）': '#ffc107',
        '1-100成长期（重仓期/C点）': '#28a745',
        'C-D阶段（减仓期）': '#fd7e14',
        'D点之后（回避期）': '#dc3545'
    };

    container.innerHTML = stageOrder.map(key => {
        const strategy = strategies[key];
        if (!strategy) return '';

        // 获取该阶段的赛道列表用于显示
        const stageSectors = getSectorsByStage(key);
        const sectorsList = stageSectors.map(s => s.name).join('、');

        return `
            <div class="strategy-card clickable" style="border-left: 4px solid ${colors[strategy.stage] || '#007bff'}" onclick="showStageModal('${key}')">
                <h4>${strategy.stage}</h4>
                <p class="strategy-desc">${strategy.strategy}</p>
                <div class="strategy-details">
                    <div class="detail-item">
                        <span class="detail-label">建议仓位</span>
                        <span class="detail-value">${strategy.position}</span>
                    </div>
                    ${sectorsList ? `
                        <div class="detail-item">
                            <span class="detail-label">涉及赛道</span>
                            <span class="detail-value" style="color: var(--accent-blue);">${sectorsList}</span>
                        </div>
                    ` : ''}
                </div>
                ${stageSectors.length > 0 ? `
                    <div style="margin-top: 0.75rem; padding-top: 0.75rem; border-top: 1px solid var(--border-color); text-align: center;">
                        <span style="font-size: 0.85rem; color: var(--text-muted);">👆 点击查看详情</span>
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');
}

// 显示阶段赛道详情弹窗
function showStageModal(stageKey) {
    if (!trackerData) return;

    const strategies = trackerData.investment_strategy_by_stage || {};
    const strategy = strategies[stageKey];
    if (!strategy) return;

    const modal = document.getElementById('stage-sectors-modal');
    const modalTitle = document.getElementById('modal-title');
    const modalBody = document.getElementById('modal-body');

    if (!modal || !modalTitle || !modalBody) {
        console.error('Modal elements not found');
        return;
    }

    modalTitle.textContent = strategy.stage;

    // 获取该阶段的所有赛道
    const stageSectors = getSectorsByStage(stageKey);

    modalBody.innerHTML = `
        <div style="margin-bottom: 1.5rem;">
            <p style="font-size: 1.1rem; color: var(--text-secondary); margin-bottom: 1rem;">${strategy.strategy}</p>
            <div style="display: flex; gap: 2rem;">
                <div>
                    <span style="color: var(--text-muted);">建议仓位：</span>
                    <span style="color: var(--accent-green); font-weight: bold;">${strategy.position}</span>
                </div>
                ${strategy.sectors ? `
                    <div>
                        <span style="color: var(--text-muted);">赛道数量：</span>
                        <span style="color: var(--accent-blue); font-weight: bold;">${stageSectors.length}个</span>
                    </div>
                ` : ''}
            </div>
        </div>
        <div class="modal-sectors-grid">
            ${stageSectors.map(s => renderSectorCard(s)).join('')}
        </div>
    `;

    modal.style.display = 'flex';
}

// 关闭弹窗
function closeStageModal() {
    const modal = document.getElementById('stage-sectors-modal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// 点击弹窗外部关闭
document.addEventListener('click', function(event) {
    const modal = document.getElementById('stage-sectors-modal');
    if (modal && event.target === modal) {
        closeStageModal();
    }
});

// 根据阶段获取赛道
function getSectorsByStage(stageKey) {
    if (!trackerData) return [];

    const allSectors = [
        ...(trackerData.sectors?.future_industries?.sectors || []),
        ...(trackerData.sectors?.existing_tracks?.sectors || [])
    ];

    // 阶段映射 - 与JSON数据中的stage_summary对应
    const stageMap = {
        'stage_1': s => s.current_stage.includes('0-1前夜'),
        'stage_2': s => s.current_stage.includes('0-1突破'),
        'stage_3': s => s.current_stage.includes('0-1到1-100') || s.current_stage.includes('验证'),
        'stage_4': s => s.current_stage.includes('1-100成长期') || s.current_stage.includes('成长') || s.current_stage.includes('C点'),
        'stage_5': s => s.current_stage.includes('1-100成熟期') || s.current_stage.includes('成熟期') || s.current_stage.includes('C-D') || s.current_stage.includes('减仓') || s.current_stage.includes('第四阶段'),
        'stage_6': s => s.current_stage.includes('D点') || s.current_stage.includes('回避')
    };

    const filter = stageMap[stageKey];
    return filter ? allSectors.filter(filter) : [];
}

function renderSectorsByStage() {
    const container = document.getElementById('sectors-by-stage');
    if (!container || !trackerData) return;

    // 统一的6阶段顺序
    const stageOrder = [
        { key: '观察期', title: '0-1前夜（观察期）', color: '#6c757d', description: '技术尚未突破，仅限观察学习' },
        { key: '试探期', title: '0-1突破期（试探期）', color: '#17a2b8', description: '技术初步突破，小仓位试探' },
        { key: '验证期', title: '0-1到1-100过渡（验证期）', color: '#ffc107', description: '商业模式验证，中等仓位配置' },
        { key: '重仓期', title: '1-100成长期（重仓期/C点）', color: '#28a745', description: 'C点确认，重仓配置核心受益股' },
        { key: '减仓期', title: 'C-D阶段（减仓期）', color: '#fd7e14', description: '逐步兑现收益，降低仓位' },
        { key: '回避期', title: 'D点之后（回避期）', color: '#dc3545', description: '产能过剩，回避为主' }
    ];

    const allSectors = [
        ...(trackerData.sectors?.future_industries?.sectors || []),
        ...(trackerData.sectors?.existing_tracks?.sectors || [])
    ];

    const stageMap = {
        '观察期': s => s.current_stage.includes('0-1前夜'),
        '试探期': s => s.current_stage.includes('0-1突破'),
        '验证期': s => s.current_stage.includes('0-1到1-100') || s.current_stage.includes('验证'),
        '重仓期': s => s.current_stage.includes('成长') || s.current_stage.includes('1-100') && !s.current_stage.includes('成熟'),
        '减仓期': s => s.current_stage.includes('C-D') || s.current_stage.includes('第三阶段') || s.current_stage.includes('第四阶段') && !s.current_stage.includes('成熟'),
        '回避期': s => s.current_stage.includes('成熟') || s.current_stage.includes('D点')
    };

    container.innerHTML = stageOrder.map(stage => {
        const stageSectors = allSectors.filter(stageMap[stage.key]);
        if (stageSectors.length === 0) return '';

        return `
            <div class="stage-group-section" style="margin-bottom: 2rem;">
                <div class="stage-group-header" style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem; padding-bottom: 0.75rem; border-bottom: 2px solid ${stage.color};">
                    <h3 style="margin: 0; color: ${stage.color};">${stage.title}</h3>
                    <span style="color: var(--text-muted); font-size: 0.9rem;">${stage.description}</span>
                    <span style="margin-left: auto; background: var(--bg-tertiary); padding: 0.25rem 0.75rem; border-radius: 12px; font-size: 0.85rem;">${stageSectors.length}个赛道</span>
                </div>
                <div class="sectors-grid">
                    ${stageSectors.map(s => renderSectorCard(s)).join('')}
                </div>
            </div>
        `;
    }).join('');
}

function renderSectorCard(s) {
    const stageClass = s.current_stage.includes('成熟') ? 'mature' :
                      s.current_stage.includes('成长') ? 'growth' : 'early';
    const actionClass = s.action.includes('等待') || s.action.includes('不') ? 'avoid' :
                       s.action.includes('配置') || s.action.includes('重仓') ? 'buy' : 'hold';
    const riskClass = getRiskClass(s.risk_level);
    const isFuture = s.id ? !trackerData.sectors?.existing_tracks?.sectors?.find(es => es.id === s.id) : false;

    const leadingStocks = s.leading_stocks?.a_shares || s.leading_stocks?.china || [];

    return `
        <div class="sector-card ${stageClass} ${isFuture ? 'future' : ''}">
            <div class="sector-header">
                <h3>${s.name}</h3>
                <span class="sector-stage action-${actionClass}">${s.current_stage}</span>
            </div>
            <div class="sector-body">
                <p class="ceiling">${s.ceiling_narrative}</p>
                <div class="sector-info">
                    <div class="info-item">
                        <span class="info-label">N位置</span>
                        <span class="info-value">${s.n_shaped_position || 'N/A'}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">风险等级</span>
                        <span class="info-value ${riskClass}">${s.risk_level || 'N/A'}</span>
                    </div>
                </div>
                <div class="sector-action action-${actionClass}">
                    <strong>建议：</strong>${s.action}
                </div>
                ${leadingStocks.length ? `
                    <div class="sector-stocks">
                        <strong>标的：</strong>${leadingStocks.slice(0, 4).join('、')}
                    </div>
                ` : ''}
            </div>
        </div>
    `;
}

function renderDefaultTracker() {
    const futureContainer = document.getElementById('future-sectors');
    const existingContainer = document.getElementById('existing-sectors');

    if (!futureContainer || !existingContainer) return;

    const defaultSectors = [
        { name: '核聚变', stage: '0-1前夜', action: '观察为主', ceiling: '人类终极能源' },
        { name: '脑机接口', stage: '0-1突破期', action: '小仓位配置', ceiling: '人机融合' },
        { name: '固态电池', stage: 'B-C阶段', action: '配置材料端', ceiling: '电池技术革命' },
        { name: '光伏', stage: '1-100成熟期', action: '等待出清', ceiling: '能源革命' }
    ];

    futureContainer.innerHTML = defaultSectors.slice(0, 2).map(s => `
        <div class="sector-card future">
            <h3>${s.name}</h3>
            <p>${s.ceiling}</p>
            <p><strong>建议：</strong>${s.action}</p>
        </div>
    `).join('');

    existingContainer.innerHTML = defaultSectors.slice(2).map(s => `
        <div class="sector-card">
            <h3>${s.name}</h3>
            <p>${s.ceiling}</p>
            <p><strong>建议：</strong>${s.action}</p>
        </div>
    `).join('');
}

// ==================== 回测页面 ====================

let backtestResults = [];
let backtestCases = [];

async function loadBacktestData() {
    try {
        // 并行加载结果和案例
        const [resultsRes, casesRes] = await Promise.all([
            fetch('/api/backtest/results'),
            fetch('/api/backtest/cases')
        ]);

        const resultsData = await resultsRes.json();
        const casesData = await casesRes.json();

        backtestResults = resultsData.results || [];
        backtestCases = casesData.cases || [];

        // 更新汇总数据
        updateBacktestSummary(resultsData.summary);

        // 渲染案例列表
        renderBacktestCases();

    } catch (error) {
        console.error('加载回测数据失败:', error);
        document.getElementById('backtest-cases-list').innerHTML =
            '<div class="error-message">加载失败，请刷新重试</div>';
    }
}

function updateBacktestSummary(summary) {
    if (!summary) return;

    // 更新hero区统计
    document.getElementById('backtest-total-cases').textContent = summary.total_cases || 0;
    document.getElementById('backtest-avg-return').textContent =
        (summary.avg_annual_return || 0) + '%';
    document.getElementById('backtest-win-rate').textContent =
        (summary.total_win_rate || 0) + '%';

    // 更新策略汇总
    document.getElementById('summary-annual-return').textContent =
        (summary.avg_annual_return || 0) + '%';
    document.getElementById('summary-max-drawdown').textContent =
        (summary.avg_max_drawdown || 0) + '%';
    document.getElementById('summary-sharpe').textContent =
        (summary.avg_sharpe_ratio || 0).toFixed(2);
    document.getElementById('summary-win-rate').textContent =
        (summary.total_win_rate || 0) + '%';
}

function renderBacktestCases() {
    const container = document.getElementById('backtest-cases-list');
    if (!container) return;

    if (backtestResults.length === 0) {
        container.innerHTML = '<div class="error-message">暂无案例数据</div>';
        return;
    }

    container.innerHTML = backtestResults.map(result => {
        const totalReturnClass = result.total_return >= 0 ? 'success' : 'danger';
        const annualReturnClass = result.annual_return >= 0 ? 'success' : 'danger';

        return `
            <div class="backtest-case-card" onclick="showCaseDetail('${result.case_id}')">
                <div class="case-header">
                    <h3>${result.case_name}</h3>
                    <span class="case-gain ${totalReturnClass}">
                        总收益 ${result.total_return >= 0 ? '+' : ''}${result.total_return}%
                    </span>
                </div>
                <div class="case-metrics">
                    <div class="metric-item">
                        <span class="metric-label">年化收益</span>
                        <span class="metric-value ${annualReturnClass}">
                            ${result.annual_return >= 0 ? '+' : ''}${result.annual_return}%
                        </span>
                    </div>
                    <div class="metric-item">
                        <span class="metric-label">最大回撤</span>
                        <span class="metric-value">${result.max_drawdown}%</span>
                    </div>
                    <div class="metric-item">
                        <span class="metric-label">夏普比率</span>
                        <span class="metric-value">${result.sharpe_ratio}</span>
                    </div>
                    <div class="metric-item">
                        <span class="metric-label">胜率</span>
                        <span class="metric-value">${result.win_rate}%</span>
                    </div>
                    <div class="metric-item">
                        <span class="metric-label">持仓周期</span>
                        <span class="metric-value">${result.holding_period}个月</span>
                    </div>
                </div>
                <div class="case-signals">
                    <div class="signal-item">
                        <span class="signal-label">入场信号</span>
                        <span class="signal-value">${result.entry_signal || '-'}</span>
                    </div>
                    <div class="signal-item">
                        <span class="signal-label">出场信号</span>
                        <span class="signal-value">${result.exit_signal || '-'}</span>
                    </div>
                </div>
                <div class="case-hint">点击查看详细分析</div>
            </div>
        `;
    }).join('');
}

async function showCaseDetail(caseId) {
    try {
        const response = await fetch(`/api/backtest/case/${caseId}`);
        const data = await response.json();

        if (data.error) {
            alert(data.error);
            return;
        }

        renderCaseDetail(data);
        openCaseModal();

    } catch (error) {
        console.error('加载案例详情失败:', error);
        alert('加载案例详情失败');
    }
}

function renderCaseDetail(data) {
    const { case: caseInfo, stages, result } = data;

    const modalBody = document.getElementById('case-modal-body');
    modalBody.innerHTML = `
        <div class="case-detail-content">
            <!-- 案例基本信息 -->
            <div class="detail-section">
                <h4>案例概览</h4>
                <div class="detail-info">
                    <div class="info-row">
                        <span class="info-label">行业</span>
                        <span class="info-value">${caseInfo.industry}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">时间区间</span>
                        <span class="info-value">${caseInfo.period_start} ~ ${caseInfo.period_end}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">代表股票</span>
                        <span class="info-value">${caseInfo.actual_stocks.join('、')}</span>
                    </div>
                </div>
                <p class="case-description">${caseInfo.description}</p>
            </div>

            <!-- 回测结果 -->
            <div class="detail-section">
                <h4>回测结果</h4>
                <div class="result-metrics">
                    <div class="result-metric">
                        <span class="metric-label">总收益率</span>
                        <span class="metric-value ${result.total_return >= 0 ? 'success' : 'danger'}">
                            ${result.total_return >= 0 ? '+' : ''}${result.total_return}%
                        </span>
                    </div>
                    <div class="result-metric">
                        <span class="metric-label">年化收益率</span>
                        <span class="metric-value ${result.annual_return >= 0 ? 'success' : 'danger'}">
                            ${result.annual_return >= 0 ? '+' : ''}${result.annual_return}%
                        </span>
                    </div>
                    <div class="result-metric">
                        <span class="metric-label">最大回撤</span>
                        <span class="metric-value">${result.max_drawdown}%</span>
                    </div>
                    <div class="result-metric">
                        <span class="metric-label">夏普比率</span>
                        <span class="metric-value">${result.sharpe_ratio}</span>
                    </div>
                    <div class="result-metric">
                        <span class="metric-label">胜率</span>
                        <span class="metric-value">${result.win_rate}%</span>
                    </div>
                    <div class="result-metric">
                        <span class="metric-label">持仓周期</span>
                        <span class="metric-value">${result.holding_period}个月</span>
                    </div>
                </div>
            </div>

            <!-- N字型阶段 -->
            <div class="detail-section">
                <h4>N字型定价阶段</h4>
                <div class="stages-timeline">
                    ${stages.map(stage => `
                        <div class="stage-point stage-${stage.signal}">
                            <div class="stage-marker">${stage.stage}</div>
                            <div class="stage-date">${stage.date}</div>
                            <div class="stage-details">
                                <div class="stage-row">
                                    <span>价格: ${stage.price}</span>
                                    <span>市值: ${stage.market_cap}亿</span>
                                </div>
                                <div class="stage-row">
                                    <span>渗透率: ${stage.penetration_rate}%</span>
                                    <span>信号: ${stage.signal}</span>
                                </div>
                                <div class="stage-narrative">${stage.narrative}</div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>

            <!-- 策略说明 -->
            <div class="detail-section">
                <h4>投资策略复盘</h4>
                <div class="strategy-explanation">${result.strategy_explanation.replace(/\n/g, '<br>')}</div>
            </div>
        </div>
    `;
}

function openCaseModal() {
    const modal = document.getElementById('case-detail-modal');
    if (modal) {
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
    }
}

function closeCaseModal() {
    const modal = document.getElementById('case-detail-modal');
    if (modal) {
        modal.style.display = 'none';
        document.body.style.overflow = '';
    }
}

// 点击弹窗外部关闭
document.addEventListener('click', (e) => {
    const caseModal = document.getElementById('case-detail-modal');
    if (caseModal && e.target === caseModal) {
        closeCaseModal();
    }
});

// ==================== 信号监控Dashboard ====================

let signalsData = [];

async function loadSignalsData() {
    try {
        const response = await fetch('/api/signals/dashboard');
        const data = await response.json();

        if (data.error) {
            throw new Error(data.error);
        }

        signalsData = data.signals || [];

        // 更新汇总数据
        updateSignalsSummary(data);

        // 渲染重点关注赛道
        renderAttentionSectors(data.attention_sectors);

        // 渲染所有赛道信号表格
        renderSignalsTable(signalsData);

        // 初始化筛选和排序事件监听（只初始化一次）
        if (!window.signalFiltersInitialized) {
            initSignalFiltersAndSort();
            window.signalFiltersInitialized = true;
        }

    } catch (error) {
        console.error('加载信号数据失败:', error);
        document.getElementById('signals-table-body').innerHTML =
            '<tr><td colspan="8" class="error-message">加载失败，请刷新重试</td></tr>';
    }
}

function updateSignalsSummary(data) {
    if (!data) return;

    // 更新hero区统计（带空值检查）
    const totalEl = document.getElementById('signals-total');
    if (totalEl) totalEl.textContent = data.total_sectors || 0;

    // 长期信号统计
    const longTermDist = data.long_term_distribution || {};
    const longBuyCount = (longTermDist['强烈买入'] || 0) + (longTermDist['买入'] || 0);
    const longAvoidCount = (longTermDist['回避'] || 0);

    // 短期信号统计
    const shortTermDist = data.short_term_distribution || {};
    const shortTradeCount = (shortTermDist['博弈买入'] || 0) + (shortTermDist['高风险博弈'] || 0);

    const longBuyEl = document.getElementById('signals-long-buy');
    const shortTradeEl = document.getElementById('signals-short-trade');
    const avoidEl = document.getElementById('signals-avoid');

    if (longBuyEl) longBuyEl.textContent = longBuyCount;
    if (shortTradeEl) shortTradeEl.textContent = shortTradeCount;
    if (avoidEl) avoidEl.textContent = longAvoidCount;
}

function renderSignalDistribution(distribution, totalSectors) {
    const container = document.getElementById('signal-distribution');
    if (!container) return;

    // 长期信号分布
    const longTermDist = distribution.long_term_distribution || distribution;
    const shortTermDist = distribution.short_term_distribution || {};

    const longTermTypes = [
        { key: '强烈买入', color: 'var(--accent-green)', icon: '🔥' },
        { key: '买入', color: 'var(--accent-green)', icon: '📈' },
        { key: '持有', color: 'var(--accent-blue)', icon: '⏸️' },
        { key: '观望', color: 'var(--text-muted)', icon: '👀' },
        { key: '回避', color: 'var(--accent-red)', icon: '🛑' }
    ];

    const shortTermTypes = [
        { key: '买入', color: 'var(--accent-green)', icon: '📈' },
        { key: '观望', color: 'var(--text-muted)', icon: '⏸️' },
        { key: '卖出', color: 'var(--accent-red)', icon: '📉' },
        { key: '博弈买入', color: 'var(--accent-orange)', icon: '🎲' },
        { key: '高风险博弈', color: 'var(--accent-red)', icon: '⚠️' }
    ];

    container.innerHTML = `
        <div class="dist-section">
            <h4>长期趋势信号</h4>
            <div class="dist-grid">
                ${longTermTypes.map(type => {
                    const count = longTermDist[type.key] || 0;
                    const percentage = totalSectors > 0 ? (count / totalSectors * 100).toFixed(1) : 0;
                    return `
                        <div class="signal-dist-card">
                            <div class="dist-header" style="border-left-color: ${type.color}">
                                <span class="dist-icon">${type.icon}</span>
                                <span class="dist-label">${type.key}</span>
                            </div>
                            <div class="dist-stats">
                                <div class="dist-count">${count}</div>
                                <div class="dist-percentage">${percentage}%</div>
                            </div>
                        </div>
                    `;
                }).join('')}
            </div>
        </div>
        <div class="dist-section">
            <h4>短期交易信号</h4>
            <div class="dist-grid">
                ${shortTermTypes.map(type => {
                    const count = shortTermDist[type.key] || 0;
                    const percentage = totalSectors > 0 ? (count / totalSectors * 100).toFixed(1) : 0;
                    return `
                        <div class="signal-dist-card">
                            <div class="dist-header" style="border-left-color: ${type.color}">
                                <span class="dist-icon">${type.icon}</span>
                                <span class="dist-label">${type.key}</span>
                            </div>
                            <div class="dist-stats">
                                <div class="dist-count">${count}</div>
                                <div class="dist-percentage">${percentage}%</div>
                            </div>
                        </div>
                    `;
                }).join('')}
            </div>
        </div>
    `;
}

function renderAttentionSectors(sectors) {
    const container = document.getElementById('attention-sectors');
    if (!container) return;

    if (!sectors || sectors.length === 0) {
        container.innerHTML = '<div class="no-data">暂无重点关注赛道</div>';
        return;
    }

    container.innerHTML = sectors.map(sector => {
        const isLongBuy = sector.long_term_signal === '强烈买入' || sector.long_term_signal === '买入';
        const isShortTrade = sector.short_term_signal && sector.short_term_signal.includes('博弈');
        const signalClass = isLongBuy ? 'buy' : (isShortTrade ? 'warning' : 'sell');
        const icon = isLongBuy ? '🔥' : (isShortTrade ? '🎲' : '⚠️');

        return `
            <div class="attention-card ${signalClass}" onclick="showSignalDetail('${sector.id}')">
                <div class="attention-header">
                    <h3>${sector.name}</h3>
                    <span class="attention-icon">${icon}</span>
                </div>
                <div class="attention-signals">
                    <div class="attention-signal-row">
                        <span class="signal-label">长期:</span>
                        <span class="attention-signal ${getSignalClass(sector.long_term_signal)}">${sector.long_term_signal}</span>
                    </div>
                    <div class="attention-signal-row">
                        <span class="signal-label">短线:</span>
                        <span class="attention-signal ${getShortTermSignalClass(sector.short_term_signal)}">${sector.short_term_signal}</span>
                    </div>
                </div>
                <div class="attention-action">${sector.strategy_advice}</div>
            </div>
        `;
    }).join('');
}

// 全局变量存储原始数据和当前排序状态
let originalSignalsData = [];
let currentSortColumn = null;
let currentSortDirection = 'asc';

function renderSignalsTable(signals) {
    const tbody = document.getElementById('signals-table-body');
    if (!tbody) return;

    // 存储原始数据
    originalSignalsData = signals || [];

    // 应用筛选和排序
    const filteredAndSorted = applyFiltersAndSort();

    if (!filteredAndSorted || filteredAndSorted.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="no-data">暂无信号数据</td></tr>';
        updateSignalsCount(0);
        return;
    }

    tbody.innerHTML = filteredAndSorted.map(signal => {
        const longTermClass = getSignalClass(signal.long_term_signal);
        const shortTermClass = getShortTermSignalClass(signal.short_term_signal);

        return `
            <tr class="signals-table-row" onclick="showSignalDetail('${signal.id}')">
                <td class="sector-name">${signal.name}</td>
                <td class="stage-info">${signal.current_stage || '-'}</td>
                <td class="signal-badge ${longTermClass}">${signal.long_term_signal || '-'}</td>
                <td class="signal-badge ${shortTermClass}">${signal.short_term_signal || '-'}</td>
                <td class="mini-signal">${signal.penetration?.signal_level || '-'}</td>
                <td class="mini-signal">${signal.sentiment?.signal_level || '-'}</td>
                <td class="mini-signal">${signal.capital?.signal_level || '-'}</td>
                <td class="strategy-advice">${signal.strategy_advice || '-'}</td>
            </tr>
        `;
    }).join('');

    updateSignalsCount(filteredAndSorted.length);
}

function applyFiltersAndSort() {
    let filtered = [...originalSignalsData];

    // 应用筛选
    const longTermFilter = document.getElementById('filter-long-term')?.value;
    const shortTermFilter = document.getElementById('filter-short-term')?.value;
    const nameFilter = document.getElementById('filter-name')?.value?.toLowerCase();

    if (longTermFilter) {
        filtered = filtered.filter(s => s.long_term_signal === longTermFilter);
    }
    if (shortTermFilter) {
        filtered = filtered.filter(s => s.short_term_signal === shortTermFilter);
    }
    if (nameFilter) {
        filtered = filtered.filter(s => s.name.toLowerCase().includes(nameFilter));
    }

    // 应用排序
    if (currentSortColumn) {
        filtered.sort((a, b) => {
            let aVal, bVal;

            switch (currentSortColumn) {
                case 'name':
                    aVal = a.name;
                    bVal = b.name;
                    break;
                case 'current_stage':
                    aVal = a.current_stage;
                    bVal = b.current_stage;
                    break;
                case 'long_term_signal':
                    aVal = a.long_term_signal;
                    bVal = b.long_term_signal;
                    break;
                case 'short_term_signal':
                    aVal = a.short_term_signal;
                    bVal = b.short_term_signal;
                    break;
                case 'penetration':
                    aVal = a.penetration?.signal_level || '';
                    bVal = b.penetration?.signal_level || '';
                    break;
                case 'sentiment':
                    aVal = a.sentiment?.signal_level || '';
                    bVal = b.sentiment?.signal_level || '';
                    break;
                case 'capital':
                    aVal = a.capital?.signal_level || '';
                    bVal = b.capital?.signal_level || '';
                    break;
                default:
                    return 0;
            }

            if (aVal < bVal) return currentSortDirection === 'asc' ? -1 : 1;
            if (aVal > bVal) return currentSortDirection === 'asc' ? 1 : -1;
            return 0;
        });
    }

    return filtered;
}

function updateSignalsCount(count) {
    const countEl = document.getElementById('signals-count');
    if (countEl) {
        countEl.textContent = `共 ${count} 条记录`;
    }
}

function resetSignalFilters() {
    const longTermSelect = document.getElementById('filter-long-term');
    const shortTermSelect = document.getElementById('filter-short-term');
    const nameInput = document.getElementById('filter-name');

    if (longTermSelect) longTermSelect.value = '';
    if (shortTermSelect) shortTermSelect.value = '';
    if (nameInput) nameInput.value = '';

    currentSortColumn = null;
    currentSortDirection = 'asc';

    // 重置排序指示器
    document.querySelectorAll('.sort-indicator').forEach(el => {
        el.textContent = '';
    });

    renderSignalsTable(originalSignalsData);
}

function handleSort(column) {
    if (currentSortColumn === column) {
        currentSortDirection = currentSortDirection === 'asc' ? 'desc' : 'asc';
    } else {
        currentSortColumn = column;
        currentSortDirection = 'asc';
    }

    // 更新排序指示器
    document.querySelectorAll('.sort-indicator').forEach(el => {
        el.textContent = '';
    });
    const activeHeader = document.querySelector(`th[data-sort="${column}"] .sort-indicator`);
    if (activeHeader) {
        activeHeader.textContent = currentSortDirection === 'asc' ? '▲' : '▼';
    }

    renderSignalsTable(originalSignalsData);
}

function getSignalClass(signal) {
    if (!signal) return '';
    if (signal === '强烈买入') return 'strong-buy';
    if (signal === '买入') return 'buy';
    if (signal === '持有') return 'hold';
    if (signal === '观望') return 'watch';
    if (signal === '减仓') return 'reduce';
    if (signal === '回避') return 'avoid';
    return '';
}

function getShortTermSignalClass(signal) {
    if (!signal) return '';
    if (signal === '买入') return 'buy';
    if (signal === '卖出') return 'sell';
    if (signal === '观望') return 'watch';
    if (signal === '博弈买入') return 'speculative-buy';
    if (signal === '高风险博弈') return 'high-risk';
    return '';
}

async function showSignalDetail(sectorId) {
    try {
        const response = await fetch(`/api/signals/sector/${sectorId}`);
        const data = await response.json();

        if (data.error) {
            alert(data.error);
            return;
        }

        renderSignalDetail(data);
        openSignalModal();

    } catch (error) {
        console.error('加载信号详情失败:', error);
        alert('加载信号详情失败');
    }
}

function renderSignalDetail(data) {
    const modalBody = document.getElementById('signal-modal-body');

    const longTermClass = getSignalClass(data.long_term_signal);
    const shortTermClass = getShortTermSignalClass(data.short_term_signal);

    modalBody.innerHTML = `
        <div class="signal-detail-content">
            <!-- 双策略信号头部 -->
            <div class="detail-header">
                <h2>${data.name}</h2>
                <div class="dual-signals">
                    <div class="signal-badge-large ${longTermClass}">
                        <div class="signal-type">长期趋势</div>
                        <div class="signal-value">${data.long_term_signal}</div>
                    </div>
                    <div class="signal-badge-large ${shortTermClass}">
                        <div class="signal-type">短期交易</div>
                        <div class="signal-value">${data.short_term_signal}</div>
                    </div>
                </div>
            </div>

            <div class="detail-metrics">
                <div class="metric-item">
                    <span class="metric-label">当前阶段</span>
                    <span class="metric-value">${data.current_stage || '-'}</span>
                </div>
                <div class="metric-item">
                    <span class="metric-label">N位置</span>
                    <span class="metric-value">${data.n_position || '-'}</span>
                </div>
            </div>

            <!-- 策略建议 -->
            <div class="detail-section">
                <h4>策略建议</h4>
                <div class="strategy-advice-large">${data.strategy_advice || '-'}</div>
            </div>

            <!-- 风险提示 -->
            <div class="detail-section">
                <h4>风险提示</h4>
                <ul class="risk-warnings">
                    ${(data.risk_warnings || []).map(w => `<li>${w}</li>`).join('')}
                </ul>
            </div>

            <!-- 渗透率信号 -->
            ${data.penetration ? `
            <div class="detail-section">
                <h4>渗透率信号</h4>
                <div class="signal-detail-grid">
                    <div class="detail-item">
                        <span class="item-label">当前渗透率</span>
                        <span class="item-value">${data.penetration.current_rate}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">上月渗透率</span>
                        <span class="item-value">${data.penetration.previous_rate}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">变化</span>
                        <span class="item-value ${data.penetration.rate_change >= 0 ? 'positive' : 'negative'}">
                            ${data.penetration.rate_change >= 0 ? '+' : ''}${data.penetration.rate_change.toFixed(2)}%
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">趋势</span>
                        <span class="item-value">${data.penetration.rate_trend}</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">C点距离</span>
                        <span class="item-value">${data.penetration.c_point_distance.toFixed(1)}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">信号等级</span>
                        <span class="item-value">${data.penetration.signal_level}</span>
                    </div>
                </div>
            </div>
            ` : ''}

            <!-- 舆情信号 -->
            ${data.sentiment ? `
            <div class="detail-section">
                <h4>舆情信号</h4>
                <div class="signal-detail-grid">
                    <div class="detail-item">
                        <span class="item-label">情感评分</span>
                        <span class="item-value ${data.sentiment.score >= 0 ? 'positive' : 'negative'}">
                            ${data.sentiment.score >= 0 ? '+' : ''}${data.sentiment.score.toFixed(2)}
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">24h新闻数</span>
                        <span class="item-value">${data.sentiment.news_count_24h}</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">信号等级</span>
                        <span class="item-value">${data.sentiment.signal_level}</span>
                    </div>
                </div>
                <div class="hot-topics">
                    <strong>热门话题：</strong>
                    ${data.sentiment.hot_topics.map(t => `<span class="topic-tag">${t}</span>`).join('')}
                </div>
                <div class="key-events">
                    <strong>关键事件：</strong>
                    <ul>${data.sentiment.key_events.map(e => `<li>${e}</li>`).join('')}</ul>
                </div>
            </div>
            ` : ''}

            <!-- 资金信号 -->
            ${data.capital ? `
            <div class="detail-section">
                <h4>资金流向信号</h4>
                <div class="signal-detail-grid">
                    <div class="detail-item">
                        <span class="item-label">主力净流入</span>
                        <span class="item-value ${data.capital.net_inflow_main >= 0 ? 'positive' : 'negative'}">
                            ${data.capital.net_inflow_main >= 0 ? '+' : ''}${data.capital.net_inflow_main}亿
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">散户净流入</span>
                        <span class="item-value ${data.capital.net_inflow_retail >= 0 ? 'positive' : 'negative'}">
                            ${data.capital.net_inflow_retail >= 0 ? '+' : ''}${data.capital.net_inflow_retail}亿
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">换手率</span>
                        <span class="item-value">${data.capital.turnover_rate}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">量比</span>
                        <span class="item-value">${data.capital.volume_ratio}</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">机构持仓</span>
                        <span class="item-value">${data.capital.institutional_position}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">信号等级</span>
                        <span class="item-value">${data.capital.signal_level}</span>
                    </div>
                </div>
            </div>
            ` : ''}

            <!-- 短期技术指标 -->
            ${data.short_term_indicators ? `
            <div class="detail-section">
                <h4>短期技术指标</h4>
                <div class="signal-detail-grid">
                    <div class="detail-item">
                        <span class="item-label">RSI</span>
                        <span class="item-value ${data.short_term_indicators.oversold ? 'positive' : data.short_term_indicators.overbought ? 'negative' : ''}">
                            ${data.short_term_indicators.rsi.toFixed(1)}
                            ${data.short_term_indicators.oversold ? ' (超卖)' : data.short_term_indicators.overbought ? ' (超买)' : ''}
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">布林带位置</span>
                        <span class="item-value">${data.short_term_indicators.bb_position.toFixed(2)}</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">换手率</span>
                        <span class="item-value">${data.short_term_indicators.turnover_rate}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">量比</span>
                        <span class="item-value">${data.short_term_indicators.volume_ratio.toFixed(2)}</span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">情绪指数</span>
                        <span class="item-value ${data.short_term_indicators.sentiment_index < 30 ? 'positive' : data.short_term_indicators.sentiment_index > 70 ? 'negative' : ''}">
                            ${data.short_term_indicators.sentiment_index.toFixed(0)}
                            ${data.short_term_indicators.sentiment_index < 30 ? ' (恐慌)' : data.short_term_indicators.sentiment_index > 70 ? ' (贪婪)' : ''}
                        </span>
                    </div>
                    <div class="detail-item">
                        <span class="item-label">信号等级</span>
                        <span class="item-value">${data.short_term_indicators.signal_level}</span>
                    </div>
                </div>
                <div class="short-term-reason">
                    <strong>信号原因：</strong>${data.short_term_indicators.signal_reason}
                </div>
            </div>
            ` : ''}
        </div>
    `;
}

function openSignalModal() {
    const modal = document.getElementById('signal-detail-modal');
    if (modal) {
        modal.style.display = 'block';
        document.body.style.overflow = 'hidden';
    }
}

function closeSignalModal() {
    const modal = document.getElementById('signal-detail-modal');
    if (modal) {
        modal.style.display = 'none';
        document.body.style.overflow = '';
    }
}

// 点击弹窗外部关闭
document.addEventListener('click', (e) => {
    const signalModal = document.getElementById('signal-detail-modal');
    if (signalModal && e.target === signalModal) {
        closeSignalModal();
    }
});

// ==================== 信号筛选和排序事件监听 ====================

// 初始化筛选和排序事件监听
function initSignalFiltersAndSort() {
    // 长期信号筛选
    const longTermFilter = document.getElementById('filter-long-term');
    if (longTermFilter) {
        longTermFilter.addEventListener('change', () => renderSignalsTable(originalSignalsData));
    }

    // 短期信号筛选
    const shortTermFilter = document.getElementById('filter-short-term');
    if (shortTermFilter) {
        shortTermFilter.addEventListener('change', () => renderSignalsTable(originalSignalsData));
    }

    // 赛道名称筛选（实时搜索）
    const nameFilter = document.getElementById('filter-name');
    if (nameFilter) {
        nameFilter.addEventListener('input', () => renderSignalsTable(originalSignalsData));
    }

    // 表头排序点击事件
    document.querySelectorAll('th[data-sort]').forEach(th => {
        th.style.cursor = 'pointer';
        th.addEventListener('click', function() {
            const column = this.getAttribute('data-sort');
            handleSort(column);
        });
    });
}
