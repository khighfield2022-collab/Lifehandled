# LIFEHANDLED AI | Phase 3 launch pack

## Host and connect
- Use a single persistent Docker web service on a hosting provider such as Render. This project still uses a development/staging server; do not expose a paid production service until the production gates in DEPLOY.md are completed. Mount durable storage at /data, configure DATABASE_PATH=/data/lifehandled.sqlite3 and confirm the service user can write it. Configure /healthz as a health check. Set PUBLIC_BASE_URL to the actual HTTPS origin and keep credentials in hosting secrets. No public URL has been created.
- Configure the API key and model through server secrets; test each customer assistant. Optional ENABLE_AI_OPS=1 generates a single daily AI-assisted report for 25 management roles, using aggregate counts and configuration only. ENABLE_DAILY_OPS=1 schedules daily reports after 7 AM Detroit time. Run manually via /owner. The report is cached for the date; on invalid/unavailable AI it falls back to templates. No sending, publishing, purchasing or self-modification occurs. Provider usage can incur costs; set spending controls.
- Set up Stripe test mode first. Basic $0, Pro $9.99 USD/month, Family $19.99 USD/month. Checkout is disabled unless the secret key, two distinct price IDs and webhook signing secret are present. Validate price amounts and recurring intervals in Stripe; do not switch to live payments until integration tests and the public launch gates pass. Family sharing is not implemented; sell it only as a household planning tier with 300 requests, or keep it unavailable until sharing is delivered.
- Owner access uses a high-entropy server-side token, HTTPS and additional route protection. No credentials should be placed in the zip, HTML or conversation. Verify backups and restore. Add verified email, reset, account deletion and export, production-grade rate limits, privacy/terms and support before live customer use.

## Customer acquisition: first 100 opt-in testers (goal, not a forecast)
Start with working adults and busy households. Invite 10 trusted testers per day for 10 days through permission-based channels. Ask them to try organizing one task, drafting one email, and reviewing one redacted suspicious message. Do not collect account numbers, confidential documents or passwords. Track signups, activated users, repeat users, and voluntary feedback. Use findings to prioritize improvements. Do not advertise autonomous bill payments, guaranteed savings, external account access or active family sharing.

### Draft social post — publish only after a public test URL is verified
Too much to do and not enough time? LIFEHANDLED AI helps you organize everyday tasks, draft messages, make shopping checklists and understand confusing paperwork. We're opening an early-access test. Try the Basic plan and tell us what would make your day easier. [VERIFIED WEBSITE URL]

### Draft short video
0–3s: A pile of reminders and unfinished tasks. Text: “Too much on your list?”
3–10s: Show actual dashboard and a redacted example task. Text: “One place to organize your day.”
10–15s: Show logo and Basic plan. Text: “LIFEHANDLED AI — early access.”

### Owner success metrics
- 100 consenting testers; at least 30 complete an initial assistant request (target).
- Review feedback, support tickets, API cost per active user, and opt-in conversion before paid marketing.
- Do not count list-price MRR as actual revenue. Reconcile Stripe payouts, refunds, fees and taxes independently.
