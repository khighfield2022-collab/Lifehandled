# Private beta update

Read BETA-LAUNCH.md first for the current staging instructions. Hosted registration defaults to closed; configure invite mode for controlled testing. Real billing is disabled in invite/closed mode. Existing demo and earlier deployment guidance follows.

# LIFEHANDLED AI — 50-agent edition

This upgrade preserves the prior launch package, account and checkout flows. See AGENT-ROSTER.md for all 50 roles.

## Preview
Open public-demo/index.html for a static browser-only preview. The 25 customer specialists produce guided templates without an AI connection. The Assistants tab includes a keyword-based agent selector. No payment or server connection occurs in the public preview.

## Run locally
Run `python server.py` and open http://localhost:8080. Set environment variables from .env.example before starting the server. Use `/owner` for the private dashboard (requires a server-configured owner token at least 32 characters long). The existing Basic $0 / Pro $9.99 / Family $19.99 plans and quotas remain unchanged.

## Operations
25 owner roles generate rule-based operational drafts. With ENABLE_AI_OPS=1 and a working OPENAI_API_KEY, the same roles can produce AI-assisted drafts. ENABLE_DAILY_OPS=1 enables the daily report at or after 7 AM Eastern while the server is running. They do not send messages, publish, spend money or make external changes.

## Launch
Upload this project to your private GitHub repository and use render.yaml for an invitation-only, disposable backend beta. For a static preview use render-static.example.yaml. Review ANDROID-LAUNCH.md, LAUNCH.md and STRIPE-SETUP.md. That example is not production-ready: provision persistent storage, HTTPS, secure secrets, backups and verify billing in Stripe test mode before accepting customers. Family profiles, external tools, robust production monitoring and full autonomy remain future work.

## Tests
Run `python -m unittest -v test_launch test_billing test_agents`. Results cover local and mocked provider workflows, not real OpenAI or Stripe transactions.

## Operation Launch update
See LAUNCH-NEXT.md for the next steps. The owner can now mark saved management drafts reviewed or dismissed, reset their review status and pause future management reports. Decisions and pause persist in SQLite. The pause does not stop customer requests or an already-running report. These controls are not authorizations for outbound activity. A GitHub regression workflow is included but has not run remotely. Local test command: `python -m unittest -v test_launch test_billing test_agents test_controls` (12 tests passed).

## Growth phase
See GROWTH-PLAYBOOK.md for the 30-day campaign. The private owner dashboard allows review and manual entry of aggregate campaign metrics. No posts or messages are sent.
