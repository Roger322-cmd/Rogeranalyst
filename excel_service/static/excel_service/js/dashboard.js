document.addEventListener("DOMContentLoaded", function () {
    const datasetId = window.DATASET_ID;
    console.log('Dashboard loaded, datasetId:', datasetId);
    if (!datasetId) {
        console.error('DATASET_ID is missing - calculator will not work');
        const calcResultEl = document.getElementById("calc-result");
        if (calcResultEl) {
            calcResultEl.innerHTML = '<div class="alert alert-danger">Error: Dataset ID not found. Please refresh the page.</div>';
        }
    }

    function fetchRows(top = null) {
        let url = `/api/excel/datasets/${datasetId}/all-rows/`;
        if (top) url += `?top=${top}`;
        return fetch(url, {
            credentials: 'same-origin',
            headers: { 'Accept': 'application/json' }
        })
            .then(res => {
                const ct = res.headers.get('content-type') || '';
                if (!ct.includes('application/json')) {
                    return res.text().then(t => ({ _non_json: true, text: t, status: res.status }));
                }
                return res.json();
            })
            .then(data => data && data._non_json ? { rows: [] } : data)

            .then(data => data.rows || [])
            .catch(err => {
                console.error("Fetch error:", err);
                return [];
            });
    }

    // -------------------------------
    // FRIENDLY CALCULATOR
    // -------------------------------
    const calcTextEl = document.getElementById("calc-text");
    const calcActionEl = document.getElementById("calc-action");
    const calcColumnEl = document.getElementById("calc-column");
    const calcValueColumnEl = document.getElementById("calc-value-column");
    const calcDateColumnEl = document.getElementById("calc-date-column");
    const calcYColumnEl = document.getElementById("calc-y-column");
    const calcFilterColumnEl = document.getElementById("calc-filter-column");
    const calcFilterValueEl = document.getElementById("calc-filter-value");
    const calcRunBtn = document.getElementById("calc-run");
    const calcResultEl = document.getElementById("calc-result");

    function escapeHtml(str) {
        return String(str)
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }

    function renderCalcResult(payload) {
        if (!calcResultEl) return;
        const err = payload && payload.error;
        if (err) {
            calcResultEl.innerHTML = `<div class="alert alert-danger">${escapeHtml(err)}</div>`;
            return;
        }

        const resultText = payload && payload.result_text ? payload.result_text : "";
        const tableHtml = payload && payload.table_html ? payload.table_html : "";
        const chartType = payload && payload.chart_type;
        const chartData = payload && payload.chart_data;

        let chartCanvas = "";
        if (chartType && chartData) {
            const canvasId = "calc-chart-" + Date.now();
            chartCanvas = `<canvas id="${canvasId}" height="150"></canvas>`;
            setTimeout(() => renderChart(canvasId, chartType, chartData), 10);
        }

        calcResultEl.innerHTML = `
            <div class="alert alert-info mb-2">${escapeHtml(resultText)}</div>
            ${tableHtml ? tableHtml : ""}
            ${chartCanvas}
        `;
    }

    function applyChartSizeToCanvas(canvasEl) {
        if (!canvasEl) return;
        const widthEl = document.getElementById('chart-width');
        const heightEl = document.getElementById('chart-height');
        if (!widthEl || !heightEl) return;

        const w = Number(widthEl.value);
        const h = Number(heightEl.value);
        if (!Number.isFinite(w) || !Number.isFinite(h) || w <= 0 || h <= 0) return;

        // Update CSS size
        canvasEl.style.width = w + 'px';
        canvasEl.style.height = h + 'px';

        // Update internal bitmap size (Chart.js uses this)
        canvasEl.width = Math.floor(w);
        canvasEl.height = Math.floor(h);
    }


    function getChartResizeScope() {
        const scopeEl = document.getElementById('chart-resize-scope');
        return scopeEl ? scopeEl.value : 'all';
    }

    function getChartCanvases() {
        const ids = [
            'barChart',
            'barChartClustered',
            'textChart',
            'timeseriesChart',
            'multiNumericChart',
            'scatterChart',
            'pieChart'
        ];
        return ids.map(id => document.getElementById(id)).filter(Boolean);
    }

    // Apply chart size immediately + on button click
    function applyChartSizeToAllCharts() {
        // Scope currently applies to every known chart on the page
        // (we still keep the selector for future improvement).
        const widthEl = document.getElementById('chart-width');
        const heightEl = document.getElementById('chart-height');
        if (!widthEl || !heightEl) return;

        const canvases = getChartCanvases();
        canvases.forEach(c => applyChartSizeToCanvas(c));

        // Re-render charts after canvas bitmap size changes.
        // Important: only call update handlers if their dependent DOM variables are initialized.
        try {
            // updatePie depends on pieSliceSelect (declared later in the file), so avoid calling it here.
            if (typeof updateBar === 'function') updateBar();
            if (typeof updateTimeSeries === 'function') updateTimeSeries();
            if (typeof updateScatter === 'function') updateScatter();
            if (typeof updateText === 'function') updateText();
            if (typeof updateMulti === 'function') updateMulti();
        } catch (e) {}


    }



    const chartApplyBtn = document.getElementById('chart-apply-size');
    if (chartApplyBtn) {
        chartApplyBtn.addEventListener('click', (e) => {
            e.preventDefault();
            applyChartSizeToAllCharts();
            // Re-render (Chart.js sometimes needs an explicit rebuild)
            if (typeof updatePie === 'function' && pieSliceSelect && pieSliceSelect.value) updatePie();
            if (typeof updateBar === 'function') updateBar();
            if (typeof updateTimeSeries === 'function') updateTimeSeries();
            if (typeof updateScatter === 'function') updateScatter();
            if (typeof updateText === 'function') updateText();
            if (typeof updateMulti === 'function') updateMulti();
        });
    }

    // Initial apply
    applyChartSizeToAllCharts();

    // Ensure pie renders (it was previously “missing” due to timing/handlers order)
    try {
        if (typeof updatePie === 'function' && pieSliceSelect && pieSliceSelect.value) updatePie();
    } catch (e) {}





    function chartOptionsWithFixedSize(extra) {
        return {
            responsive: false,
            maintainAspectRatio: false,
            animation: false,
            // Chart.js reads these values from the canvas, so after we set width/height
            // it will re-render at the user-selected size.
            ...extra
        };
    }



    function renderChart(canvasId, type, data) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return;

        applyChartSizeToCanvas(ctx);

        if (type === "bar") {
            new Chart(ctx.getContext("2d"), {
                type: "bar",
                data: {
                    labels: data.labels,
                    datasets: [{ label: "Count", data: data.values, backgroundColor: "rgba(75, 192, 192, 0.6)" }]
                },
                options: chartOptionsWithFixedSize({ plugins: { legend: { display: false } } })
            });
        } else if (type === "pie") {
            new Chart(ctx.getContext("2d"), {
                type: "pie",
                data: {
                    labels: data.labels,
                    datasets: [{ data: data.values, backgroundColor: generateColors(data.labels.length) }]
                },
                options: chartOptionsWithFixedSize({})
            });
        } else if (type === "line") {
            new Chart(ctx.getContext("2d"), {
                type: "line",
                data: {
                    labels: data.labels,
                    datasets: [{ label: "Value", data: data.values, borderColor: "rgba(255, 99, 132, 1)", fill: false }]
                },
                options: chartOptionsWithFixedSize({ scales: { y: { beginAtZero: false } } })
            });
        } else if (type === "scatter") {
            new Chart(ctx.getContext("2d"), {
                type: "scatter",
                data: {
                    datasets: [{ label: "Scatter", data: data.x.map((x, i) => ({ x, y: data.y[i] })), backgroundColor: "rgba(54, 162, 235, 0.7)" }]
                },
                options: chartOptionsWithFixedSize({ scales: { x: { type: "linear" }, y: { type: "linear" } } })
            });
        }
    }


    function generateColors(n) {
        const colors = [];
        for (let i = 0; i < n; i++) {
            colors.push(`rgba(${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, 0.6)`);
        }
        return colors;
    }

    async function runCalculator() {
        console.log('runCalculator called, text:', calcTextEl ? calcTextEl.value : '', 'action:', calcActionEl ? calcActionEl.value : '');
        const text = calcTextEl ? calcTextEl.value : "";
        const action = calcActionEl ? calcActionEl.value : "";
        const column = calcColumnEl ? calcColumnEl.value : "";
        const valueColumn = calcValueColumnEl ? calcValueColumnEl.value : "";
        const dateColumn = calcDateColumnEl ? calcDateColumnEl.value : "";
        const yColumn = calcYColumnEl ? calcYColumnEl.value : "";
        const filterColumn = calcFilterColumnEl ? calcFilterColumnEl.value : "";
        const filterValue = calcFilterValueEl ? calcFilterValueEl.value : "";

        if (!datasetId) {
            renderCalcResult({ error: "Dataset ID missing on this page. Reload the dashboard after upload." });
            return;
        }

        if (!text.trim() && !action) {
            renderCalcResult({ error: "Type a request or choose a quick action." });
            return;
        }

        // Immediate feedback while the request runs
        renderCalcResult({ result_text: "Calculating..." });

        try {
            const res = await fetch(`/api/excel/datasets/${datasetId}/query/`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": window.CSRF_TOKEN || ""
                },
                body: JSON.stringify({
                    text,
                    action,
                    column,
                    value_column: valueColumn,
                    date_column: dateColumn,
                    y_column: yColumn,
                    filter_column: filterColumn,
                    filter_value: filterValue
                })
            });

            // Try JSON first, but always show something if the server errors.
            let data = null;
            const contentType = res.headers.get("content-type") || "";
            if (contentType.includes("application/json")) {
                data = await res.json();
            } else {
                const raw = await res.text();
                data = { error: `HTTP ${res.status}: ${raw}` };
            }

            if (!res.ok) {
                renderCalcResult(data);
                return;
            }

            renderCalcResult(data);
        } catch (err) {
            console.error("Calculator error:", err);
            renderCalcResult({ error: "Request failed: " + (err && err.message ? err.message : String(err)) });
        }
    }


    // -------------------------------
    // CALCULATOR AUTOSUGGEST (Google-like)
    // -------------------------------
    const calcSuggestionBoxId = 'calc-suggestions';

    function ensureSuggestionBox() {
        if (!calcTextEl) return null;
        let box = document.getElementById(calcSuggestionBoxId);
        if (box) return box;

        box = document.createElement('div');
        box.id = calcSuggestionBoxId;
        box.className = 'list-group position-absolute shadow-sm';
        box.style.zIndex = '2000';
        box.style.width = '100%';
        box.style.left = '0';
        box.style.top = '100%';
        box.style.display = 'none';

        // Wrap positioning
        calcTextEl.parentElement.style.position = 'relative';
        calcTextEl.parentElement.appendChild(box);
        return box;
    }

    async function getCalcSuggestions(q) {
        const queryRaw = (q || '').trim();
        const query = queryRaw.toLowerCase();

        // Dataset-aware suggestions
        // We rely on schema rendered as part of the page (see dashboard.html).
        const schema = window.SCHEMA || null;
        const columns = schema && schema.columns ? schema.columns : null;
        // If the server sent a schema under another key, try it.
        const columns2 = (!columns && schema && schema.schema && schema.schema.columns) ? schema.schema.columns : null;
        const finalColumns = columns || columns2;

        const colsSource = finalColumns || [];
        const numericCols = colsSource.filter(c => c.type === 'numeric').map(c => c.name);
        const textCols = colsSource.filter(c => c.type === 'text' || c.type === 'categorical').map(c => c.name);
        const dateCols = colsSource.filter(c => c.type === 'date').map(c => c.name);

        // If finalColumns missing, fall back behavior.
        // (placeholders are only used when we truly don't have schema)


        // If we don't have schema yet, do NOT show placeholders.
        // Instead, show only generic intents that contain no fake tokens.
        if (!columns) {
            const base = ['Count rows', 'Calculate median', 'Calculate sum', 'Find the minimum value', 'Find the maximum value', 'Sort by date'];
            return base.slice(0, 7);
        }


        // If user starts typing, we try to suggest concrete column-specific statements.
        const suggestions = new Set();

        // Base intents
        const intents = [];
        if (!query) {
            intents.push('count_rows', 'median', 'sum', 'min', 'max', 'sort_date');
        } else {
            if (query.includes('count')) intents.push('count_rows');
            if (query.includes('median') || query.includes('med')) intents.push('median');
            if (query.includes('average') || query.includes('avg')) intents.push('average');
            if (query.includes('sum')) intents.push('sum');
            if (query.includes('minimum') || query.includes('min') || query.includes('smallest')) intents.push('min');
            if (query.includes('maximum') || query.includes('max') || query.includes('largest')) intents.push('max');
            if (query.includes('sort') || query.includes('date') || query.includes('time')) intents.push('sort_date');
            if (query.includes('countif')) intents.push('countif');
            if (query.includes('sumif')) intents.push('sumif');
            if (query.includes('averageif')) intents.push('averageif');
            if (query.includes('medianif')) intents.push('medianif');
        }

        // Helper: match column names inside query
        function queryMentionsColumn(colName) {
            return query.includes(colName.toLowerCase());
        }

        const addIfMatches = (text) => {
            if (!query || text.toLowerCase().includes(query)) suggestions.add(text);
        };

        // Count
        if (intents.includes('count_rows')) {
            addIfMatches('Count rows');
            for (const c of textCols.slice(0, 8)) {
                addIfMatches(`Count rows where ${c} = <value>`);
            }
        }

        // Numeric aggregates
        const numericPick = numericCols.slice(0, 12);
        for (const c of numericPick) {
            if (intents.includes('median')) addIfMatches(`Calculate median for ${c}`);
            if (intents.includes('average')) addIfMatches(`Calculate average of ${c}`);
            if (intents.includes('sum')) addIfMatches(`Calculate sum of ${c}`);
            if (intents.includes('min')) addIfMatches(`Find the minimum value of ${c}`);
            if (intents.includes('max')) addIfMatches(`Find the maximum value of ${c}`);
        }

        // IF functions (template suggestions)
        if (intents.includes('countif')) addIfMatches('COUNTIF(range, criteria)');
        if (intents.includes('sumif')) addIfMatches('SUMIF(range, criteria, sum_range)');
        if (intents.includes('averageif')) addIfMatches('AVERAGEIF(range, criteria, average_range)');
        if (intents.includes('medianif')) addIfMatches('MEDIANIF(range, criteria, median_range)');

        // Sorting
        if (intents.includes('sort_date')) {
            for (const d of dateCols.slice(0, 8)) {
                addIfMatches(`Sort by date (${d})`);
            }
            addIfMatches('Sort by date');
        }

        // If query doesn't match much, still show a few generic intents.
        if (suggestions.size === 0) {
            ['Count rows', 'Calculate median for <numeric column>', 'Calculate sum of <numeric column>', 'Sort by date']
                .forEach(x => suggestions.add(x));
        }

        return Array.from(suggestions).slice(0, 8);
    }


    function renderSuggestions(list) {
        const box = ensureSuggestionBox();
        if (!box) return;
        box.innerHTML = '';

        if (!list || !list.length) {
            box.style.display = 'none';
            return;
        }

        // Debug: verify schema usage during development
        try {
            if (window.SCHEMA && window.SCHEMA.columns) {
                // no-op
            }
        } catch (e) {}


        for (const item of list) {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'list-group-item list-group-item-action';
            btn.style.textAlign = 'left';
            btn.textContent = item;
            btn.addEventListener('mousedown', (e) => {
                // mousedown to prevent input blur
                e.preventDefault();
                calcTextEl.value = item;
                box.style.display = 'none';
            });
            box.appendChild(btn);
        }
        box.style.display = 'block';
    }

    let activeSuggestionIndex = -1;

    function setActiveSuggestion(index) {
        const box = document.getElementById(calcSuggestionBoxId);
        if (!box) return;
        const items = Array.from(box.querySelectorAll('button.list-group-item'));
        items.forEach((el, i) => {
            if (i === index) el.classList.add('active');
            else el.classList.remove('active');
        });
        activeSuggestionIndex = index;
    }

    if (calcTextEl) {
        calcTextEl.addEventListener('input', async () => {
            activeSuggestionIndex = -1;
            const list = await getCalcSuggestions(calcTextEl.value);
            renderSuggestions(list);
        });


        calcTextEl.addEventListener('keydown', (e) => {
            const box = document.getElementById(calcSuggestionBoxId);
            if (!box || box.style.display === 'none') {
                if (e.key === 'ArrowDown') {
                    renderSuggestions(getCalcSuggestions(calcTextEl.value));
                    e.preventDefault();
                }
                return;
            }

            const items = Array.from(box.querySelectorAll('button.list-group-item'));
            if (!items.length) return;

            if (e.key === 'ArrowDown') {
                e.preventDefault();
                const next = Math.min(items.length - 1, activeSuggestionIndex + 1);
                setActiveSuggestion(next);
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                const prev = Math.max(0, activeSuggestionIndex - 1);
                setActiveSuggestion(prev);
            } else if (e.key === 'Enter' && activeSuggestionIndex >= 0) {
                e.preventDefault();
                calcTextEl.value = items[activeSuggestionIndex].textContent;
                box.style.display = 'none';
            } else if (e.key === 'Escape') {
                box.style.display = 'none';
            }
        });

        document.addEventListener('click', (e) => {
            const box = document.getElementById(calcSuggestionBoxId);
            if (!box) return;
            if (!calcTextEl.contains(e.target) && !box.contains(e.target)) {
                box.style.display = 'none';
            }
        });
    }

    if (calcRunBtn) {
        calcRunBtn.addEventListener("click", function(e) {
            console.log('Calculate button clicked');
            e.preventDefault();
            runCalculator();
        });
    } else {
        console.error('calcRunBtn not found in DOM');
    }


    if (calcActionEl) {
        calcActionEl.addEventListener("change", function () {
            const action = calcActionEl.value;
            if (!action) return;
            const actionToText = {
                average: "Calculate average",
                median: "Calculate median",
                sum: "Calculate sum",
                min: "Find the minimum value",
                max: "Find the maximum value",
                count_rows: "Count rows",
                // IF functions
                countif: "COUNTIF(range, criteria)",
                sumif: "SUMIF(range, criteria, sum_range)",
                averageif: "AVERAGEIF(range, criteria, average_range)",
                medianif: "MEDIANIF(range, criteria, median_range)",
                sort_by_date: "Sort by date"
            };
            if (calcTextEl && !calcTextEl.value.trim()) {
                calcTextEl.value = actionToText[action] || "";
            }
        });
    }

    // -------------------------------
    // WORKBOOK-LIKE IF BUILDER
    // -------------------------------
    const wbFunctionEl = document.getElementById('wb-function');
    const wbRangeColumnEl = document.getElementById('wb-range-column');
    const wbCriteriaColumnEl = document.getElementById('wb-criteria-column');
    const wbOperatorEl = document.getElementById('wb-operator');
    const wbCriteriaValueEl = document.getElementById('wb-criteria-value');
    const wbSumRangeColumnEl = document.getElementById('wb-sum-range-column');
    const wbRowSubsetTypeEl = document.getElementById('wb-row-subset-type');
    const wbRowSubsetNEl = document.getElementById('wb-row-subset-n');
    const wbComputeBtn = document.getElementById('wb-compute');
    const wbResultEl = document.getElementById('wb-result');

    function setOptions(selectEl, values) {
        if (!selectEl) return;
        selectEl.innerHTML = '';
        const frag = document.createDocumentFragment();
        for (const v of values) {
            const opt = document.createElement('option');
            opt.value = v;
            opt.textContent = v;
            frag.appendChild(opt);
        }
        selectEl.appendChild(frag);
    }

    async function fetchDistinctValues(column) {
        if (!column) return [];
        const url = `/api/excel/datasets/${datasetId}/distinct-values/?column=${encodeURIComponent(column)}`;
        const res = await fetch(url, { headers: { 'Accept': 'application/json' } });
        if (!res.ok) {
            const raw = await res.text();
            throw new Error(`Failed to fetch distinct values: HTTP ${res.status} ${raw}`);
        }
        const data = await res.json();
        return data.values || [];
    }

    async function refreshCriteriaValues() {
        const criteriaCol = wbCriteriaColumnEl ? wbCriteriaColumnEl.value : '';
        if (!wbCriteriaValueEl || !wbCriteriaColumnEl) return;
        if (!criteriaCol) {
            setOptions(wbCriteriaValueEl, []);
            return;
        }
        // load all distinct values
        const values = await fetchDistinctValues(criteriaCol);
        setOptions(wbCriteriaValueEl, values);
    }

    async function computeWorkbookIF() {
        if (!wbResultEl) return;
        wbResultEl.innerHTML = '<div class="alert alert-info">Calculating...</div>';

        const functionName = wbFunctionEl ? wbFunctionEl.value : '';
        const rangeColumn = wbRangeColumnEl ? wbRangeColumnEl.value : '';
        const criteriaColumn = wbCriteriaColumnEl ? wbCriteriaColumnEl.value : '';
        const operator = wbOperatorEl ? wbOperatorEl.value : '=';
        const criteriaValue = wbCriteriaValueEl ? wbCriteriaValueEl.value : '';
        const sumRangeColumn = wbSumRangeColumnEl ? wbSumRangeColumnEl.value : '';

        const rowSubsetType = wbRowSubsetTypeEl ? wbRowSubsetTypeEl.value : 'all';
        const nVal = wbRowSubsetNEl ? wbRowSubsetNEl.value : '';

        if (!functionName) {
            wbResultEl.innerHTML = '<div class="alert alert-danger">Select a function.</div>';
            return;
        }
        if (!criteriaColumn) {
            wbResultEl.innerHTML = '<div class="alert alert-danger">Select a criteria column.</div>';
            return;
        }
        if (criteriaValue === undefined || criteriaValue === null || String(criteriaValue).trim() === '') {
            wbResultEl.innerHTML = '<div class="alert alert-danger">Select a criteria value.</div>';
            return;
        }

        const payload = {
            function: functionName,
            range_column: rangeColumn,
            criteria_column: criteriaColumn,
            operator: operator,
            criteria_value: criteriaValue,
            sum_range_column: sumRangeColumn,
            row_subset: {
                type: rowSubsetType,
                n: rowSubsetType === 'top' ? nVal : null
            }
        };

        try {
            const res = await fetch(`/api/excel/datasets/${datasetId}/if-aggregate/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': window.CSRF_TOKEN || ''
                },
                body: JSON.stringify(payload)
            });

            const contentType = res.headers.get('content-type') || '';
            let data;
            if (contentType.includes('application/json')) {
                data = await res.json();
            } else {
                data = { error: await res.text() };
            }

            if (!res.ok || data.error) {
                wbResultEl.innerHTML = `<div class="alert alert-danger">${escapeHtml(data.error || 'Request failed')}</div>`;
                return;
            }

            const text = data.result_text || JSON.stringify(data);
            wbResultEl.innerHTML = `<div class="alert alert-success">${escapeHtml(text)}</div>`;
        } catch (e) {
            wbResultEl.innerHTML = `<div class="alert alert-danger">${escapeHtml(e.message || String(e))}</div>`;
        }
    }

    if (wbCriteriaColumnEl) {
        wbCriteriaColumnEl.addEventListener('change', async () => {
            try {
                await refreshCriteriaValues();
            } catch (e) {
                if (wbResultEl) wbResultEl.innerHTML = `<div class="alert alert-danger">${escapeHtml(e.message || String(e))}</div>`;
            }
        });
    }

    if (wbComputeBtn) {
        wbComputeBtn.addEventListener('click', function (e) {
            e.preventDefault();
            computeWorkbookIF();
        });
    }

    // initial load of criteria values
    if (wbCriteriaColumnEl && wbCriteriaColumnEl.value) {
        refreshCriteriaValues().catch(() => {});
    }


    // -------------------------------
    // BAR CHART (AXIS SELECT) - clustered + original single chart
    // -------------------------------

    // Old behavior used numeric-column-select as a value axis only.
    // New behavior lets the user pick X and Y columns for an easier-to-understand chart.

    const barXAxisSelect = document.getElementById("bar-x-axis");
    const barYAxisSelect = document.getElementById("bar-y-axis");
    const barTopNEl = document.getElementById("bar-top-n");
    const barStackModeEl = document.getElementById("bar-stack-mode");
    const barStackYColsEl = document.getElementById("bar-stack-y-columns");
    const barChartCtx = document.getElementById("barChart");
    const barChartClusteredCtx = document.getElementById("barChartClustered");

    let barChart = null;
    let barChartClustered = null;

    // IMPORTANT: bundled Chart.js code below expects these canvas elements.

    // -------------------------------
    // Helpers
    // -------------------------------
    function parseMaybeNumber(v) {
        if (v === null || v === undefined) return null;
        if (typeof v === 'number') return v;
        if (typeof v === 'string') {
            const cleaned = v.replace(/,/g, '').trim();
            const num = Number(cleaned);
            return isNaN(num) ? null : num;
        }
        return null;
    }

    function destroyIfExists(chart) {
        if (chart) {
            try { chart.destroy(); } catch (e) {}
        }
    }

    function buildBarChartDataset(byCat, topCats, cols, stackMode) {
        const stack = stackMode === 'stack';
        const datasets = cols.map((c) => {
            const baseColor = `rgba(${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, 0.65)`;
            const data = topCats.map(cat => {
                const rec = byCat.get(cat);
                const arr = rec.y[c] || [];
                const nums = arr.filter(v => v !== null);
                if (nums.length) return nums.reduce((a,b)=>a+b,0);
                return rec.rowCount;
            });
            return {
                label: c,
                data,
                backgroundColor: baseColor,
                borderWidth: 0,
                stack: stack ? 'stack1' : undefined
            };
        });
        return datasets;
    }

    function createBarChartClustered(rows, xCol, yCols, topN, stackMode) { 

        // Clustered (grouped) bar chart: side-by-side bars per category.
        // In Chart.js, that means: DO NOT stack datasets.
        if (!xCol || !yCols || (Array.isArray(yCols) ? yCols.length === 0 : !yCols)) return;

        const cols = Array.isArray(yCols) ? yCols : [yCols];

        // Force non-stacked grouped behavior.
        const stack = false;

        // Aggregate values per category
        const byCat = new Map();
        for (const r of rows) {
            const xVal = r[xCol] === null || r[xCol] === undefined ? '' : String(r[xCol]);
            if (!byCat.has(xVal)) {
                byCat.set(xVal, {
                    rowCount: 0,
                    y: Object.fromEntries(cols.map(c => [c, []]))
                });
            }
            const rec = byCat.get(xVal);
            rec.rowCount += 1;
            for (const c of cols) {
                rec.y[c].push(parseMaybeNumber(r[c]));
            }
        }

        // Rank categories by total of first Y column (same as your original logic)
        const ranking = [];
        for (const [cat, rec] of byCat.entries()) {
            const arr0 = rec.y[cols[0]] || [];
            const nums0 = arr0.filter(v => v !== null);
            const total0 = nums0.length ? nums0.reduce((a, b) => a + b, 0) : rec.rowCount;
            ranking.push({ cat, total: total0 });
        }
        ranking.sort((a, b) => b.total - a.total);

        const safeTopN = (topN && String(topN).trim() && !isNaN(Number(topN))) ? Math.max(1, Number(topN)) : 20;
        const topCats = ranking.slice(0, safeTopN).map(x => x.cat);

        if (barChartClustered) {
            destroyIfExists(barChartClustered);
        }

        // Build datasets WITHOUT stack property => grouped bars
        const datasets = cols.map((c) => {
            const baseColor = `rgba(${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, 0.65)`;

            const data = topCats.map(cat => {
                const rec = byCat.get(cat);
                const arr = rec?.y?.[c] || [];
                const nums = arr.filter(v => v !== null);
                if (nums.length) return nums.reduce((a, b) => a + b, 0);
                return rec.rowCount;
            });

            return {
                label: c,
                data,
                backgroundColor: baseColor,
                borderWidth: 0,
                stack: undefined
            };
        });

        barChartClustered = new Chart(barChartClusteredCtx.getContext('2d'), {
            type: 'bar',
            data: {
                labels: topCats,
                datasets
            },
            options: {
                responsive: true,
                plugins: {
                    title: {
                        display: true,
                        text: 'Clustered (Grouped) Bar Chart'
                    },
                    legend: {
                        display: true
                    }
                },
                scales: {
                    x: {
                        stacked: false,
                        ticks: { maxRotation: 60, minRotation: 0 }
                    },
                    y: {
                        stacked: false
                    }
                }
            }
        });
    }


    function createBarChart(rows, xCol, yCols, topN, stackMode) {


        if (!xCol || !yCols || yCols.length === 0) return;

        const cols = Array.isArray(yCols) ? yCols : [yCols];
        const stack = stackMode === 'stack';

        // Accumulate per-category numeric sums for each Y column.
        // Also track row-count fallback.
        const byCat = new Map();

        for (const r of rows) {
            const xVal = r[xCol] === null || r[xCol] === undefined ? '' : String(r[xCol]);
            if (!byCat.has(xVal)) {
                byCat.set(xVal, {
                    rowCount: 0,
                    y: Object.fromEntries(cols.map(c => [c, []]))
                });
            }
            const rec = byCat.get(xVal);
            rec.rowCount += 1;
            for (const c of cols) {
                rec.y[c].push(parseMaybeNumber(r[c]));
            }
        }

        // Compute totals for ranking: sum of first Y column numeric values.
        const ranking = [];
        for (const [cat, rec] of byCat.entries()) {
            const arr0 = rec.y[cols[0]] || [];
            const nums0 = arr0.filter(v => v !== null);
            const total0 = nums0.length ? nums0.reduce((a,b)=>a+b,0) : rec.rowCount;
            ranking.push({ cat, total: total0 });
        }

        ranking.sort((a,b) => b.total - a.total);

        const safeTopN = (topN && String(topN).trim() && !isNaN(Number(topN))) ? Math.max(1, Number(topN)) : 20;
        const topCats = ranking.slice(0, safeTopN).map(x => x.cat);

        destroyIfExists(barChart);

        const datasets = cols.map((c, idx) => {
            const baseColor = `rgba(${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, 0.65)`;
            const data = topCats.map(cat => {
                const rec = byCat.get(cat);
                const arr = rec.y[c] || [];
                const nums = arr.filter(v => v !== null);
                if (nums.length) return nums.reduce((a,b)=>a+b,0);
                // fallback if no numeric values
                return rec.rowCount;
            });
            return {
                label: c,
                data,
                backgroundColor: baseColor,
                borderWidth: 0,
                stack: stack ? 'stack1' : undefined
            };
        });

        barChart = new Chart(barChartCtx.getContext('2d'), {
            type: 'bar',
            data: {
                labels: topCats,
                datasets
            },
            options: {
                responsive: true,
                plugins: { legend: { display: true } },
                scales: {
                    x: { stacked: stack, ticks: { maxRotation: 60, minRotation: 0 } },
                    y: { stacked: stack }
                }
            }
        });
    }


    if (barXAxisSelect && barYAxisSelect && barChartCtx && barChartClusteredCtx) {
        function updateBar() {
            const xCol = barXAxisSelect.value;
            const stackMode = barStackModeEl ? barStackModeEl.value : 'single';
            const topN = barTopNEl ? barTopNEl.value : 20;

            if (!xCol) return;

            if (stackMode === 'stack') {
                const selected = barStackYColsEl ? Array.from(barStackYColsEl.selectedOptions).map(o => o.value) : [];
                if (!selected || selected.length < 2) return;
                fetchRows(topN).then(rows => {
                    createBarChart(rows, xCol, selected, topN, 'stack');
                    if (barChartClusteredCtx) {
                        createBarChartClustered(rows, xCol, selected, topN, 'stack');
                    }
                });

            } else {
                const yCol = barYAxisSelect.value;
                if (!yCol) return;
                fetchRows(topN).then(rows => {
                    createBarChart(rows, xCol, [yCol], topN, 'single');
                    if (barChartClusteredCtx) {
                        createBarChartClustered(rows, xCol, [yCol], topN, 'single');
                    }
                });

            }
        }
        barXAxisSelect.addEventListener('change', updateBar);
        barYAxisSelect.addEventListener('change', updateBar);
        if (barTopNEl) barTopNEl.addEventListener('change', updateBar);
        if (barStackModeEl) barStackModeEl.addEventListener('change', updateBar);
        if (barStackYColsEl) barStackYColsEl.addEventListener('change', updateBar);

        function ensureBarDefaults() {
            if (barXAxisSelect && !barXAxisSelect.value) {
                const first = barXAxisSelect.querySelector('option[value=""]');
                const next = first ? first.nextElementSibling : null;
                if (next && next.value) barXAxisSelect.value = next.value;
            }
            if (barStackModeEl && barStackModeEl.value === 'single') {
                if (barYAxisSelect && !barYAxisSelect.value) {
                    const firstYEmpty = barYAxisSelect.querySelector('option[value=""]');
                    const nextY = firstYEmpty ? firstYEmpty.nextElementSibling : null;
                    if (nextY && nextY.value) barYAxisSelect.value = nextY.value;
                }
            }
        }

        // Initial render: ensure defaults exist, then render charts
        ensureBarDefaults();
        updateBar();
    }





    // Backward compatibility: if old numeric-column-select exists, keep chart rendering off.
    const numericSelect = document.getElementById("numeric-column-select");
    if (numericSelect) {
        // no-op to avoid weird duplicate rendering
    }


    // -------------------------------
    // PIE CHART (slice selection + optional filter)
    // -------------------------------
    const pieSliceSelect = document.getElementById("pie-slice-column");
    const pieTopNEl = document.getElementById("pie-top-n");
    const pieFilterColumnEl = document.getElementById("pie-filter-column");
    const pieFilterValueEl = document.getElementById("pie-filter-value");
    const pieCtx = document.getElementById("pieChart");
    let pieChart = null;

    function destroyIfExists2(chart) {
        if (chart) {
            try { chart.destroy(); } catch (e) {}
        }
    }

    function createPieChart(rows, opts) {
        const sliceCol = opts.sliceCol;
        const metricCol = opts.metricCol;
        const metricMode = opts.metricMode;
        const chartTitle = opts.chartTitle || '';
        const filterColumn = opts.filterColumn || '';
        const filterValue = opts.filterValue || '';

        if (!pieCtx || !sliceCol) {
            console.warn('Pie chart not rendered. Missing pieCtx or sliceCol', { sliceCol });
            return;
        }

        let filteredRows = rows;
        if (filterColumn && String(filterValue || '').trim() !== '') {
            const fv = String(filterValue).toLowerCase();
            filteredRows = rows.filter(r => {
                const v = r[filterColumn];
                if (v === null || v === undefined) return false;
                return String(v).toLowerCase() === fv;
            });
        }


        // Aggregate values per slice.
        // metricMode: 'count' (how many rows) OR 'sum'/'average' (numeric metric)
        const agg = {};

        function pushMetric(key, r) {
            if (!agg[key]) {
                agg[key] = { sum: 0, count: 0 };
            }
            const v = metricCol ? parseMaybeNumber(r[metricCol]) : null;
            // For count mode, we don't care about metric value.
            if (metricMode === 'count') {
                agg[key].count += 1;
            } else {
                if (v !== null) {
                    agg[key].sum += v;
                    agg[key].count += 1;
                }
            }
        }

        for (const r of filteredRows) {
            const val = r[sliceCol];
            if (val === null || val === undefined) continue;
            const key = String(val);
            pushMetric(key, r);
        }

        function metricValueFor(entry) {
            if (metricMode === 'count') return entry.count;
            if (metricMode === 'sum') return entry.sum;
            if (metricMode === 'average') return entry.count ? (entry.sum / entry.count) : 0;
            return entry.count;
        }

        const entries = Object.entries(agg).map(([k, entry]) => ({
            k,
            v: metricValueFor(entry)
        }));

        entries.sort((a, b) => b.v - a.v);
        const topNLocal = Number.isFinite(opts.topN) ? opts.topN : (opts.topN ? Number(opts.topN) : 10);
        const top = entries.slice(0, topNLocal);

        const labels = top.map(x => x.k);
        const values = top.map(x => x.v);

        const legendLabel = metricMode === 'count'
            ? `Count of ${sliceCol}`
            : `${metricMode.toUpperCase()} of ${metricCol}`;

        destroyIfExists2(pieChart);
        pieChart = new Chart(pieCtx.getContext("2d"), {
            type: "pie",
            data: {
                labels,
                datasets: [{
                    label: legendLabel,
                    data: values,
                    backgroundColor: generateColors(Math.max(labels.length, 1))
                }]
            },
            options: {
                responsive: false,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: true, position: 'bottom' }
                }
            }
        });
    }

    const pieMetricModeEl = document.getElementById("pie-metric-mode");
    if (pieSliceSelect) {
        // Ensure the chart renders when the page loads (without waiting for user interaction)
        const initialPie = pieSliceSelect.value;
        if (initialPie) {
            setTimeout(updatePie, 50);
        }
    }
    const pieMetricColumnEl = document.getElementById("pie-metric-column");
    const pieLegendSliceColEl = null;

    function updatePie() {
        try {
            if (!pieSliceSelect || !pieCtx) return;
            const sliceCol = pieSliceSelect.value;
            if (!sliceCol) return;

            // If metricMode==count, ignore metric column selection.
            const metricMode = pieMetricModeEl ? pieMetricModeEl.value : 'count';
            const metricCol = pieMetricColumnEl ? pieMetricColumnEl.value : '';

            const topN = (pieTopNEl && pieTopNEl.value && !isNaN(Number(pieTopNEl.value)))
                ? Math.max(1, Number(pieTopNEl.value))
                : 10;

            const filterColumn = pieFilterColumnEl ? pieFilterColumnEl.value : '';
            const filterValue = pieFilterValueEl ? pieFilterValueEl.value : '';

            fetchRows(topN).then(rows => {
                createPieChart(rows, {

                    sliceCol,
                    metricCol: (metricMode === 'count') ? '' : metricCol,
                    metricMode,
                    sliceLegendCol: '',
                    topN,
                    filterColumn,
                    filterValue,
                    chartTitle: `Pie: ${sliceCol}`
                });
            });
        } catch (e) {
            console.error('updatePie failed:', e);
        }

        return;
    }

    const pieChangeEvents = [
        pieSliceSelect,
        pieTopNEl,
        pieFilterColumnEl,
        pieFilterValueEl,
        pieMetricModeEl,
        pieMetricColumnEl,
        pieLegendSliceColEl
    ].filter(Boolean);

    if (pieChangeEvents.length && pieSliceSelect && pieSliceSelect.value) {
        // Also try once more after handlers are attached
        setTimeout(updatePie, 150);
    }


    for (const el of pieChangeEvents) {
        const type = el === pieFilterValueEl ? 'input' : 'change';
        el.addEventListener(type, updatePie);
    }



    // -------------------------------
    // TEXT CATEGORY CHART
    // -------------------------------
    const textSelect = document.getElementById("text-column-select");
    const textCtx = document.getElementById("textChart");
    let textChart = null;

    function createTextChart(rows, col) {
        const counts = {};
        rows.forEach(r => {
            const val = r[col];
            if (val) counts[val] = (counts[val] || 0) + 1;
        });
        const sorted = Object.entries(counts)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 10);
        const labels = sorted.map(x => x[0]);
        const values = sorted.map(x => x[1]);

        if (textChart) textChart.destroy();
        textChart = new Chart(textCtx.getContext("2d"), {
            type: "bar",
            data: {
                labels,
                datasets: [{
                    label: `Top 10 ${col}`,
                    data: values,
                    backgroundColor: "rgba(153, 102, 255, 0.6)"
                }]
            },
            options: { responsive: true }
        });
    }

    if (textSelect) {
        textSelect.addEventListener("change", () => {
            const col = textSelect.value;
            if (!col) return;
            fetchRows(20).then(rows => createTextChart(rows, col));

        });
    }

    // -------------------------------
    // TIME SERIES CHART (Year → Quarter → Month → Day drilldown)
    // -------------------------------
    const tsDateSelect = document.getElementById("timeseries-date-select");
    const tsValueSelect = document.getElementById("timeseries-value-select");
    const tsCtx = document.getElementById("timeseriesChart");
    let tsChart = null;

    // drill UI
    const tsGranularityEl = document.getElementById("timeseries-granularity");
    const tsGranularityLabelEl = document.getElementById("timeseries-granularity-label");
    const tsDrillUpBtn = document.getElementById("timeseries-drill-up");
    const tsDrillDownBtn = document.getElementById("timeseries-drill-down");

    // Ensure we don't error when the widget isn't on the page
    if (!tsDateSelect || !tsValueSelect || !tsCtx) {
        // exit early; keep existing dashboard.js behavior for other widgets
        return;
    }


    const GRAN_LEVELS = ["year", "quarter", "month", "day"];

    function getCurrentGranularity() {
        const v = tsGranularityEl ? tsGranularityEl.value : "day";
        return GRAN_LEVELS.includes(v) ? v : "day";
    }

    function setCurrentGranularity(level) {
        const safe = GRAN_LEVELS.includes(level) ? level : "day";
        if (tsGranularityEl) tsGranularityEl.value = safe;
        if (tsGranularityLabelEl) {
            const labelMap = { year: "Year", quarter: "Quarter", month: "Month", day: "Day" };
            tsGranularityLabelEl.textContent = labelMap[safe] || safe;
        }
        updateTimeSeries();
    }

    function parseToDate(v) {
        if (v === null || v === undefined || v === "") return null;
        if (v instanceof Date) {
            if (isNaN(v.getTime())) return null;
            return v;
        }
        const d = new Date(v);
        if (isNaN(d.getTime())) return null;
        return d;
    }

    function quarterFromDate(d) {
        // 1..4
        return Math.floor(d.getMonth() / 3) + 1;
    }

    function formatBucketKey(d, level) {
        const y = d.getFullYear();
        const m = String(d.getMonth() + 1).padStart(2, "0");
        const day = String(d.getDate()).padStart(2, "0");
        if (level === "year") return `${y}`;
        if (level === "quarter") return `${y}-Q${quarterFromDate(d)}`;
        if (level === "month") return `${y}-${m}`;
        return `${y}-${m}-${day}`;
    }

    function bucketStartDateForKey(d, level) {
        // Map bucket key to a representative timestamp (start of bucket)
        const y = d.getFullYear();
        if (level === "year") return new Date(y, 0, 1);
        if (level === "quarter") {
            const q = quarterFromDate(d);
            const startMonth = (q - 1) * 3;
            return new Date(y, startMonth, 1);
        }
        if (level === "month") return new Date(y, d.getMonth(), 1);
        return new Date(y, d.getMonth(), d.getDate());
    }

    function chartUnitForGranularity(level) {
        if (level === "year") return "year";
        if (level === "quarter") return "quarter";
        if (level === "month") return "month";
        return "day";
    }

    function chartLabelForGranularity(level) {
        const labelMap = { year: "Year", quarter: "Quarter", month: "Month", day: "Day" };
        return labelMap[level] || level;
    }

    function aggregateTimeSeries(rows, dateCol, valueCol, level) {
        const buckets = new Map();

        for (const r of rows) {
            const d = parseToDate(r[dateCol]);
            if (!d) continue;
            const rawVal = r[valueCol];
            if (rawVal === null || rawVal === undefined) continue;

            const val = (typeof rawVal === 'number') ? rawVal : Number(String(rawVal).replace(/,/g, ''));
            if (!Number.isFinite(val)) continue;

            const key = formatBucketKey(d, level);
            if (!buckets.has(key)) {
                buckets.set(key, { sum: 0, count: 0, start: bucketStartDateForKey(d, level) });
            }
            const b = buckets.get(key);
            b.sum += val;
            b.count += 1;
        }

        // Sort by bucket start date
        const entries = Array.from(buckets.entries()).map(([key, b]) => ({
            key,
            start: b.start,
            sum: b.sum,
            count: b.count
        }));

        entries.sort((a, b) => a.start.getTime() - b.start.getTime());
        return entries;
    }

    function createTimeSeriesChartFromBuckets(buckets, dateCol, valueCol, level) {
        if (!tsCtx) return;

        const points = buckets.map(b => ({ x: b.start, y: b.sum }));
        const labels = buckets.map(b => b.key);

        if (tsChart) tsChart.destroy();
        tsChart = new Chart(tsCtx.getContext("2d"), {
            type: "line",
            data: {
                labels,
                datasets: [{
                    label: `${valueCol} (${chartLabelForGranularity(level)})`,
                    data: points,
                    borderColor: "rgba(255, 99, 132, 1)",
                    backgroundColor: "rgba(255, 99, 132, 0.2)",
                    tension: 0.2,
                    pointRadius: 2
                }]
            },
            options: {
                responsive: true,
                interaction: { mode: 'index', intersect: false },
                scales: {
                    x: { type: "time", time: { unit: chartUnitForGranularity(level) } },
                    y: { beginAtZero: false }
                }
            }
        });
    }

    function updateTimeSeries() {
        const dateCol = tsDateSelect ? tsDateSelect.value : "";
        const valueCol = tsValueSelect ? tsValueSelect.value : "";
        if (!dateCol || !valueCol) return;

        const level = getCurrentGranularity();
        fetchRows().then(rows => {
            // log for debugging granularity changes
            // console.log('TimeSeries render', { dateCol, valueCol, level });

            const buckets = aggregateTimeSeries(rows, dateCol, valueCol, level);
            createTimeSeriesChartFromBuckets(buckets, dateCol, valueCol, level);

            updateDrillButtonsUI();
        });
    }


    function updateDrillButtonsUI() {
        const level = getCurrentGranularity();
        const idx = GRAN_LEVELS.indexOf(level);
        if (tsDrillUpBtn) tsDrillUpBtn.disabled = idx <= 0;
        if (tsDrillDownBtn) tsDrillDownBtn.disabled = idx >= GRAN_LEVELS.length - 1;
    }

    if (tsDrillUpBtn) {
        tsDrillUpBtn.addEventListener("click", () => {
            const level = getCurrentGranularity();
            const idx = GRAN_LEVELS.indexOf(level);
            if (idx > 0) setCurrentGranularity(GRAN_LEVELS[idx - 1]);
        });
    }

    if (tsDrillDownBtn) {
        tsDrillDownBtn.addEventListener("click", () => {
            const level = getCurrentGranularity();
            const idx = GRAN_LEVELS.indexOf(level);
            if (idx < GRAN_LEVELS.length - 1) setCurrentGranularity(GRAN_LEVELS[idx + 1]);
        });
    }

    if (tsDateSelect) {
        tsDateSelect.addEventListener("change", () => {
            // Reset to day when the user changes date column
            setCurrentGranularity("day");
        });
    }

    if (tsValueSelect) {
        tsValueSelect.addEventListener("change", () => {
            updateDrillButtonsUI();
            updateTimeSeries();
        });
    }

    // Initial state
    updateDrillButtonsUI();


    // -------------------------------
    // MULTI-COLUMN COMPARISON
    // -------------------------------
    const multiSelect = document.getElementById("multi-numeric-select");
    const multiCtx = document.getElementById("multiNumericChart");
    let multiChart = null;

    function createMultiColumnChart(rows, columns) {
        const labels = rows.map((_, i) => i + 1);
        const datasets = columns.map(col => ({
            label: col,
            data: rows.map(r => r[col]),
            borderWidth: 2,
            borderColor: randomColor(),
            backgroundColor: "transparent",
            tension: 0.2
        }));

        if (multiChart) multiChart.destroy();
        multiChart = new Chart(multiCtx.getContext("2d"), {
            type: "line",
            data: { labels, datasets },
            options: { responsive: true }
        });
    }

    if (multiSelect) {
        multiSelect.addEventListener("change", () => {
            const selected = Array.from(multiSelect.selectedOptions).map(o => o.value);
            if (selected.length === 0) return;
            fetchRows().then(rows => createMultiColumnChart(rows, selected));
        });
    }

    // -------------------------------
    // SCATTER PLOT
    // -------------------------------
    const scatterX = document.getElementById("scatter-x-select");
    const scatterY = document.getElementById("scatter-y-select");
    const scatterCtx = document.getElementById("scatterChart");
    let scatterChart = null;

    function createScatterChart(rows, xCol, yCol) {
        const points = rows
            .filter(r => r[xCol] !== null && r[yCol] !== null)
            .map(r => ({ x: r[xCol], y: r[yCol] }));

        if (scatterChart) scatterChart.destroy();
        scatterChart = new Chart(scatterCtx.getContext("2d"), {
            type: "scatter",
            data: {
                datasets: [{
                    label: `${xCol} vs ${yCol}`,
                    data: points,
                    backgroundColor: "rgba(54, 162, 235, 0.7)"
                }]
            },
            options: { responsive: true }
        });
    }

    function updateScatter() {
        const x = scatterX ? scatterX.value : "";
        const y = scatterY ? scatterY.value : "";
        if (!x || !y) return;
        fetchRows().then(rows => createScatterChart(rows, x, y));
    }

    if (scatterX) scatterX.addEventListener("change", updateScatter);
    if (scatterY) scatterY.addEventListener("change", updateScatter);

    // -------------------------------
    // Utility
    // -------------------------------
    function randomColor() {
        return `rgba(${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, 1)`;
    }
});