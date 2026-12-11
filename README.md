# TaskFlow

Xodimlarga topshiriq berish va ularning bajarilishini nazorat qilish platformasi.
Tizim tashkilot **lokal serverida** (Docker) ishlaydi va ichki LAN orqali foydalaniladi —
doimiy internet talab qilinmaydi.

## Texnologiyalar

| Qism | Texnologiya |
|---|---|
| Backend | Django 6.0, Django REST Framework (token autentifikatsiya) |
| Ma’lumotlar bazasi | PostgreSQL 16 (sinov uchun SQLite) |
| Web interfeys | Vue 3 + Vite + Vue Router |
| Joylashtirish | Docker Compose (PostgreSQL + Django/Gunicorn + Nginx) |

## Imkoniyatlar

- Tashkilot tuzilmasi: bo‘limlar, lavozimlar (daraja bilan), rahbar–bo‘ysunuvchi bog‘lanishi
- Topshiriq yaratish: nomi, tavsif, ustuvorlik, muddat, bir nechta bajaruvchi
- **Flexible**: vakolatli xodim o‘zidan **past lavozimdagi** xodimga topshiriq beradi
- **Chain**: ko‘rish huquqi faqat boshqaruv zanjiri (bevosita va bilvosita bo‘ysunuvchilar) bilan cheklanadi
- **Individual**: guruh topshirig‘ida har bir xodim o‘z ijrosini alohida yakunlaydi;
  hammasi bajarilgach umumiy topshiriq avtomatik «Bajarilgan» bo‘ladi
- Delegatsiya: bajaruvchi o‘z topshirig‘ini quyi lavozimdagi xodimga qism sifatida beradi
- Holatlar: yangi, jarayonda, bajarilgan, bekor qilingan; muddati o‘tganlar ajratib ko‘rsatiladi
- Tarix (har bir o‘zgarish qayd etiladi), bildirishnomalar, qidiruv va filtrlar
- Hisobot: holatlar kesimi, muddati o‘tganlar, o‘z vaqtida bajarilish foizi, xodimlar kesimi

## Tezkor ishga tushirish (Docker, server uchun)

1. Loyihani serverga klonlang:
   ```bash
   git clone https://github.com/ahadjon777/TaskFlow.git
   cd TaskFlow
   ```
2. `.env` faylini yarating va qiymatlarni to‘ldiring:
   ```bash
   cp .env.example .env
   ```
   Kamida `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` va serverning LAN IP manzilini
   (`DJANGO_ALLOWED_HOSTS`) o‘rnating.
3. Ishga tushiring:
   ```bash
   docker compose up -d --build
   ```
4. Birinchi administrator yarating:
   ```bash
   docker compose exec backend python manage.py createsuperuser
   ```
5. (Ixtiyoriy) Sinov uchun demo ma’lumotlar:
   ```bash
   docker compose exec backend python manage.py seed_demo
   ```
   Demo parol: `demo12345` — **darhol o‘zgartiring**.

Brauzerda `http://<server-IP>/` manziliga kiring. Administrator paneli: `http://<server-IP>/admin/`.

### Muddati o‘tgan topshiriqlar uchun eslatma (ixtiyoriy)

Har kuni bir marta ishlatish uchun serverning cron yoki Windows Task Scheduler ga qo‘shing:
```bash
docker compose exec backend python manage.py notify_overdue
```

## Lokal ishlab chiqish (Windows / Linux)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # ixtiyoriy
python manage.py createsuperuser    # ixtiyoriy
python manage.py runserver          # http://127.0.0.1:8000
```
Standart holatda SQLite ishlatiladi. PostgreSQL bilan ishlash uchun `POSTGRES_DB`,
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` o‘zgaruvchilarini o‘rnating.

Testlar:
```bash
cd backend
python manage.py test
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (so‘rovlar backendga yo‘naltiriladi)
npm run build      # ishlab chiqarish uchun dist/ papkasi
```

## API (qisqacha)

| Metod | Manzil | Vazifa |
|---|---|---|
| POST | `/api/auth/login/` | Kirish, token olish |
| POST | `/api/auth/logout/` | Chiqish |
| GET | `/api/auth/me/` | Joriy foydalanuvchi |
| GET | `/api/employees/assignable/` | Topshiriq bera oladigan xodimlar |
| GET, POST | `/api/tasks/` | Ro‘yxat (filtrlar: `status`, `priority`, `assignee`, `mine`, `overdue`, `q`) / yaratish |
| GET | `/api/tasks/{id}/` | Batafsil ma’lumot, tarix, bajaruvchilar |
| POST | `/api/tasks/{id}/status/` | Ijro holatini o‘zgartirish (`status`, ixtiyoriy `employee_id`) |
| POST | `/api/tasks/{id}/cancel/` | Bekor qilish |
| GET | `/api/reports/summary/` | Hisobot |
| GET | `/api/notifications/` | Bildirishnomalar (`unread=1`) |
| GET | `/api/notifications/unread-count/` | O‘qilmaganlar soni |

Autentifikatsiya: `Authorization: Token <token>` sarlavhasi.

## Loyiha tuzilmasi

```
backend/
  config/        Django sozlamalari, URL lar
  accounts/      Foydalanuvchi, bo‘lim, lavozim, rahbar bog‘lanishi, login
  tasks/         Topshiriq, ijro, tarix, biznes qoidalari (services.py), API, testlar
  notifications/ Bildirishnomalar
frontend/
  src/views/     Sahifalar (login, boshqaruv paneli, topshiriqlar, batafsil, bildirishnomalar)
docker-compose.yml
```
