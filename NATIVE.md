# TaskFlow: Docker siz, internetsiz o'rnatish

Tayyor to'plam repo ichidagi `native-bundle` papkasida. ZIP kerak emas.

## 1. Tayyorlash (internetli PC, bir marta)

1. Loyihani oling:
   ```
   git clone https://github.com/ahadjon777/TaskFlow.git
   ```
2. `native-bundle\installers\` papkasiga ikki faylni yuklab qo'ying:
   - `python-3.14.3-amd64.exe` — https://www.python.org/ftp/python/3.14.3/python-3.14.3-amd64.exe
   - `nginx.zip` — https://nginx.org/download/nginx-1.26.2.zip (faylni `nginx.zip` deb nomlang, ochmang)
3. Sertifikatni `native-bundle\certs\` papkasiga qo'ying: `server.crt` va `server.key`.
   Agar sertifikat yo'q bo'lsa: `scripts\gen-cert.ps1` bilan yarating, so'ng `certs` ichiga ko'chiring.
   (Sertifikat GitHub'ga yuklanmaydi, shuning uchun uni alohida nusxalash kerak.)
4. Butun `native-bundle` papkasini flesh-xotiraga ko'chiring (nusxalash, ZIP qilish shart emas).

## 2. Serverda o'rnatish (internetsiz)

1. `native-bundle` papkasini serverga ko'chiring, masalan `E:\TaskFlow-native-bundle`.
2. Python 3.14 ni o'rnating: `installers\python-3.14.3-amd64.exe`. **Add python.exe to PATH** ni belgilang.
3. PowerShell'ni **administrator** sifatida oching:
   ```
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   cd E:\TaskFlow-native-bundle
   .\native-setup.ps1 -BundleDir "E:\TaskFlow-native-bundle" -ServerIp "192.168.0.52"
   ```
   Skript avval barcha fayllar borligini tekshiradi. Yetishmasa, qaysi fayl kerakligini aytadi.
4. Superadmin yarating (skript oxirida buyruq chiqadi):
   ```
   cd D:\TaskFlow\app\backend
   . D:\TaskFlow\run\env.ps1
   D:\TaskFlow\venv\Scripts\python.exe manage.py createsuperuser
   ```
5. Brauzerda oching: `https://192.168.0.52`

Kompyuter qayta yoqilganda xizmatlar o'zi ishga tushadi (TaskFlow-Web, TaskFlow-Reminders, TaskFlow-Nginx).

## 3. Hodim kompyuterlari

Docker variantidagi bilan bir xil: saytdagi Profil sahifasidan agent ZIP ni yuklab, `install-agent.ps1` ni ishga tushiring. Python 3.14 o'rnatilgan bo'lishi kerak. Internet yo'q bo'lsa, `wheels` papkasidagi fayllarni agent papkasi ichiga `wheels` nomi bilan nusxalang.

## Ma'lumotlar

- Baza: `D:\TaskFlow\app\backend\db.sqlite3`
- Yuklangan fayllar: `D:\TaskFlow\media`
- Sozlamalar va maxfiy kalit: `D:\TaskFlow\run\env.ps1`

Zaxira uchun shu uchtasini nusxalang.

## Loglar va boshqaruv

- Loglar: `D:\TaskFlow\logs\web.log`, `reminders.log`, nginx: `D:\TaskFlow\nginx\logs\error.log`
- Xizmatni qayta ishga tushirish: `Stop-ScheduledTask -TaskName "TaskFlow-Web"` keyin `Start-ScheduledTask -TaskName "TaskFlow-Web"`

## Xatolar

| Belgi | Yechim |
|---|---|
| `Topilmadi: ...` | Ko'rsatilgan fayl yo'q. Uni tegishli papkaga qo'ying. |
| `py -3.14` topilmadi | Python 3.14 ni PATH belgisi bilan qayta o'rnating. |
| `nginx -t` xato | `D:\TaskFlow\nginx\logs\error.log` ni o'qing. |
| Sayt ochilmaydi | `TaskFlow-Web` ishlayaptimi, `logs\web.log` ni tekshiring. |
