const settingsForm = document.getElementById("settings-form");
const resetSettingsButton = document.getElementById("reset-settings-btn");
const logoutButton = document.getElementById("logout-btn");
const settingsMessage = document.getElementById("settings-message");

function showMessage(text, type = "success") {
    settingsMessage.textContent = text;
    settingsMessage.className = `alert ${type === "success" ? "alert-success" : "alert-error"}`;
    settingsMessage.classList.remove("hidden");
}

function hideMessage() {
    settingsMessage.classList.add("hidden");
}

async function logout() {
    try {
        await safeFetchJSON("/auth/logout", { method: "POST" });
    } catch (e) {
        console.error("Ошибка logout:", e);
    } finally {
        window.location.href = "/login";
    }
}

async function loadSettings() {
    hideMessage();

    try {
        const { response, data } = await safeFetchJSON("/api/settings/");
        if (!response.ok || !data.success) {
            throw new Error(data?.message || "Не удалось загрузить настройки");
        }

        const s = data.settings || {};

        // Устанавливаем значения только для РАБОТАЮЩИХ настроек
        if (s.default_habit_color) {
            document.getElementById("default_habit_color").value = s.default_habit_color;
        }

        if (s.default_habit_priority) {
            document.getElementById("default_habit_priority").value = s.default_habit_priority;
        }

        if (s.default_habit_type) {
            document.getElementById("default_habit_type").value = s.default_habit_type;
        }

    } catch (e) {
        console.error("Ошибка loadSettings:", e);
        showMessage(e.message || "Ошибка загрузки настроек", "error");
    }
}

async function saveSettings(event) {
    event.preventDefault();
    hideMessage();

    const payload = {
        default_habit_color: document.getElementById("default_habit_color").value,
        default_habit_priority: document.getElementById("default_habit_priority").value,
        default_habit_type: document.getElementById("default_habit_type").value
    };

    try {
        const { response, data } = await safeFetchJSON("/api/settings/", {
            method: "PUT",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        if (!response.ok || !data.success) {
            throw new Error(data?.message || "Не удалось сохранить настройки");
        }

        showMessage("Настройки успешно сохранены", "success");
    } catch (e) {
        console.error("Ошибка saveSettings:", e);
        showMessage(e.message || "Ошибка сохранения настроек", "error");
    }
}

async function resetSettings() {
    hideMessage();

    try {
        const { response, data } = await safeFetchJSON("/api/settings/reset", {
            method: "POST"
        });

        if (!response.ok || !data.success) {
            throw new Error(data?.message || "Не удалось сбросить настройки");
        }

        showMessage("Настройки сброшены", "success");
        await loadSettings();
    } catch (e) {
        console.error("Ошибка resetSettings:", e);
        showMessage(e.message || "Ошибка сброса настроек", "error");
    }
}

settingsForm?.addEventListener("submit", saveSettings);
resetSettingsButton?.addEventListener("click", resetSettings);
logoutButton?.addEventListener("click", logout);

document.addEventListener("DOMContentLoaded", loadSettings);