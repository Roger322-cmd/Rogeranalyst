document.addEventListener("DOMContentLoaded", function () {

    const datasetId = window.DATASET_ID;

    // Unified fetch function with optional ?top=
    function fetchRows(top = null) {
        let url = `/api/excel/datasets/${datasetId}/all-rows/`;
        if (top) url += `?top=${top}`;

        return fetch(url)
            .then(res => res.json())
            .then(data => data.rows || [])
            .catch(err => {
                console.error("Fetch error:", err);
                return [];
            });
    }

    // -------------------------------
    // NUMERIC DISTRIBUTION CHART
    // -------------------------------
    const numericSelect = document.getElementById("numeric-column-select");
    const numericCtx = document.getElementById("numericChart").getContext("2d");
    let numericChart = null;

    function createNumericChart(rows, col) {
        // Convert numeric-like strings to numbers
        const values = rows
            .map(r => r[col])
            .map(v => {
                if (v === null || v === undefined) return null;
                if (typeof v === "number") return v;

                // Convert "12,000" → 12000
                if (typeof v === "string") {
                    const cleaned = v.replace(/,/g, "").trim();
                    const num = Number(cleaned);
                    return isNaN(num) ? null : num;
                }

                return null;
            })
            .filter(v => v !== null);

        if (values.length === 0) {
            console.warn(`No numeric values found for column: ${col}`);
            if (numericChart) numericChart.destroy();
            return;
        }

        if (numericChart) numericChart.destroy();

        numericChart = new Chart(numericCtx, {
            type: "bar",
            data: {
                labels: values.map((_, i) => i + 1),
                datasets: [{
                    label: `${col} distribution`,
                    data: values,
                    backgroundColor: "rgba(75, 192, 192, 0.6)"
                }]
            },
            options: { responsive: true }
        });
    }

    numericSelect.addEventListener("change", () => {
        const col = numericSelect.value;
        if (!col) return;

        fetchRows(500).then(rows => createNumericChart(rows, col));
    });

    // -------------------------------
    // TEXT CATEGORY CHART (TOP 10)
    // -------------------------------
    const textSelect = document.getElementById("text-column-select");
    const textCtx = document.getElementById("textChart").getContext("2d");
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

        textChart = new Chart(textCtx, {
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

    textSelect.addEventListener("change", () => {
        const col = textSelect.value;
        if (!col) return;

        fetchRows(10000).then(rows => createTextChart(rows, col));
    });

    // -------------------------------
    // TIME SERIES CHART
    // -------------------------------
    const tsDateSelect = document.getElementById("timeseries-date-select");
    const tsValueSelect = document.getElementById("timeseries-value-select");
    const tsCtx = document.getElementById("timeseriesChart").getContext("2d");
    let tsChart = null;

    function createTimeSeriesChart(rows, dateCol, valueCol) {
        const filtered = rows.filter(r => r[dateCol] && r[valueCol] !== null);

        const labels = filtered.map(r => r[dateCol]);
        const values = filtered.map(r => r[valueCol]);

        if (tsChart) tsChart.destroy();

        tsChart = new Chart(tsCtx, {
            type: "line",
            data: {
                labels,
                datasets: [{
                    label: `${valueCol} over time`,
                    data: values,
                    borderColor: "rgba(255, 99, 132, 1)",
                    backgroundColor: "rgba(255, 99, 132, 0.2)",
                    tension: 0.2
                }]
            },
            options: {
                responsive: true,
                scales: {
                    x: { type: "time", time: { unit: "day" } },
                    y: { beginAtZero: false }
                }
            }
        });
    }

    function updateTimeSeries() {
        const dateCol = tsDateSelect.value;
        const valueCol = tsValueSelect.value;
        if (!dateCol || !valueCol) return;

        fetchRows().then(rows => createTimeSeriesChart(rows, dateCol, valueCol));
    }

    tsDateSelect.addEventListener("change", updateTimeSeries);
    tsValueSelect.addEventListener("change", updateTimeSeries);

    // -------------------------------
    // MULTI-COLUMN COMPARISON
    // -------------------------------
    const multiSelect = document.getElementById("multi-numeric-select");
    const multiCtx = document.getElementById("multiNumericChart").getContext("2d");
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

        multiChart = new Chart(multiCtx, {
            type: "line",
            data: { labels, datasets },
            options: { responsive: true }
        });
    }

    multiSelect.addEventListener("change", () => {
        const selected = Array.from(multiSelect.selectedOptions).map(o => o.value);
        if (selected.length === 0) return;

        fetchRows().then(rows => createMultiColumnChart(rows, selected));
    });

    // -------------------------------
    // SCATTER PLOT
    // -------------------------------
    const scatterX = document.getElementById("scatter-x-select");
    const scatterY = document.getElementById("scatter-y-select");
    const scatterCtx = document.getElementById("scatterChart").getContext("2d");
    let scatterChart = null;

    function createScatterChart(rows, xCol, yCol) {
        const points = rows
            .filter(r => r[xCol] !== null && r[yCol] !== null)
            .map(r => ({ x: r[xCol], y: r[yCol] }));

        if (scatterChart) scatterChart.destroy();

        scatterChart = new Chart(scatterCtx, {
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
        const x = scatterX.value;
        const y = scatterY.value;
        if (!x || !y) return;

        fetchRows().then(rows => createScatterChart(rows, x, y));
    }

    scatterX.addEventListener("change", updateScatter);
    scatterY.addEventListener("change", updateScatter);

    // -------------------------------
    // Utility
    // -------------------------------
    function randomColor() {
        return `rgba(${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, ${Math.floor(Math.random()*255)}, 1)`;
    }
});
