import requests

BOT_TOKEN = "8894864505:AAHmlhDsD81Wwoew8DNxnMEaGlxYKFvehx4"
CHAT_ID = 5226918379

url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

requests.post(url, data={
    "chat_id": CHAT_ID,
    "text": "🚀 Telegram test message working"
})