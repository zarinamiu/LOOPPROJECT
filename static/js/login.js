const loginForm = document.getElementById("login-form");
const errorMessage = document.getElementById("error-message");
const successMessage = document.getElementById("success-message");

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
    successMessage.classList.add("hidden");
}

function showSuccess(message) {
    successMessage.textContent = message;
    successMessage.classList.remove("hidden");
    errorMessage.classList.add("hidden");
}

loginForm?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value.trim();

    errorMessage.classList.add("hidden");
    successMessage.classList.add("hidden");

    try {
        const response = await fetch("/auth/login", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            showError(data.message || "Ошибка входа");
            return;
        }

        showSuccess(data.message || "Успешный вход");
        setTimeout(() => {
            window.location.href = data.redirect || "/dashboard";
        }, 500);
    } catch (error) {
        showError("Ошибка соединения с сервером");
    }
});