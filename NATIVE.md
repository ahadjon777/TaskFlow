# TaskFlow: Docker siz, internetsiz o'rnatish (native)

Bu variantda Docker va WSL kerak emas. Kerak bo'ladi:
- Python 3.14 (Windows, 64-bit)
- nginx (Windows, ZIP)
- Windows Task Scheduler (o'rnatilgan)

Ma'lumotlar bazasi SQLite. 10-50 foydalanuvchi uchun yetarli.

---

## 1. Internetli PC'da to'plamni tayyorlash

1. Loyihani klonlang (yoki yangilang):
   ```
   git clone https://github.com/ahadjon777/TaskFlow.git
   cd TaskFlow
   git pull
   ```
2. Quyidagi ikki faylni yuklab, to'plam papkasining `installers` bo'limiga qo'ying:
   - Python 3.14.3 (Windows 64-bit): `https://www.python.org/ftp/python/3.14.3/python-3.14.3-amd64.exe`
     Saqlash nomi: `python-3.14.3-amd64.exe`
   - nginx 1.26.2 (Windows ZIP): `https://nginx.org/download/nginx-1.26.2.zip`
     Saqlash nomi: `nginx.zip`
3. Serverdagi sertifikatni nusxalang: `certs\server.crt` va `certs\server.key` fayllarini to'plam papkasining `certs` bo'limiga qo'ying.
   Agar sertifikat yo'q bo'lsa, `scripts\gen-cert.ps1` bilan yarating.
4. To'plam papkasini flesh-xotiraga ko'chiring.

To'plam tarkibi:
```
TaskFlow-native-bundle\
  app\            backend kodi va desktop-agent
  web\            frontend (tayyor)
  certs\          server.crt, server.key
  wheels\         Python kutubxonalari (Windows, Python 3.14)
  installers\     python-3.14.3-amd64.exe, nginx.zip
  run\            ishga tushirish skriptlari
  native-setup.ps1
  nginx-native.conf.tpl
  requirements-native.txt
```

## 2. Serverda o'rnatish (internetsiz)

1. Python 3.14 ni o'rnating: `installers\python-3.14.3-amd64.exe`. **Add python.exe to PATH** belgisini qo'ying.
2. PowerShell'ni **administrator** sifatida oching va to'plam papkasiga o'ting:
   ```
   cd E:\TaskFlow-native-bundle
   .\native-setup.ps1 -BundleDir "E:\TaskFlow-native-bundle" -ServerIp "192.168.0.52"
   ```
   Skript quyidagilarni bajaradi: `D:\TaskFlow` papkasini yaratadi, kutubxonalarni o'rnatadi, bazani yaratadi, nginx ni sozlaydi, firewall qoidasini ochadi va 3 ta xizmatni (TaskFlow-Web, TaskFlow-Reminders, TaskFlow-Nginx) Task Scheduler'ga qo'shadi.
3. Superadmin yarating (skript oxirida buyruq chiqadi):
   ```
   cd D:\TaskFlow\app\backend
   . D:\TaskFlow\run\env.ps1
   D:\TaskFlow\venv\Scripts\python.exe manage.py createsuperuser
   ```
4. Brauzerda oching: `https://192.168.0.52`

Kompyuter qayta yoqilganda xizmatlar o'zi ishga tushadi.

## 3. Hodim kompyuterlari (bildirishnoma agenti)

Docker variantidagi bilan bir xil. Profil sahifasidan agent ZIP ni yuklab, `install-agent.ps1` ni ishga tushiring. Python 3.14 o'rnatilgan bo'lishi kerak. Agar internet yo'q bo'lsa, `wheels` papkasini agent papkasi ichiga nusxalang.

## Ma'lumotlarni saqlash

- Baza fayli: `D:\TaskFlow\app\backend\db.sqlite3`
- Yuklangan fayllar: `D:\TaskFlow\media`
- Maxfiy kalit va sozlamalar: `D:\TaskFlow\run\env.ps1`

Zaxira uchun shu uch joyni nusxalang. Yangilashda `app` papkasini almashtirmang, faqat ichidagi kodni yangilang.

## Xizmatlarni boshqarish

```
Stop-ScheduledTask  -TaskName "TaskFlow-Web"
Start-ScheduledTask -TaskName "TaskFlow-Web"
```
Xuddi shu tarzda `TaskFlow-Nginx` va `TaskFlow-Reminders` bilan.

Loglar: `D:\TaskFlow\logs\web.log`, `reminders.log`, nginx: `D:\TaskFlow\nginx\logs\error.log`.

## Xatolar

| Belgi | Yechim |
|---|---|
| `py -3.14` topilmadi | Python 3.14 ni PATH belgisi bilan qayta o'rnating. |
| `nginx -t` xato | `D:\TaskFlow\nginx\logs\error.log` ni o'qing. Sertifikat yo'li noto'g'ri bo'lishi mumkin. |
| Sayt ochilmaydi | `TaskFlow-Web` ishlayaptimi, `logs\web.log` ni tekshiring. |
| "Failed to fetch" | Sahifani `https://` bilan oching, sertifikat ishonchli bo'lsin. |
