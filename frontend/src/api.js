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


function authHeaders() {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;
  return headers;
}

// Autentifikatsiyali faylni yuklab olish (brauzer havolasi token yubormaydi)
export async function downloadFile(path, filename) {
  const response = await fetch(`/api${path}`, { headers: authHeaders() });
  if (!response.ok) throw new Error(`Yuklab bo‘lmadi (${response.status})`);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Multipart fayl yuklash
export async function uploadFile(path, file) {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`/api${path}`, { method: "POST", headers: authHeaders(), body: form });
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const error = new Error(buildMessage(data) || `Xatolik (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return data;
}
