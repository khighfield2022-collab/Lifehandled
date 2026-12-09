# LIFEHANDLED AI — launch checklist

## Local / staging setup
1. Install Python 3.10+ (or Docker). Generate a private owner token with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
2. Set `OWNER_ACCESS_TOKEN` in your shell or host secret settings. Do not put secrets in HTML, git or chat. See `.env.example` for available settings; the Python server does not automatically load a .env file.
3. Run `python server.py` and open http://localhost:8080/owner. The customer site is at `/`. The owner page requires the token and has no access to customer prompts or email addresses.
4. Set `ENABLE_DAILY_OPS=1` to generate one aggregate report per Detroit calendar day after 7 AM while the server is running. By default it uses rules and templates. With ENABLE_AI_OPS=1 and a configured API, it produces AI-assisted drafts, not independently acting agents. The button creates or retrieves today's saved report. The refresh button shows current metrics. No notifications or external actions occur.
5. Run `python -m unittest -v test_launch.py`.

## Connect AI and test-mode billing
- Set an OpenAI API project key and an accessible model. Set API project spending controls and monitor usage. Test a non-sensitive prompt on each assistant.
- In Stripe test mode, make two recurring USD prices ($9.99 and $19.99 monthly); copy their Price IDs to `STRIPE_PRO_PRICE_ID` and `STRIPE_FAMILY_PRICE_ID`. Set the test secret key and enable the billing portal. Set webhook signing secret `STRIPE_WEBHOOK_SECRET` from your webhook endpoint. Webhook path: `/api/stripe/webhook`. Subscribe to checkout.session.completed, checkout.session.async_payment_succeeded, customer.subscription.created/updated/deleted, invoice.paid and invoice.payment_failed. Signed webhook events reconcile live subscription state. The local tests mock the Stripe API; actual test checkout is still required.
- Test checkout, duplicate clicks, cancellation, failed payment, reactivation, webhook retries, and no access to paid tools without entitlement. If a completed checkout has no current paid entitlement, the app conservatively blocks a second checkout pending manual review; resolve this before production. Price IDs and payment amounts must be verified independently. No live charges have been made.

## Deploy staging container
Build: `docker build -t lifehandled-ai .`
Run: `docker run --rm -p 127.0.0.1:8080:8080 --env-file .env -v lifehandled-data:/data lifehandled-ai` (create a private .env from the example first). Set `PUBLIC_BASE_URL` to the exact external HTTPS origin for hosted staging. Use a single instance with persistent volume; the checkout lock is process-local. Reverse proxy HTTPS and protect the owner route with additional access controls. Confirm volume ownership, backups, restore, and secret management. Docker image not tested here. The standard-library server is for development/staging, not hardened production.

## Public launch gates
Verified email, reset, deletion/export, privacy and terms review, data minimization, external monitoring, automated backups, support, incident response, accessibility testing, production serving/rate limiting, legal/tax/refund review, family sharing, end-to-end integration tests and a real domain. Don't advertise live monitoring or family sharing until built. Owner dashboard reports list-price estimates from cached plan records, not money collected. No hosting account, keys, domain, or Stripe account were supplied. The business is not yet public or autonomously operating.

References: https://docs.stripe.com/webhooks ; https://docs.stripe.com/api/idempotent_requests ; https://platform.openai.com/docs/api-reference/responses
