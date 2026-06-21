import { useState } from "react";
import { api } from "../api/client.js";

const STAGE = { PHONE: "phone", CODE: "code", TWOFA: "twofa" };

export default function LoginForm({ onLoggedIn }) {
  const [stage, setStage] = useState(STAGE.PHONE);
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [hash, setHash] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function run(fn) {
    setError("");
    setLoading(true);
    try {
      await fn();
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const handleSendCode = () =>
    run(async () => {
      const res = await api.sendCode(phone.trim());
      if (res.already_authorized) {
        onLoggedIn(res.session_id);
        return;
      }
      setHash(res.phone_code_hash);
      setStage(STAGE.CODE);
    });

  const handleVerifyCode = () =>
    run(async () => {
      const res = await api.verifyCode(phone.trim(), code.trim(), hash);
      if (res.needs_2fa) {
        setStage(STAGE.TWOFA);
        return;
      }
      onLoggedIn(res.session_id);
    });

  const handleVerify2fa = () =>
    run(async () => {
      const res = await api.verify2fa(phone.trim(), password);
      onLoggedIn(res.session_id);
    });

  return (
    <div className="card">
      <div className="section-title">Telegram Login</div>
      <div className="section-sub">
        Akkauntingizga kirib, guruh va kanallaringizni boshqaring.
      </div>

      {error && <div className="alert error">{error}</div>}

      {stage === STAGE.PHONE && (
        <>
          <div className="field">
            <label>Telefon raqami (xalqaro format)</label>
            <input
              type="tel"
              placeholder="+998901234567"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSendCode()}
            />
          </div>
          <button className="btn" disabled={loading || !phone} onClick={handleSendCode}>
            {loading ? "Yuborilmoqda..." : "Kod yuborish"}
          </button>
        </>
      )}

      {stage === STAGE.CODE && (
        <>
          <div className="alert info">
            {phone} raqamiga Telegram orqali tasdiqlash kodi yuborildi.
          </div>
          <div className="field">
            <label>Tasdiqlash kodi</label>
            <input
              type="text"
              inputMode="numeric"
              placeholder="12345"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleVerifyCode()}
            />
          </div>
          <button className="btn" disabled={loading || !code} onClick={handleVerifyCode}>
            {loading ? "Tekshirilmoqda..." : "Tasdiqlash"}
          </button>
        </>
      )}

      {stage === STAGE.TWOFA && (
        <>
          <div className="alert info">
            Akkauntingizda 2FA yoqilgan. Iltimos, parolni kiriting.
          </div>
          <div className="field">
            <label>2FA paroli</label>
            <input
              type="password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleVerify2fa()}
            />
          </div>
          <button className="btn" disabled={loading || !password} onClick={handleVerify2fa}>
            {loading ? "Tekshirilmoqda..." : "Kirish"}
          </button>
        </>
      )}
    </div>
  );
}
