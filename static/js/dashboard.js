let habits = [];
let editingHabitId = null;

const todayHabitsList = document.getElementById("today-habits-list");
const allHabitsList = document.getElementById("all-habits-list");
const aiList = document.getElementById("ai-list");

const statTotalHabits = document.getElementById("stat-total-habits");
const statDueToday = document.getElementById("stat-due-today");
const statCompletedToday = document.getElementById("stat-completed-today");
const statStreak = document.getElementById("stat-streak");

const openCreateModalBtn = document.getElementById("open-create-modal-btn");
const habitModal = document.getElementById("habit-modal");
const habitModalCloseBg = document.getElementById("habit-modal-close-bg");
const habitModalCloseBtn = document.getElementById("habit-modal-close-btn");
const habitCancelBtn = document.getElementById("habit-cancel-btn");
const habitForm = document.getElementById("habit-form");
const modalTitle = document.getElementById("modal-title");
const habitFormMessage = document.getElementById("habit-form-message");

const frequencySelect = document.getElementById("habit-frequency");
const groupTargetCount = document.getElementById("group-target-count");
const groupTargetDays = document.getElementById("group-target-days");
const groupTargetDate = document.getElementById("group-target-date");

const refreshAiBtn = document.getElementById("refresh-ai-btn");
const logoutBtn = document.getElementById("logout-btn");

function showFormMessage(message, type = "success") {
    habitFormMessage.textContent = message;
    habitFormMessage.className = `alert alert-${type}`;
    habitFormMessage.classList.remove("hidden");
}

function hideFormMessage() {
    habitFormMessage.classList.add("hidden");
}

function openModal() {
    habitModal.classList.remove("hidden");
}

function closeModal() {
    habitModal.classList.add("hidden");
    habitForm.reset();
    editingHabitId = null;

    const habitIdField = document.getElementById("habit-id");
    const colorField = document.getElementById("habit-color");
    const iconField = document.getElementById("habit-icon");
    const priorityField = document.getElementById("habit-priority");
    const typeField = document.getElementById("habit-type");

    if (habitIdField) habitIdField.value = "";
    modalTitle.textContent = "Новая привычка";
    if (colorField) colorField.value = localStorage.getItem("loop_default_habit_color") || "#6366f1";
    if (iconField) iconField.value = "fa-check";
    if (priorityField) priorityField.value = localStorage.getItem("loop_default_habit_priority") || "medium";
    if (typeField) typeField.value = localStorage.getItem("loop_default_habit_type") || "good";

    updateFrequencyFields();
    hideFormMessage();
    uncheckAllWeekdays();
}

function uncheckAllWeekdays() {
    document.querySelectorAll('#group-target-days input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
    });
}

function updateFrequencyFields() {
    const value = frequencySelect?.value || "daily";

    groupTargetCount?.classList.add("hidden");
    groupTargetDays?.classList.add("hidden");
    groupTargetDate?.classList.add("hidden");

    if (value === "weekly") {
        groupTargetCount?.classList.remove("hidden");
    } else if (value === "custom_weekdays") {
        groupTargetDays?.classList.remove("hidden");
    } else if (value === "once") {
        groupTargetDate?.classList.remove("hidden");
    }
}

function getPriorityText(priority) {
    if (priority === "high") return "Высокий";
    if (priority === "medium") return "Средний";
    return "Низкий";
}

function getFrequencyText(habit) {
    if (habit.frequency === "daily") return "Ежедневно";
    if (habit.frequency === "weekly") return `${habit.target_count || 1} р./неделю`;
    if (habit.frequency === "monthly") return "Ежемесячно";
    if (habit.frequency === "custom_weekdays") {
        const map = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];
        return "Дни: " + (habit.target_days || []).map(d => map[d] ?? d).join(", ");
    }
    if (habit.frequency === "once") return `Один раз: ${habit.target_date || "—"}`;
    return habit.frequency || "—";
}

function createHabitCard(habit, showTodayActions = false) {
    const card = document.createElement("div");
    card.className = "habit-card";

    const badgeClass = habit.completed_today
        ? "badge-success"
        : (habit.is_due_today ? "badge-warning" : "badge-muted");

    const badgeText = habit.completed_today
        ? "Выполнено"
        : (habit.is_due_today ? "На сегодня" : "Не на сегодня");

    card.innerHTML = `
        <div class="habit-top">
            <div class="habit-title-wrap">
                <div class="habit-color-dot" style="background:${escapeHtml(habit.color || "#6366f1")}"></div>
                <div>
                    <div class="habit-title">${escapeHtml(habit.name)}</div>
                    <div class="habit-meta">
                        <span>${escapeHtml(getFrequencyText(habit))}</span>
                        <span>•</span>
                        <span>Приоритет: ${escapeHtml(getPriorityText(habit.priority))}</span>
                        <span>•</span>
                        <span>Серия: ${Number(habit.streak || 0)}</span>
                    </div>
                </div>
            </div>
            <div class="badge ${badgeClass}">${badgeText}</div>
        </div>

        ${habit.description ? `<div class="habit-description">${escapeHtml(habit.description)}</div>` : ""}

        <div class="habit-actions"></div>
    `;

    const actions = card.querySelector(".habit-actions");

    if (showTodayActions && habit.is_due_today) {
        const completeBtn = document.createElement("button");
        completeBtn.className = habit.completed_today ? "btn btn-secondary" : "btn btn-primary";
        completeBtn.textContent = habit.completed_today ? "Снять отметку" : "Отметить выполненной";
        completeBtn.addEventListener("click", () => toggleCompleteHabit(habit));
        actions.appendChild(completeBtn);
    }

    const editBtn = document.createElement("button");
    editBtn.className = "btn btn-secondary";
    editBtn.textContent = "Редактировать";
    editBtn.addEventListener("click", () => fillEditForm(habit));
    actions.appendChild(editBtn);

    const deleteBtn = document.createElement("button");
    deleteBtn.className = "btn btn-danger";
    deleteBtn.textContent = "Удалить";
    deleteBtn.addEventListener("click", () => deleteHabit(habit.id));
    actions.appendChild(deleteBtn);

    return card;
}

function renderHabits() {
    if (todayHabitsList) todayHabitsList.innerHTML = "";
    if (allHabitsList) allHabitsList.innerHTML = "";

    const dueToday = habits.filter(h => h.is_due_today);

    if (todayHabitsList) {
        if (dueToday.length === 0) {
            todayHabitsList.innerHTML = `<div class="empty-state">На сегодня нет привычек. Можно немного выдохнуть 😌</div>`;
        } else {
            dueToday.forEach(habit => {
                todayHabitsList.appendChild(createHabitCard(habit, true));
            });
        }
    }

    if (allHabitsList) {
        if (habits.length === 0) {
            allHabitsList.innerHTML = `<div class="empty-state">Пока привычек нет. Самое время добавить первую.</div>`;
        } else {
            habits.forEach(habit => {
                allHabitsList.appendChild(createHabitCard(habit, false));
            });
        }
    }
}

function renderAI(recommendations) {
    if (!aiList) return;

    aiList.innerHTML = "";

    if (!recommendations || recommendations.length === 0) {
        aiList.innerHTML = `<div class="empty-state">Пока рекомендаций нет</div>`;
        return;
    }

    recommendations.forEach(item => {
        const div = document.createElement("div");
        div.className = "ai-item";
        div.innerHTML = `
            <div class="ai-priority ai-${escapeHtml(item.priority || "low")}"></div>
            <div class="ai-content">
                <div class="ai-type">${escapeHtml(item.recommendation_type || "tip")}</div>
                <div class="ai-text">${escapeHtml(item.content || "")}</div>
            </div>
        `;
        aiList.appendChild(div);
    });
}

async function loadHabits() {
    try {
        const { response, data } = await safeFetchJSON("/api/habits/");
        if (!response.ok || !data.success) {
            throw new Error(data.message || "Не удалось загрузить привычки");
        }

        habits = data.habits || [];
        renderHabits();
    } catch (error) {
        console.error("loadHabits:", error);
    }
}

async function loadStats() {
    try {
        const { response, data } = await safeFetchJSON("/api/stats/");
        if (!response.ok || !data.success) {
            throw new Error(data.message || "Не удалось загрузить статистику");
        }

        const stats = data.stats || {};
        if (statTotalHabits) statTotalHabits.textContent = stats.total_habits ?? 0;
        if (statDueToday) statDueToday.textContent = stats.due_today ?? 0;
        if (statCompletedToday) statCompletedToday.textContent = stats.completed_today ?? 0;
        if (statStreak) statStreak.textContent = stats.streak_days ?? stats.best_streak ?? 0;
    } catch (error) {
        console.error("loadStats:", error);
    }
}

async function loadAI() {
    try {
        const { response, data } = await safeFetchJSON("/api/ai/analyze");
        if (!response.ok || !data.success) {
            renderAI([]);
            return;
        }
        renderAI(data.recommendations || []);
    } catch (error) {
        console.error("loadAI:", error);
        renderAI([]);
    }
}

async function loadSettingsDefaults() {
    try {
        const { response, data } = await safeFetchJSON("/api/settings/");
        if (!response.ok || !data.success || !data.settings) return;

        const settings = data.settings;
        localStorage.setItem("loop_default_habit_color", settings.default_habit_color || "#6366f1");
        localStorage.setItem("loop_default_habit_priority", settings.default_habit_priority || "medium");
        localStorage.setItem("loop_default_habit_type", settings.default_habit_type || "good");
    } catch (error) {
        console.error("loadSettingsDefaults:", error);
    }
}

async function loadAll() {
    await Promise.allSettled([
        loadSettingsDefaults(),
        loadHabits(),
        loadStats(),
        loadAI()
    ]);
}

function fillEditForm(habit) {
    editingHabitId = habit.id;

    document.getElementById("habit-id").value = habit.id;
    document.getElementById("habit-name").value = habit.name || "";
    document.getElementById("habit-description").value = habit.description || "";
    document.getElementById("habit-type").value = habit.type || "good";
    document.getElementById("habit-frequency").value = habit.frequency || "daily";
    document.getElementById("habit-target-count").value = habit.target_count || 1;
    document.getElementById("habit-priority").value = habit.priority || "medium";
    document.getElementById("habit-color").value = habit.color || "#6366f1";
    document.getElementById("habit-icon").value = habit.icon || "fa-check";
    document.getElementById("habit-target-date").value = habit.target_date || "";

    uncheckAllWeekdays();
    if (habit.target_days && Array.isArray(habit.target_days)) {
        habit.target_days.forEach(day => {
            const checkbox = document.querySelector(`#group-target-days input[value="${day}"]`);
            if (checkbox) checkbox.checked = true;
        });
    }

    updateFrequencyFields();
    modalTitle.textContent = "Редактирование привычки";
    hideFormMessage();
    openModal();
}

function collectFormData() {
    const frequency = document.getElementById("habit-frequency").value;
    const targetDays = [];

    document.querySelectorAll('#group-target-days input[type="checkbox"]:checked').forEach(cb => {
        targetDays.push(parseInt(cb.value, 10));
    });

    return {
        name: document.getElementById("habit-name").value.trim(),
        description: document.getElementById("habit-description").value.trim(),
        type: document.getElementById("habit-type").value,
        frequency: frequency,
        target_count: parseInt(document.getElementById("habit-target-count").value || "1", 10),
        target_days: targetDays,
        target_date: document.getElementById("habit-target-date").value || null,
        priority: document.getElementById("habit-priority").value,
        color: document.getElementById("habit-color").value,
        icon: document.getElementById("habit-icon").value.trim() || "fa-check"
    };
}

async function saveHabit(e) {
    e.preventDefault();
    hideFormMessage();

    const payload = collectFormData();

    if (!payload.name) {
        showFormMessage("Введите название привычки", "error");
        return;
    }

    const habitId = document.getElementById("habit-id").value;
    const isEdit = Boolean(habitId);

    const url = isEdit ? `/api/habits/${habitId}` : "/api/habits/";
    const method = isEdit ? "PUT" : "POST";

    try {
        const { response, data } = await safeFetchJSON(url, {
            method,
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        if (!response.ok || !data.success) {
            showFormMessage(data.message || "Ошибка сохранения", "error");
            return;
        }

        showFormMessage(data.message || "Сохранено", "success");

        setTimeout(async () => {
            closeModal();
            await loadAll();
        }, 300);
    } catch (error) {
        showFormMessage(error.message || "Ошибка соединения с сервером", "error");
    }
}

async function toggleCompleteHabit(habit) {
    const endpoint = habit.completed_today
        ? `/api/habits/${habit.id}/uncomplete`
        : `/api/habits/${habit.id}/complete`;

    try {
        const { response, data } = await safeFetchJSON(endpoint, { method: "POST" });

        if (!response.ok || !data.success) {
            alert(data.message || "Ошибка изменения статуса");
            return;
        }

        await loadAll();
    } catch (error) {
        alert(error.message || "Ошибка соединения с сервером");
    }
}

async function deleteHabit(habitId) {
    if (!confirm("Удалить привычку?")) return;

    try {
        const { response, data } = await safeFetchJSON(`/api/habits/${habitId}`, {
            method: "DELETE"
        });

        if (!response.ok || !data.success) {
            alert(data.message || "Ошибка удаления");
            return;
        }

        await loadAll();
    } catch (error) {
        alert(error.message || "Ошибка соединения с сервером");
    }
}

async function logout() {
    try {
        await safeFetchJSON("/auth/logout", { method: "POST" });
    } catch (e) {
        // ignore
    } finally {
        window.location.href = "/login";
    }
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
}

openCreateModalBtn?.addEventListener("click", () => {
    closeModal();
    modalTitle.textContent = "Новая привычка";
    openModal();
});

habitModalCloseBg?.addEventListener("click", closeModal);
habitModalCloseBtn?.addEventListener("click", closeModal);
habitCancelBtn?.addEventListener("click", closeModal);
habitForm?.addEventListener("submit", saveHabit);
frequencySelect?.addEventListener("change", updateFrequencyFields);
refreshAiBtn?.addEventListener("click", loadAI);
logoutBtn?.addEventListener("click", logout);

updateFrequencyFields();
loadAll();