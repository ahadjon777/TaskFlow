"""TaskFlow Windows agenti.

Kompyuter fonida ishlaydi: serverdan yangi bildirishnomalarni oladi va Windows
tostida (ovoz bilan) ko‘rsatadi. Brauzer yopiq bo‘lsa ham ishlaydi.

Talab: Python 3.10+, `pip install requests winotify`
Sozlama: config.json (config.example.json dan nusxa oling).
"""
import json
import logging
import sys
import time
from pathlib import Path

import requests

try:
    from winotify import Notification, audio
except ImportError:  # Windows bo‘lmagan muhitda ham modul import bo‘lsin (test uchun)
    Notification = None
    audio = None

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "config.json"
POLL_SECONDS = 60
LOG_PATH = HERE / "agent.log"

logging.basicConfig(
    filename=str(LOG_PATH), level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8",
)
log = logging.getLogger("taskflow-agent")


def load_config():
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    for key in ("server", "username", "password"):
        if not cfg.get(key):
            raise SystemExit(f"config.json da '{key}' bo‘sh.")
    cfg["server"] = cfg["server"].rstrip("/")
    return cfg


class Client:
    def __init__(self, cfg):
        self.cfg = cfg
        self.session = requests.Session()
        # O‘z-o‘zidan imzolangan sertifikat: ca_cert ko‘rsatilsa, shu fayl bilan tekshiriladi
        ca = cfg.get("ca_cert")
        self.session.verify = ca if ca else True
        self.token = None

    def login(self):
        r = self.session.post(f"{self.cfg['server']}/api/auth/login/", timeout=20, json={
            "username": self.cfg["username"], "password": self.cfg["password"],
        })
        r.raise_for_status()
        self.token = r.json()["token"]
        self.session.headers["Authorization"] = f"Token {self.token}"
        log.info("Kirish muvaffaqiyatli")

    def get(self, path):
        r = self.session.get(f"{self.cfg['server']}{path}", timeout=20)
        if r.status_code == 401:
            self.login()
            r = self.session.get(f"{self.cfg['server']}{path}", timeout=20)
        r.raise_for_status()
        return r.json()

    def post(self, path, payload):
        r = self.session.post(f"{self.cfg['server']}{path}", json=payload, timeout=20)
        if r.status_code == 401:
            self.login()
            r = self.session.post(f"{self.cfg['server']}{path}", json=payload, timeout=20)
        r.raise_for_status()


def show(item):
    """Bitta bildirishnomani Windows tostida ko‘rsatadi."""
    is_reminder = item.get("kind") == "reminder"
    title = "TaskFlow: eslatma" if is_reminder else "TaskFlow"
    if Notification is None:
        print(f"[{title}] {item['message']}")
        return
    toast = Notification(app_id="TaskFlow", title=title, msg=item["message"], duration="long")
    toast.set_audio(audio.Reminder if is_reminder else audio.Default, loop=False)
    toast.show()


def run_once(client):
    pending = client.get("/api/notifications/desktop/pending/")
    if not pending:
        return
    ids = []
    for item in pending:
        try:
            show(item)
            ids.append(item["id"])
        except Exception:  # bitta xabar xato bo‘lsa, qolganlari ko‘rsatiladi
            log.exception("Bildirishnomani ko‘rsatib bo‘lmadi: %s", item.get("id"))
    if ids:
        client.post("/api/notifications/desktop/ack/", {"ids": ids})
        log.info("%d ta bildirishnoma ko‘rsatildi", len(ids))


def main():
    cfg = load_config()
    client = Client(cfg)
    log.info("Agent ishga tushdi: %s", cfg["server"])
    while True:
        try:
            if client.token is None:
                client.login()
            run_once(client)
        except requests.RequestException as exc:
            # Server yoki tarmoq vaqtincha ishlamasa, keyinroq qayta uriniladi
            log.warning("Server bilan aloqa yo‘q: %s", exc)
        except Exception:
            log.exception("Kutilmagan xato")
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
