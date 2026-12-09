# ShortLink — URL Shortener

A full-stack URL shortener built with **Python Flask** and **SQLite**. Paste a long web address, get a short link, and share it. Every short link redirects to the original page and counts each visit.

Built for the **CodeAlpha Backend Development Internship — Task 1: Simple URL Shortener**.

![Home page](screenshots/home.png)

## Features

- Shorten any `http://` or `https://` URL into a unique 6-character code (letters and numbers, generated with Python's `secrets` module).
- Redirect from the short link to the original URL.
- Store every original URL and short code in an SQLite database.
- Input validation: empty input, spaces, unsupported schemes (`javascript:`, `ftp:` …), malformed domains, private/local addresses, over-long URLs.
- Friendly error pages for unknown or deleted short codes.
- Custom short codes (for example `/my-portfolio`) with duplicate and reserved-word checks.
- Visit counter and last-visited time for each link.
- "My links" page with copy and delete buttons.
- JSON API for programmatic use.
- Responsive HTML/CSS interface that also works on phones.
- 37 automated tests.

## Tech stack

| Part | Technology |
| --- | --- |
| Backend | Python 3.9+ and Flask 3 |
| Database | SQLite (built into Python, no setup needed) |
| Frontend | HTML (Jinja2 templates) and CSS, plus a small JavaScript file for the copy button |
| Testing | Python `unittest` |

## Project structure

```
CodeAlpha_URL_Shortener/
├── app.py              # Flask app: routes, API, error handlers
├── config.py           # Settings (database path, code length)
├── database.py         # SQLite connection and table creation
├── shortener.py        # Database operations (create, find, count, delete)
├── utils.py            # URL/alias validation and short-code generator
├── requirements.txt    # Python dependencies
├── templates/          # HTML pages (base, index, links, error)
├── static/
│   ├── css/style.css   # Styling
│   └── js/main.js      # Copy button and delete confirmation
├── tests/test_app.py   # Automated tests
├── screenshots/        # Images used in this README
├── .gitignore
├── LICENSE
└── README.md
```

## Installation and running

You need **Python 3.9 or newer** and **pip**. Check with `python --version` (on macOS/Linux you may need `python3`).

```bash
# 1. Get the code
git clone https://github.com/<your-username>/CodeAlpha_URL_Shortener.git
cd CodeAlpha_URL_Shortener

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the app
python app.py
```

Open **http://127.0.0.1:5000** in your browser. The database file (`instance/urls.db`) is created automatically on first run.

Optional settings (environment variables): `PORT`, `HOST`, `FLASK_DEBUG=1`, `DATABASE_PATH`, `SHORT_CODE_LENGTH`.

## How to use

1. Paste a long URL on the home page and click **Shorten link**.
2. Optionally open "Choose your own short code" to pick a custom alias.
3. Copy the short link and share it. Opening it redirects to the original page.
4. Open **My links** to see visit counts, copy links, or delete them.

## API

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/shorten` | Create a short link. Body: `{"url": "...", "alias": "optional"}` |
| `GET` | `/api/links/<code>` | Get details and visit count for a short code |
| `GET` | `/<code>` | Redirect to the original URL (HTTP 302) |
| `GET` | `/health` | Health check |

```bash
curl -X POST http://127.0.0.1:5000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.python.org/downloads/"}'
```

Response (`201 Created`):

```json
{
  "short_code": "fCoqOM",
  "short_url": "http://127.0.0.1:5000/fCoqOM",
  "original_url": "https://www.python.org/downloads/",
  "clicks": 0,
  "custom_alias": false,
  "created_at": "2026-12-07T12:10:34+00:00",
  "last_clicked": null
}
```

Status codes: `201` created, `200` existing link reused, `400` invalid input, `404` unknown code, `409` alias already taken.

## Running the tests

```bash
python -m unittest -v
```

The tests use a temporary database, so your real links are never touched. They cover validation, short-code generation, redirects, click counting, custom aliases, error pages, the API and deletion.

## Design decisions

- **Random codes with 62 characters, length 6** gives about 56 billion combinations. A collision is handled by retrying, and the database `UNIQUE` constraint guarantees no duplicates.
- **HTTP 302 (temporary) redirect**, not 301, so browsers don't cache the redirect and every visit is counted.
- **Parameterised SQL queries** everywhere, so SQL injection is not possible. Jinja2 auto-escapes output, which prevents HTML injection.
- **Only http/https URLs** are accepted, which blocks `javascript:` links.
- **Same URL, same short link:** shortening a URL that was already shortened (without a custom alias) returns the existing code instead of creating a duplicate.
- **Application factory (`create_app`)** keeps the app easy to test.

## Possible improvements

User accounts, link expiry dates, QR codes, rate limiting, CSRF protection for the delete button, and deployment with Gunicorn behind a reverse proxy. The built-in Flask server (`python app.py`) is meant for development, not production.

## License

MIT — see [LICENSE](LICENSE).
