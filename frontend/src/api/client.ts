import axios from "axios";
import { getOrCreateCartSession } from "@/lib/utils";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export const api = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

export async function ensureCsrfCookie(): Promise<void> {
  if (!readCookie("csrftoken")) {
    try {
      await axios.get(`${API_BASE}/auth/csrf/`, { withCredentials: true });
    } catch {
      // ignore if backend unreachable during initial load
    }
  }
}

// Cleanup legacy localStorage tokens from older builds (tokens now live strictly in HttpOnly cookies)
if (typeof window !== "undefined") {
  localStorage.removeItem("kora_access_token");
  localStorage.removeItem("kora_refresh_token");
}

api.interceptors.request.use((config) => {
  config.headers["X-Cart-Session"] = getOrCreateCartSession();
  const method = (config.method || "get").toLowerCase();
  if (["post", "put", "patch", "delete"].includes(method)) {
    const csrfToken = readCookie("csrftoken");
    if (csrfToken) {
      config.headers["X-CSRFToken"] = csrfToken;
    }
  }
  return config;
});

let isRefreshing = false;
let pendingQueue: Array<(ok: boolean) => void> = [];

function resolveQueue(ok: boolean) {
  pendingQueue.forEach((cb) => cb(ok));
  pendingQueue = [];
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const url = original?.url || "";
    if (
      error.response?.status === 401 &&
      !original?._retry &&
      !url.includes("/auth/login/") &&
      !url.includes("/auth/register/") &&
      !url.includes("/auth/refresh/") &&
      !url.includes("/auth/me/")
    ) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          pendingQueue.push((ok) => {
            if (!ok) return reject(error);
            resolve(api(original));
          });
        });
      }
      original._retry = true;
      isRefreshing = true;
      try {
        await axios.post(`${API_BASE}/auth/refresh/`, {}, { withCredentials: true });
        resolveQueue(true);
        return api(original);
      } catch (refreshError) {
        resolveQueue(false);
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }
    return Promise.reject(error);
  }
);
