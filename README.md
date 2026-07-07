# MichMoney

[![CI](https://github.com/rramboer/MichMoney/actions/workflows/ci.yml/badge.svg)](https://github.com/rramboer/MichMoney/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)
![Node 22](https://img.shields.io/badge/node-%E2%89%A522-green.svg)

MichMoney is a fintech web application built at **SpartaHack 9** with two main
features: an earnings-call transcript sentiment analyzer and an intuitive
visualizer of global forex prices. It also exposes a token-authenticated JSON
API with a portfolio-optimization endpoint built on
[PyPortfolioOpt](https://pyportfolioopt.readthedocs.io/).

> **Heads up:** this is a hackathon project. The forex map renders
> **synthetic demo data** (see `scripts/generate_demo_forex_data.py`), the
> earnings treemap is a **frozen snapshot** generated offline (see
> `scripts/sentiment_analysis.py`), and the optimizer ships with **synthetic
> sample prices** (see `scripts/generate_sample_market_data.py`). Nothing here
> is investment advice.

## Features

- **Forex visualizer** — an animated world choropleth map (React +
  react-simple-maps + d3) that cycles through years of currency data.
- **Earnings analyzer** — a Plotly treemap of S&P 500 earnings-call sentiment,
  scored offline with TextBlob and sized by market cap.
- **Portfolio optimizer API** — `POST /api/optimize/` computes a max-Sharpe
  portfolio over a requested ticker universe with configurable constraints.
- **Accounts** — registration/login with bcrypt password hashing, per-session
  CSRF tokens, and per-user API keys with expiry and usage quotas.

## Tech stack

Flask 3 + SQLite on the backend; React 18 bundled with Vite and styled with
Tailwind CSS on the frontend; pandas + PyPortfolioOpt for the optimizer;
TextBlob and Plotly in the offline sentiment pipeline. Python tooling is
managed with [uv](https://docs.astral.sh/uv/) and linted/formatted with ruff;
JavaScript is linted with ESLint 9.

## Quickstart

Prerequisites: [uv](https://docs.astral.sh/uv/), Node.js >= 20 (with npm).

```bash
git clone https://github.com/rramboer/MichMoney.git
cd MichMoney
./bin/setup        # uv sync + npm ci + asset build + dev database
./bin/run dev      # http://127.0.0.1:8000
```

Or step by step:

```bash
uv sync            # Python env from uv.lock
npm ci             # Node deps from package-lock.json
npm run css        # Tailwind -> michmoney/static/css/output.css
npm run build      # Vite -> michmoney/static/js/bundle.js
./bin/db create    # SQLite db in var/ from sql/ (fake dev seeds)
uv run flask --app michmoney --debug run --port 8000
```

The seeded development logins are fake and documented in `sql/data.sql`:
`devuser` / `devuser-password` and `devadmin` / `devadmin-password` (admin,
API token `dev-token-admin-not-a-secret`).

### Scripts

| Command | What it does |
| --- | --- |
| `./bin/setup` | One-shot environment bootstrap |
| `./bin/run dev` | Dev server + tailwind/vite watchers |
| `./bin/run prod` | Production build + gunicorn on 127.0.0.1:8000 |
| `./bin/db create\|destroy\|reset\|dump` | Manage the SQLite database |
| `npm run build` / `npm run dev` | Build / watch the React bundle |
| `npm run css` / `npm run css:watch` | Build / watch Tailwind CSS |
| `npm run lint` | ESLint |
| `uv run pytest` | Python test suite |
| `uv run ruff check .` / `uv run ruff format .` | Lint / format Python |

## Configuration

| Variable | Purpose |
| --- | --- |
| `MICHMONEY_SECRET_KEY` | Signs session cookies. **Required in production**; a clearly-labeled insecure fallback is used for local dev. Generate with `python3 -c "import secrets; print(secrets.token_hex(32))"`. |
| `MICHMONEY_SETTINGS` | Optional path to a Flask config file with per-deployment overrides. |

See `.env.example`. The database lives at `var/michmoney.sqlite3` and is never
committed.

> **Security note / key rotation:** earlier revisions of this repository
> committed a hardcoded `SECRET_KEY`, real seed accounts, and long-lived admin
> API tokens. All of these remain in git history and must be treated as
> **compromised**: rotate the secret key in any deployment and revoke/reissue
> any tokens or passwords that were ever reused elsewhere.

## API

All endpoints accept/return JSON. Authenticate by passing your API token in
the `Authorization` header. Admin endpoints require a token owned by a user in
the `admins` table and fail closed with `403` otherwise.

| Endpoint | Method | Auth | Description |
| --- | --- | --- | --- |
| `/api/` | GET/POST | none | Usage info |
| `/api/account` | POST | token | Account details for `{"username": ...}` |
| `/api/optimize/` | POST | token (consumes 1 use) | Max-Sharpe portfolio optimization |
| `/api/db/status/` | POST | admin | Database health check |
| `/api/db/dump/` | GET/POST | admin | Dump users/tokens (secrets redacted) |
| `/api/admin/add/`, `/api/admin/remove/` | POST | admin | Grant/revoke admin |
| `/api/admin/user-info` | POST | admin | Look up a user |
| `/api/admin/update-user/`, `/api/admin/delete-user/` | POST | admin | Modify/delete a user |

Example:

```bash
curl -s -X POST http://127.0.0.1:8000/api/optimize/ \
  -H "Authorization: dev-token-admin-not-a-secret" \
  -H "Content-Type: application/json" \
  -d '{"initial_cash": 10000, "universe": ["AAPL", "MSFT", "GOOGL"]}'
```

## Project structure

```
michmoney/            Flask package
├── api/              JSON API (auth, admin, optimize, app state)
├── views/            Server-rendered pages (login, account, forex, earnings)
├── templates/        Jinja templates (base.html + per-page templates)
├── js/               React sources -> built by Vite into static/js/bundle.js
├── data/             Synthetic sample market data for the optimizer
└── static/           Images, CSS, demo CSVs, world geometry, build outputs
sql/                  Schema + fake development seeds
scripts/              Offline data generators (sentiment, demo forex, sample prices)
tests/                pytest suite (Flask test client + unit tests)
bin/                  setup / run / db helper scripts
var/                  Runtime state (SQLite db) -- gitignored
```

## Data pipeline

- `scripts/sentiment_analysis.py` is the offline generator behind the earnings
  treemap. It needs `motley-fool-data.pkl` (an earnings-call transcript
  dataset that is **not** distributed here) plus the optional dependencies
  (`uv sync --extra scripts`). The treemap shipped in
  `michmoney/templates/earnings.html` is a frozen snapshot of its output.
- `scripts/generate_demo_forex_data.py` regenerates the synthetic values the
  forex map displays.
- `scripts/generate_sample_market_data.py` regenerates the deterministic
  synthetic price history the optimizer uses.

## Development

CI (GitHub Actions) runs ruff, pytest, ESLint, and the Vite/Tailwind builds on
every push and pull request. Please run the same checks locally before
sending changes:

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
npm run lint && npm run build
```

## About the hackathon

<details>
<summary>The original SpartaHack 9 Devpost story</summary>

### Inspiration

We were inspired by the democratization of stocks and cryptocurrencies in the wake of the popularization of platforms like Robinhood and CoinBase to bring Forex into the hands of the people. Additionally, we want to create a world where the average person can extract the same amount of actionable insights out of earnings calls as the industry members who spend all their time spewing murky financial jargon.

### What it does

MichMoney is a web application that has two main features: an earnings call transcript sentiment analyzer, and an intuitive visualizer of global Forex prices. User accounts are protected with bcrypt password hashing and the API uses token-based authentication.

### How we built it

We built MichMoney using a modern tech stack including Python, Flask, React, and frontend languages and frameworks such as TailwindCSS and HTML. On the frontend, we employed React to create an interactive user interface, providing a responsive and dynamic experience. Additionally, we used several React components for visualizing global Forex prices as well as our earnings call sentiment heat map, offering an intuitive and user-friendly display of financial data. For the backend, we relied on a Flask web server to handle server-side logic. Plotly and Pandas power the offline pipeline that pregenerates the sentiment heat map, and Natural Language Processing techniques (TextBlob) were utilized for the earnings call transcript sentiment analyzer.

### Challenges we ran into

Throughout the development of MichMoney, we faced various challenges that pushed us to expand our technical skills and problem-solving capabilities. One significant challenge was the integration of financial data into the React components we used. We had to aggregate data from several different sources via several different methods, including web scraping and various APIs. Another hurdle we encountered was the lack of uniformity across devices. The virtual environment and version requirements of all the different technologies was a problem throughout the hackathon.

### Accomplishments that we're proud of

We are incredibly proud of our ability to effectively create a dual-feature hackathon project within the time limit in such a manner that leaves us impressed at our own work, and equally as shocked at our lack of sleep. We are also very proud of how clean and sleek our frontend is. We are very pleased with our newfound sense of confidence in our skills.

### What we learned

Our team acquired valuable insights and knowledge throughout the development of MichMoney. While we aren't new in the realm markets and financial analysis, delving so deeply into Forex provided us a deeper appreciation for the intricacies of it, as well as how it differs from other financial instruments. We significantly increased our proficiency with React during this project. Additionally, the collaborative nature of the project taught us effective teamwork, communication, and project management skills.

### What's next for MichMoney

As we move forward, MichMoney has ambitious plans for continuous growth and innovation. We plan to integrate the next iterations of this project into our prospective FinTech startup: WolvWealth. User feedback will be a priority, allowing us to collect valuable insights and further enhance the user experience based on specific needs. We aim to expand the coverage of Forex data, exploring possibilities for integration with additional financial markets to provide users with a more comprehensive view of global financial landscapes. MichMoney is committed to democratizing financial insights, and our future endeavors are geared towards making these insights even more accessible and valuable to a broad audience.

</details>

## License

[MIT](LICENSE) © 2024-2026 Ryan Ramboer / MichMoney Team
