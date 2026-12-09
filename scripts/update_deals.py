import hashlib
import hmac
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ACCESS_KEY = os.environ.get("COUPANG_ACCESS_KEY", "").strip()
SECRET_KEY = os.environ.get("COUPANG_SECRET_KEY", "").strip()
DOMAIN = "https://api-gateway.coupang.com"
PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/products/goldbox"
KST = timezone(timedelta(hours=9))


def generate_hmac(method: str, url_path: str, secret_key: str, access_key: str) -> str:
    path, _, query = url_path.partition("?")
    dt_gmt = time.strftime("%y%m%dT%H%M%SZ", time.gmtime())
    message = f"{dt_gmt}{method}{path}{query}"
    signature = hmac.new(
        secret_key.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"CEA algorithm=HmacSHA256, access-key={access_key}, signed-date={dt_gmt}, signature={signature}"


def main():
    if not ACCESS_KEY or not SECRET_KEY:
        print("COUPANG_ACCESS_KEY / COUPANG_SECRET_KEY not set; skipping update.")
        return

    auth = generate_hmac("GET", PATH, SECRET_KEY, ACCESS_KEY)
    req = urllib.request.Request(
        DOMAIN + PATH,
        headers={"Authorization": auth, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"HTTP {e.code} error body: {body}")
        raise

    raw_items = payload.get("data") or []
    items = []
    for x in raw_items[:30]:
        items.append({
            "productId": x.get("productId"),
            "productName": x.get("productName"),
            "productPrice": x.get("productPrice"),
            "productImage": x.get("productImage"),
            "productUrl": x.get("productUrl"),
            "categoryName": x.get("categoryName", "골드박스"),
            "isRocket": x.get("isRocket", False),
        })

    out = {
        "updated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
        "items": items,
    }
    Path("deals.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Updated deals.json with {len(items)} items.")


if __name__ == "__main__":
    main()
