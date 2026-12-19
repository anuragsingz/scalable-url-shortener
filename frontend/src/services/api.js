import axios from "axios";

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
export const SHORT_BASE_URL = (import.meta.env.VITE_SHORT_BASE_URL || API_BASE_URL).replace(
  /\/$/,
  ""
);

const TOKEN_STORAGE_KEY = "sniplink_access_token";

export const tokenStorage = {
  get: () => {
    try {
      return localStorage.getItem(TOKEN_STORAGE_KEY);
    } catch {
      return null;
    }
  },
  set: (token) => {
    try {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } catch {
      // Ignore storage quota / privacy mode errors
    }
  },
  clear: () => {
    try {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    } catch {
      // Ignore
    }
  },
};

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = tokenStorage.get();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Emit an auth-expired event on 401 so AuthContext cleanly resets session
    if (error.response?.status === 401 && tokenStorage.get()) {
      const reqUrl = error.config?.url || "";
      if (!reqUrl.includes("/auth/login") && !reqUrl.includes("/auth/register")) {
        tokenStorage.clear();
        window.dispatchEvent(new CustomEvent("sniplink:unauthorized"));
      }
    }
    return Promise.reject(error);
  }
);

export function getApiErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  return (
    error?.response?.data?.error?.message ||
    error?.response?.data?.detail ||
    error?.message ||
    fallback
  );
}
