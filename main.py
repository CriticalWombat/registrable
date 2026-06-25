import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

CF_TOKEN = os.environ["CF_Token"]
CF_ACCOUNT_ID = os.environ["CF_ID"]
CF_API_BASE = "https://api.cloudflare.com/client/v4"
CACHE_FILE = Path(__file__).parent / "checked.json"
AVAILABLE_FILE = Path(__file__).parent / "available.json"


def load_cache() -> dict[str, str]:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text())
    return {}


def save_cache(cache: dict[str, str]) -> None:
    CACHE_FILE.write_text(json.dumps(cache, indent=2, sort_keys=True))


def load_available() -> dict[str, dict]:
    if AVAILABLE_FILE.exists():
        return json.loads(AVAILABLE_FILE.read_text())
    return {}


def save_available(available: dict[str, dict]) -> None:
    AVAILABLE_FILE.write_text(json.dumps(available, indent=2, sort_keys=True))


def check_domains(domains: list[str], cache: dict[str, str]) -> tuple[list[dict], list[str]]:
    uncached = [d for d in domains if d not in cache]
    skipped = [d for d in domains if d in cache]

    if skipped:
        print(f"Skipping {len(skipped)} cached domain(s): {', '.join(skipped)}")

    results = []
    headers = {
        "Authorization": f"Bearer {CF_TOKEN}",
        "Content-Type": "application/json",
    }

    for i in range(0, len(uncached), 20):
        batch = uncached[i : i + 20]
        resp = httpx.post(
            f"{CF_API_BASE}/accounts/{CF_ACCOUNT_ID}/registrar/domain-check",
            headers=headers,
            json={"domains": batch},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("success") and data.get("result", {}).get("domains"):
            results.extend(data["result"]["domains"])
        elif not data.get("success"):
            print(f"Cloudflare API error: {data.get('errors', [])}", file=sys.stderr)

    return results, skipped


def display_results(domains: list[dict]) -> None:
    available = [d for d in domains if d.get("registrable")]
    unavailable = [d for d in domains if not d.get("registrable")]

    print(f"\n{'='*62}")
    print(f"  AVAILABLE DOMAINS ({len(available)} found)")
    print(f"{'='*62}")

    if available:
        def sort_key(d):
            try:
                return float(d.get("pricing", {}).get("registration_cost") or 9999)
            except (TypeError, ValueError):
                return 9999

        for domain in sorted(available, key=sort_key):
            pricing = domain.get("pricing", {})
            reg = pricing.get("registration_cost", "N/A")
            renew = pricing.get("renewal_cost", "N/A")
            currency = pricing.get("currency", "USD")
            print(f"  ✓  {domain.get('name', ''):<38} Register: ${reg} | Renew: ${renew} {currency}")
    else:
        print("  No available domains found.")

    if unavailable:
        print(f"\n{'='*62}")
        print(f"  UNAVAILABLE ({len(unavailable)})")
        print(f"{'='*62}")
        for domain in unavailable:
            reason = domain.get("reason", "taken")
            print(f"  ✗  {domain.get('name', ''):<38} ({reason})")


def main() -> None:
    if len(sys.argv) > 1:
        domains = sys.argv[1:]
    elif not sys.stdin.isatty():
        domains = sys.stdin.read().split()
    else:
        print("Usage:")
        print("  python3 main.py example.com myapp.dev coolproject.app")
        print("  echo 'example.com myapp.dev' | python3 main.py")
        sys.exit(1)

    domains = [d.strip().lower() for d in domains if d.strip()]
    if not domains:
        print("No domains provided.")
        sys.exit(1)

    cache = load_cache()
    available = load_available()
    # Treat already-confirmed-available domains as cached so we don't re-query them
    skip = {**cache, **{k: "available" for k in available}}
    print(f"Checking {len(domains)} domain(s) via Cloudflare...")
    results, skipped = check_domains(domains, skip)

    if results:
        display_results(results)

        for domain in results:
            name = domain["name"]
            if domain.get("registrable"):
                pricing = domain.get("pricing", {})
                available[name] = {
                    "registration_cost": pricing.get("registration_cost"),
                    "renewal_cost": pricing.get("renewal_cost"),
                    "currency": pricing.get("currency", "USD"),
                }
            else:
                cache[name] = domain.get("reason", "unavailable")

        save_cache(cache)
        save_available(available)
        print(f"\nCache updated → {CACHE_FILE.name} ({len(cache)} entries)")
        print(f"Available saved → {AVAILABLE_FILE.name} ({len(available)} entries)")
    elif not skipped:
        print("No results returned from Cloudflare API.")


if __name__ == "__main__":
    main()
