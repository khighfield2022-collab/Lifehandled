# LIFEHANDLED AI — Launch from Android

## 1. Download and extract
Download LIFEHANDLED-AI-DEPLOY.zip. Open Files by Google, select the ZIP, and tap Extract. The ZIP contains the project files at its root. You only need one current package.

## 2. GitHub in Chrome
Visit https://github.com/new. Sign in and create a private repository named lifehandled-ai (or use your existing repository). If mobile layout hides controls, enable Chrome > three-dot menu > Desktop site. In the repository, use Add file > Upload files. Upload the extracted project files (not the ZIP), preserving folders. Commit changes. At minimum the root must contain server.py, operations.py, campaign.json, index.html, owner.html, and render.yaml. If Chrome cannot select folders, upload these six root files first. The remaining documentation and test files are optional for the staging deployment; preserve .github/workflows/checks.yml and public-demo/index.html if adding them. Do not upload a real .env, database or API secrets.

## 3. Render
Visit https://dashboard.render.com. Choose New > Blueprint. Connect GitHub and authorize access to your private lifehandled-ai repository. Select that repository, inspect the plan, and deploy only the free web service from render.yaml. Do not create a static site. The service generates two independent secrets, OWNER_ACCESS_TOKEN and BETA_INVITE_CODE. Inspect them in the service's Environment settings privately. Never share the owner token or API keys in chat or with beta testers. No AI keys or billing credentials are required for this initial step.

## 4. Test the service
Open the HTTPS service URL displayed in Render. Visit /healthz (append to that URL); expect {"status":"ok"}. Visit /owner and enter the owner token. Run a report. Test registration with synthetic data and the invite code. The free service may sleep and its SQLite data may disappear on redeploy or restart. Never use it for paying customers or real personal data.

## 5. Activation after the first hosted test
When the hosted beta is working, use BETA-LAUNCH.md for persistent staging storage, OpenAI API setup and Stripe test-mode payments. AI and daily automatic reports are deliberately off in the default configuration; the owner can generate rule-based reports manually. No live billing. Production still requires independent security review, account recovery, privacy and retention controls, backups, monitoring and provider tests. No 24/7 guarantee on free hosting.

Official references: https://render.com/docs/infrastructure-as-code and https://render.com/docs/blueprint-spec. This package passed 14 local regression tests and eight local subprocess HTTP smoke checks; hosted deployment has not been verified.
