# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo does

This is a domain availability checker driven by conversation with Claude Code. The intended workflow is:
1. The user describes the kind of domain name they want (vibe, length, style)
2. Claude generates a batch of ~20 candidate domains
3. Claude runs `python3 main.py <domains...>` to check availability via the Cloudflare Registrar API
4. Results are cached on disk; repeat until the user finds something they like

There is no purchasing logic — this script only checks availability and price.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Credentials live in `.env` (never committed):
```
CF_Token=<cloudflare api token with Registrar:Read>
CF_ID=<cloudflare account id>
```

## Running the checker

```bash
python3 main.py example.com myapp.dev coolproject.app
# or via stdin
echo "example.com myapp.dev" | python3 main.py
```

## Caching — important

Both cache files are checked before every API call. A domain already in either file is **never re-queried**.

| File | Contains |
|------|----------|
| `checked.json` | Domains confirmed **unavailable** (`domain → reason`) |
| `available.json` | Domains confirmed **available** (`domain → {registration_cost, renewal_cost, currency}`) |

Both files are gitignored. To force a re-check, remove the domain from the relevant file.

## TLD support

The `POST /accounts/{id}/registrar/domain-check` endpoint does **not** support all TLDs. Confirmed unsupported (will return `extension_not_supported_via_api`): `.io` `.co` `.me` `.us` `.biz`. Stick to: `.com` `.net` `.dev` `.app` `.xyz` `.org` `.info` `.tech`.

Pricing reference: `.com` ~$10.46 · `.net` ~$11.86 · `.dev`/`.xyz` ~$12.20 · `.app` ~$14.20 · `.tech` ~$49.20

## Domain generation conventions

- Batch size: always generate exactly 20 domains per `python3 main.py` invocation (API max per request)
- Leet substitution: only `O → 0` is in scope (no other leet characters unless explicitly requested)
- Compound word pattern that produces high availability: `<adjective|action|animal> + <box|hub|lab|pod|kit|hop>` on `.dev`
- `.com` is almost always squatted for short meaningful words; `.dev` has the highest hit rate

## Regenerating the markdown summary

After accumulating new available domains, regenerate `available_domains.md` with:

```bash
python3 -c "
import json
from pathlib import Path

data = json.loads(Path('available.json').read_text())
domains = []
for name, info in data.items():
    try:
        reg = float(info.get('registration_cost') or 9999)
        renew = float(info.get('renewal_cost') or 9999)
    except (TypeError, ValueError):
        reg = renew = 9999
    domains.append((name, reg, renew, info.get('currency', 'USD'), len(name)))

domains.sort(key=lambda x: (x[4], x[1], x[0]))

lines = ['# Available Domains', '', f'**{len(domains)} domains available** · sorted by length, then price', '', '---', '']
current_len = None
for name, reg, renew, curr, length in domains:
    if length != current_len:
        if current_len is not None:
            lines.append('')
        lines.append(f'## {length} characters')
        lines.append('')
        lines.append('| Domain | Register | Renew |')
        lines.append('|--------|----------|-------|')
        current_len = length
    lines.append(f'| \`{name}\` | \${reg:.2f} | \${renew:.2f} |')

Path('available_domains.md').write_text('\n'.join(lines) + '\n')
print(f'Written {len(domains)} domains to available_domains.md')
"
```
