// A股分析Agent - 前端交互逻辑

// ==================== 全局变量 ====================
let comparisonChart = null;
let methodologies = [];

// ==================== 初始化 ====================
document.addEventListener('DOMContentLoaded', function() {
    loadMarketInfo();
    loadMethodologies();
    // 不再需要初始化Chart.js
});

// ==================== 市场信息 ====================
async function loadMarketInfo() {
    try {
        const response = await fetch('/api/market-data');
        const data = await response.json();

        const marketInfo = document.getElementById('marketInfo');
        const changeColor = data.sh_change >= 0 ? '#10b981' : '#ef4444';
        const trendIcon = data.sh_change >= 0 ? '📈' : '📉';

        marketInfo.innerHTML = `
            <span style="margin-right: 20px;">${trendIcon} 上证指数: ${data.sh_index}</span>
            <span style="color: ${changeColor};">${data.sh_change}%</span>
            <span style="margin-left: 10px; color: #94a3b8;">| ${data.market_trend}</span>
        `;

        addLog('市场', `上证指数: ${data.sh_index} (${data.sh_change}%)`);
    } catch (error) {
        console.error('加载市场信息失败:', error);
        document.getElementById('marketInfo').innerHTML = '<span class="log-error">加载失败</span>';
    }
}

// ==================== 方法论列表 ====================
async function loadMethodologies() {
    try {
        const response = await fetch('/api/methodologies');
        const data = await response.json();
        methodologies = data.methodologies;

        renderMethodologyList(methodologies);
        addLog('系统', `加载了 ${methodologies.length} 个方法论`);
    } catch (error) {
        console.error('加载方法论失败:', error);
        addLog('错误', '加载方法论失败', 'error');
    }
}

function renderMethodologyList(methodologies) {
    const container = document.getElementById('methodologyList');

    if (methodologies.length === 0) {
        container.innerHTML = '<div class="placeholder">暂无方法论</div>';
        return;
    }

    container.innerHTML = methodologies.map(m => `
        <label class="methodology-item" onclick="toggleMethodology(this)">
            <input type="checkbox" value="${m.id}" checked>
            <div class="methodology-name">${m.name}</div>
            <div class="methodology-meta">
                ${m.type} | 质量: ${(m.quality * 100).toFixed(0)}%
            </div>
        </label>
    `).join('');
}

function toggleMethodology(element) {
    const checkbox = element.querySelector('input[type="checkbox"]');
    if (event.target !== checkbox) {
        checkbox.checked = !checkbox.checked;
    }
    element.classList.toggle('selected', checkbox.checked);
}

// ==================== 行业分析 ====================
async function analyzeIndustry() {
    const industry = document.getElementById('industryInput').value.trim();

    if (!industry) {
        alert('请输入行业名称');
        return;
    }

    // 获取选中的方法论
    const selectedIds = Array.from(document.querySelectorAll('.methodology-item input:checked'))
        .map(cb => cb.value);

    // 高亮决策链路
    highlightFlowSteps();

    // 加载行业数据
    await loadIndustryData(industry);

    addLog('开始', `开始分析行业: ${industry}`);

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                industry: industry,
                methodology_ids: selectedIds
            })
        });

        const result = await response.json();

        if (result.error) {
            addLog('错误', result.error, 'error');
            return;
        }

        // 显示结果
        displayAnalysisResult(result);

        addLog('完成', `分析完成: ${industry}`, 'success');

    } catch (error) {
        console.error('分析失败:', error);
        addLog('错误', '分析请求失败', 'error');
    }
}

async function loadIndustryData(industry) {
    try {
        const response = await fetch(`/api/industry-data?industry=${encodeURIComponent(industry)}`);
        const data = await response.json();

        const container = document.getElementById('marketDataDisplay');
        container.innerHTML = `
            <div class="data-item">
                <div class="data-label">PE分位</div>
                <div class="data-value">${data.pe_percentile?.toFixed(1) || '-'}%</div>
            </div>
            <div class="data-item">
                <div class="data-label">PB分位</div>
                <div class="data-value">${data.pb_percentile?.toFixed(1) || '-'}%</div>
            </div>
            <div class="data-item">
                <div class="data-label">营收增速</div>
                <div class="data-value">${data.revenue_growth || '-'}%</div>
            </div>
            <div class="data-item">
                <div class="data-label">景气指数</div>
                <div class="data-value">${data.prosperity_index?.toFixed(1) || '-'}</div>
            </div>
            <div class="data-item" style="grid-column: span 2;">
                <div class="data-label">数据源</div>
                <div class="data-value" style="font-size: 1em;">${data.data_source || '-'}</div>
            </div>
        `;

        addLog('数据', `获取${industry}行业数据: PE分位${data.pe_percentile?.toFixed(1)}%, 景气${data.prosperity_index?.toFixed(1)}`);
    } catch (error) {
        console.error('加载行业数据失败:', error);
    }
}

function displayAnalysisResult(result) {
    // 显示结果区域
    document.getElementById('resultsSection').style.display = 'block';

    // 显示共识
    displayConsensus(result.rating_consensus);

    // 显示对比表格
    displayComparisonTable(result.methodologies);

    // 更新对比图表
    updateComparisonChart(result.methodologies);

    // 显示推荐
    displayRecommendations(result.recommendations);

    // 滚动到结果区域
    document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth' });
}

function displayConsensus(consensus) {
    const container = document.getElementById('consensusContent');

    if (!consensus) {
        container.innerHTML = '<div class="placeholder">暂无共识数据</div>';
        return;
    }

    container.innerHTML = `
        <div class="consensus-item">
            <div class="consensus-value">${consensus.average_score || '-'}</div>
            <div>平均评分</div>
        </div>
        <div class="consensus-item">
            <div class="consensus-value">${consensus.score_range || '-'}</div>
            <div>分数区间</div>
        </div>
        <div class="consensus-item">
            <div class="consensus-value">${consensus.consensus_level || '-'}</div>
            <div>共识水平</div>
        </div>
        <div class="consensus-item">
            <div class="consensus-value">${consensus.consensus_view || '-'}</div>
            <div>整体观点</div>
        </div>
    `;
}

function displayComparisonTable(methodologies) {
    const tbody = document.getElementById('comparisonTableBody');

    tbody.innerHTML = methodologies.map(m => `
        <tr>
            <td><strong>${m.name}</strong></td>
            <td>${m.type}</td>
            <td>${m.score}</td>
            <td><span class="rating-badge rating-${m.rating}">${m.rating}</span></td>
            <td>${m.score_breakdown?.理念层适配 || '-'}</td>
            <td>${m.score_breakdown?.策略层得分 || '-'}</td>
            <td>${m.score_breakdown?.执行层信号 || '-'}</td>
            <td>
                <button onclick="showDetail('${m.id}')" style="padding: 4px 12px; cursor: pointer;">详情</button>
            </td>
        </tr>
    `).join('');
}

function displayRecommendations(recommendations) {
    const container = document.getElementById('recommendations');

    if (!recommendations || recommendations.length === 0) {
        container.innerHTML = '<div class="placeholder">暂无推荐</div>';
        return;
    }

    container.innerHTML = recommendations.map(name => `
        <div class="recommendation-card">
            <h4>✓ ${name}</h4>
            <p style="color: #64748b; font-size: 0.9em;">综合评分领先，推荐优先使用</p>
        </div>
    `).join('');
}

// ==================== 对比图表（纯CSS实现）====================
function updateComparisonChart(methodologies) {
    const container = document.getElementById('comparisonChart');

    if (!methodologies || methodologies.length === 0) {
        container.innerHTML = '<p class="placeholder">暂无对比数据</p>';
        return;
    }

    container.innerHTML = `
        <div class="simple-chart">
            ${methodologies.map(m => {
                const width = m.score || 0;
                const color = getScoreColor(width);
                return `
                    <div class="chart-row">
                        <div class="chart-label">${m.name}</div>
                        <div class="chart-bar-container">
                            <div class="chart-bar" style="width: ${width}%; background: ${color};">
                                <span class="chart-value">${width.toFixed(1)}</span>
                            </div>
                        </div>
                        <div class="chart-rating">${m.rating}</div>
                    </div>
                `;
            }).join('')}
        </div>
    `;
}

function getScoreColor(score) {
    if (score >= 75) return '#10b981';  // 绿色
    if (score >= 60) return '#3b82f6';  // 蓝色
    if (score >= 45) return '#f59e0b';  // 黄色
    if (score >= 30) return '#f97316';  // 橙色
    return '#ef4444';                    // 红色
}

// ==================== 详细分析 ====================
async function showDetail(methodologyId) {
    try {
        const response = await fetch(`/api/methodologies/${methodologyId}`);
        const methodology = await response.json();

        if (methodology.error) {
            alert(methodology.error);
            return;
        }

        const detailCard = document.getElementById('detailCard');
        const detailContent = document.getElementById('detailContent');

        detailCard.style.display = 'block';

        detailContent.innerHTML = `
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                <div>
                    <h4>基本信息</h4>
                    <p><strong>名称:</strong> ${methodology.name}</p>
                    <p><strong>类型:</strong> ${methodology.type}</p>
                    <p><strong>投资风格:</strong> ${methodology.investment_style}</p>
                    <p><strong>时间周期:</strong> ${methodology.time_horizon}</p>

                    <h4 style="margin-top: 20px;">质量评估</h4>
                    <p>完整性: ${(methodology.quality.completeness * 100).toFixed(0)}%</p>
                    <p>可操作性: ${(methodology.quality.operability * 100).toFixed(0)}%</p>
                    <p>清晰度: ${(methodology.quality.clarity * 100).toFixed(0)}%</p>
                    <p>证据充分性: ${(methodology.quality.evidence_level * 100).toFixed(0)}%</p>
                </div>

                <div>
                    <h4>理念层</h4>
                    <p>${methodology.layers.philosophy.core_philosophy}</p>
                    <ul>
                        ${methodology.layers.philosophy.core_beliefs.map(b => `<li>${b}</li>`).join('')}
                    </ul>

                    <h4 style="margin-top: 20px;">执行层</h4>
                    <p><strong>买入条件:</strong></p>
                    <ul>
                        ${methodology.layers.execution.entry_conditions.map(c => `<li>${c}</li>`).join('')}
                    </ul>
                    <p><strong>卖出条件:</strong></p>
                    <ul>
                        ${methodology.layers.execution.exit_conditions.map(c => `<li>${c}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;

        detailCard.scrollIntoView({ behavior: 'smooth' });

    } catch (error) {
        console.error('加载详情失败:', error);
    }
}

// ==================== 高亮流程步骤 ====================
function highlightFlowSteps() {
    const steps = document.querySelectorAll('.flow-step');
    steps.forEach((step, index) => {
        setTimeout(() => {
            step.classList.add('active');
            setTimeout(() => step.classList.remove('active'), 1000);
        }, index * 300);
    });
}

// ==================== 快速命令 ====================
async function listMethodologies() {
    addLog('命令', '执行: 查看所有方法论');

    try {
        const response = await fetch('/api/methodologies');
        const data = await response.json();

        let message = `共 ${data.methodologies.length} 个方法论:\n`;
        data.methodologies.forEach(m => {
            message += `  - ${m.name} (${m.type}, 质量:${(m.quality * 100).toFixed(0)}%)\n`;
        });

        alert(message);
        addLog('完成', `找到 ${data.methodologies.length} 个方法论`, 'success');
    } catch (error) {
        addLog('错误', '获取失败', 'error');
    }
}

async function showStats() {
    addLog('命令', '执行: 统计信息');

    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();

        let message = `方法论库统计:\n`;
        message += `  总数: ${stats.total_methodologies}\n`;
        message += `  平均质量: ${(stats.avg_quality * 100).toFixed(0)}%\n`;
        message += `  类型分布:\n`;
        for (let [type, count] of Object.entries(stats.type_distribution)) {
            message += `    ${type}: ${count}\n`;
        }

        alert(message);
        addLog('完成', '统计信息已显示', 'success');
    } catch (error) {
        addLog('错误', '获取统计失败', 'error');
    }
}

async function testMethodologies() {
    addLog('命令', '执行: 测试方法论（此功能需要后端支持）');
    alert('测试功能需要通过命令行运行:\npython3 scripts/test_methodology_correctness.py --all');
}

async function refreshMarketData() {
    addLog('命令', '执行: 刷新市场数据');
    await loadMarketInfo();
    await loadMethodologies();
    addLog('完成', '数据已刷新', 'success');
}

// ==================== 日志 ====================
function addLog(source, message, type = '') {
    const container = document.getElementById('logsContainer');
    const time = new Date().toLocaleTimeString('zh-CN');

    const logEntry = document.createElement('div');
    logEntry.className = 'log-entry';
    logEntry.innerHTML = `
        <span class="log-time">[${time}] ${source}</span>
        <span class="log-message ${type === 'success' ? 'log-success' : type === 'error' ? 'log-error' : ''}">${message}</span>
    `;

    container.appendChild(logEntry);
    container.scrollTop = container.scrollHeight;
}

function toggleLogs() {
    const container = document.getElementById('logsContainer');
    const icon = document.querySelector('.toggle-icon');

    if (container.style.display === 'none') {
        container.style.display = 'block';
        icon.style.transform = 'rotate(0deg)';
    } else {
        container.style.display = 'none';
        icon.style.transform = 'rotate(-90deg)';
    }
}

// ==================== 键盘快捷键 ====================
document.addEventListener('keydown', function(e) {
    // Enter键触发分析
    if (e.key === 'Enter' && document.activeElement.id === 'industryInput') {
        analyzeIndustry();
    }
});
