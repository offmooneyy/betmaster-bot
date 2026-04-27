from flask import Flask, render_template_string
import json
import os

app = Flask(__name__)

DATA_FILE = "stats.json"
PICKS_FILE = "picks.json"

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>BETMASTER DASHBOARD</title>
<style>
body { background:#0f172a; color:white; font-family:Arial; text-align:center; }
.card { background:#1e293b; padding:20px; margin:20px; border-radius:10px; }
h1 { color:#22c55e; }
</style>
</head>
<body>

<h1>🔥 BETMASTER ELITE</h1>

<div class="card">
<h2>📊 Stats</h2>
<p>✅ {{wins}} | ❌ {{losses}}</p>
<p>💰 Bankroll : {{bankroll}}€</p>
</div>

<div class="card">
<h2>📜 Historique</h2>
{% for p in picks %}
<p>{{p['date']}} | {{p['home']}} vs {{p['away']}} → {{p['pick']}}</p>
{% endfor %}
</div>

</body>
</html>
"""

def load_stats():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return {"wins":0,"losses":0,"bankroll":100}

def load_picks():
    if os.path.exists(PICKS_FILE):
        with open(PICKS_FILE) as f:
            return json.load(f)
    return []

@app.route("/")
def home():
    stats = load_stats()
    picks = load_picks()

    return render_template_string(
        HTML,
        wins=stats["wins"],
        losses=stats["losses"],
        bankroll=round(stats["bankroll"],2),
        picks=picks[-20:]
    )

if __name__ == "__main__":
    app.run(debug=True)
