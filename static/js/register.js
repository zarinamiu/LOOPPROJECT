const registerForm = document.getElementById("register-form");
const registerError = document.getElementById("error-message");
const registerSuccess = document.getElementById("success-message");

function showRegisterError(message) {
    registerError.textContent = message;
    registerError.classList.remove("hidden");
    registerSuccess.classList.add("hidden");
}

function showRegisterSuccess(message) {
    registerSuccess.textContent = message;
    registerSuccess.classList.remove("hidden");
    registerError.classList.add("hidden");
}

registerForm?.addEventListener("submit", async (e) => {
    e.preventDefault();

    const username = document.getElementById("username").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value.trim();
    const passwordConfirm = document.getElementById("password_confirm").value.trim();

    if (password !== passwordConfirm) {
        showRegisterError("Пароли не совпадают");
        return;
    }

    try {
        const response = await fetch("/auth/register", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({ username, email, password })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            showRegisterError(data.message || "Ошибка регистрации");
            return;
        }

        showRegisterSuccess(data.message || "Регистрация успешна");
        setTimeout(() => {
            window.location.href = data.redirect || "/login";
        }, 700);
    } catch (error) {
        showRegisterError("Ошибка соединения с сервером");
    }
});