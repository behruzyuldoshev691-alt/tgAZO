import { useMemo, useState } from "react";

function typeLabel(type) {
  return (
    {
      group: "Guruh",
      supergroup: "Superguruh",
      channel: "Kanal",
      contacts: "Kontaktlar",
    }[type] || type
  );
}

export default function ChatList({
  chats,
  loading,
  selectedId,
  onSelect,
  excludeId = null,
}) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return chats
      .filter((c) => c.id !== excludeId)
      .filter((c) => !q || c.title.toLowerCase().includes(q));
  }, [chats, query, excludeId]);

  if (loading) {
    return (
      <div className="chat-grid">
        {Array.from({ length: 5 }).map((_, i) => (
          <div className="skeleton" key={i} />
        ))}
      </div>
    );
  }

  return (
    <>
      <div className="search">
        <input
          placeholder="🔍 Qidirish..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>
      <div className="chat-grid">
        {filtered.length === 0 && (
          <div className="muted" style={{ padding: "20px", textAlign: "center" }}>
            Chat topilmadi.
          </div>
        )}
        {filtered.map((c) => (
          <div
            key={c.id}
            className={`chat-item ${selectedId === c.id ? "selected" : ""}`}
            onClick={() => onSelect(c)}
          >
            <div className="avatar">
              {c.type === "contacts" ? "📇" : (c.title || "?").charAt(0).toUpperCase()}
            </div>
            <div className="chat-meta">
              <div className="title">{c.title}</div>
              <div className="sub">
                {c.members != null
                  ? `${c.members.toLocaleString()} ${c.type === "contacts" ? "kontakt" : "a'zo"}`
                  : c.type === "contacts"
                  ? "barcha kontaktlar"
                  : "a'zolar soni noma'lum"}
                {c.is_admin ? " · admin" : ""}
              </div>
            </div>
            <span className="badge">{typeLabel(c.type)}</span>
          </div>
        ))}
      </div>
    </>
  );
}
