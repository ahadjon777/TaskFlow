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
- Topshiriqni tahrirlash (muddatni uzaytirish ham), izohlar, bildirishnomalar, qidiruv va filtrlar
- Rahbar o‘z jamoasiga xodim qo‘shadi va boshqaradi; «Sxema» da kim kimga bo‘ysunishi ko‘rinadi
- Administrator: xodimlar, bo‘lim va lavozimlarni boshqaradi (tahrirlash, o‘chirish — ishlatilmayotganlari)
- Birinchi kirishda parolni almashtirish; har bir kirishda yangi sessiya, muddat 12 soat (sozlanadi)
- HTTPS (nginx), kuniga bir marta avtomatik eslatma, zaxira nusxa skripti
- Web ilovani kompyuterga o‘rnatish mumkin (PWA): brauzerda «Ilovani o‘rnatish»
- Ovozli eslatmalar: muddati o‘tganlar kuniga 3 marta, bugun tugaydiganlar har 2 soatda; Windows agenti brauzer yopiq bo‘lsa ham ishlaydi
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
   Kamida `DJANGO_SECRET_KEY` (uzun tasodifiy matn), `POSTGRES_PASSWORD` va serverning
   LAN IP manzilini (`DJANGO_ALLOWED_HOSTS`) o‘rnating. Kalit bo‘lmasa, tizim ishga tushmaydi.
3. HTTPS sertifikat yarating (bir marta):
   ```powershell
   .\scripts\gen-cert.ps1 -ServerIp 192.168.1.10
   ```
   Linux/macOS: `./scripts/gen-cert.sh 192.168.1.10`
4. Ishga tushiring:
   ```bash
   docker compose up -d --build
   ```
5. Birinchi administrator yarating (u xodimlar va tuzilmani boshqaradi):
   ```bash
   docker compose exec backend python manage.py createsuperuser
   ```

Brauzerda `https://<server-IP>/` manziliga kiring. Sertifikat o‘z-o‘zidan imzolangan bo‘lgani uchun
brauzer ogohlantirishi chiqadi — bu normal, ishonch bildiring yoki `certs\server.crt` ni o‘rnating.
Administrator paneli: `https://<server-IP>/admin/`.

Sinov ma’lumotlari (faqat sinov uchun, productionda kerak emas):
```bash
docker compose exec backend python manage.py seed_demo --yes
```
Demo hisoblar birinchi kirishda parolni almashtirishga majbur qiladi.

### Ovozli eslatmalar

- `scheduler` xizmati har 10 daqiqada tekshiradi va quyidagilarni yuboradi:
  - muddati o‘tgan topshiriqlar: kuniga 3 marta (09:00, 13:00, 17:00);
  - muddat bugun tugaydigan topshiriqlar: 08:00 dan 20:00 gacha har 2 soatda.
- Bildirishnomalar Windows tostida ovoz bilan chiqishi uchun har bir xodim kompyuterida
  `desktop-agent` ni o‘rnatadi. Batafsil: `desktop-agent/README.md`.
- Vaqtni sinash: `docker compose exec backend python manage.py send_reminders --now "2026-12-11 09:05"`

### Zaxira nusxa

```powershell
.\scripts\backup.ps1        # backups\ papkasiga; 14 kunlik nusxalar saqlanadi
```
Tiklash (pg_restore): `docker compose exec -T db pg_restore -U taskflow -d taskflow --clean < backups\FAYL.dump`
Zaxirani muntazam (masalan, har kuni) Windows Task Scheduler orqali ishga tushiring.

## Lokal ishlab chiqish (Windows / Linux)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --yes    # ixtiyoriy (sinov uchun)
python manage.py createsuperuser    # ixtiyoriy
python manage.py runserver          # http://127.0.0.1:8000
```
Lokal ishlab chiqishda `DJANGO_DEBUG=1` o‘rnating (aks holda `DJANGO_SECRET_KEY` talab qilinadi).
Standart holatda SQLite ishlatiladi. PostgreSQL bilan ishlash uchun `POSTGRES_DB`,
`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` o‘zgaruvchilarini o‘rnating.

Testlar:
```bash
cd backend
python manage.py test          # 77 ta backend testi
cd ../frontend
npm test                       # frontend birlik testlari
```

### Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (so‘rovlar backendga yo‘naltiriladi)
npm run build      # ishlab chiqarish uchun dist/ papkasi
npm test           # birlik testlari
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
| PATCH | `/api/tasks/{id}/` | Topshiriqni tahrirlash (topshiruvchi yoki admin) |
| GET, POST | `/api/tasks/{id}/comments/` | Izohlar |
| GET | `/api/team/members/` | Rahbar jamoasi (faqat ko‘rish) |
| POST | `/api/auth/password/` | Parolni o‘zgartirish |
| GET, POST | `/api/admin/employees/` | Admin: xodimlar va rollar (faqat super admin) |
| GET | `/api/admin/logs/` | Admin jurnali (faqat super admin) |
| GET, POST | `/api/tasks/{id}/attachments/` | Topshiriq fayllari (10 MB gacha) |
| GET | `/api/attachments/{id}/download/` | Faylni yuklab olish |
| DELETE | `/api/attachments/{id}/` | Faylni o‘chirish (yuklagan yoki super admin) |
| GET | `/api/reports/export/` | Topshiriqlar ro‘yxati, CSV (Excel uchun) |
| GET, PUT | `/api/notifications/settings/` | Eslatma vaqtlari va ovoz (yozish: faqat super admin) |
| POST | `/api/notifications/desktop/pair/` | Windows agenti uchun qurilma tokenini olish |

Autentifikatsiya: `Authorization: Token <token>` sarlavhasi.

## Loyiha tuzilmasi

```
backend/
  config/        Django sozlamalari, URL lar
  accounts/      Foydalanuvchi, bo‘lim, lavozim, rahbar bog‘lanishi, login
  tasks/         Topshiriq, ijro, izoh, tarix, biznes qoidalari (services.py), API, testlar
  notifications/ Bildirishnomalar
frontend/
  src/views/     Sahifalar (login, boshqaruv paneli, topshiriqlar, batafsil, bildirishnomalar)
docker-compose.yml
scripts/       HTTPS sertifikat, zaxira nusxa, ish stoli yorlig‘i va autostart, sertifikatni ishonchli qilish
desktop-agent/ Windows ovozli bildirishnoma agenti
```


## Windows kompyuterida sozlash (bir marta)

1. `scripts\trust-cert.ps1`: HTTPS sertifikatini ishonchli qiladi (brauzerda ogohlantirish chiqmaydi).
2. `scripts\setup-autostart.ps1`: ish stolida **TaskFlow** yorlig‘ini yaratadi va Docker Desktop ni kirishda ochadi.
3. `desktop-agent\install-agent.ps1`: bildirishnoma agentini o‘rnatadi. `config.json` ga login va parolni bir marta yozing. Agent qurilma tokenini oladi va parolni diskdan o‘chiradi.

Bildirishnoma vaqtlari va ovoz super admin tomonidan **Sozlamalar** sahifasida belgilanadi. Ovoz balandligi Windows sozlamalaridan boshqariladi.
