import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Auto-logout on 401
api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// ── Auth ────────────────────────────────────────────────────────────────
export const login = (email: string, password: string) =>
  api.post<{ access_token: string }>("/auth/login", { email, password });

// ── Projects ─────────────────────────────────────────────────────────────
export const getProjects = (page = 1) =>
  api.get(`/projects/?page=${page}&page_size=20`);

export const createProject = (data: { name: string; description?: string }) =>
  api.post("/projects/", data);

export const deleteProject = (id: number) => api.delete(`/projects/${id}`);

// ── Tasks ─────────────────────────────────────────────────────────────────
export const getTasks = (params: {
  project_id?: number;
  status?: string;
  assigned_to?: number;
  page?: number;
}) => api.get("/tasks/", { params: { page_size: 20, page: 1, ...params } });

export const createTask = (data: {
  title: string;
  description?: string;
  project_id: number;
  assigned_to?: number;
  due_date?: string;
  status?: string;
}) => api.post("/tasks/", data);

export const updateTaskStatus = (id: number, status: string) =>
  api.patch(`/tasks/${id}/status`, { status });

export const assignTask = (id: number, assigned_to: number) =>
  api.post(`/tasks/${id}/assign`, { assigned_to });

export const deleteTask = (id: number) => api.delete(`/tasks/${id}`);

// ── Users ─────────────────────────────────────────────────────────────────
export const getUsers = () => api.get("/users/?page_size=100");
export const getMe = () => api.get("/users/me");
