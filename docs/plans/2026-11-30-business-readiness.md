# Turning Snap & Track into a business — what actually stands in the way

Written 2026-11-30, from a direct read of the code plus the deployment research. Not legal advice; check the tax and privacy points with a professional before charging anyone.

## The honest headline

The product idea is fine and the code is further along than most student projects: multi-user from day one, a daily AI cap, 20 test files, a real database design. What is missing is not features for users — it is the boring things a business needs before it can take money without breaking someone's trust.

## Five things that block charging users today

Verified by reading the code, not guessed:

1. **No password reset.** The login module has exactly three routes: `/login`, `/register`, `/logout`. A paying user who forgets their password is permanently locked out, and you become their support desk.
2. **No email verification.** Anyone can register with a fake address, and every fake account gets its own AI allowance.
3. **No account deletion or data export.** Handling money data means people will ask to see or delete it. You need a button, not an email thread.
4. **Session cookie is not marked HTTPS-only.** `app/main.py` sets `same_site="lax"` and an age, but never `https_only`. Fine on localhost, not fine once real people sign in.
5. **No migration system.** `db/install.py` is a one-shot installer. Changing the schema once real users have data means hand-written SQL against a live database, with no record of what ran where.

Add to that: receipt photos sit on local disk, there is no error tracking or uptime alert, and backups are manual.

## What the student credit means for a business

It cannot be used. Azure for Students is limited to education, teaching, non-commercial research, and developing or demonstrating apps for those purposes. Charging users breaks those terms, so a commercial version runs on paid hosting from day one.

Budget at small scale: roughly 2,000 to 5,000 JPY a month for app plus database plus storage, growing with usage. That is the floor, not the risk.

## The real cost driver is the AI, not the server

Every chat turn calls Gemini. You already store usage in the `ai_usage` table, which means you can measure this instead of guessing. Before setting any price:

```
SELECT user_id, COUNT(*), SUM(input_tokens), SUM(output_tokens)
FROM ai_usage GROUP BY user_id ORDER BY 3 DESC;
```

Turn that into yen with the current Gemini price list. That number, times expected messages per user, is your true cost of goods. Hosting is background noise next to it.

Two consequences worth deciding early:

- Price per user, not per message, or power users will lose you money.
- Keep the daily cap tight for free accounts and generous for paid ones. The cap already exists in `app/shared/ai.py`.

## Before you charge the first yen, in order

1. **Measure.** Run the query above for two weeks of friends using it. You need cost per user before you can price.
2. **Fix the four table stakes:** password reset over email, email verification, account deletion and export, HTTPS-only cookie.
3. **Move photos off local disk** to object storage, so a redeploy does not erase them.
4. **Add monitoring:** one uptime check and one error tracker. You should learn about an outage from a monitor, not a customer.
5. **Automate backups** and prove one restore works. A backup you have never restored is a rumour.
6. **Write three documents:** terms of service, a privacy policy, and payment disclosures. In Japan, selling to consumers also triggers the Act on Specified Commercial Transactions disclosure page.
7. **Pick a payment rail:** Stripe Japan or PAY.JP. Both handle cards; both need a bank account and identity verification.
8. **Tax:** sole-proprietor registration is simple and cheap; consumption tax obligations depend on turnover, so ask an accountant when you cross the threshold.

## A path that does not gamble

- **Now to month 2:** free test with dev friends on Azure, fake receipts.
- **Month 3:** the four table-stake fixes plus real cost numbers.
- **Month 4:** a paid beta at a low price with ten people you know. The goal is not revenue, it is finding out whether anyone pays twice.
- **Only then:** marketing, a domain, a real support inbox.

If ten friends will not pay 500 yen a month, no amount of hosting improvements will change that, and you have learned it for the price of two months of Azure.

## What I would not do

- Do not run a paid service on the student subscription.
- Do not add a second AI provider or a queue system before you know your cost per user.
- Do not buy a domain or brand anything until the paid beta proves willingness to pay.
