import { useEffect, useRef, useState } from "react";
import { api, openTransferSocket } from "../api/client.js";
import ProgressLog from "./ProgressLog.jsx";

export default function TransferPanel({ sessionId, source, target, onBack }) {
  const [delay, setDelay] = useState(30);
  const [limit, setLimit] = useState(40);
  const [skipBots, setSkipBots] = useState(true);
  const [skipDeleted, setSkipDeleted] = useState(true);
  const [status, setStatus] = useState({ logs: [] });
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);
  const [launched, setLaunched] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    const ws = openTransferSocket(setStatus);
    wsRef.current = ws;
    return () => ws.close();
  }, []);

  async function handleStart() {
    setError("");
    setStarting(true);
    try {
      await api.startTransfer({
        session_id: sessionId,
        source_id: source.id,
        target_id: target.id,
        delay: Number(delay),
        limit: Number(limit),
        skip_bots: skipBots,
        skip_deleted: skipDeleted,
        source_type: source.type === "contacts" ? "contacts" : "chat",
      });
      setLaunched(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setStarting(false);
    }
  }

  async function handleStop() {
    try {
      await api.stopTransfer();
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleResume() {
    setError("");
    try {
      await api.resumeTransfer();
      setLaunched(true);
    } catch (e) {
      setError(e.message);
    }
  }

  const running = status.running;
  // A run that this panel started; relevant only while mounted.
  const finished = launched && status.finished;
  const canResume = launched && status.can_resume;
  const started = running || launched;

  return (
    <div className="card">
      <div className="section-title">5️⃣ Ko'chirish Jarayoni</div>
      <div className="section-sub">
        <strong>{source.title}</strong> → <strong>{target.title}</strong>
      </div>

      {error && <div className="alert error">{error}</div>}
      {status.error && <div className="alert error">{status.error}</div>}

      <div className="alert info">
        ⚠️ Akkaunt xavfsizligi uchun har bir qo'shish orasida kamida 15-45 soniya
        kechikish tavsiya etiladi. Kuniga ~40 tadan oshirmang.
      </div>

      {!started && (
        <>
          <div className="row">
            <div className="field">
              <label>Kechikish (soniya)</label>
              <input
                type="number"
                min="10"
                value={delay}
                onChange={(e) => setDelay(e.target.value)}
              />
            </div>
            <div className="field">
              <label>Maksimal soni</label>
              <input
                type="number"
                min="1"
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
              />
            </div>
          </div>

          <div className="field">
            <label style={{ display: "flex", gap: "8px", alignItems: "center" }}>
              <input
                type="checkbox"
                style={{ width: "auto" }}
                checked={skipBots}
                onChange={(e) => setSkipBots(e.target.checked)}
              />
              Botlarni o'tkazib yuborish
            </label>
          </div>
          <div className="field">
            <label style={{ display: "flex", gap: "8px", alignItems: "center" }}>
              <input
                type="checkbox"
                style={{ width: "auto" }}
                checked={skipDeleted}
                onChange={(e) => setSkipDeleted(e.target.checked)}
              />
              O'chirilgan akkauntlarni o'tkazib yuborish
            </label>
          </div>

          <div className="btn-row">
            <button className="btn secondary" onClick={onBack}>
              ← Orqaga
            </button>
            <button className="btn" disabled={starting} onClick={handleStart}>
              {starting ? "Boshlanmoqda..." : "🚀 START"}
            </button>
          </div>
        </>
      )}

      {started && (
        <>
          <ProgressLog status={status} />
          <div className="spacer" />
          {running && (
            <button className="btn danger" onClick={handleStop}>
              ⏹ STOP
            </button>
          )}
          {canResume && (
            <div className="btn-row">
              <button className="btn secondary" onClick={onBack}>
                Yangi ko'chirish
              </button>
              <button className="btn" onClick={handleResume}>
                ▶ Davom ettirish
              </button>
            </div>
          )}
          {finished && !canResume && (
            <button className="btn secondary" onClick={onBack}>
              ← Yangi ko'chirish
            </button>
          )}
        </>
      )}
    </div>
  );
}
