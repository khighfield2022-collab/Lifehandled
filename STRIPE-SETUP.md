# LIFEHANDLED AI V4 — Stripe sandbox activation

Start in Stripe's sandbox or test mode. No real payment should occur. This release defaults to test mode and rejects live keys unless STRIPE_MODE=live, ENABLE_LIVE_BILLING=1 and PUBLIC_BASE_URL uses HTTPS. These conditions are not a substitute for the public-launch security and legal checks in DEPLOY.md.

1. Sign in at https://dashboard.stripe.com/ and select a sandbox/test mode.
2. In Product catalog create LIFEHANDLED Pro ($9.99 USD/month) and LIFEHANDLED Family ($19.99 USD/month), fixed per-unit recurring prices, no trial. Copy each price_ identifier. Do not create a paid product for Basic.
3. Enable the customer portal and configure cancellation and payment-method updates; allow plan changes only between these prices if supported by your portal configuration. Family sharing is not built; Family is currently a higher-usage individual plan for testing, not a shared-account feature.
4. Once the staging server has an HTTPS URL, add a webhook endpoint at that origin + /api/stripe/webhook. Select checkout.session.completed, checkout.session.async_payment_succeeded, customer.subscription.created, customer.subscription.updated, customer.subscription.deleted, invoice.paid, invoice.payment_failed. Copy its signing secret.
5. In the host's private environment variables set PUBLIC_BASE_URL, STRIPE_SECRET_KEY (test), STRIPE_PRO_PRICE_ID, STRIPE_FAMILY_PRICE_ID, STRIPE_WEBHOOK_SECRET, STRIPE_MODE=test, ENABLE_LIVE_BILLING=0, OWNER_ACCESS_TOKEN. Never put keys in GitHub, HTML or chat. The app checks that prices are active, correctly priced, monthly, fixed recurring USD, and in the correct mode before checkout.
6. In staging create an account, choose Pro, and use Stripe's test card 4242 4242 4242 4242 with any future expiry and test CVC. Verify return to dashboard and plan entitlement. Test cancellation, duplicates, incorrect prices, declines and webhook retries. Use sandbox subscriptions to test renewal. No test card in live mode.
7. Run python -m unittest -v test_launch test_billing. Nine local tests passed with mocked provider responses, not a live Stripe sandbox.

Render deployment still requires a source repository and confirmed workspace. Free hosting can sleep and lose data; use it only for disposable staging accounts. For production use durable storage, HTTPS, backups, monitored worker scheduling, hardened server, verification and reset flows, privacy/terms, support, taxes and refunds, and provider end-to-end tests. See DEPLOY.md. One known limitation: completed checkout that cannot reconcile paid entitlement can require manual support; cancellation and re-subscription must be tested and this recovery path improved before launch. Do not sell shared Family accounts or continuous external monitoring yet.

Official guidance: https://docs.stripe.com/testing ; https://docs.stripe.com/billing/subscriptions/build-subscriptions ; https://docs.stripe.com/customer-management ; https://docs.stripe.com/webhooks
