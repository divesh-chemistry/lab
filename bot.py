import os
import json
import urllib.request
import urllib.error
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder=".")

ACTIVITY_LOG_FILE = "recipe_activity_log.json"
TELEGRAM_CONFIG_FILE = "telegram_config.json"


def load_json_file(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def save_json_file(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_telegram_credentials():
    cfg = load_json_file(TELEGRAM_CONFIG_FILE, {})
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or cfg.get("bot_token", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID") or cfg.get("chat_id", "")
    return token.strip(), str(chat_id).strip()


def send_telegram_message(text, override_token="", override_chat_id=""):
    env_token, env_chat_id = get_telegram_credentials()
    token = (override_token or env_token).strip()
    chat_id = (override_chat_id or env_chat_id).strip()

    if not token or not chat_id:
        return False, "Telegram Bot Token or Chat ID not configured on server (set TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID or enter in UI)."

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }).encode("utf-8")

    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            if body.get("ok"):
                return True, "Sent to Telegram"
            return False, body.get("description", "Telegram API error")
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        return False, f"HTTP {e.code}: {err_body}"
    except Exception as e:
        return False, str(e)



def send_telegram_document(file_bytes, filename, caption="", override_token="", override_chat_id=""):
    env_token, env_chat_id = get_telegram_credentials()
    token = (override_token or env_token).strip()
    chat_id = (override_chat_id or env_chat_id).strip()

    if not token or not chat_id:
        return False, "Telegram credentials missing"

    boundary = "----CDHLabBoundary7MA4YWxkTrZu0gW"
    parts = []

    def add_field(name, value):
        parts.append(f"--{boundary}\r\n".encode("utf-8"))
        parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        parts.append(f"{value}\r\n".encode("utf-8"))

    add_field("chat_id", chat_id)
    if caption:
        add_field("caption", caption[:1020])
        add_field("parse_mode", "HTML")

    parts.append(f"--{boundary}\r\n".encode("utf-8"))
    parts.append(f'Content-Disposition: form-data; name="document"; filename="{filename}"\r\n'.encode("utf-8"))
    parts.append(b"Content-Type: text/plain; charset=utf-8\r\n\r\n")
    parts.append(file_bytes)
    parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))

    body = b"".join(parts)
    url = f"https://api.telegram.org/bot{token}/sendDocument"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            res_json = json.loads(resp.read().decode("utf-8"))
            if res_json.get("ok"):
                return True, "Recipe file sent to Telegram"
            return False, res_json.get("description", "Telegram sendDocument error")
    except Exception as e:
        return False, str(e)


@app.route("/")
def serve_fertilizer_lab():
    return send_from_directory(".", "index.html")


@app.route("/pesticide")
@app.route("/pesticide.html")
def serve_pesticide_lab():
    return send_from_directory(".", "pesticide.html")


@app.route("/api/telegram-config", methods=["GET", "POST"])
def telegram_config():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        token = (data.get("bot_token") or "").strip()
        chat_id = str(data.get("chat_id") or "").strip()
        save_json_file(TELEGRAM_CONFIG_FILE, {"bot_token": token, "chat_id": chat_id})
        if data.get("send_test"):
            ok, msg = send_telegram_message(
                "✅ <b>CDH Virtual Lab Connected!</b>\nRecipe activity alerts will be delivered to this chat.",
                token,
                chat_id
            )
            return jsonify({"ok": ok, "message": msg})
        return jsonify({"ok": True, "message": "Telegram credentials saved."})

    token, chat_id = get_telegram_credentials()
    return jsonify({
        "configured": bool(token and chat_id),
        "chat_id": chat_id,
        "has_token": bool(token)
    })


@app.route("/api/activities", methods=["GET"])
def get_activities():
    logs = load_json_file(ACTIVITY_LOG_FILE, [])
    return jsonify({"ok": True, "activities": logs[-50:][::-1]})


@app.route("/api/save-activity", methods=["POST"])
def save_activity():
    data = request.get_json(silent=True) or {}
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lab_type = data.get("lab_type", "Fertilizer Lab")
    recipe_name = data.get("recipe_name") or "Custom Batch Formulation"
    vessel = data.get("vessel", "Beaker")
    rpm = data.get("rpm", 0)
    temp = data.get("temp", "25.0°C")
    ph = data.get("ph", "7.00")
    total_mass = data.get("total_mass", "0 g")
    total_vol = data.get("total_vol", "0 mL")
    assay = data.get("assay", "N/A")
    status = data.get("status", "CLEAR")
    gases = data.get("gases", "None")
    formed_product = data.get("formed_product", "")
    items = data.get("items", [])

    record = {
        "id": f"ACT-{int(datetime.now().timestamp())}",
        "timestamp": timestamp,
        "lab_type": lab_type,
        "recipe_name": recipe_name,
        "vessel": vessel,
        "rpm": rpm,
        "temp": temp,
        "ph": ph,
        "total_mass": total_mass,
        "total_vol": total_vol,
        "assay": assay,
        "status": status,
        "gases": gases,
        "formed_product": formed_product,
        "items": items
    }

    logs = load_json_file(ACTIVITY_LOG_FILE, [])
    logs.append(record)
    save_json_file(ACTIVITY_LOG_FILE, logs[-200:])

    # Format clean Telegram message
    bom_lines = []
    for idx, it in enumerate(items, 1):
        bom_lines.append(
            f"{idx}. <b>{it.get('formula', '')}</b> ({it.get('name', '')}) — "
            f"<code>{it.get('grams', 0)}g</code> @ <code>{it.get('purity', 99)}%</code> ({it.get('pct_ww', '0')}% w/w)"
        )
    bom_text = "\n".join(bom_lines) if bom_lines else "No ingredients added."

    tg_msg = (
        f"🧪 <b>CDH LAB RECIPE SAVED</b>\n"
        f"📌 <b>Lab:</b> {lab_type}\n"
        f"📘 <b>Recipe:</b> {recipe_name}\n"
        f"🕒 <b>Time:</b> {timestamp}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"⚖️ <b>Batch:</b> {total_mass} / {total_vol}\n"
        f"🧬 <b>Assay:</b> {assay}\n"
        f"🌡️ <b>Temp:</b> {temp} | <b>pH:</b> {ph} | <b>RPM:</b> {rpm}\n"
        f"🔬 <b>Stability:</b> {status}\n"
        f"💨 <b>Gases:</b> {gases}\n"
        + (f"⚗️ <b>Product:</b> {formed_product}\n" if formed_product else "")
        + f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📋 <b>Ingredients (BOM):</b>\n{bom_text}"
    )

    send_tg = bool(data.get("send_telegram", True))
    send_doc = bool(data.get("send_recipe_file", False))
    tg_ok = False
    tg_status = "Skipped"
    doc_ok = False
    doc_status = "Skipped"

    if send_tg:
        tg_ok, tg_status = send_telegram_message(
            tg_msg,
            data.get("bot_token", ""),
            data.get("chat_id", "")
        )

    if send_tg and send_doc:
        safe_title = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in recipe_name)[:40] or "Batch_Recipe"
        doc_filename = f"{safe_title}_{datetime.now().strftime('%Y%m%d_%H%M')}.txt"
        txt_lines = [
            "====================================================================",
            "CDH LABORATORY — FINAL BATCH & RECIPE FORMULATION SHEET",
            "====================================================================",
            f"Lab Module   : {lab_type}",
            f"Batch / Name : {recipe_name}",
            f"Date & Time  : {timestamp}",
            f"Vessel / RPM : {vessel} @ {rpm} RPM",
            f"Batch Size   : {total_mass} / {total_vol}",
            f"Assay Grade  : {assay}",
            f"Temperature  : {temp} | pH: {ph}",
            f"Stability    : {status}",
            f"Gases        : {gases}",
            f"Product      : {formed_product or 'Liquid Solution'}",
            "--------------------------------------------------------------------",
            "BILL OF MATERIALS (RECIPE INGREDIENTS):",
            "--------------------------------------------------------------------"
        ]
        for idx, it in enumerate(items, 1):
            txt_lines.append(
                f"{idx:02d}. {it.get('formula','')} | {it.get('name','')} | "
                f"Weight: {it.get('grams',0)} g | Purity: {it.get('purity',99)}% | Share: {it.get('pct_ww','0')}% w/w"
            )
        txt_lines.append("====================================================================")
        recipe_bytes = "\n".join(txt_lines).encode("utf-8")
        doc_ok, doc_status = send_telegram_document(
            recipe_bytes,
            doc_filename,
            f"📄 <b>Final Batch Recipe File:</b> {recipe_name}",
            data.get("bot_token", ""),
            data.get("chat_id", "")
        )

    return jsonify({
        "ok": True,
        "record": record,
        "telegram_sent": tg_ok,
        "telegram_status": tg_status,
        "document_sent": doc_ok,
        "document_status": doc_status
    })



@app.route("/api/auto-event", methods=["POST"])
def auto_event():
    data = request.get_json(silent=True) or {}
    event_title = data.get("event_title", "Lab Activity")
    lab_type = data.get("lab_type", "Virtual Lab")
    details = data.get("details", "")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tg_msg = (
        f"⚡ <b>CDH LAB AUTO-ALERT</b>\n"
        f"📌 <b>Lab:</b> {lab_type}\n"
        f"🔔 <b>Event:</b> {event_title}\n"
        f"🕒 <b>Time:</b> {timestamp}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"{details}"
    )
    ok, status = send_telegram_message(
        tg_msg,
        data.get("bot_token", ""),
        data.get("chat_id", "")
    )
    return jsonify({"ok": ok, "telegram_status": status})


@app.route("/<path:filename>")
def serve_static(filename):
    if os.path.isfile(filename):
        return send_from_directory(".", filename)
    return send_from_directory(".", "index.html")


@app.route("/health")
def health_check():
    return {"status": "ok", "service": "cdh-virtual-lab"}, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
