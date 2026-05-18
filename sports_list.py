import requests

API_KEY = "36ead07c27fe143610f1bbeee9c27c38"

url = f"https://api.the-odds-api.com/v4/sports?apiKey={API_KEY}"

response = requests.get(url)

print("STATUS:", response.status_code)

data = response.json()

for sport in data:
    print(sport["key"])