# You are the regulator — PFAS live audience calculator

## Deploy (free-tier services)
1. Create a project at https://supabase.com/dashboard. In SQL Editor, create a new query, paste schema.sql and run it once in a new project.
2. In project settings/API keys, copy the project URL and the legacy service_role JWT key (not the anon key). Keep this key private. The app uses it only on the server. No public database policies are required.
3. Create a GitHub repository at https://github.com/new. Upload scenarios.py, app.py, requirements.txt, README.md, schema.sql and .gitignore. Never upload secrets.
4. Sign in at https://share.streamlit.io/ with GitHub. Create an app from your repository, choose app.py and select a public app URL. In Advanced settings / Secrets, enter the following TOML (replace placeholders):

```toml
SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
SUPABASE_SERVICE_KEY = "YOUR-LEGACY-SERVICE-ROLE-KEY"
PUBLIC_URL = "https://YOUR-APP.streamlit.app"
PRESENTER_PASSWORD = "REPLACE-WITH-A-LONG-RANDOM-PASSWORD"
```

5. Deploy. Open https://YOUR-APP.streamlit.app/?mode=presenter, enter the password and create a session. The QR code and participant link appear automatically. Download the QR code for your slides. Keep the presenter dashboard open in a separate browser tab and screen-share it when ready. Results refresh every three seconds while the dashboard is connected.
6. Test with two different browsers or devices before presenting. Submit scenarios, verify the count and CSV, close submissions and confirm that further writes fail. Create a new session for each event. Reopen a session if necessary.

## Local testing
Install Python 3.11 or 3.12. Run `python -m pip install -r requirements.txt`. Create `.streamlit/secrets.toml` with the same four settings, using `PUBLIC_URL = "http://localhost:8501"` for local testing. Run `streamlit run app.py`. A localhost QR code will not work on other phones; deploy publicly for that.

## Scientific assumptions
C = TWI * BW * (allocation/100) / (7 * water). TWI is ng/kg/week; result is ng/L. Default TWI 4.4, weight 70 kg, water 2 L/day, allocation 20% gives 4.4 ng/L. At 10% it gives 2.2 ng/L. Denmark 2 and Sweden 4 ng/L are fixed regulatory reference points, not exact reproductions of national derivations. Select EFSA or one of four Australian compound-specific effective TDIs. Australian daily values are converted to weekly equivalents internally. The dashboard separates bases rather than pooling unlike substances. EFSA 2020: https://doi.org/10.2903/j.efsa.2020.6223.

## Privacy and limitations
No names, emails or actual body measurements requested. A random browser-session token is hashed for response updates. Reloading or reconnecting may create a new token; this is not a verified one-person-one-vote system. Hosting providers may process connection metadata. The shared presenter password is suitable for a small teaching event, not sensitive research or high-stakes polling. Anyone with the participant link can submit while open. Do not collect sensitive information. Delete sessions and associated responses through Supabase Table Editor when no longer needed. Free hosting quotas, sleeping/pausing and UI labels may change; verify before the event. The app uses polling rather than a websocket. Keep the dashboard active. This package has not been tested against a deployed Supabase instance.

## Upgrade an existing v1 deployment
Run upgrade_v1.sql instead of schema.sql, then replace app.py and upload scenarios.py to GitHub. Old custom TWI responses remain labeled Legacy custom TWI. Start a new presentation session for the revised exercise.
