// Thin wrapper around the backend REST + WebSocket API.

async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `So'rov xatosi (${res.status})`);
  }
  return data;
}

export const api = {
  sendCode: (phone) =>
    request("/api/auth/send-code", {
      method: "POST",
      body: JSON.stringify({ phone }),
    }),

  verifyCode: (phone, code, phone_code_hash) =>
    request("/api/auth/verify-code", {
      method: "POST",
      body: JSON.stringify({ phone, code, phone_code_hash }),
    }),

  verify2fa: (phone, password) =>
    request("/api/auth/verify-2fa", {
      method: "POST",
      body: JSON.stringify({ phone, password }),
    }),

  logout: (session_id) =>
    request("/api/auth/logout", {
      method: "POST",
      body: JSON.stringify({ session_id }),
    }),

  getChats: (session_id) =>
    request(`/api/chats?session_id=${encodeURIComponent(session_id)}`),

  getContactsCount: (session_id) =>
    request(`/api/contacts/count?session_id=${encodeURIComponent(session_id)}`),

  startTransfer: (payload) =>
    request("/api/transfer/start", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  stopTransfer: () => request("/api/transfer/stop", { method: "POST" }),

  resumeTransfer: () => request("/api/transfer/resume", { method: "POST" }),

  getStatus: () => request("/api/transfer/status"),
};

export function openTransferSocket(onMessage) {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws/transfer`);
  ws.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data);
      if (!data.keepalive) onMessage(data);
    } catch {
      /* ignore malformed frames */
    }
  };
  return ws;
}
