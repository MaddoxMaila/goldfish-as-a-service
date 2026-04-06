import { defineStore } from "pinia";
import { ref, computed } from "vue";
import axios from "axios";
import type { User } from "@/types";

export const useAuthStore = defineStore("auth", () => {
  const accessToken  = ref<string | null>(localStorage.getItem("access_token"));
  const refreshToken = ref<string | null>(localStorage.getItem("refresh_token"));
  const user         = ref<User | null>(null);

  const isAuthenticated = computed(() => !!accessToken.value);
  const isAdmin         = computed(() => user.value?.role === "admin");

  async function login(email: string, password: string) {
    const { data } = await axios.post("/api/v1/auth/login", { email, password });
    _setTokens(data.access_token, data.refresh_token);
    await fetchMe();
  }

  async function register(email: string, password: string) {
    await axios.post("/api/v1/auth/register", { email, password });
  }

  async function refresh() {
    if (!refreshToken.value) throw new Error("No refresh token");
    const { data } = await axios.post("/api/v1/auth/refresh", {
      refresh_token: refreshToken.value,
    });
    _setTokens(data.access_token, data.refresh_token);
  }

  async function logout() {
    try {
      if (refreshToken.value) {
        await axios.post("/api/v1/auth/logout", { refresh_token: refreshToken.value });
      }
    } finally {
      _clearTokens();
    }
  }

  async function fetchMe() {
    const { data } = await axios.get("/api/v1/auth/me", {
      headers: { Authorization: `Bearer ${accessToken.value}` },
    });
    user.value = data;
  }

  function _setTokens(access: string, refresh: string) {
    accessToken.value  = access;
    refreshToken.value = refresh;
    localStorage.setItem("access_token",  access);
    localStorage.setItem("refresh_token", refresh);
  }

  function _clearTokens() {
    accessToken.value  = null;
    refreshToken.value = null;
    user.value         = null;
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
  }

  return { accessToken, refreshToken, user, isAuthenticated, isAdmin, login, register, refresh, logout, fetchMe };
});
