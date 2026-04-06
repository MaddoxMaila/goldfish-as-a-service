<template>
  <div class="login-page">
    <!-- Hero section — full black -->
    <section class="login-hero">
      <h1 class="login-hero-title">BotFund</h1>
      <p class="login-hero-sub">Algorithmic trading, shared returns.</p>
    </section>

    <!-- Form section — dark surface -->
    <section class="login-form-section">
      <div class="login-card">
        <!-- Mode toggle -->
        <div class="mode-toggle">
          <button
            class="mode-btn"
            :class="{ 'mode-btn--active': mode === 'login' }"
            @click="mode = 'login'"
          >Sign In</button>
          <button
            class="mode-btn"
            :class="{ 'mode-btn--active': mode === 'register' }"
            @click="mode = 'register'"
          >Create Account</button>
        </div>

        <form @submit.prevent="submit" class="login-form">
          <div class="field">
            <label class="field-label">Email</label>
            <input
              v-model="email"
              type="email"
              required
              class="field-input"
              placeholder="you@example.com"
            />
          </div>

          <div class="field">
            <label class="field-label">Password</label>
            <input
              v-model="password"
              type="password"
              required
              class="field-input"
              placeholder="••••••••"
            />
          </div>

          <p v-if="error" class="login-error">{{ error }}</p>

          <button type="submit" :disabled="loading" class="apple-btn-primary login-submit">
            {{ loading ? "Please wait…" : mode === "login" ? "Sign In" : "Create Account" }}
          </button>
        </form>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router   = useRouter();
const auth     = useAuthStore();
const mode     = ref<"login" | "register">("login");
const email    = ref("");
const password = ref("");
const loading  = ref(false);
const error    = ref("");

async function submit() {
  error.value   = "";
  loading.value = true;
  try {
    if (mode.value === "login") {
      await auth.login(email.value, password.value);
      router.push(auth.isAdmin ? "/admin" : "/dashboard");
    } else {
      await auth.register(email.value, password.value);
      mode.value  = "login";
      error.value = "Account created — please sign in.";
    }
  } catch (e: any) {
    error.value = e.response?.data?.detail ?? "Something went wrong";
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background: var(--apple-black);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  gap: 48px;
}

/* ── Hero ────────────────────────────────────────────────────────────── */
.login-hero {
  text-align: center;
}

.login-hero-title {
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 3.5rem;
  font-weight: 600;
  line-height: 1.07;
  letter-spacing: -0.28px;
  color: #fff;
  margin: 0 0 12px;
}

.login-hero-sub {
  font-size: 1.3125rem;
  font-weight: 400;
  line-height: 1.19;
  letter-spacing: 0.231px;
  color: rgba(255, 255, 255, 0.72);
  margin: 0;
  font-family: "SF Pro Display", "Helvetica Neue", Helvetica, Arial, sans-serif;
}

/* ── Card ────────────────────────────────────────────────────────────── */
.login-form-section {
  width: 100%;
  max-width: 420px;
}

.login-card {
  background: var(--apple-surface-1);
  border-radius: 8px;
  padding: 40px 36px;
  box-shadow: var(--apple-shadow);
}

/* ── Mode toggle ─────────────────────────────────────────────────────── */
.mode-toggle {
  display: flex;
  background: rgba(255, 255, 255, 0.08);
  border-radius: 8px;
  padding: 3px;
  margin-bottom: 32px;
}

.mode-btn {
  flex: 1;
  padding: 8px 12px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: rgba(255, 255, 255, 0.48);
  font-size: 0.875rem;
  font-weight: 400;
  letter-spacing: -0.224px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
}

.mode-btn--active {
  background: var(--apple-blue);
  color: #fff;
}

/* ── Form ────────────────────────────────────────────────────────────── */
.login-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-label {
  font-size: 0.75rem;
  font-weight: 400;
  color: rgba(255, 255, 255, 0.48);
  letter-spacing: -0.12px;
}

.field-input {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 8px;
  padding: 12px 16px;
  color: #fff;
  font-size: 1.0625rem;
  font-family: "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
  letter-spacing: -0.374px;
  outline: none;
  transition: border-color 0.15s;
  width: 100%;
}

.field-input::placeholder {
  color: rgba(255, 255, 255, 0.28);
}

.field-input:focus {
  border-color: var(--apple-blue);
}

.login-error {
  font-size: 0.875rem;
  color: #ff6b6b;
  letter-spacing: -0.224px;
  margin: 0;
}

.login-submit {
  width: 100%;
  padding: 12px 20px;
  font-size: 1.0625rem;
  justify-content: center;
}
</style>
