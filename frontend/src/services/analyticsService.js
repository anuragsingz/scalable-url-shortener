import { api } from "./api";

export const analyticsService = {
  async getOverview(params = {}) {
    const { data } = await api.get("/analytics/overview", { params });
    return data;
  },
  async getUrlAnalytics(urlId) {
    const { data } = await api.get(`/analytics/${urlId}`);
    return data;
  },
  async getUrlTimeline(urlId, params = {}) {
    const { data } = await api.get(`/analytics/${urlId}/timeline`, { params });
    return data;
  },
};
