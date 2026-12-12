import io
import json
import zipfile
from pathlib import Path

from django.conf import settings

KIT_FILES = ["taskflow_agent.py", "install-agent.ps1", "start.bat"]

README = """TaskFlow bildirishnoma agenti: o‘rnatish qo‘llanmasi
=====================================================

Bu agent eslatmalaringizni Windows ekranida (va ovoz bilan) ko‘rsatadi.
Kompyuter yonganda o‘zi ishga tushadi. Brauzer yopiq bo‘lsa ham ishlaydi.

1. Python 3.13 (yoki yangiroq) o‘rnating: https://www.python.org/downloads/
   O‘rnatish oynasida «Add python.exe to PATH» belgisini qo‘ying.

2. config.json faylini Notepad da oching va "password" maydoniga
   parolingizni yozing. Login allaqachon to‘ldirilgan.
   Faylni saqlang.

3. Bu papkada PowerShell ni oching va buyruqni yozing:

   powershell -ExecutionPolicy Bypass -File install-agent.ps1

   Skript kutubxonalarni o‘rnatadi, agentni Windows kirishida avtomatik
   ishga tushadigan qiladi va hozir ishga tushiradi.

4. Tekshirish: agent.log faylida «Qurilma ro‘yxatdan o‘tdi» yozuvi chiqishi kerak.
   Parol avtomatik ravishda config.json dan o‘chiriladi.

Muammo bo‘lsa: agent.log faylidagi oxirgi qatorlarni administratorga yuboring.
Ovoz balandligi Windows sozlamalarida: Sozlamalar → Tizim → Bildirishnomalar.
"""


def build_kit(user, server_url):
    """Foydalanuvchiga tayyor zip: agent fayllari, shu foydalanuvchining logini bilan config.json."""
    buffer = io.BytesIO()
    kit_dir = Path(settings.AGENT_KIT_DIR)
    cert = Path(settings.CERT_PATH)
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in KIT_FILES:
            path = kit_dir / name
            if path.is_file():
                archive.write(path, f"TaskFlow-agent/{name}")
        config = {"server": server_url, "username": user.username, "password": ""}
        if cert.is_file():
            archive.write(cert, "TaskFlow-agent/server.crt")
            config["ca_cert"] = "server.crt"
        archive.writestr("TaskFlow-agent/config.json",
                         json.dumps(config, ensure_ascii=False, indent=2))
        archive.writestr("TaskFlow-agent/README.txt", README)
    return buffer.getvalue()
