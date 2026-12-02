import os
import json
import requests
from pathlib import Path
from datetime import datetime, timezone

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
PINCODE = os.environ.get("PINCODE", "422101")

API = "https://zepto-scraper.omkar.cloud/zepto/products/search"
STATE_FILE = Path("seen_products.json")

def telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": CHAT_ID, "text": message},
        timeout=30
    )
    response.raise_for_status()

def load_seen():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return []

def main():
    seen = set(load_seen())
    found = []
    status = []

    # Zepto search
    try:
        response = requests.get(
            API,
            params={"query": "Hot Wheels", "location": PINCODE, "page": 1},
            timeout=45
        )
        response.raise_for_status()
        data = response.json()

        if not isinstance(data.get("products"), list):
            raise ValueError("Unexpected response format")

        status.append("Zepto: search successful")

        for product in data["products"]:
            name = str(product.get("name", ""))
            stock = product.get("stock") or {}
            product_id = str(product.get("id", ""))

            if (
                "hot wheels" in name.lower()
                and stock.get("is_in_stock") is True
                and product_id
            ):
                if product_id not in seen:
                    found.append(
                        f"🛒 {name}\n"
                        f"Price: ₹{(product.get('pricing') or {}).get('price', 'N/A')}\n"
                        f"Link: {product.get('link', 'Not available')}\n"
                        f"Store: Zepto"
                    )
                    seen.add(product_id)

    except Exception as error:
        status.append(f"Zepto: CHECK FAILED ({error})")

    # Blinkit is not yet connected.
    status.append("Blinkit: NOT CONFIGURED — no stock claim made")

    # Send newly discovered products
    for item in found:
        telegram("🚗 HOT WHEELS ALERT\n\n" + item)

    # Save product IDs for duplicate prevention
    STATE_FILE.write_text(json.dumps(sorted(seen), indent=2))

    report = (
        "🏁 HOT WHEELS RADAR\n"
        f"Location PIN: {PINCODE}\n"
        f"Time: {datetime.now(timezone.utc).isoformat()}\n\n"
        + "\n".join(status)
        + f"\n\nNew in-stock products: {len(found)}"
    )
    telegram(report)

if __name__ == "__main__":
    main()
