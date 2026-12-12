"""TaskFlow Windows agenti.

Kompyuter fonida ishlaydi: serverdan yangi bildirishnomalarni oladi va Windows
tostida ko‘rsatadi (ovoz sozlamalar bo‘yicha). Brauzer yopiq bo‘lsa ham ishlaydi.

Birinchi ishga tushirishda config.json dagi login/parol bilan qurilma tokeni olinadi,
so‘ng parol config.json dan o‘chiriladi va faqat token ishlatiladi.

Talab: Python 3.10+, `pip install requests winotify`
"""
import json
import logging
import socket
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
LOG_PATH = HERE / "agent.log"
POLL_SECONDS = 60
RETRY_SECONDS = 300  # token bekor bo‘lganda yoki parol xato bo‘lganda

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("taskflow-agent")

DEFAULT_SETTINGS = {"sound_enabled": True, "sound_default": "Default", "sound_reminder": "Reminder"}


class AuthError(Exception):
    """Qurilma tokeni yaroqsiz yoki bekor qilingan."""


def load_config():
    if not CONFIG_PATH.exists():
        raise SystemExit("config.json topilmadi. config.example.json dan nusxa oling va to‘ldiring.")
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if not cfg.get("server"):
        raise SystemExit("config.json da 'server' bo‘sh.")
    cfg["server"] = cfg["server"].rstrip("/")
    if not cfg.get("device_token") and not (cfg.get("username") and cfg.get("password")):
        raise SystemExit("config.json da username va password bo‘sh.")
    return cfg


def save_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


class Client:
    def __init__(self, cfg):
        self.cfg = cfg
        self.session = requests.Session()
        # O‘z-o‘zidan imzolangan sertifikat: ca_cert ko‘rsatilsa, shu fayl bilan tekshiriladi
        ca = cfg.get("ca_cert")
        self.session.verify = ca if ca else True

    def _url(self, path):
        return f"{self.cfg['server']}{path}"

    def pair(self):
        """Login/parol bilan bir marta kirib, qurilma tokenini oladi."""
        r = self.session.post(self._url("/api/notifications/desktop/pair/"), timeout=20, json={
            "username": self.cfg["username"],
            "password": self.cfg["password"],
            "device": socket.gethostname(),
        })
        if r.status_code == 400:
            raise AuthError("Login yoki parol noto‘g‘ri (config.json).")
        r.raise_for_status()
        self.cfg["device_token"] = r.json()["device_token"]
        self.cfg.pop("password", None)  # parol diskda saqlanmaydi
        save_config(self.cfg)
        log.info("Qurilma ro‘yxatdan o‘tdi: %s", r.json().get("display_name", ""))

    def _headers(self):
        return {"Authorization": f"Device {self.cfg['device_token']}"}

    def get(self, path):
        r = self.session.get(self._url(path), headers=self._headers(), timeout=20)
        if r.status_code in (401, 403):
            raise AuthError("Qurilma tokeni bekor qilingan.")
        r.raise_for_status()
        return r.json()

    def post(self, path, payload):
        r = self.session.post(self._url(path), headers=self._headers(), json=payload, timeout=20)
        if r.status_code in (401, 403):
            raise AuthError("Qurilma tokeni bekor qilingan.")
        r.raise_for_status()


def pick_sound(settings, kind):
    """Sozlamalardan ovoz nomini topadi. Noma’lum nom bo‘lsa standart ovoz."""
    if not settings.get("sound_enabled", True):
        return audio.Silent
    name = settings.get("sound_reminder" if kind == "reminder" else "sound_default", "Default")
    return getattr(audio, name, audio.Default)


def show(item, settings):
    """Bitta bildirishnomani Windows tostida ko‘rsatadi."""
    is_reminder = item.get("kind") == "reminder"
    title = "TaskFlow: eslatma" if is_reminder else "TaskFlow"
    if Notification is None:
        log.info("[%s] %s", title, item["message"])
        return
    toast = Notification(app_id="TaskFlow", title=title, msg=item["message"], duration="long")
    toast.set_audio(pick_sound(settings, item.get("kind")), loop=False)
    toast.show()


def run_once(client):
    settings = {**DEFAULT_SETTINGS, **client.get("/api/notifications/settings/")}
    pending = client.get("/api/notifications/desktop/pending/")
    if not pending:
        return
    ids = []
    for item in pending:
        try:
            show(item, settings)
            ids.append(item["id"])
            log.info("Ko‘rsatildi: %s", item["message"])
        except Exception:  # bitta xabar xato bo‘lsa, qolganlari ko‘rsatiladi
            log.exception("Bildirishnomani ko‘rsatib bo‘lmadi: %s", item.get("id"))
    if ids:
        client.post("/api/notifications/desktop/ack/", {"ids": ids})


def main():
    cfg = load_config()
    client = Client(cfg)
    log.info("TaskFlow agenti ishga tushdi: %s", cfg["server"])
    while True:
        delay = POLL_SECONDS
        try:
            if not cfg.get("device_token"):
                client.pair()
            run_once(client)
        except AuthError as exc:
            if cfg.get("username") and cfg.get("password"):
                log.warning("%s Qayta ro‘yxatdan o‘tishga urinilmoqda.", exc)
                cfg.pop("device_token", None)
                try:
                    client.pair()
                except Exception as pair_exc:
                    log.error("Qayta ro‘yxatdan o‘tib bo‘lmadi: %s", pair_exc)
            else:
                log.error("%s Super admin qurilmani qayta ulashi kerak.", exc)
            delay = RETRY_SECONDS
        except requests.RequestException as exc:
            # Server yoki tarmoq vaqtincha ishlamasa, keyinroq qayta uriniladi
            log.warning("Server bilan aloqa yo‘q: %s", exc)
        except Exception:
            log.exception("Kutilmagan xato")
        time.sleep(delay)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as exc:
        log.error("%s", exc)
        raise
