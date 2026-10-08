import api from "./base";

export const authApi = {
  login: (data: any) => api.post("/auth/login", new URLSearchParams(data)),
  register: (data: any) => api.post("/auth/register", data),
};
