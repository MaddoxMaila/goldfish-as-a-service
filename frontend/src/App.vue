<template>
  <div class="app-shell">
    <!-- Apple glass navigation — desktop + mobile top bar -->
    <nav v-if="auth.isAuthenticated" class="apple-nav">
      <div class="apple-nav-inner">
        <span class="apple-nav-logo">BotFund</span>

        <!-- Desktop nav links (hidden on mobile) -->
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

    <!-- Mobile bottom tab bar -->
    <nav v-if="auth.isAuthenticated" class="mobile-tab-bar" aria-label="Navigation">
      <router-link to="/dashboard" class="tab-item">
        <svg class="tab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <rect x="3" y="3" width="7" height="7" rx="1.5"/>
          <rect x="14" y="3" width="7" height="7" rx="1.5"/>
          <rect x="3" y="14" width="7" height="7" rx="1.5"/>
          <rect x="14" y="14" width="7" height="7" rx="1.5"/>
        </svg>
        <span class="tab-label">Dashboard</span>
      </router-link>
      <router-link to="/deposits" class="tab-item">
        <svg class="tab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="12" cy="12" r="9"/>
          <path d="M12 8v8M8 12l4 4 4-4"/>
        </svg>
        <span class="tab-label">Deposit</span>
      </router-link>
      <router-link to="/withdraw" class="tab-item">
        <svg class="tab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <circle cx="12" cy="12" r="9"/>
          <path d="M12 16V8M8 12l4-4 4 4"/>
        </svg>
        <span class="tab-label">Withdraw</span>
      </router-link>
      <router-link v-if="auth.isAdmin" to="/admin" class="tab-item tab-item--admin">
        <svg class="tab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M12 2l2.5 5.5L21 9l-4.5 4.5L17.5 21 12 18l-5.5 3 1-7.5L3 9l6.5-1.5L12 2z"/>
        </svg>
        <span class="tab-label">Admin</span>
      </router-link>
    </nav>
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

/* ── Mobile bottom tab bar ─────────────────────────────────────────────── */
.mobile-tab-bar {
  display: none; /* hidden on desktop */
}

@media (max-width: 768px) {
  .apple-nav-links  { display: none; }
  .apple-nav-email  { display: none; }

  .page-content {
    padding: 10px 12px;
    padding-bottom: calc(68px + env(safe-area-inset-bottom, 0px));
    overflow: visible;
  }

  .mobile-tab-bar {
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 200;
    height: calc(56px + env(safe-area-inset-bottom, 0px));
    padding-bottom: env(safe-area-inset-bottom, 0px);
    background: rgba(249, 249, 249, 0.92);
    backdrop-filter: saturate(180%) blur(20px);
    -webkit-backdrop-filter: saturate(180%) blur(20px);
    border-top: 0.5px solid rgba(0, 0, 0, 0.12);
    align-items: stretch;
  }

  .tab-item {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 3px;
    text-decoration: none;
    color: rgba(0, 0, 0, 0.4);
    padding-top: 8px;
    transition: color 0.15s;
  }

  .tab-item.router-link-active {
    color: var(--apple-blue);
  }

  .tab-item--admin.router-link-active {
    color: var(--apple-link-dark);
  }

  .tab-icon {
    width: 24px;
    height: 24px;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .tab-label {
    font-size: 0.625rem;
    font-weight: 500;
    letter-spacing: -0.1px;
  }
}
</style>
