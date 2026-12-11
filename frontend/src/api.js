const TOKEN_KEY = "taskflow_token";

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* localStorage ishlamasa ham ilova ishlaydi */
  }
}

function buildMessage(data) {
  if (!data) return "";
  if (data.detail) return String(data.detail);
  return Object.entries(data)
    .map(([field, value]) => `${field}: ${Array.isArray(value) ? value.join(" ") : value}`)
    .join("; ");
}

export function buildQuery(query) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query || {})) {
    if (value !== "" && value !== null && value !== undefined && value !== false) {
      params.append(key, value === true ? "1" : value);
    }
  }
  return params.toString();
}

export async function api(path, { method = "GET", body, query } = {}) {
  let url = `/api${path}`;
  const qs = buildQuery(query);
  if (qs) url += `?${qs}`;

  const headers = { Accept: "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(url, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 204) return null;
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (response.status === 401 && !path.startsWith("/auth/login")) {
    // Sessiya tugagan: qayta kirishga yo‘naltiramiz
    setToken(null);
    if (typeof window !== "undefined" && window.location.pathname !== "/login") {
      window.location.assign("/login");
    }
  }
  if (!response.ok) {
    const error = new Error(buildMessage(data) || `Xatolik (${response.status})`);
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}
