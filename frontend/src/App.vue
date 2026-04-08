<template>
  <div class="app-shell">
    <!-- Apple glass navigation -->
    <nav v-if="auth.isAuthenticated" class="apple-nav">
      <div class="apple-nav-inner">
        <span class="apple-nav-logo">BotFund</span>

        <div class="apple-nav-links">
          <router-link to="/dashboard" class="apple-nav-link">Dashboard</router-link>
          <router-link to="/deposits"  class="apple-nav-link">Deposit</router-link>
          <router-link to="/withdraw"  class="apple-nav-link">Withdraw</router-link>
          <router-link v-if="auth.isAdmin" to="/admin" class="apple-nav-link apple-nav-link--admin">Admin</router-link>
        </div>

        <div class="apple-nav-actions">
          <span class="apple-nav-email">{{ auth.user?.email }}</span>
          <button class="apple-nav-signout" @click="auth.logout(); $router.push('/login')">
            Sign Out
          </button>
        </div>
      </div>
    </nav>

    <main :class="auth.isAuthenticated ? 'page-content' : 'page-content--full'">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from "vue";
import { useAuthStore } from "@/stores/auth";

const auth = useAuthStore();

onMounted(async () => {
  if (auth.isAuthenticated && !auth.user) {
    try { await auth.fetchMe(); } catch { auth.logout(); }
  }
});
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
  background: var(--apple-light);
}

/* ── Navigation ────────────────────────────────────────────────────────── */
.apple-nav {
  position: sticky;
  top: 0;
  z-index: 100;
  height: 48px;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
}

.apple-nav-inner {
  max-width: 1400px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.apple-nav-logo {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 1.0625rem;
  font-weight: 600;
  color: #fff;
  letter-spacing: -0.374px;
  flex: 0 0 auto;
}

.apple-nav-links {
  display: flex;
  align-items: center;
  gap: 28px;
}

.apple-nav-link {
  font-size: 0.75rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.85);
  text-decoration: none;
  letter-spacing: -0.12px;
  transition: color 0.15s;
}
.apple-nav-link:hover { color: #fff; }
.apple-nav-link.router-link-active { color: #fff; }

.apple-nav-link--admin {
  color: var(--apple-link-dark);
}
.apple-nav-link--admin:hover { color: #4db3ff; }

.apple-nav-actions {
  display: flex;
  align-items: center;
  gap: 16px;
  flex: 0 0 auto;
}

.apple-nav-email {
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.48);
  letter-spacing: -0.12px;
}

.apple-nav-signout {
  font-size: 0.75rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.85);
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  letter-spacing: -0.12px;
  transition: color 0.15s;
}
.apple-nav-signout:hover { color: #fff; }

/* ── Page content ──────────────────────────────────────────────────────── */
.page-content {
  margin: 4px auto;
  padding: 10px 10px;
  overflow: hidden;
}

.page-content--full {
  /* Login page — no constraint */
}
</style>
