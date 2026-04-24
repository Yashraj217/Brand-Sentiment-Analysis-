document.addEventListener('DOMContentLoaded', () => {
    fetchData();
    setupSearch();
    setupExport();
});

let globalData = null;
let overallChartInstance = null;
let reputationChartInstance = null;
let trendChartInstance = null;
let posTopicChartInstance = null;
let negTopicChartInstance = null;

async function fetchData() {
    try {
        const response = await fetch('/api/data');
        const data = await response.json();
        
        if (data.error) {
            console.error("API Error:", data.error);
            document.getElementById('loading').innerText = "Error: " + data.error;
            return;
        }
        
        globalData = data;

        document.getElementById('loading').classList.add('hidden');
        document.getElementById('dashboard-content').classList.remove('hidden');

        populateBrandFilter(data.reputation);
        populateDateFilter(data.comments);
        renderLeaderboard(data.leaderboard);
        
        const brandFilter = document.getElementById('brand-filter');
        const dateFilter = document.getElementById('date-filter');

        brandFilter.addEventListener('change', () => renderDashboard(brandFilter.value, dateFilter.value));
        dateFilter.addEventListener('change', () => renderDashboard(brandFilter.value, dateFilter.value));

        renderDashboard('all', 'all');

    } catch (error) {
        console.error('Error fetching data:', error);
        document.getElementById('loading').innerText = "Failed to connect to API. Is the server running?";
    }
}

function populateDateFilter(comments) {
    const filter = document.getElementById('date-filter');
    const dates = [...new Set(comments.map(c => c.date))].sort().reverse();
    dates.forEach(date => {
        const option = document.createElement('option');
        option.value = date;
        option.innerText = date;
        filter.appendChild(option);
    });
}

function setupSearch() {
    const searchInput = document.getElementById('comment-search');
    searchInput.addEventListener('input', (e) => {
        if (!globalData) return;
        const term = e.target.value.toLowerCase();
        const selectedBrand = document.getElementById('brand-filter').value;
        const selectedDate = document.getElementById('date-filter').value;
        
        let filtered = globalData.comments;
        if (selectedBrand !== 'all') filtered = filtered.filter(c => c.brand === selectedBrand);
        if (selectedDate !== 'all') filtered = filtered.filter(c => c.date === selectedDate);
        
        filtered = filtered.filter(c => 
            c.comment.toLowerCase().includes(term) || 
            c.brand.toLowerCase().includes(term)
        );
        
        renderComments(filtered);
    });
}

function setupExport() {
    const exportBtn = document.getElementById('export-json');
    if (exportBtn) {
        exportBtn.addEventListener('click', () => {
            if (!globalData) return;
            const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(globalData, null, 2));
            const downloadAnchorNode = document.createElement('a');
            downloadAnchorNode.setAttribute("href", dataStr);
            downloadAnchorNode.setAttribute("download", "sentiment_report.json");
            document.body.appendChild(downloadAnchorNode);
            downloadAnchorNode.click();
            downloadAnchorNode.remove();
        });
    }
}

function renderLeaderboard(leaderboard) {
    const list = document.getElementById('leaderboard-list');
    if (!list || !leaderboard) return;
    list.innerHTML = '';
    leaderboard.forEach((item, index) => {
        const div = document.createElement('div');
        div.className = 'leader-item';

        const rank = document.createElement('span');
        rank.className = 'leader-rank';
        rank.textContent = `#${index + 1}`;

        const name = document.createElement('span');
        name.className = 'leader-name';
        name.textContent = item.brand;

        const score = document.createElement('span');
        score.className = 'leader-score';
        score.style.color = item.score > 0 ? 'var(--positive)' : 'var(--negative)';
        score.textContent = item.score.toFixed(2);

        div.appendChild(rank);
        div.appendChild(name);
        div.appendChild(score);
        div.addEventListener('click', () => {
            document.getElementById('brand-filter').value = item.brand;
            renderDashboard(item.brand, document.getElementById('date-filter').value);
        });
        list.appendChild(div);
    });
}

function populateBrandFilter(reputationData) {
    const filter = document.getElementById('brand-filter');
    if (!filter) return;
    const brands = Object.keys(reputationData);
    brands.forEach(brand => {
        const option = document.createElement('option');
        option.value = brand;
        option.innerText = brand;
        filter.appendChild(option);
    });
}

function renderDashboard(selectedBrand, selectedDate) {
    if (!globalData) return;

    try {
        let filteredComments = globalData.comments;
        if (selectedBrand !== 'all') filteredComments = filteredComments.filter(c => c.brand === selectedBrand);
        if (selectedDate !== 'all') filteredComments = filteredComments.filter(c => c.date === selectedDate);

        const overall = filteredComments.reduce((acc, c) => {
            acc[c.Sentiment] = (acc[c.Sentiment] || 0) + 1;
            return acc;
        }, { Positive: 0, Negative: 0, Neutral: 0 });

        const reputation = filteredComments.reduce((acc, c) => {
            if (!acc[c.brand]) acc[c.brand] = { Positive: 0, Negative: 0, Neutral: 0 };
            acc[c.brand][c.Sentiment]++;
            return acc;
        }, {});

        const displayData = {
            overall: overall,
            reputation: reputation,
            comments: filteredComments
        };

        updateKPIs(displayData, selectedBrand);
        renderOverallChart(displayData.overall);
        renderReputationChart(displayData.reputation);
        renderTrendChart(globalData.timeline, selectedBrand);
        const posTopics = (selectedBrand !== 'all') ? computeTopics(filteredComments, 'Positive') : globalData.trending.positive;
        const negTopics = (selectedBrand !== 'all') ? computeTopics(filteredComments, 'Negative') : globalData.trending.negative;
        renderTopicBarChart('positiveTopicsChart', posTopics, '#10b981', posTopicChartInstance, (inst) => posTopicChartInstance = inst);
        renderTopicBarChart('negativeTopicsChart', negTopics, '#ef4444', negTopicChartInstance, (inst) => negTopicChartInstance = inst);
        renderExtremes(selectedBrand, selectedDate);
        renderComments(displayData.comments);
    } catch (e) {
        console.error("Dashboard Render Error:", e);
    }
}

function renderExtremes(selectedBrand, selectedDate) {
    const bestEl = document.getElementById('best-comment');
    const worstEl = document.getElementById('worst-comment');
    if (!bestEl || !worstEl) return;

    let filtered = globalData.comments;
    if (selectedBrand !== 'all') filtered = filtered.filter(c => c.brand === selectedBrand);
    if (selectedDate !== 'all') filtered = filtered.filter(c => c.date === selectedDate);

    if (filtered.length === 0) {
        bestEl.innerText = "No data for this selection";
        worstEl.innerText = "No data for this selection";
        return;
    }

    // Use precomputed scores for a single brand, otherwise scan filtered comments
    let bestText, worstText;
    if (selectedBrand !== 'all' && globalData.extremes && globalData.extremes[selectedBrand]) {
        bestText = globalData.extremes[selectedBrand].best.text;
        worstText = globalData.extremes[selectedBrand].worst.text;
    } else {
        let bestScore = -Infinity, worstScore = Infinity;
        filtered.forEach(c => {
            if (c.Score !== undefined) {
                if (c.Score > bestScore) { bestScore = c.Score; bestText = c.comment; }
                if (c.Score < worstScore) { worstScore = c.Score; worstText = c.comment; }
            }
        });
        if (!bestText) bestText = (filtered.find(c => c.Sentiment === 'Positive') || filtered[0])?.comment;
        if (!worstText) worstText = (filtered.find(c => c.Sentiment === 'Negative') || filtered[filtered.length - 1])?.comment;
    }

    bestEl.innerText = bestText ? `"${bestText}"` : "No positive feedback";
    worstEl.innerText = worstText ? `"${worstText}"` : "No negative feedback";

    if (bestText) bestEl.parentElement.onclick = () => jumpToComment(bestText);
    if (worstText) worstEl.parentElement.onclick = () => jumpToComment(worstText);
}

function jumpToComment(text) {
    const comments = document.querySelectorAll('.comment-item');
    for (let c of comments) {
        if (c.querySelector('.comment-text').innerText === `"${text}"` || c.querySelector('.comment-text').innerText === text) {
            c.scrollIntoView({ behavior: 'smooth', block: 'center' });
            c.classList.add('comment-highlight');
            setTimeout(() => c.classList.remove('comment-highlight'), 2000);
            break;
        }
    }
}

function updateKPIs(data, selectedBrand) {
    const total = data.overall.Positive + data.overall.Negative + data.overall.Neutral;
    document.getElementById('total-tweets').innerText = total.toLocaleString();

    if (selectedBrand !== 'all') {
        document.getElementById('top-brand').innerText = selectedBrand;
    } else {
        let topBrand = '-';
        let maxPosRatio = 0;
        for (const [brand, stats] of Object.entries(data.reputation)) {
            const bTotal = stats.Positive + stats.Negative + stats.Neutral;
            const posRatio = bTotal > 0 ? stats.Positive / bTotal : 0;
            if (posRatio > maxPosRatio) {
                maxPosRatio = posRatio;
                topBrand = brand;
            }
        }
        document.getElementById('top-brand').innerText = topBrand;
    }

    let score = 0;
    if (total > 0) {
        score = (data.overall.Positive - data.overall.Negative) / total;
    }
    
    const scoreEl = document.getElementById('brand-score');
    if (scoreEl) {
        scoreEl.innerText = score.toFixed(2);
        scoreEl.style.color = score > 0 ? 'var(--positive)' : score < 0 ? 'var(--negative)' : 'var(--neutral)';
    }
}

function renderOverallChart(overallData) {
    const canvas = document.getElementById('overallChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (overallChartInstance) overallChartInstance.destroy();

    overallChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Positive', 'Negative', 'Neutral'],
            datasets: [{
                data: [overallData.Positive, overallData.Negative, overallData.Neutral],
                backgroundColor: ['#10b981', '#ef4444', '#64748b'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: 'bottom', labels: { color: '#f8fafc' } } },
            cutout: '70%'
        }
    });
}

function renderReputationChart(reputationData) {
    const canvas = document.getElementById('reputationChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (reputationChartInstance) reputationChartInstance.destroy();

    const brands = Object.keys(reputationData);
    const positive = brands.map(b => reputationData[b].Positive || 0);
    const negative = brands.map(b => reputationData[b].Negative || 0);
    const neutral = brands.map(b => reputationData[b].Neutral || 0);

    reputationChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: brands,
            datasets: [
                { label: 'Positive', data: positive, backgroundColor: '#10b981' },
                { label: 'Negative', data: negative, backgroundColor: '#ef4444' },
                { label: 'Neutral', data: neutral, backgroundColor: '#64748b' }
            ]
        },
        options: {
            responsive: true,
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.1)' }, ticks: { color: '#94a3b8' } },
                y: { grid: { color: 'rgba(255,255,255,0.1)' }, ticks: { color: '#94a3b8' } }
            },
            plugins: { legend: { labels: { color: '#f8fafc' } } }
        }
    });
}

function renderTrendChart(timelineData, selectedBrand) {
    const canvas = document.getElementById('trendChart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (trendChartInstance) trendChartInstance.destroy();

    let data = timelineData;
    if (selectedBrand !== 'all') {
        const brandComments = globalData.comments.filter(c => c.brand === selectedBrand);
        data = brandComments.reduce((acc, c) => {
            const date = c.date;
            if (!acc[date]) acc[date] = { Positive: 0, Negative: 0, Neutral: 0 };
            acc[date][c.Sentiment] = (acc[date][c.Sentiment] || 0) + 1;
            return acc;
        }, {});
    }

    const labels = Object.keys(data).sort();
    const positive = labels.map(date => data[date].Positive || 0);
    const negative = labels.map(date => data[date].Negative || 0);

    trendChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                { label: 'Positive', data: positive, borderColor: '#10b981', backgroundColor: 'rgba(16, 185, 129, 0.1)', fill: true, tension: 0.4 },
                { label: 'Negative', data: negative, borderColor: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', fill: true, tension: 0.4 }
            ]
        },
        options: {
            responsive: true,
            plugins: { legend: { labels: { color: '#f8fafc' } } },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' }, beginAtZero: true }
            }
        }
    });
}

function computeTopics(comments, sentimentFilter) {
    const stopwords = new Set(['the', 'is', 'in', 'and', 'to', 'a', 'my', 'of', 'for', 'it', 'on', 'with', 'so', 'are', 'was', 'very', 'but', 'this', 'have', 'been', 'you', 'tco', 'https', 'http', 'that', 'not', 'your', 'from', 'just', 'new', 'after', 'ive', 'im', 'its']);
    const filtered = comments.filter(c => c.Sentiment === sentimentFilter);
    const counts = {};
    filtered.forEach(c => {
        c.comment.toLowerCase().replace(/[^\w\s]/g, '').split(/\s+/).forEach(w => {
            if (!stopwords.has(w) && w.length > 3) counts[w] = (counts[w] || 0) + 1;
        });
    });
    return Object.fromEntries(Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 10));
}

function renderTopicBarChart(canvasId, topicsObject, color, instance, setInstance) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (instance) instance.destroy();

    const labels = Object.keys(topicsObject);
    const counts = Object.values(topicsObject);

    const newInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{ data: counts, backgroundColor: color, borderRadius: 4 }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: '#94a3b8' } },
                y: { grid: { display: false }, ticks: { color: '#f8fafc' } }
            }
        }
    });
    setInstance(newInstance);
}

function renderComments(commentsList) {
    const feed = document.getElementById('comments-feed');
    if (!feed) return;
    feed.innerHTML = '';
    if (!commentsList || commentsList.length === 0) {
        feed.innerHTML = '<p style="color: var(--text-secondary);">No comments found.</p>';
        return;
    }
    commentsList.forEach(c => {
        const div = document.createElement('div');
        div.className = 'comment-item';
        const sentimentClass = c.Sentiment ? c.Sentiment.toLowerCase() : 'neutral';

        const header = document.createElement('div');
        header.className = 'comment-header';

        const metaDiv = document.createElement('div');
        const brandSpan = document.createElement('span');
        brandSpan.className = 'comment-brand';
        brandSpan.textContent = c.brand;
        const dateSpan = document.createElement('span');
        dateSpan.className = 'comment-date';
        dateSpan.textContent = c.date;
        metaDiv.appendChild(brandSpan);
        metaDiv.appendChild(dateSpan);

        const badge = document.createElement('span');
        badge.className = `badge ${sentimentClass}`;
        badge.textContent = c.Sentiment;

        header.appendChild(metaDiv);
        header.appendChild(badge);

        const text = document.createElement('div');
        text.className = 'comment-text';
        text.textContent = c.comment;

        div.appendChild(header);
        div.appendChild(text);
        feed.appendChild(div);
    });
}
