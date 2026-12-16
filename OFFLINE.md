# TaskFlow: internetsiz (lokal tarmoq) o'rnatish

Bu qo'llanma TaskFlow'ni internet yo'q lokal tarmoqda o'rnatish uchun.

Qadamlar uchta kompyuterda bajariladi:
1. **Internetli PC** (GitHub va Docker bilan): to'plam tayyorlanadi.
2. **Server PC** (internetsiz): TaskFlow shu yerda ishlaydi.
3. **Hodim PC'lari**: bildirishnoma agenti o'rnatiladi.

---

## 1. Internetli PC'da to'plam tayyorlash

Kerak dasturlar:
- **Git** (git-scm.com)
- **Docker Desktop** (docker.com)
- **Python 3.14** (python.org, `Add to PATH` belgilangan)
- **WSL2 yangilanishi** `wsl_update_x64.msi` (Microsoft)

Qadamlar (PowerShell):
```
cd D:\Projects
git clone https://github.com/ahadjon777/TaskFlow.git
cd TaskFlow
docker compose build
.\scripts\offline-export.ps1
```
Natija: `Desktop\TaskFlow-offline` papkasi (bir necha GB bo'lishi mumkin). Uni flesh-xotiraga ko'chiring.

Muhim: `.env` faylini tekshiring. Parollar va `SECRET_KEY` shu yerda bo'lishi kerak.

## 2. Server PC'da (internetsiz)

Oldindan o'rnatilishi kerak:
1. Windows 10 (22H2+) yoki Windows 11.
2. WSL2 yangilanishi `wsl_update_x64.msi` ni o'rnating.
3. Docker Desktop ni o'rnating va ishga tushiring (Settings → General → "Use Docker Compose V2" yoqilgan bo'lsin).
4. BIOS'da virtualizatsiya (VT-x / SVM) yoqilgan bo'lsin.

Keyin:
```
.\scripts\offline-import.ps1 -BundleDir "E:\TaskFlow-offline" -ProjectDir "D:\Projects\TaskFlow"
```
Skript tasvirlarni yuklaydi, bazani tiklaydi, konteynerlarni ishga tushiradi va sertifikatni ishonchli qiladi.
Tugagach brauzerda oching: `https://192.168.51.100`

Eslatma: loyiha papkasi nomi `TaskFlow` bo'lishi kerak. Aks holda Docker volume nomlari o'zgaradi.

## 3. Hodim PC'larida bildirishnoma agenti

Har bir hodim kompyuteri uchun:
1. **Python 3.14** o'rnating: to'plamdagi `installers\python-3.14.3-amd64.exe` ni ishga tushiring. `Add python.exe to PATH` belgilansin.
2. Saytga login qiling va Profil sahifasidan **agent ZIP** ni yuklab oling. ZIP'ni oching.
3. To'plamdagi `project\desktop-agent\wheels` papkasini ZIP ochilgan papkaning ichiga, `wheels` nomi bilan nusxalang.
4. PowerShell'da agent papkasiga kiring va `.\install-agent.ps1` ni ishga tushiring. `wheels` papkasi topilsa, kutubxonalar internetsiz o'rnatiladi.
5. Ochilgan `config.json` da login va parolni yozing. Keyin skriptni qayta ishga tushiring.
6. Sertifikatni ishonchli qiling: `scripts\trust-cert.ps1` (to'plamdagi `project\scripts` ichida).

Tekshirish: Profil sahifasida "Agent holati" da kompyuter "Ulangan" ko'rinishi kerak. "Sinov eslatmasi yuborish" tugmasi bilan ovoz va ekran eslatmasini tekshiring.

## Xatolar bo'lsa

| Belgi | Sabab va yechim |
|---|---|
| `docker load` ishlamadi | `.tar` fayl to'liq ko'chirilmagan. Fayl hajmini tekshiring. |
| `docker compose up` xato | Docker Desktop ishlamayapti yoki WSL2 yo'q. |
| Sayt ochilmadi | `docker compose ps` bilan konteynerlarni tekshiring. |
| Agent kutubxonalari o'rnatilmadi | `wheels` papkasi noto'g'ri joyda yoki Python versiyasi 3.14 emas. |

Eslatma: `docker compose down -v` buyrug'ini ishlatmang. U bazani o'chiradi.
