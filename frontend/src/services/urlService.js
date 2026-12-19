import { api } from "./api";

export const urlService = {
  async createPublic(payload) {
    const { data } = await api.post("/urls/public", payload);
    return data;
  },
  async create(payload) {
    const { data } = await api.post("/urls", payload);
    return data;
  },
  async list(params = {}) {
    const { data } = await api.get("/urls", { params });
    return data;
  },
  async get(id) {
    const { data } = await api.get(`/urls/${id}`);
    return data;
  },
  async update(id, payload) {
    const { data } = await api.put(`/urls/${id}`, payload);
    return data;
  },
  async remove(id) {
    await api.delete(`/urls/${id}`);
  },
};
