# Operation Launch — LIFEHANDLED AI

This edition adds persistent owner review controls, a scheduled-management-report pause switch, and a GitHub regression-test workflow. The pause applies to future management report generation, not customer assistants or a report already in progress. Review buttons record decisions only; they never execute recommendations.

## 1. Upload the project
- Extract the ZIP. Upload the contents of the `lifehandled-launch` folder (including hidden configuration and workflow files) into a private GitHub repository named `lifehandled-ai`. You can use Git on a computer or GitHub's web upload interface. Keep `.env`, credentials and databases out of Git.
- Confirm the regression workflow passes. Its configuration was created locally; execution in GitHub itself is unverified.

## 2. Preview before connecting providers
- The default render.yaml now deploys an invitation-only backend beta with AI and billing disabled until configured.
- For a full private staging environment, use the backend example or Dockerfile and the deployment checklist in DEPLOY.md. Configure persistent storage, HTTPS, a private owner token and the exact origin. Do not open registration to the general public until the production security and privacy gates are addressed.

## 3. Enable services in staging
- In the hosting service's private environment settings, set OPENAI_API_KEY and an available OPENAI_MODEL. Never paste keys into chat, public files or Git.
- Configure the Stripe test-mode prices, test secret and webhook signing secret according to STRIPE-SETUP.md. Leave ENABLE_LIVE_BILLING=0.
- Verify a real AI request and test checkout, cancellation, failed payments and webhook reconciliation.
- Visit /owner using the private token. Run the management report, mark entries reviewed or dismissed, test the pause/resume control. Set ENABLE_DAILY_OPS=1 for a report after 7 AM Detroit time while the backend runs; ENABLE_AI_OPS=1 optionally generates the report with the AI provider.

## 4. Before paid public launch
Complete the public launch gates in DEPLOY.md, including account recovery, verified email, account deletion/export, security review, privacy, backup restore, monitoring, support and legal/tax review. No external account has been connected by this package. Hosting, provider charges and live checkout are unverified. Never switch to live billing merely because local tests passed.
