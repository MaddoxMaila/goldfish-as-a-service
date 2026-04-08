import { ref, onMounted, onUnmounted } from "vue";

export type LogLevel = "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL";

export interface LogLine {
  ts:      string;
  level:   LogLevel;
  logger:  string;
  message: string;
}

const MAX_LINES = 500;

export function useLogSocket() {
  const lines     = ref<LogLine[]>([]);
  const connected = ref(false);
  let ws: WebSocket | null = null;
  let pingInterval: ReturnType<typeof setInterval> | null = null;

  function connect() {
    const protocol = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${protocol}://${location.host}/ws/logs`);

    ws.onopen = () => {
      connected.value = true;
      pingInterval = setInterval(
        () => ws?.readyState === WebSocket.OPEN && ws.send("ping"),
        30_000,
      );
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data as string);
        if (msg.type === "log_line") {
          lines.value.push(msg.data as LogLine);
          if (lines.value.length > MAX_LINES) lines.value.shift();
        }
      } catch { /* ignore malformed */ }
    };

    ws.onclose = () => {
      connected.value = false;
      if (pingInterval) clearInterval(pingInterval);
      setTimeout(connect, 3_000);
    };

    ws.onerror = () => ws?.close();
  }

  onMounted(connect);

  onUnmounted(() => {
    if (pingInterval) clearInterval(pingInterval);
    ws?.close();
  });

  return { lines, connected };
}
