import { createApp } from "vue";
import { createPinia } from "pinia";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
import "./style.css";

import Login          from "./pages/Login.vue";
import Dashboard      from "./pages/Dashboard.vue";
import AdminDashboard from "./pages/admin/AdminDashboard.vue";
import { useAuthStore } from "./stores/auth";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/",          redirect: "/dashboard" },
    { path: "/login",     component: Login,          meta: { public: true } },
    { path: "/dashboard", component: Dashboard,       meta: { requiresAuth: true } },
    { path: "/admin",     component: AdminDashboard,  meta: { requiresAuth: true, requiresAdmin: true } },
  ],
});

router.beforeEach((to) => {
  const auth = useAuthStore();
  if (!to.meta.public && !auth.isAuthenticated) return "/login";
  if (to.meta.requiresAdmin && !auth.isAdmin) return "/dashboard";
});

const app = createApp(App);
app.use(createPinia());
app.use(router);
app.mount("#app");
