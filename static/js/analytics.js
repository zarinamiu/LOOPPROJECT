const logoutButton = document.getElementById("logout-btn");
const heatmapDaysSelect = document.getElementById("heatmap-days-select");
const weeklyChart = document.getElementById("weekly-chart");
const heatmapContainer = document.getElementById("heatmap-container");

async function logout() {
    try {
        await safeFetchJSON("/auth/logout", { method: "POST" });
    } catch (e) {
        console.error("Ошибка logout:", e);
    } finally {
        window.location.href = "/login";
    }
}

async function loadAnalyticsStats() {
    try {
        const { response, data } = await safeFetchJSON("/api/stats/");
        if (!response.ok || !data.success) {
            throw new Error(data?.message || "Не удалось загрузить статистику");
        }

        const stats = data.stats || {};
        document.getElementById("analytics-total-habits").textContent = stats.total_habits ?? 0;
        document.getElementById("analytics-completed-today").textContent = stats.completed_today ?? 0;
        document.getElementById("analytics-best-streak").textContent = stats.best_streak ?? 0;
        document.getElementById("analytics-total-completions").textContent = stats.total_completions ?? 0;
    } catch (e) {
        console.error("Ошибка загрузки analytics stats:", e);
    }
}

async function loadWeeklyStats() {
    try {
        const { response, data } = await safeFetchJSON("/api/stats/weekly");
        if (!response.ok || !data.success) {
            throw new Error(data?.message || "Не удалось загрузить weekly");
        }
        renderWeeklyChart(data.weekly || []);
    } catch (e) {
        console.error("Ошибка загрузки weekly:", e);
        weeklyChart.innerHTML = `<div class="empty-state">Не удалось загрузить недельную статистику</div>`;
    }
}

function renderWeeklyChart(items) {
    weeklyChart.innerHTML = "";

    if (!items.length) {
        weeklyChart.innerHTML = `<div class="empty-state">Нет данных за неделю</div>`;
        return;
    }

    const maxValue = Math.max(...items.map(item => Number(item.count || 0)), 1);

    items.forEach(item => {
        const column = document.createElement("div");
        column.className = "week-bar-col";

        const value = document.createElement("div");
        value.className = "week-bar-value";
        value.textContent = item.count ?? 0;

        const bar = document.createElement("div");
        bar.className = "week-bar";
        bar.style.height = `${Math.max(12, Math.round((Number(item.count || 0) / maxValue) * 180))}px`;
        bar.title = `${item.day_name || ""}: ${item.count || 0}`;

        const label = document.createElement("div");
        label.className = "week-bar-label";
        label.textContent = item.day_name || "";

        column.appendChild(value);
        column.appendChild(bar);
        column.appendChild(label);

        weeklyChart.appendChild(column);
    });
}

async function loadHeatmap(days = 140) {
    try {
        const { response, data } = await safeFetchJSON(`/api/stats/heatmap?days=${days}`);
        if (!response.ok || !data.success) {
            throw new Error(data?.message || "Не удалось загрузить heatmap");
        }
        renderHeatmap(data.heatmap || []);
    } catch (e) {
        console.error("Ошибка загрузки heatmap:", e);
        heatmapContainer.innerHTML = `<div class="empty-state">Не удалось загрузить heatmap</div>`;
    }
}

function renderHeatmap(items) {
    heatmapContainer.innerHTML = "";

    if (!items.length) {
        heatmapContainer.innerHTML = `<div class="empty-state">Нет данных для heatmap</div>`;
        return;
    }

    const wrapper = document.createElement("div");
    wrapper.className = "heatmap-grid";

    // Группируем по неделям (по 7 дней в каждом столбце)
    const weeks = [];
    let currentWeek = [];

    for (const item of items) {
        currentWeek.push(item);
        if (currentWeek.length === 7) {
            weeks.push(currentWeek);
            currentWeek = [];
        }
    }

    // Дополняем последнюю неделю до 7 дней
    if (currentWeek.length > 0) {
        while (currentWeek.length < 7) {
            currentWeek.push({ in_range: false });
        }
        weeks.push(currentWeek);
    }

    // Создаём столбцы (недели)
    for (const week of weeks) {
        const col = document.createElement("div");
        col.className = "heatmap-col";

        // Создаём ячейки (дни) внутри столбца
        for (const item of week) {
            const cell = document.createElement("div");

            if (!item || item.in_range === false) {
                cell.className = "heatmap-cell heat-empty";
            } else {
                const level = Number(item.level || 0);
                cell.className = `heatmap-cell heat-${level}`;
                cell.title = `${item.date}: ${item.count || 0}`;
            }

            col.appendChild(cell);
        }

        wrapper.appendChild(col);
    }

    heatmapContainer.appendChild(wrapper);
}

logoutButton?.addEventListener("click", logout);

heatmapDaysSelect?.addEventListener("change", async () => {
    await loadHeatmap(Number(heatmapDaysSelect.value || 140));
});

document.addEventListener("DOMContentLoaded", async () => {
    await loadAnalyticsStats();
    await loadWeeklyStats();
    await loadHeatmap(Number(heatmapDaysSelect?.value || 140));
});