import streamlit as st
from PIL import Image
import requests
import pandas as pd
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="ArbEdge",
    page_icon="logo.png",
    layout="wide"
)
logo = Image.open("logo.png")

# =========================================================
# AUTO REFRESH
# =========================================================

st_autorefresh(
    interval=10000,
    key="arbrefresh"
)

# =========================================================
# CUSTOM DARK STYLE
# =========================================================

st.markdown("""
<style>

.main {
    background-color: #0E1117;
    color: white;
}

.block-container {
    padding-top: 2rem;
}

div[data-testid="metric-container"] {
    background-color: #161B22;
    border: 1px solid #30363D;
    padding: 15px;
    border-radius: 10px;
}

.stDataFrame {
    border-radius: 10px;
}

h1, h2, h3 {
    color: #58A6FF;
}

</style>
""", unsafe_allow_html=True)

# =========================================================
# CONFIG
# =========================================================

API_KEY = "fda6bbdce8ab7c743df5e05ef8ba1898"

BOT_TOKEN = "8894864505:AAHmlhDsD81Wwoew8DNxnMEaGlxYKFvehx4"

CHAT_ID = 5226918379

SPORTS = [
    "baseball_mlb",
    "americanfootball_nfl"
]

# =========================================================
# TELEGRAM FUNCTION
# =========================================================

def send_telegram(message):

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    payload = {
        "chat_id": CHAT_ID,
        "text": message
    }

    try:
        requests.post(url, data=payload)

    except:
        pass

# =========================================================
# STAKE CALCULATOR
# =========================================================

def calculate_stakes(best_odds, bankroll):

    inverse_total = sum(
        1 / x["price"]
        for x in best_odds.values()
    )

    stakes = {}

    for team, info in best_odds.items():

        odd = info["price"]

        stake = (
            ((1 / odd) / inverse_total)
            * bankroll
        )

        payout = stake * odd

        stakes[team] = {
            "stake": round(stake, 2),
            "payout": round(payout, 2)
        }

    return stakes

# =========================================================
# HEADER
# =========================================================

st.image(logo, width=180)

st.title("ArbEdge")

st.markdown(
    "### Real-Time Arbitrage Intelligence"
)

st.markdown(
    "### Professional Real-Time Arbitrage Dashboard"
)

st.write(
    f"Last Updated: "
    f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)

# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.header("⚙️ Settings")

bankroll = st.sidebar.number_input(
    "Bankroll ($)",
    min_value=10,
    value=100,
    step=10
)

alert_threshold = st.sidebar.slider(
    "Minimum Profit Alert (%)",
    min_value=1,
    max_value=20,
    value=2
)

send_alerts = st.sidebar.checkbox(
    "Enable Telegram Alerts",
    value=True
)

# =========================================================
# METRICS
# =========================================================

metric1, metric2, metric3 = st.columns(3)

# =========================================================
# MAIN DATA
# =========================================================

all_arbs = []

matches_scanned = 0

# =========================================================
# LOOP SPORTS
# =========================================================

for sport in SPORTS:

    url = (
        f"https://api.the-odds-api.com/v4/sports/"
        f"{sport}/odds/?apiKey={API_KEY}"
        f"&regions=us,uk"
        f"&markets=h2h"
        f"&oddsFormat=decimal"
    )

    try:

        response = requests.get(
            url,
            timeout=15
        )

        if response.status_code != 200:
            continue

        data = response.json()

        # =================================================
        # LOOP MATCHES
        # =================================================

        for match in data:

            matches_scanned += 1

            home = match.get("home_team")
            away = match.get("away_team")

            best_odds = {}

            bookmakers = match.get(
                "bookmakers",
                []
            )

            # =============================================
            # FIND BEST ODDS
            # =============================================

            for bookmaker in bookmakers:

                bookie_name = bookmaker.get(
                    "title"
                )

                for market in bookmaker.get(
                    "markets",
                    []
                ):

                    if market.get("key") != "h2h":
                        continue

                    for outcome in market.get(
                        "outcomes",
                        []
                    ):

                        name = outcome.get("name")
                        price = outcome.get("price")

                        if (
                            name is None
                            or price is None
                        ):
                            continue

                        if (
                            name not in best_odds
                            or price >
                            best_odds[name]["price"]
                        ):

                            best_odds[name] = {
                                "price": price,
                                "bookmaker": bookie_name
                            }

            odds = [
                x["price"]
                for x in best_odds.values()
            ]

            if len(odds) < 2:
                continue

            # =============================================
            # ARBITRAGE CALCULATION
            # =============================================

            arb_total = sum(
                1 / odd
                for odd in odds
            )

            profit = (
                (1 - arb_total)
                * 100
            )

            # =============================================
            # REAL ARB
            # =============================================

            if arb_total < 1:

                stakes = calculate_stakes(
                    best_odds,
                    bankroll
                )

                odds_text = ""

                for (
                    team,
                    info
                ) in best_odds.items():

                    odds_text += (
                        f"{team}: "
                        f"{info['price']} "
                        f"({info['bookmaker']})\n"
                    )

                stake_text = ""

                for (
                    team,
                    data2
                ) in stakes.items():

                    stake_text += (
                        f"{team}\n"
                        f"Stake: "
                        f"${data2['stake']} | "
                        f"Payout: "
                        f"${data2['payout']}\n\n"
                    )

                all_arbs.append({

                    "Match":
                    f"{home} vs {away}",

                    "Profit %":
                    round(profit, 2),

                    "Arb Total":
                    round(arb_total, 4),

                    "Best Odds":
                    odds_text,

                    "Stake Distribution":
                    stake_text

                })

                # =========================================
                # TELEGRAM ALERT
                # =========================================

                if (
                    send_alerts
                    and profit >= alert_threshold
                ):

                    message = (
                        f"🔥 Arbitrage Opportunity\n\n"
                        f"{home} vs {away}\n\n"
                        f"Profit: "
                        f"{profit:.2f}%\n\n"
                        f"{stake_text}"
                    )

                    send_telegram(message)

    except:
        pass

# =========================================================
# SORT DATA
# =========================================================

if len(all_arbs) > 0:

    df = pd.DataFrame(all_arbs)

    df = df.sort_values(
        by="Profit %",
        ascending=False
    )

else:

    df = pd.DataFrame()

# =========================================================
# METRICS DISPLAY
# =========================================================

metric1.metric(
    "Matches Scanned",
    matches_scanned
)

metric2.metric(
    "Arbitrage Found",
    len(df)
)

if len(df) > 0:

    metric3.metric(
        "Top Profit %",
        f"{df.iloc[0]['Profit %']}%"
    )

else:

    metric3.metric(
        "Top Profit %",
        "0%"
    )

# =========================================================
# MAIN TABLE
# =========================================================

st.divider()

st.header("📊 Live Arbitrage Opportunities")

if len(df) == 0:

    st.warning(
        "No arbitrage opportunities found."
    )

else:

    st.dataframe(
        df,
        use_container_width=True,
        height=700
    )

    st.success(
        f"Total Opportunities: "
        f"{len(df)}"
    )

# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    "Ultimate Arbitrage Scanner • "
    "Live Odds Monitoring • "
    "Auto Refresh Enabled"
)