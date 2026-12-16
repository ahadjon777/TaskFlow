# TaskFlow Windows agenti

Ovozli bildirishnomalar uchun. Kompyuter yoqilgan va siz tizimga kirgan bo‘lsa,
brauzer yopiq bo‘lsa ham tostlar chiqadi.

## O‘rnatish (har bir xodim o‘z kompyuterida)

1. Python 3.10+ o‘rnating (python.org, **Add python.exe to PATH** belgilansin).
2. Loyihadagi `desktop-agent` papkasini oching va PowerShell’da:
   ```powershell
   .\install-agent.ps1
   ```
3. Birinchi marta `config.json` ochiladi. Quyidagilarni to‘ldiring:
   - `server`: `https://192.168.51.100`
   - `username` va `password`: TaskFlow’dagi o‘z loginingiz va parolingiz
   - `ca_cert`: `certs\server.crt` fayliga to‘liq yo‘l (sertifikat ogohlantirishini chetlab o‘tish uchun)
4. Scriptni yana bir marta ishga tushiring. Agent tizimga kirganda avtomatik ishlaydi.

## Bildirishnomalar jadvali

- **Muddati o‘tgan topshiriqlar:** kuniga 3 marta — 09:00, 13:00, 17:00 (ovozli eslatma).
- **Muddat bugun tugaydigan topshiriqlar:** 08:00 dan 20:00 gacha har 2 soatda (ovozli eslatma).
- **Yangi topshiriq, izoh, o‘zgarish:** darhol (oddiy ovoz).

## Muammolar

- Log: `desktop-agent\agent.log`.
- Agentni to‘xtatish: Task Scheduler → `TaskFlowAgent` → Disable.
- Parol `config.json` da ochiq saqlanadi. Shu kompyuterda boshqalar ko‘rmasligi uchun papkaga ruxsatni cheklang.

## Cheklovlar

- Kompyuter o‘chiq yoki uyqu rejimida bo‘lsa, tost ko‘rinmaydi. Kompyuter yonganda barcha yig‘ilgan bildirishnomalar (24 soat ichida) ko‘rsatiladi.
- Brauzer orqali internet push (web push) LAN’da ishlamaydi, shuning uchun shu agent ishlatiladi.
