# 🚀 Telegram A'zo Ko'chirish Tizimi — Mukammal Amalga Oshirish Rejasi

## Loyiha Tavsifi

Foydalanuvchi veb-sayt orqali Telegram akkauntiga login qiladi → o'zi qo'shilgan barcha guruh va kanallar ro'yxatini ko'radi → **manba** (a'zolarni olish uchun) guruh/kanalni tanlaydi → **maqsad** (a'zolarni qo'shish uchun) guruh/kanalni tanlaydi → **"Start"** tugmasini bosadi → a'zolar avtomatik ko'chiriladi, jarayon real-time ko'rsatiladi.

---

## ⚠️ Muhim Telegram Cheklovlari

> [!WARNING]
> **Akkaunt xavfsizligi:** Telegram bitta akkauntdan kuniga ~50 ta odamni guruhga qo'shishga ruxsat beradi. Bundan oshsa akkaunt vaqtincha yoki butunlay bloklanadi (SpamBlock). Har bir qo'shish orasida 15-45 soniya kutish **majburiy**.

> [!CAUTION]
> **Kanal cheklovlari:** Kanalda boshqa a'zolarni ko'rish faqat **admin** uchun mumkin. Oddiy a'zo kanal a'zolarini ko'ra olmaydi. Kanalga a'zo qo'shish ham faqat admin uchun va dastlabki 200 ta a'zo uchun ishlaydi.

> [!IMPORTANT]
> **Guruh cheklovlari:** Guruhga odam qo'shish uchun "Add Members" huquqi kerak. Ba'zi foydalanuvchilar privacy sozlamalarida "Nobody can add me to groups" qo'ygan bo'lishi mumkin — ular qo'shilmaydi.

---

## 🏗 Arxitektura

```mermaid
graph TB
    subgraph Frontend["Frontend (React + Vite)"]
        A[Login Sahifasi] --> B[Dashboard]
        B --> C[Manba Tanlash]
        C --> D[Maqsad Tanlash]
        D --> E[Ko'chirish Jarayoni]
    end

    subgraph Backend["Backend (Python FastAPI)"]
        F[Auth API] --> G[Telethon Client]
        H[Chats API] --> G
        I[Transfer API] --> G
        J[WebSocket] --> I
    end

    Frontend -->|REST API + WebSocket| Backend
    G -->|MTProto| K[Telegram Servers]
```

### Texnologiyalar

| Qism | Texnologiya | Sabab |
|------|-------------|-------|
| **Backend** | Python 3.13 + FastAPI | Tezkor API, async qo'llab-quvvatlash |
| **Telegram API** | Telethon | MTProto protokoli, to'liq user API |
| **Frontend** | React + Vite | Tez, zamonaviy SPA |
| **Dizayn** | Custom CSS (Dark Glassmorphism) | Premium ko'rinish |
| **Real-time** | WebSocket (FastAPI) | Jonli progress ko'rsatish |
| **Ma'lumotlar** | Telethon session fayllar | Login sessiyalarini saqlash |

---

## 📱 Foydalanuvchi Oqimi (User Flow) — 5 Bosqich

```mermaid
flowchart LR
    S1["1️⃣ Login\nTelefon raqam\n+ Kod + 2FA"] 
    S2["2️⃣ Chatlar\nGuruh va kanallar\nro'yxati"]
    S3["3️⃣ Manba\nA'zolarni olish\nuchun tanlash"]
    S4["4️⃣ Maqsad\nA'zolarni qo'shish\nuchun tanlash"]
    S5["5️⃣ Start\nKo'chirish jarayoni\n+ Progress"]
    
    S1 --> S2 --> S3 --> S4 --> S5
```

### 1️⃣ Login Bosqichi
- Foydalanuvchi **telefon raqamini** kiritadi (xalqaro formatda: +998...)
- Telegram o'sha raqamga **tasdiqlash kodi** yuboradi
- Foydalanuvchi kodni kiritadi
- Agar **2FA (Two-Factor Auth)** yoqilgan bo'lsa — parol so'raladi
- Muvaffaqiyatli login → Dashboard sahifasiga o'tadi

### 2️⃣ Dashboard — Chatlar Ro'yxati
- Login bo'lgandan keyin foydalanuvchi a'zo bo'lgan **barcha guruh va kanallar** yuklanadi
- Har birida ko'rsatiladi: **nomi**, **turi** (guruh/kanal/superguruh), **a'zolar soni**, **avatar**
- Qidiruv (search/filter) funksiyasi

### 3️⃣ Manba (Source) Tanlash
- Foydalanuvchi **a'zolarni qayerdan olmoqchi** — shu guruh/kanalni tanlaydi
- Tanlagandan keyin a'zolar soni ko'rsatiladi
- "Keyingi" tugmasi bilan davom etadi

### 4️⃣ Maqsad (Target) Tanlash
- Foydalanuvchi **a'zolarni qayerga qo'shmoqchi** — shu guruh/kanalni tanlaydi
- Manba bilan bir xil chat tanlanishining oldini olish (validatsiya)
- Sozlamalar: kechikish vaqti (delay), maksimal soni (limit)

### 5️⃣ Ko'chirish Jarayoni
- **"START"** tugmasi bosiladi
- Backend fonda (background) a'zolarni birma-bir qo'sha boshlaydi
- WebSocket orqali real-time progress:
  - Umumiy / Qo'shilgan / Xatolik / Qolgan soni
  - Progress bar (foizda)
  - Har bir a'zo uchun log (✅ qo'shildi / ❌ xatolik sababi)
- **STOP** tugmasi bilan istalgan vaqtda to'xtatish mumkin

---

## 📂 Loyiha Tuzilishi

```text
d:\TGazo\
├── backend\
│   ├── main.py               # FastAPI serveri, barcha endpointlar
│   ├── telegram_service.py   # Telethon bilan ishlash (login, chatlar, transfer)
│   ├── config.py             # API_ID, API_HASH sozlamalari
│   ├── requirements.txt      # Python kutubxonalar
│   ├── .env                  # Maxfiy sozlamalar
│   └── sessions\             # Telethon session fayllar
│
└── frontend\
    ├── index.html
    ├── src\
    │   ├── main.jsx           # React entry point
    │   ├── App.jsx            # Router va asosiy layout
    │   ├── index.css          # Global premium styling
    │   ├── components\
    │   │   ├── LoginForm.jsx      # Telefon + Kod + 2FA formasi
    │   │   ├── ChatList.jsx       # Guruh/kanallar ro'yxati
    │   │   ├── StepWizard.jsx     # Bosqichma-bosqich wizard
    │   │   ├── TransferPanel.jsx  # Ko'chirish boshqaruvi
    │   │   └── ProgressLog.jsx    # Real-time log va progress
    │   └── api\
    │       └── client.js          # Backend API ga so'rovlar
    ├── package.json
    └── vite.config.js
```

---

## 🔌 Backend API Endpointlari

### Auth (Login)

| Endpoint | Method | Tavsif | Body / Response |
|----------|--------|--------|-----------------|
| `/api/auth/send-code` | POST | Telegram'ga kod yuborish | `{ phone: "+998901234567" }` → `{ phone_code_hash }` |
| `/api/auth/verify-code` | POST | Kodni tasdiqlash | `{ phone, code, phone_code_hash }` → `{ success, needs_2fa }` |
| `/api/auth/verify-2fa` | POST | 2FA parolni tekshirish | `{ phone, password }` → `{ success, session_id }` |
| `/api/auth/logout` | POST | Chiqish | `{ session_id }` → `{ success }` |

### Chats (Guruh va Kanallar)

| Endpoint | Method | Tavsif |
|----------|--------|--------|
| `/api/chats` | GET | Barcha guruh/kanallar ro'yxati (nomi, turi, a'zolar soni, rasm) |

### Transfer (Ko'chirish)

| Endpoint | Method | Tavsif |
|----------|--------|--------|
| `/api/transfer/start` | POST | Ko'chirishni boshlash `{ source_id, target_id, delay, limit }` |
| `/api/transfer/status` | GET | Hozirgi holat (progress, loglar) |
| `/api/transfer/stop` | POST | Jarayonni to'xtatish |
| `/ws/transfer` | WebSocket | Real-time progress stream |

---

## 🎨 Frontend Dizayn Konseptsiyasi

### Rang Palitrasi (Dark Premium Theme)
- **Background:** `#0a0a1a` → `#1a1a2e` gradient
- **Kartochkalar:** `rgba(255,255,255,0.05)` glassmorphism + blur
- **Aksent rang:** `#7c3aed` (binafsha) → `#06b6d4` (ko'k-yashil) gradient
- **Matn:** `#e2e8f0` (asosiy), `#94a3b8` (ikkilamchi)
- **Muvaffaqiyat:** `#10b981` (yashil)
- **Xatolik:** `#ef4444` (qizil)

### Animatsiyalar
- Sahifalar o'tishida **fade + slide** animatsiyalar
- Tugmalarda **hover glow** effekti
- Progress barda **silliq to'ldirish** animatsiyasi
- Kartochka tanlashda **border glow** effekti
- Yuklanish paytida **pulse/skeleton** loading

### Responsive
- Desktop va mobil qurilmalarda to'g'ri ishlaydi
- Wizard bosqichlari mobilda vertikal joylashadi

---

## 🔐 Xavfsizlik Choralari

1. **Session fayllar** serverda `sessions/` papkasida saqlanadi, frontend ularni ko'rmaydi
2. **CORS** faqat frontend domeniga ruxsat beradi
3. **Rate limiting** — ko'p so'rov yuborishdan himoya
4. **FloodWait** — Telegram'dan kelgan kutish buyrug'iga avtomatik rioya qilish
5. **Maxfiy ma'lumotlar** `.env` faylda saqlanadi, gitignore'ga qo'shiladi

---

## ✅ Tekshirish Rejasi (Verification)

### Avtomatik
- Backend API endpointlarini manual test qilish (curl/Postman)
- Frontend-backend integratsiyasini tekshirish

### Qo'lda sinash
- Haqiqiy Telegram akkaunt bilan login
- Test guruhlarida (2-3 ta test akkaunt bilan) a'zo ko'chirishni sinash
- FloodWait va xatoliklar boshqarilishini kuzatish
- Progress bar va WebSocket to'g'ri ishlashini tekshirish

---

## ❓ Ochiq Savollar

> [!IMPORTANT]
> **1. Telegram API kalitlari:** `api_id` va `api_hash` ni qayerdan olasiz? Agar hali olmaganingiz bo'lsa, [my.telegram.org](https://my.telegram.org) saytiga kirib, "API development tools" bo'limidan olish kerak. Bu kalitlarni `.env` faylga yozamiz.

> [!IMPORTANT]
> **2. A'zo filtrlari kerakmi?** Ko'chirish paytida quyidagi filtrlar qo'shilsinmi:
> - Faqat yaqinda faol bo'lgan foydalanuvchilar
> - Botlarni avtomatik tashlab ketish
> - O'chirilgan akkauntlarni tashlab ketish
> - Yoki hamma a'zolarni ko'chirish

> [!IMPORTANT]
> **3. Ko'p akkaunt:** Bir vaqtda bir nechta Telegram akkaunt bilan ishlash kerakmi yoki bitta akkaunt yetarli?
