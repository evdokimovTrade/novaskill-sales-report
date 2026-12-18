"""Задача 2: бот @iloyou… — email из сообщения → data/emails.csv → Google Таблица (IMPORTDATA).
Работает в GitHub Actions долгим опросом Telegram (getUpdates), без своего сервера.
Токен — секрет репозитория BOT_TOKEN, в коде его нет."""
import csv, json, os, re, subprocess, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}/"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
CSV = "data/emails.csv"
DEADLINE = time.time() + float(os.environ.get("RUN_SECONDS", "20700"))  # ~5 ч 45 мин


def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(API + method, data=data, timeout=70) as r:
        return json.load(r)


def send(chat_id, text):
    try:
        call("sendMessage", chat_id=chat_id, text=text)
    except Exception as e:  # ответ пользователю не должен ронять бота
        print("sendMessage error:", e)


def save(rows):
    """Пишет строки поверх свежего main: репозиторий могли обновить, пока бот работал."""
    for _ in range(5):
        subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
        subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)
        with open(CSV, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
        subprocess.run(["git", "add", CSV], check=True)
        subprocess.run(["git", "commit", "-qm", f"email: +{len(rows)}"], check=True)
        if subprocess.run(["git", "push", "-q", "origin", "HEAD:main"]).returncode == 0:
            return True
        time.sleep(2)
    return False


def main():
    call("deleteWebhook")
    offset = 0
    while time.time() < DEADLINE:
        try:
            res = call("getUpdates", offset=offset, timeout=50)
        except Exception as e:
            print("getUpdates error:", e)
            time.sleep(5)
            continue
        rows = []
        for u in res.get("result", []):
            offset = u["update_id"] + 1
            msg = u.get("message") or u.get("edited_message") or {}
            text, chat = msg.get("text", ""), msg.get("chat", {}).get("id")
            if not chat:
                continue
            if text.strip() == "/start":
                send(chat, "Привет! Пришлите email — я запишу его в Google Таблицу.")
                continue
            emails = EMAIL.findall(text)
            if not emails:
                send(chat, "Не вижу email. Пример: name@example.com")
                continue
            frm = msg.get("from", {})
            when = datetime.now(timezone(timedelta(hours=7))).strftime("%d.%m.%Y %H:%M:%S")
            user = "@" + frm["username"] if frm.get("username") else ""
            rows.append((chat, [[when, e.lower(), user] for e in emails], emails))
        for chat, r, emails in rows:
            if save(r):
                send(chat, "Записал в таблицу: " + ", ".join(emails) + ". В Google Таблице строка появится в течение часа.")
            else:
                send(chat, "Не получилось записать, попробуйте ещё раз через минуту.")


if __name__ == "__main__":
    main()
