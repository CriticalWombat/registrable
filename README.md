# Domain Finder

Checks domain availability and pricing via the Cloudflare Registrar API. Designed to be used interactively with Claude Code — you describe what you want, Claude suggests domain names, and you pipe them straight into the script.

## Setup

### 1. Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure credentials

Create a `.env` file in the project root:

```
CF_Token=your_cloudflare_api_token
CF_ID=your_cloudflare_account_id
```

Get these from the [Cloudflare dashboard](https://dash.cloudflare.com/profile/api-tokens). The token needs **Registrar:Read** permissions.

---

## Usage

Pass domains as arguments:

```bash
python3 main.py example.com myapp.dev coolproject.app
```

Or pipe a list in:

```bash
echo "example.com myapp.dev coolproject.app" | python3 main.py
```

### Output

Available domains are shown with registration and renewal pricing. Unavailable ones are listed separately with a reason. Results are cached so you never burn an API call on a domain you've already checked.

---

## The Claude Code Workflow

This script is built to be driven by conversation with Claude Code in the terminal. The loop is:

**1. Open Claude Code in the project directory**

```bash
claude
```

**2. Describe what you're looking for**

Tell Claude the vibe, industry, style, or constraints you want:

```
I want something short and tech-flavored, hacker culture, compound words
```

```
Give me homelab-style names, O can be replaced with 0
```

```
Find something platform-neutral I can use for subdomains
```

**3. Claude generates a batch of candidates**

Claude will suggest ~20 domains tuned to your description, then run them automatically:

```bash
python3 main.py boltbox.dev driftbox.dev rawbox.dev ...
```

**4. Review the results**

Available domains print with pricing. Unavailable ones are cached so they're skipped in future runs.

**5. Iterate**

Tell Claude what you liked, what missed the mark, or ask to try different TLDs, styles, or lengths. Claude tracks what's been checked and adjusts.

---

## Cache Files

| File | Purpose |
|---|---|
| `checked.json` | All domains that came back unavailable — skipped on future runs |
| `available.json` | All domains confirmed available, with pricing |

Both files are excluded from git. To reset the cache, delete either file.

---

## TLD Limitations

Cloudflare Registrar supports a wide range of TLDs for purchase — including `.io`, `.co`, and `.me` — but the `domain-check` API endpoint used by this script does not support all of them. TLDs that return `extension_not_supported_via_api` must be checked manually through the Cloudflare dashboard.

**Confirmed unsupported by the API endpoint** (check via dashboard instead):

`.io` `.co` `.me` `.us` `.biz`

**Confirmed supported by the API endpoint** (non-exhaustive):

`.com` `.net` `.org` `.dev` `.app` `.xyz` `.info` `.tech` `.run` `.works` `.live` `.blog` `.online` `.site`
