import { useEffect, useState } from "react";
import { api } from "./api/client.js";
import LoginForm from "./components/LoginForm.jsx";
import StepWizard from "./components/StepWizard.jsx";
import ChatList from "./components/ChatList.jsx";
import TransferPanel from "./components/TransferPanel.jsx";

const STEP = { LOGIN: 1, CHATS: 2, SOURCE: 3, TARGET: 4, TRANSFER: 5 };

const CONTACTS_SOURCE = {
  id: 0,
  title: "Mening kontaktlarim",
  type: "contacts",
  members: null,
};

export default function App() {
  const [sessionId, setSessionId] = useState(() => localStorage.getItem("tg_session"));
  const [step, setStep] = useState(sessionId ? STEP.SOURCE : STEP.LOGIN);
  const [chats, setChats] = useState([]);
  const [contactsCount, setContactsCount] = useState(null);
  const [loadingChats, setLoadingChats] = useState(false);
  const [error, setError] = useState("");
  const [source, setSource] = useState(null);
  const [target, setTarget] = useState(null);

  useEffect(() => {
    if (sessionId) loadChats(sessionId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

  async function loadChats(sid) {
    setError("");
    setLoadingChats(true);
    try {
      const res = await api.getChats(sid);
      setChats(res.chats || []);
    } catch (e) {
      // An invalid/expired session means we must log in again.
      if (/auth|session|not authenticated/i.test(e.message)) {
        localStorage.removeItem("tg_session");
        setSessionId(null);
        setStep(STEP.LOGIN);
        setError("Sessiya tugagan yoki yaroqsiz. Iltimos, qaytadan kiring.");
        setLoadingChats(false);
        return;
      }
      setError(e.message);
    } finally {
      setLoadingChats(false);
    }
    // Contacts count is best-effort; don't block the chat list on it.
    try {
      const res = await api.getContactsCount(sid);
      setContactsCount(res.count);
    } catch {
      setContactsCount(null);
    }
  }

  function handleLoggedIn(sid) {
    localStorage.setItem("tg_session", sid);
    setSessionId(sid);
    setStep(STEP.SOURCE);
  }

  async function handleLogout() {
    try {
      if (sessionId) await api.logout(sessionId);
    } catch {
      /* ignore */
    }
    localStorage.removeItem("tg_session");
    setSessionId(null);
    setChats([]);
    setSource(null);
    setTarget(null);
    setStep(STEP.LOGIN);
  }

  return (
    <div className="app">
      <div className="brand">
        <h1>TGazo</h1>
        <p>Telegram a'zo ko'chirish tizimi</p>
      </div>

      {sessionId && <StepWizard current={step} />}

      {error && <div className="alert error">{error}</div>}

      {step === STEP.LOGIN && <LoginForm onLoggedIn={handleLoggedIn} />}

      {step === STEP.SOURCE && (
        <div className="card">
          <div className="section-title">3️⃣ Manba tanlash</div>
          <div className="section-sub">
            A'zolarni qayerdan olmoqchisiz? Guruh, kanal yoki kontaktlaringizni tanlang.
          </div>
          <ChatList
            chats={[{ ...CONTACTS_SOURCE, members: contactsCount }, ...chats]}
            loading={loadingChats}
            selectedId={source?.id}
            onSelect={setSource}
          />
          <div className="spacer" />
          <div className="btn-row">
            <button className="btn secondary" onClick={handleLogout}>
              Chiqish
            </button>
            <button
              className="btn"
              disabled={!source}
              onClick={() => setStep(STEP.TARGET)}
            >
              Keyingi →
            </button>
          </div>
        </div>
      )}

      {step === STEP.TARGET && (
        <div className="card">
          <div className="section-title">4️⃣ Maqsad tanlash</div>
          <div className="section-sub">
            A'zolarni qayerga qo'shmoqchisiz? Manbadan boshqa chatni tanlang.
          </div>
          <ChatList
            chats={chats}
            loading={loadingChats}
            selectedId={target?.id}
            onSelect={setTarget}
            excludeId={source?.id}
          />
          <div className="spacer" />
          <div className="btn-row">
            <button className="btn secondary" onClick={() => setStep(STEP.SOURCE)}>
              ← Orqaga
            </button>
            <button
              className="btn"
              disabled={!target}
              onClick={() => setStep(STEP.TRANSFER)}
            >
              Keyingi →
            </button>
          </div>
        </div>
      )}

      {step === STEP.TRANSFER && source && target && (
        <TransferPanel
          sessionId={sessionId}
          source={source}
          target={target}
          onBack={() => {
            setStep(STEP.SOURCE);
            setTarget(null);
          }}
        />
      )}
    </div>
  );
}
