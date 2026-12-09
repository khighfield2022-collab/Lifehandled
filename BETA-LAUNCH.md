# LIFEHANDLED AI — Operation Go Live (private beta)

The 50-role application is ready for a controlled staging test, not a paid public launch. The default render.yaml now defines a disposable backend beta. Follow ANDROID-LAUNCH.md for the Blueprint route; the manual configuration below is an alternative.

## 1. GitHub (owner action)
- Sign in at https://github.com/new and create a private repository named lifehandled-ai. If the repository already exists, update it instead.
- Extract the ZIP and upload the contents of lifehandled-beta, not the ZIP itself. Preserve the .github folder if using Git from a computer. Do not upload secrets, a real .env file or customer databases.
- Check the Actions tab for the regression test run.

## 2. Render (owner action)
- At https://dashboard.render.com create a new Web Service (not a Static Site), connect your repository and select Python runtime.
- Build command: `python -m py_compile server.py operations.py`
- Start command: `python server.py`
- Health check path: `/healthz`
- Choose a paid instance with a persistent disk if you need durable staging data. Mount the disk at `/opt/render/project/src/storage`; set DATABASE_PATH to `/opt/render/project/src/storage/lifehandled.sqlite3`. A free service without persistent storage is suitable only for disposable synthetic tests, not real customers. Keep exactly one backend instance.
- Set private environment variables in the Render dashboard (never commit them):

| Name | Value |
|---|---|
| HOST | 0.0.0.0 |
| REGISTRATION_MODE | invite |
| OWNER_ACCESS_TOKEN | independently generated private random value, at least 32 characters |
| BETA_INVITE_CODE | different independently generated private random value, at least 32 characters |
| STRIPE_MODE | test |
| ENABLE_LIVE_BILLING | 0 |
| ENABLE_DAILY_OPS | 1 |
| ENABLE_AI_OPS | 0 initially |
| DATABASE_PATH | persistent path above, or omit only for disposable testing |
| PUBLIC_BASE_URL | exact service HTTPS URL, or leave unset to use RENDER_EXTERNAL_URL |

Use a password manager to generate the two random values. Never share the owner token with testers. A shared beta invite is a registration gate, not a substitute for authentication or a private network. Rotate it or set REGISTRATION_MODE=closed to stop new accounts. Existing users can still log in. The beta must use synthetic or non-sensitive data only until privacy/security requirements are met.

## 3. AI and payments
- Create a private API project at https://platform.openai.com/ ; set OPENAI_API_KEY and OPENAI_MODEL in hosting secrets. API charges are separate from ChatGPT. Set usage limits and alerts, and monitor spending.
- Verify an actual non-sensitive customer request. ENABLE_AI_OPS=1 enables AI-assisted aggregate management drafts when the API works. Agents cannot send messages or take external actions.
- Follow STRIPE-SETUP.md using test keys only. Test prices: Pro $9.99 USD/month and Family $19.99 USD/month. Configure webhook signing, validate successful and failed checkouts, cancellation and duplicate handling. No real charges in invite/closed mode.

## 4. Verify the deployed beta
- Open the service URL and /healthz. Confirm status ok.
- Register a test user without a code (must fail), with an incorrect code (must fail), and with the correct code (must succeed).
- Sign in and test quotas, account separation and AI responses. Use synthetic data.
- Open /owner and sign in with the private owner token. Run a report, review a recommendation, test pause/resume and record a campaign result.
- Restart or redeploy, and confirm test records survive if using a persistent disk.
- Check logs for failures, not secrets. Verify Stripe in test mode only.

## 5. Gates for paid public service
Complete DEPLOY.md and independent security review, verified email, account recovery, export/deletion, production-grade rate limiting and serving, monitoring, backup and restoration, customer support, privacy and terms, and real provider integration tests. Family sharing remains unbuilt. Do not switch to open registration or real billing until these gates are complete. The local test suite passed 14 tests, with provider calls mocked; no live hosting, AI call, purchase or customer acquisition has been verified.

Official references: https://render.com/docs/web-services ; https://render.com/docs/disks ; https://render.com/docs/configure-environment-variables ; https://docs.stripe.com/webhooks ; https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform
