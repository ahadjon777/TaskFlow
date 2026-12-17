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
3. Sertifikat yarating (Git bilan birga kelgan `openssl` yordamida, Docker kerak emas):
   ```
   New-Item -ItemType Directory -Force -Path "native-bundle\certs" | Out-Null
   cd native-bundle\certs
   & "C:\Program Files\Git\usr\bin\openssl.exe" req -x509 -nodes -newkey rsa:2048 -days 825 -keyout server.key -out server.crt -subj "/CN=TaskFlow" -addext "subjectAltName=IP:192.168.51.100,IP:127.0.0.1,DNS:localhost"
   cd ..\..
   ```
   Natijada `server.crt` va `server.key` hosil bo'ladi. Agar `openssl.exe` topilmasa, Git'ning o'rnatilgan joyini `Get-ChildItem "C:\Program Files" -Recurse -Filter openssl.exe` bilan toping.
   Sertifikat GitHub'ga yuklanmaydi. Yaratilgan sertifikat boshqa kompyuterda ham ishlashi uchun bir xil papkada qoldiring.
   Diqqat: IP manzil (`192.168.51.100`) serverning haqiqiy IP manzili bilan bir xil bo'lishi kerak.
4. Butun `native-bundle` papkasini flesh-xotiraga ko'chiring (nusxalash, ZIP qilish shart emas).

## 2. Serverda o'rnatish (internetsiz)

1. `native-bundle` papkasini serverga ko'chiring, masalan `E:\TaskFlow-native-bundle`.
2. Python 3.14 ni o'rnating: `installers\python-3.14.3-amd64.exe`. **Add python.exe to PATH** ni belgilang.
3. PowerShell'ni **administrator** sifatida oching:
   ```
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   cd E:\TaskFlow-native-bundle
   powershell -NoProfile -ExecutionPolicy Bypass -File ".
ative-setup.ps1"
   (IP va portlar avtomatik aniqlanadi. Sayt manzili skript oxirida chiqadi.)
   ```
   Skript avval barcha fayllar borligini tekshiradi. Yetishmasa, qaysi fayl kerakligini aytadi.
4. Superadmin yarating (skript oxirida buyruq chiqadi):
   ```
   cd D:\TaskFlow\app\backend
   . D:\TaskFlow\run\env.ps1
   D:\TaskFlow\venv\Scripts\python.exe manage.py createsuperuser
   ```
5. Brauzerda oching: `https://192.168.51.100`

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
