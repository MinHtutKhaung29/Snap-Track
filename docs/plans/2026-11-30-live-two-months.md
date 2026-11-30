# Live for one to two months with real users — the best way

Decided 2026-11-30. Prices from the Azure Retail Prices API and vendor docs read the same day; treat them as estimates to confirm before deploying.

## The situation

- You have no domain, no VPS, and no student credit on the signed-in account (it is pay-as-you-go with the spending cap off).
- The app needs MySQL 8, a persistent disk for receipt photos, HTTPS, and a name that does not change, because an installed home-screen app breaks when the hostname changes.
- Five developer friends using it for weeks need it to be **awake when they open it**, not woken by their own request.

That last point rules out every free tier: they sleep after 5 to 15 minutes and take a minute to wake.

## The three shapes that actually work

### 1. Azure App Service + Azure Database for MySQL (recommended)

- App Service on Linux, B1 plan, in `japaneast`.
- Azure Database for MySQL Flexible Server, smallest burstable tier, in the same region.
- Deploy from GitHub with an Actions workflow, so a push ships it.
- Cost: about **13 to 28 USD a month**, roughly **2,000 to 4,200 JPY**, so **4,000 to 8,400 JPY for two months**.
- What you get: always on, trusted HTTPS on `https://<name>.azurewebsites.net` with no certificate work, persistent home storage for photos, automatic database backups, portal logs and restart, and no laptop dependency.
- What you must change first: put the secrets in App Service settings, run `db/install.py` once against the Azure MySQL, and add one deploy workflow.

### 2. One small Linux virtual machine (cheapest, most control)

- A B-series VM, MySQL 8, the app and Caddy on it, HTTPS through a free `sslip.io` hostname.
- Cost: about **3,500 to 4,200 JPY a month**. Zero code changes.
- What you get: everything behaves exactly like your laptop.
- What you take on: patching the OS, restarting MySQL yourself, and taking your own database backups. For two months with friends, that is real ongoing work.

### 3. Laptop plus a tunnel (free, but not for two months)

- Fine for a demo afternoon. Not fine for weeks: the laptop sleeps, reboots, changes network, and the tunnel name moves.
- Keep it as the fallback for a single demo, not as the plan.

## If the student subscription gets activated

Azure for Students gives 100 USD of credit. On shape 1 that is **three and a half to seven months** of the same setup, free. That beats everything else, so it is worth ten minutes to try: sign in with the school email and check whether a subscription named "Azure for Students" appears. If it does, deploy there and keep the pay-as-you-go account untouched.

## Before real users touch it

1. **Cap the AI spend.** Every chat turn calls Gemini. Add a per-user daily limit, or five friends experimenting in one evening will drain the key. This is the single most likely surprise.
2. **Set a budget alert**, for example 2,000 JPY, so an unexpected bill emails you on day one instead of at month end.
3. **Tell friends to use fake receipts.** Real photos of real shopping are personal data sitting on a test server with no privacy promise.
4. **Take a database backup weekly**, even though Azure does daily ones, because a two-month test is worth protecting.
5. **Write the schema installer down** for the remote database. Tables are not created at startup, and forgetting this is the most common "it works locally but not there" failure.

## Recommendation in one line

Deploy shape 1 in `japaneast` on the student subscription if it exists, otherwise on pay-as-you-go with a 2,000 JPY budget alert; keep the laptop tunnel for demo days only.
