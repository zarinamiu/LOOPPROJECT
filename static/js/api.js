async function safeFetchJSON(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options
    });

    const contentType = response.headers.get("content-type") || "";
    const text = await response.text();
    const lowerText = text.toLowerCase();

    const looksLikeHTML =
        contentType.includes("text/html") ||
        lowerText.includes("<!doctype html") ||
        lowerText.includes("<html");

    if (looksLikeHTML) {
        const redirectedToLogin =
            response.redirected &&
            response.url &&
            response.url.includes("/login");

        if (redirectedToLogin || response.status === 401 || response.status === 403) {
            window.location.href = "/login";
            throw new Error("Требуется повторный вход");
        }

        if (response.status === 404) {
            throw new Error(`Маршрут ${url} не найден (404)`);
        }

        if (response.status >= 500) {
            throw new Error(`Ошибка сервера (${response.status})`);
        }

        throw new Error(`Сервер вернул не JSON, а HTML для ${url}`);
    }

    let data;
    try {
        data = text ? JSON.parse(text) : {};
    } catch (e) {
        throw new Error(`Некорректный JSON от ${url}`);
    }

    if ((response.status === 401 || response.status === 403) && !data.success) {
        window.location.href = "/login";
        throw new Error(data.message || "Требуется повторный вход");
    }

    return { response, data };
}