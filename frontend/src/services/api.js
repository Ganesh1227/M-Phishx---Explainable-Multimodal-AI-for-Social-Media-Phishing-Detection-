import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 15000,
});

export const analyzeFull = (payload) => api.post("/analyze", payload);
export const analyzeMessage = (message) => api.post("/analyze/message", { message });
export const analyzeUrl = (url) => api.post("/analyze/url", { url });
export const analyzeProfile = (profile) => api.post("/analyze/profile", { profile });
export const getAnalysis = (id) => api.get(`/analysis/${id}`);
export const getHistory = (params) => api.get("/analysis/history", { params });
export const getDashboardSummary = () => api.get("/dashboard/summary");
export const getModelStatus = () => api.get("/model/status");
export const getResearchReport = () => api.get("/research/evaluate");
export const getHealth = () => api.get("/health");

export default api;
