import axios, { type AxiosError } from "axios";
import { API_BASE_URL } from "../../app/config/env";

export const httpClient = axios.create({ baseURL: API_BASE_URL, timeout: 15000 });
httpClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("lab_access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing: Promise<string | null> | null = null;
httpClient.interceptors.response.use((response) => response, async (error: AxiosError) => {
  const original = error.config;
  if (error.response?.status !== 401 || !original || original.url?.includes("/auth/token") || original.headers["x-retried"]) {
    return Promise.reject(error);
  }
  const refresh = localStorage.getItem("lab_refresh_token");
  if (!refresh) return Promise.reject(error);
  refreshing ??= axios.post<{ access: string }>(`${API_BASE_URL}/auth/token/refresh/`, { refresh })
    .then(({ data }) => { localStorage.setItem("lab_access_token", data.access); return data.access; })
    .catch(() => { localStorage.removeItem("lab_access_token"); localStorage.removeItem("lab_refresh_token"); return null; })
    .finally(() => { refreshing = null; });
  const token = await refreshing;
  if (!token) return Promise.reject(error);
  original.headers["x-retried"] = "true";
  original.headers.Authorization = `Bearer ${token}`;
  return httpClient(original);
});
