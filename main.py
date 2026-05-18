import requests
import time
import os
from datetime import datetime

# =========================================================
# CONFIG
# =========================================================

API_KEY = "fda6bbdce8ab7c743df5e05ef8ba1898"

BOT_TOKEN = "8894864505:AAHmlhDsD81Wwoew8DNxnMEaGlxYKFvehx4"

CHAT_ID = 5226918379

# Total bankroll for stake calculations
BANKROLL = 100

# Refresh speed in seconds
REFRESH_TIME = 10

# Cooldown before same arb alerts again
COOLDOWN_SECONDS = 1200  # 20 minutes

# Minimum profit % for Telegram alerts
ALERT_THRESHOLD = 2

# =========================================================
# SPORTS
# =========================================================

SPORTS = [
    "baseball_mlb",
    "americanfootball_nfl"
]

# =========================================================
# MEMORY
# =========================================================

# Prevent duplicate alerts
alert_memory = {}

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

    except Exception as e:

        print("Telegram Error:", e)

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
# CHECK COOLDOWN
# =========================================================

def can_alert(arb_id):

    now = time.time()

    if arb_id not in alert_memory:

        alert_memory[arb_id] = now
        return True

    last_alert = alert_memory[arb_id]

    if now - last_alert > COOLDOWN_SECONDS:

        alert_memory[arb_id] = now
        return True

    return False

# =========================================================
# MAIN LOOP
# =========================================================

while True:

    try:

        os.system("cls")

        print("=" * 60)
        print("         ULTIMATE ARBITRAGE SCANNER")
        print(f"         Updated: {datetime.now().strftime('%H:%M:%S')}")
        print("=" * 60)

        total_matches = 0
        total_arbs = 0

        all_arbs = []

        # =================================================
        # LOOP SPORTS
        # =================================================

        for sport in SPORTS:

            print(f"\nChecking: {sport}")

            url = (
                f"https://api.the-odds-api.com/v4/sports/"
                f"{sport}/odds/?apiKey={API_KEY}"
                f"&regions=us,uk"
                f"&markets=h2h"
                f"&oddsFormat=decimal"
            )

            response = requests.get(
                url,
                timeout=15
            )

            print("Status:", response.status_code)

            if response.status_code != 200:

                print("API ERROR")
                continue

            data = response.json()

            print(f"Matches found: {len(data)}")

            # =============================================
            # LOOP MATCHES
            # =============================================

            for match in data:

                total_matches += 1

                home = match.get("home_team")
                away = match.get("away_team")

                best_odds = {}

                bookmakers = match.get(
                    "bookmakers",
                    []
                )

                # =========================================
                # FIND BEST ODDS
                # =========================================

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

                # =========================================
                # NEED AT LEAST 2 OUTCOMES
                # =========================================

                if len(odds) < 2:
                    continue

                # =========================================
                # ARBITRAGE CALCULATION
                # =========================================

                arb_total = sum(
                    1 / odd
                    for odd in odds
                )

                profit = (
                    (1 - arb_total)
                    * 100
                )

                # =========================================
                # REAL ARBITRAGE
                # =========================================

                if arb_total < 1:

                    total_arbs += 1

                    stakes = calculate_stakes(
                        best_odds,
                        BANKROLL
                    )

                    arb_id = (
                        f"{home}_{away}_"
                        f"{round(profit, 2)}"
                    )

                    all_arbs.append({

                        "home": home,
                        "away": away,
                        "profit": profit,
                        "arb_total": arb_total,
                        "best_odds": best_odds,
                        "stakes": stakes,
                        "arb_id": arb_id

                    })

        # =================================================
        # SORT BY MOST PROFITABLE
        # =================================================

        all_arbs.sort(
            key=lambda x: x["profit"],
            reverse=True
        )

        # =================================================
        # DISPLAY RESULTS
        # =================================================

        if not all_arbs:

            print("\nNo arbitrage opportunities found.")

        for arb in all_arbs:

            home = arb["home"]
            away = arb["away"]

            profit = arb["profit"]
            arb_total = arb["arb_total"]

            best_odds = arb["best_odds"]
            stakes = arb["stakes"]

            arb_id = arb["arb_id"]

            print("\n" + "-" * 60)

            print(f"{home} vs {away}")

            print("-" * 60)

            print("\nBEST ODDS:\n")

            for team, info in best_odds.items():

                print(
                    f"{team}: "
                    f"{info['price']} "
                    f"({info['bookmaker']})"
                )

            print("\nARBITRAGE CHECK")

            print("-" * 50)

            print(
                f"Arb Total: "
                f"{arb_total:.4f}"
            )

            print(
                f"Profit: "
                f"{profit:.2f}%"
            )

            # =============================================
            # LABELS
            # =============================================

            if profit > 5:

                label = "🔥 STRONG ARB"

            elif profit > 2:

                label = "GOOD ARB"

            else:

                label = "SMALL ARB"

            print(f">>> {label} <<<")

            # =============================================
            # STAKE DISPLAY
            # =============================================

            print("\nSTAKE DISTRIBUTION")

            print("-" * 50)

            stake_text = ""

            for team, data in stakes.items():

                print(
                    f"{team}: "
                    f"Stake = "
                    f"${data['stake']} | "
                    f"Payout = "
                    f"${data['payout']}"
                )

                stake_text += (
                    f"{team}\n"
                    f"Stake: "
                    f"${data['stake']}\n"
                    f"Payout: "
                    f"${data['payout']}\n\n"
                )

            # =============================================
            # TELEGRAM ALERTS
            # =============================================

            if (
                profit >= ALERT_THRESHOLD
                and can_alert(arb_id)
            ):

                alert_message = (
                    f"{label}\n\n"
                    f"{home} vs {away}\n\n"
                    f"Profit: "
                    f"{profit:.2f}%\n"
                    f"Arb Total: "
                    f"{arb_total:.4f}\n\n"
                    f"{stake_text}"
                )

                send_telegram(alert_message)

        # =================================================
        # SUMMARY
        # =================================================

        print("\n" + "=" * 60)

        print("SUMMARY")

        print("=" * 60)

        print(
            f"Matches Scanned: "
            f"{total_matches}"
        )

        print(
            f"Arbitrage Found: "
            f"{total_arbs}"
        )

    except Exception as e:

        print("ERROR:", e)

    # =====================================================
    # REFRESH TIMER
    # =====================================================

    print(
        f"\nRefreshing in "
        f"{REFRESH_TIME} seconds..."
    )

    time.sleep(REFRESH_TIME)