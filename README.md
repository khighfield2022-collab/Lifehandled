# Deployment update

Start with ANDROID-LAUNCH.md. The default render.yaml now provisions a disposable invitation-only beta backend, not a static demo. No real customer data or live billing.

# Private beta update

Read BETA-LAUNCH.md first for the current staging instructions. Hosted registration defaults to closed; configure invite mode for controlled testing. Real billing is disabled in invite/closed mode. Existing demo and earlier deployment guidance follows.

# LIFEHANDLED AI
Customer website and membership dashboard — prototype, December 2026.

## Preview now
Open `index.html` in a browser. This standalone demo stores tasks, response history, and the selected simulated plan locally. The 25 assistant tools produce clearly labeled guided templates. No payments or real AI calls occur in demo mode. Do not enter private information. 

## Run the connected development version
Requires Python 3.10+; no dependencies. From this folder run `python server.py` and visit `http://localhost:8080`. Account registration, password hashing, session cookies, workspace persistence and server-side request limits are included. The SQLite database is created locally and must be backed up/protected. Live assistant calls are disabled without an API key.

Environment variables (set in your host's secret settings or local shell):
- `OPENAI_API_KEY`: server-only API key; never embed in index.html.
- `OPENAI_MODEL`: optional, defaults to gpt-4.1-mini; choose a model available to your API project. Usage incurs separate API charges.
- `STRIPE_SECRET_KEY`: start with a Stripe test-mode key.
- `STRIPE_PRO_PRICE_ID`: recurring USD $9.99/month Stripe Price ID.
- `STRIPE_FAMILY_PRICE_ID`: recurring USD $19.99/month Stripe Price ID.
- `PUBLIC_BASE_URL`: deployed HTTPS origin, without trailing slash; local default http://localhost:8080.
- `HOST`: defaults to 127.0.0.1; set 0.0.0.0 on a hosting environment if required.
- `PORT`: default 8080.
- `DATABASE_PATH`: persistent private SQLite file location.

Configure Stripe Customer Portal in test mode, with cancellation and price switching enabled. The server creates hosted Checkout Sessions and reads subscription state directly from Stripe on sign-in, account load and assistant requests; browser plan selection cannot grant paid server access. Version 2 adds signed webhook handling, event deduplication and single-process pending checkout protection. See DEPLOY.md for test-mode setup and remaining checkout edge cases. Never use a live key until you have reviewed billing behavior.

Basic = 5 requests/month, Pro = 100, Family = 300. These are proposed limits, not yet validated for unit economics. The Family plan is a single household planning workspace; separate family accounts, permissions and shared profiles are planned, not implemented. Automated monitoring, reminders/notifications, external email/calendar/bank access, and autonomous business operations are not included. Version 2 includes a protected owner dashboard and scheduled rule-based operations reports. No external action is performed by the assistant tools.

## Before a public launch
- Deploy to HTTPS on a real host with persistent storage, production-grade application serving, secret management, backups, monitoring, and a verified domain. This is a development server, not a hardened production service.
- Implement verified email, password reset, account deletion, stronger rate limiting/bot prevention, audit logs, data retention, encryption at rest, support contact, incident response, and a reviewed privacy policy and terms. Check name/trademark availability.
- Verify Stripe webhook validation, checkout idempotency, subscription-state testing, taxes/refunds handling, and test payments/cancellations end to end. Set and verify the correct recurring prices.
- Review AI prompts, abuse prevention, security, privacy, accessibility, and cost controls. Test provider calls and avoid collecting sensitive personal information. Confirm provider terms and data handling.
- Add family membership sharing and real background workflows before advertising those features. No claim of fully autonomous operation is warranted at this stage.

Reference documentation: https://platform.openai.com/docs/api-reference/responses ; https://docs.stripe.com/payments/checkout ; https://docs.stripe.com/customer-management

## Version 2
See DEPLOY.md for the owner command center at `/owner`, Docker staging configuration and 11 scheduled rule-based operational roles. Four local automated tests pass; Stripe and AI provider calls are not verified live.

## Version 3
See LAUNCH.md. Optional AI-assisted management drafts, daily fallback and caching, /healthz, and stricter billing configuration are included. AI and payment integrations remain unverified against live providers. No public hosting is configured.

## Version 4
See STRIPE-SETUP.md for test-only billing setup and new price verification. Run `python -m unittest -v test_launch test_billing` (9 local tests). Provider calls in tests are mocked. See launch gates in DEPLOY.md.
