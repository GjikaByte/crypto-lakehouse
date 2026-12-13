from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

URL = "https://data-api.binance.vision/api/v3/exchangeInfo"
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "bronze" / "exchange_info"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with urlopen(URL, timeout=30) as response:
        body = response.read()
    path = OUT_DIR / f"exchange_info_{stamp}.json"
    with open(path, "xb") as f:
        f.write(body)
    print(f"{path} {len(body)} bytes")


if __name__ == "__main__":
    main()
