# ChatGPT Account Setup Automation (Flask + Selenium)

A Flask web app that automates ChatGPT account login/setup flows using Selenium with undetected Chrome. It supports email login, Google login, new account creation, email verification, and 2FA handling, exposing a simple UI and JSON APIs.

## Features
- Headless Chrome automation with resilience/restarts
- Email, Google, and new-account flows
- 2FA prompts surfaced to the UI
- Session persistence to `Data/<email-user>.json`
- Error screenshots and metadata saved in `error_data/`
- REST API to drive the flow from any frontend

## Project Structure
```
app.py                # Flask app and API endpoints
main.py               # Selenium automation core (ChatGPT class)
locators.py           # Centralized XPath locators
templates/index.html  # Minimal frontend UI
requirements.txt      # Python dependencies
```

## Prerequisites
- Python 3.10+ (recommended)
- Google Chrome installed
- macOS, Linux, or Windows

Note: ChromeDriver is managed by `undetected-chromedriver` and does not require manual installation.

## Installation
```bash
# From the project root
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\\Scripts\\activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Configuration (Important)
This repository contains placeholder/hardcoded values intended for development only. Before running, review and update:

- Proxy configuration in `main.py` (if you use a proxy). Never commit real credentials.
- TwoCaptcha API key in `main.py` for Turnstile solving (optional). Prefer using an environment variable and loading it in code.
- Flask secret key in `app.py` (`app.secret_key`). Set a strong secret for production.

Sensitive data best practices:
- Use environment variables (e.g., `TWOCAPTCHA_API_KEY`, `HTTP_PROXY`, `HTTPS_PROXY`).
- Do not commit secrets.

Directories:
- `Data/` and `error_data/` are created automatically by the app when it starts.

## Running the Web App
```bash
# From the project root (venv activated)
python app.py
```
Then open `http://localhost:5000` in your browser.

Typical flow from the UI:
1. Enter email and start setup
2. If prompted, enter password
3. If required, enter verification code or confirm 2FA
4. On success, session JSON is saved under `Data/`

## API Endpoints
All endpoints are served from the Flask app (`app.py`).

- POST `/api/start_setup`
  - Body: `{ "email": "user@example.com" }`
  - Starts automation and returns `{ message }` or `{ error }`.

- GET `/api/status`
  - Returns `{ running, current_step, error, result }`.

- POST `/api/submit_password`
  - Body: `{ "password": "..." }`

- POST `/api/submit_code`
  - Body: `{ "code": "123456" }`

- POST `/api/confirm_2fa`

- POST `/api/confirm_second_2fa`

- POST `/api/submit_email_verification`
  - Body: `{ "code": "123456" }`

- POST `/api/submit_about_you`
  - Body: `{ "name": "Full Name", "date": "DD", "month": "MM", "year": "YYYY" }`

- POST `/api/cancel_setup`

On successful completion, `result.step` is `success` and the session file path and basic JSON status are included.

## CLI Mode (optional)
You can also run the underlying automation script directly:
```bash
python main.py
```
The script will prompt for inputs in the terminal and attempt to save the session JSON to `Data/`.

## Troubleshooting
- Chrome/driver errors (e.g., "chrome not reachable", "no such window"):
  - The app will attempt automatic recovery. If issues persist, stop the app and kill lingering `chrome`/`chromedriver` processes, then retry.
- Proxy errors or blocked IP:
  - Verify proxy credentials and connectivity; consider removing/adjusting proxy settings in `main.py`.
- Verification/2FA not appearing in UI:
  - Watch `/api/status` output. Some steps require manual confirmation on your device.
- Session JSON is empty or missing:
  - Check `error_data/` for recent error files and screenshots.

## Notes & Safety
- This project automates a third-party service. Ensure your usage complies with all applicable terms and laws.
- Treat saved session JSON and credentials as sensitive.
- For production use, remove hardcoded secrets and implement proper secret management.

## License
No license specified.
