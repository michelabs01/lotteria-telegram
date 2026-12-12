import os, sqlite3, secrets, random
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

config = {}
env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                config[k] = v.strip('"').strip("'")

BOT_TOKEN = config.get("BOT_TOKEN", "")
ADMIN_IDS = [int(x.strip()) for x in config.get("ADMIN_ID", "0").split(",") if x.strip()]
DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lotteria.db")

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, tickets INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS codes (code TEXT PRIMARY KEY, tickets INTEGER DEFAULT 1, used INTEGER DEFAULT 0, used_by INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS winners (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, first_name TEXT, prize TEXT, status TEXT DEFAULT 'PENDING', created_at TEXT)")
    conn.commit()
    conn.close()

async def cmd_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Il tuo ID numerico è: `{update.effective_user.id}`", parse_mode="Markdown")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)", (user.id, user.username or "", user.first_name or "Cliente"))
    conn.commit()
    if context.args:
        code = context.args[0].strip()
        c.execute("SELECT tickets, used FROM codes WHERE code = ?", (code,))
        row = c.fetchone()
        if not row:
            await update.message.reply_text("❌ Codice non valido o inesistente.")
        elif row[1] == 1:
            await update.message.reply_text("⚠️ Questo codice è già stato utilizzato.")
        else:
            c.execute("UPDATE codes SET used = 1, used_by = ? WHERE code = ?", (user.id, code))
            c.execute("UPDATE users SET tickets = tickets + ? WHERE user_id = ?", (row[0], user.id))
            conn.commit()
            await update.message.reply_text(f"🎟️ Codice riscattato! +{row[0]} biglietto/i.")
    c.execute("SELECT tickets FROM users WHERE user_id = ?", (user.id,))
    tot = c.fetchone()[0]
    conn.close()
    await update.message.reply_text(f"☕ *Lotteria del Baretto*\nCiao {user.first_name}! Biglietti attivi: *{tot}*", parse_mode="Markdown")

async def genera(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS: return
    qty = int(context.args[0]) if len(context.args) > 0 else 5
    pts = int(context.args[1]) if len(context.args) > 1 else 1
    bot_username = (await context.bot.get_me()).username
    base_url = "https://" + "t.me/" + bot_username + "?start="
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    links = []
    for _ in range(qty):
        code = secrets.token_hex(4).upper()
        c.execute("INSERT INTO codes (code, tickets) VALUES (?, ?)", (code, pts))
        links.append(f"• `{code}` → {base_url}{code}")
    conn.commit()
    conn.close()
    await update.message.reply_text("✅ Codici generati:\n\n" + "\n".join(links), disable_web_page_preview=True)

async def stato(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS: return
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT COUNT(*), COALESCE(SUM(tickets), 0) FROM users WHERE tickets > 0")
    p, b = c.fetchone()
    c.execute("SELECT COUNT(*) FROM codes WHERE used = 0")
    cl = c.fetchone()[0]
    conn.close()
    await update.message.reply_text(f"📊 *Stato*\nPartecipanti: *{p}*\nBiglietti: *{b}*\nCodici liberi: *{cl}*", parse_mode="Markdown")

async def expire_prize(context: ContextTypes.DEFAULT_TYPE):
    winner_id, row_id, prize = context.job.data
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT status FROM winners WHERE id = ?", (row_id,))
    row = c.fetchone()
    if row and row[0] == "PENDING":
        c.execute("UPDATE winners SET status = 'EXPIRED' WHERE id = ?", (row_id,))
        conn.commit()
        try:
            await context.bot.send_message(winner_id, f"⌛ Tempo scaduto per il premio *{prize}*!", parse_mode="Markdown")
            await context.bot.send_message(ADMIN_IDS[0], f"⚠️ Premio *{prize}* scaduto. Puoi rifare /estrai.", parse_mode="Markdown")
        except Exception: pass
    conn.close()

async def estrai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS: return
    prize = " ".join(context.args) if context.args else "Caffè o Brioche Gratis"
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT user_id, first_name, tickets FROM users WHERE tickets > 0")
    rows = c.fetchall()
    if not rows:
        conn.close()
        return await update.message.reply_text("❌ Nessun biglietto nell'urna!")
    pool = [ (uid, fn) for uid, fn, tks in rows for _ in range(tks) ]
    winner_id, winner_name = random.choice(pool)
    c.execute("UPDATE users SET tickets = 0")
    c.execute("INSERT INTO winners (user_id, first_name, prize, created_at) VALUES (?, ?, ?, ?)", (winner_id, winner_name, prize, datetime.now().isoformat()))
    row_id = c.lastrowid
    conn.commit()
    conn.close()
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🎉 CONVALIDA AL BANCO (3 min)", callback_data=f"claim_{row_id}")]])
    await context.bot.send_message(winner_id, f"🏆 *HAI VINTO!*\nPremio: *{prize}*\n⏳ Hai *3 minuti* per mostrare questo messaggio al banco!", parse_mode="Markdown", reply_markup=kb)
    context.job_queue.run_once(expire_prize, when=180, data=(winner_id, row_id, prize))
    await update.message.reply_text(f"🎲 Estratto: *{winner_name}* (`{winner_id}`)\nPremio: *{prize}*", parse_mode="Markdown")

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data.startswith("claim_"):
        row_id = int(query.data.split("_")[1])
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT status, prize, first_name FROM winners WHERE id = ?", (row_id,))
        row = c.fetchone()
        if row and row[0] == "PENDING":
            c.execute("UPDATE winners SET status = 'CLAIMED' WHERE id = ?", (row_id,))
            conn.commit()
            await query.edit_message_text(f"✅ *PREMIO CONVALIDATO!*\nPremio: *{row[1]}*", parse_mode="Markdown")
            await context.bot.send_message(ADMIN_IDS[0], f"🎉 *{row[2]}* ha convalidato: *{row[1]}*!", parse_mode="Markdown")
        else:
            await query.edit_message_text("⚠️ Premio già riscattato o scaduto.")
        conn.close()

import io, qrcode

async def qr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS: return
    pts = int(context.args[0]) if len(context.args) > 0 else 1
    bot_username = (await context.bot.get_me()).username
    c_str = secrets.token_hex(4).upper()
    link = "https://" + "t.me/" + bot_username + "?start=" + c_str
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO codes (code, tickets) VALUES (?, ?)", (c_str, pts))
    conn.commit()
    conn.close()
    img = qrcode.make(link)
    bio = io.BytesIO()
    img.save(bio, "PNG")
    bio.seek(0)
    await update.message.reply_photo(photo=bio, caption=f"🎟️ QR Code monouso (+{pts} biglietto/i)\nCodice: {c_str}")

async def classifica(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT first_name, tickets FROM users WHERE tickets > 0 ORDER BY tickets DESC LIMIT 10")
    rows = c.fetchall()
    conn.close()
    if not rows:
        return await update.message.reply_text("📉 Nessun biglietto attivo in classifica al momento.")
    lines = [f"{i+1}. {fn} — *{tks}* biglietti" for i, (fn, tks) in enumerate(rows)]
    await update.message.reply_text("🏆 *Top 10 Biglietti Attivi*\n\n" + "\n".join(lines), parse_mode="Markdown")

async def vincitori(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS: return
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT first_name, prize, status, created_at FROM winners ORDER BY id DESC LIMIT 10")
    rows = c.fetchall()
    conn.close()
    if not rows:
        return await update.message.reply_text("📭 Nessuna estrazione effettuata finora.")
    lines = [f"• {dt[:16].replace('T',' ')} | *{fn}* — {pr} [{st}]" for fn, pr, st, dt in rows]
    await update.message.reply_text("📜 *Ultimi 10 Vincitori*\n\n" + "\n".join(lines), parse_mode="Markdown")

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_IDS: return
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET tickets = 0")
    conn.commit()
    conn.close()
    await update.message.reply_text("🧹 Urna azzerata manualmente! Tutti i biglietti attivi sono stati portati a 0.")

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    for cmd, fn in [("id", cmd_id), ("start", start), ("genera", genera), ("qr", qr), ("stato", stato), ("classifica", classifica), ("vincitori", vincitori), ("reset", reset), ("estrai", estrai)]:
        app.add_handler(CommandHandler(cmd, fn))
    app.add_handler(CallbackQueryHandler(button_callback))
    print("🤖 Bot Lotteria avviato!")
    app.run_polling()

if __name__ == "__main__":
    main()
