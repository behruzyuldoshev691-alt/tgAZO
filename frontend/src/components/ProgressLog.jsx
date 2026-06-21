import { useEffect, useRef } from "react";

export default function ProgressLog({ status }) {
  const logRef = useRef(null);

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [status.logs]);

  const { total = 0, added = 0, failed = 0, skipped = 0, remaining = 0, percent = 0 } =
    status;

  return (
    <div>
      <div className="stats">
        <div className="stat">
          <div className="num">{total}</div>
          <div className="lbl">Jami</div>
        </div>
        <div className="stat added">
          <div className="num">{added}</div>
          <div className="lbl">Qo'shildi</div>
        </div>
        <div className="stat failed">
          <div className="num">{failed + skipped}</div>
          <div className="lbl">Xato/O'tkazildi</div>
        </div>
        <div className="stat remaining">
          <div className="num">{remaining}</div>
          <div className="lbl">Qolgan</div>
        </div>
      </div>

      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${percent}%` }} />
      </div>
      <div className="progress-label">{percent}%</div>

      <div className="log" ref={logRef}>
        {(status.logs || []).length === 0 && (
          <div className="muted">Loglar shu yerda ko'rinadi...</div>
        )}
        {(status.logs || []).map((l, i) => (
          <div className={`log-line ${l.status}`} key={i}>
            {l.message}
          </div>
        ))}
      </div>
    </div>
  );
}
