# How to make Snap & Track live for free, no domain, no VPS

Researched 2026-11-30 by three lanes. Limits below are vendor-documented unless marked unverified.

## The short answer

Yes. It can be live and usable from your phone and your friends' phones, free, with nothing bought. The right tool depends on how long you need it.

| Need | Use | Why |
|---|---|---|
| A team demo this week, 30 minutes, 3-5 people | Tailscale Funnel | Free, stable `https://<name>.<tailnet>.ts.net`, no warning page, friends need no account, survives reboots with `--bg` |
| Fastest possible, no account at all, one session | Cloudflare Quick Tunnel | Already installed here, https, instant; hostname changes every start |
| Laptop must be off during the demo | GitHub Codespaces | Public `*.app.github.dev` URL, guests need no GitHub account, about 1 core-hour for a 30-minute demo |
| Live for weeks, free, unattended | Nothing fits cleanly | Every card-free chain sleeps, wipes its disk, or needs code changes |

## Tunnel options

| | Cloudflare Quick | Tailscale Funnel | ngrok Free |
|---|---|---|---|
| Account needed | no | yes, free | yes |
| Stable hostname | no, new name each start | yes | yes, 1 dev domain |
| HTTPS | yes | yes | yes |
| Friends without an account | yes | yes | yes |
| Warning or interstitial page | no | no | yes, on browser GET |
| Documented caps | 200 in-flight requests, no SSE, no uptime promise | bandwidth limit unpublished | 1 GB/month, 20k requests/month, 5k TCP/month |
| Survives a reboot | no | yes with `--bg` | yes as a service |
| Home-screen install | works but breaks when the name changes | yes | yes |

All three are HTTPS, so all three count as a secure context, which is what a home-screen install needs.

## GitHub

- Pages: static HTML, CSS and JS only. It cannot run FastAPI or reach MySQL. Not an option.
- Actions: 6-hour job cap, no inbound URL, and the terms forbid using runners to serve a site. Not an option.
- Codespaces Free: 120 core-hours a month, about 60 wall-clock hours on a 2-core box, plus 15 GB-month storage. Default idle stop 30 minutes, maximum idle timeout 4 hours, hard lifetime 12 hours. A forwarded port can be made public and guests do not need a GitHub account.
  - Fine for a 30-minute demo: roughly 1 core-hour of 120.
  - Not fine for two weeks: 336 wall-clock hours is about 672 core-hours, 5.6 times the quota.
  - Terms forbid hosting a production-facing app.
  - Fragile in practice: codespaces do not wake on an incoming request, and users report 502s after a restart until the port is forwarded again.

## Always-on

The only card-free chain verified end to end: Render Free for the app, TiDB Cloud Starter for the database, Backblaze B2 for receipt photos, plus an external pinger.

- TiDB Cloud Starter supports the MySQL constructs this app uses: `JSON_EXTRACT`, `ENUM`, stored generated columns, and `INSERT` compatibility. Free quota 5 GiB and 50M request units per month, no card. Real risks: the default collation differs, `SELECT ... FOR UPDATE` gap locking behaves differently, and TLS with a username prefix must be configured.
- Render Free sleeps after 15 minutes without traffic, takes about a minute to wake, and wipes its filesystem on spin-down, restart or redeploy, so photos under `uploads/` would vanish. No persistent disk on free.
- Railway Free is the only free tier with real MySQL and a volume, but 1 dollar a month is about 100 MB of RAM around the clock, and services sleep after 5-10 minutes.
- Backblaze B2 free tier is 10 GB and states no credit card required, which matters because uploads would have to leave local disk.

So always-on free is a project, not a switch: an object-storage adapter for receipts, running the schema installer against TiDB, a keep-alive pinger, and accepting a cold start.

## What this app needs before any remote host

From the portability audit:

- 120+ queries use `%s` placeholders and MySQL-only SQL: `JSON_EXTRACT`, `JSON_UNQUOTE`, `ON DUPLICATE KEY UPDATE`, `NOW() - INTERVAL 24 HOUR`, `FOR UPDATE`, `SET time_zone = '+09:00'`.
- Tables are not created at startup: `db/install.py` must be run by hand.
- Receipt photos are written to local disk under `uploads/YYYY/MM`, 5 MB cap.
- `DB_USER`, `DB_PASSWORD` and `SECRET_KEY` are read at import time and raise if missing.
- No Dockerfile, Procfile, render.yaml or fly.toml exists yet.

## Recommended next step

Install Tailscale on the laptop, then run:

```
tailscale up
tailscale funnel --bg 8010
```

That gives one stable HTTPS address that works on your phone and your friends' phones, with no warning page and no domain purchase. Keep the laptop awake for the demo window.

For a no-install dry run right now, the already-installed Cloudflare quick tunnel gives a link in one command, with the caveat that the name changes each time it starts.

## Two risks to say out loud

1. A public link means anyone who gets it can register and spend your Gemini credit. Use fake data and turn the tunnel off after each session.
2. Tailscale's free Personal plan is non-commercial. Fine for a demo or coursework, not for charging users.
