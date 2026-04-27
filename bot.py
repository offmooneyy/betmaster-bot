from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
import requests
from datetime import datetime, UTC
import json
import os

# 🔑 CONFIG
TOKEN = "8765332224:AAETxrug65NCx22L9Sbm3OmdgwpI4anoSF0"
API_KEY = "a0e5a21c57d643c5906b46c54c2d02a0"
CHANNEL_ID = -1003924780043

DATA_FILE = "stats.json"
PICKS_FILE = "picks.json"

last_sent_date = None

# =========================
# 📊 STATS
# =========================
def load_stats():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"wins": 0, "losses": 0, "bankroll": 100}

def save_stats(stats):
    with open(DATA_FILE, "w") as f:
        json.dump(stats, f)

stats = load_stats()

# =========================
# 📊 PICKS
# =========================
def load_picks():
    if os.path.exists(PICKS_FILE):
        with open(PICKS_FILE, "r") as f:
            return json.load(f)
    return []

def save_picks(picks):
    with open(PICKS_FILE, "w") as f:
        json.dump(picks, f)

# =========================
# 📊 DATA
# =========================
def get_team_data(league_code):
    url = f"https://api.football-data.org/v4/competitions/{league_code}/standings"
    headers = {"X-Auth-Token": API_KEY}

    try:
        res = requests.get(url, headers=headers).json()
        table = res["standings"][0]["table"]

        data = {}
        for t in table:
            data[t["team"]["name"]] = {
                "rank": t["position"],
                "gf": t["goalsFor"],
                "ga": t["goalsAgainst"],
                "points": t["points"],
                "played": t["playedGames"]
            }
        return data
    except:
        return {}

# =========================
# 🧠 IA SCORE
# =========================
def ia_score(team):
    gf = team.get("gf", 0)
    ga = team.get("ga", 0)
    points = team.get("points", 0)
    rank = team.get("rank", 10)
    played = max(1, team.get("played", 1))

    avg_scored = gf / played
    avg_conceded = ga / played

    return (
        avg_scored * 2 +
        (avg_scored - avg_conceded) * 1.5 +
        points * 0.2 -
        rank * 0.5
    )

# =========================
# 🎯 SCORE
# =========================
def predict_score(home, away):
    return f"{round(home.get('gf',0)/max(1,home.get('played',1)))}-{round(away.get('gf',0)/max(1,away.get('played',1)))}"

# =========================
# 📊 ANALYSE
# =========================
def analyse_txt(d_home, d_away):
    txt = []

    if d_home["rank"] < d_away["rank"]:
        txt.append("Classement")
    if d_home["gf"] > d_away["gf"]:
        txt.append("Attaque")
    if d_home["ga"] < d_away["ga"]:
        txt.append("Défense")

    return " / ".join(txt) if txt else "Équilibré"

# =========================
# 🎯 PICKS FILTRÉS
# =========================
def find_top_picks(matches):
    results = []
    GOOD_LEAGUES = ["PL", "PD", "SA", "BL1", "FL1"]

    for m in matches:
        code = m["competition"]["code"]

        if code not in GOOD_LEAGUES:
            continue

        home = m["homeTeam"]["name"]
        away = m["awayTeam"]["name"]

        data = get_team_data(code)
        d_home = data.get(home)
        d_away = data.get(away)

        if not d_home or not d_away:
            continue

        s_home = ia_score(d_home)
        s_away = ia_score(d_away)

        diff = abs(s_home - s_away)

        if diff < 8:
            continue
        if diff > 25:
            continue

        results.append((diff, m, s_home, s_away, d_home, d_away))

    results.sort(reverse=True, key=lambda x: x[0])
    return results[:3]

# =========================
# 📅 ENVOI AVEC FALLBACK
# =========================
async def send_auto(context: ContextTypes.DEFAULT_TYPE):
    global last_sent_date

    today = datetime.now(UTC).strftime("%Y-%m-%d")

    if last_sent_date == today:
        return

    headers = {"X-Auth-Token": API_KEY}

    try:
        res = requests.get(
            "https://api.football-data.org/v4/matches",
            headers=headers,
            params={"dateFrom": today, "dateTo": today}
        ).json()

        matches = res.get("matches", [])
        if not matches:
            return

        picks = find_top_picks(matches)

        # 🔥 FALLBACK INTELLIGENT
        if not picks:
            print("⚠️ fallback intelligent")

            all_matches = []

            for m in matches:
                home = m["homeTeam"]["name"]
                away = m["awayTeam"]["name"]
                code = m["competition"]["code"]

                data = get_team_data(code)
                d_home = data.get(home)
                d_away = data.get(away)

                if not d_home or not d_away:
                    continue

                s_home = ia_score(d_home)
                s_away = ia_score(d_away)
                diff = abs(s_home - s_away)

                if diff < 5:
                    continue
                if diff > 30:
                    continue

                all_matches.append((diff, m, s_home, s_away, d_home, d_away))

            all_matches.sort(reverse=True, key=lambda x: x[0])
            picks = all_matches[:3]

        picks_data = load_picks()

        message = f"\n🔥 BETMASTER ELITE V3\n📅 {today}\n━━━━━━━━━━━━━━\n"

        for i, (diff, m, s_home, s_away, d_home, d_away) in enumerate(picks, 1):

            home = m["homeTeam"]["name"]
            away = m["awayTeam"]["name"]
            comp = m["competition"]["name"]
            time = m["utcDate"][11:16]

            pick = home if s_home > s_away else away
            confidence = min(9, int(diff/5))

            # 🚫 skip mauvais pick
            if confidence < 4:
                continue

            score = predict_score(d_home, d_away)

            message += f"""
#{i} 🔥
⚔️ {home} vs {away}
🏆 {comp} | ⏰ {time}

💡 Pick : {pick}
🎯 Score : {score}
⭐ Confiance : {confidence}/10

📊 {analyse_txt(d_home,d_away)}
━━━━━━━━━━━━━━
"""

            picks_data.append({
                "home": home,
                "away": away,
                "pick": pick,
                "date": today,
                "checked": False
            })

        save_picks(picks_data)

        message += f"""
📈 STATS
✅ {stats['wins']} | ❌ {stats['losses']}
💰 Bankroll : {round(stats['bankroll'],2)}€
"""

        await context.bot.send_message(chat_id=CHANNEL_ID, text=message)

        last_sent_date = today

    except Exception as e:
        print("Erreur:", e)

# =========================
# 🤖 START
# =========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🤖 BOT V3 PRO ACTIVÉ")

# =========================
# 🚀 BOT
# =========================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))

app.job_queue.run_repeating(send_auto, interval=3600, first=10)

print("🚀 BOT FINAL PRO LANCÉ")
app.run_polling()
