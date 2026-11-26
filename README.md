# Stock Portfolio Tracker

A personal web app to track stock holdings, log daily price data, view candlestick charts, and maintain a buy watchlist with fundamental metrics.

## 1. Goals

1. **Portfolio:** record buy and sell transactions per stock. Show total units, average cost and total investment.
    - Example: Nabil, 1 unit @ 500 plus 100 units @ 450 gives 101 units, total investment 45,500, average cost 450.50.
2. **Daily data:** each day, enter LTP, open, high, low and close for a stock. Store it and show a history table.
3. **Candlestick charts:** show today's candle. Clicking an older row shows that day's data and candle.
4. **Watchlist:** stocks to consider buying, with sector, 52-week high/low, EPS, PE, quarterly profit, book closure date, dividends and other metrics.

## 2. Tech stack

| Layer      | Choice                                                             |
| ---------- | ------------------------------------------------------------------ |
| Backend    | Django 5.x                                                         |
| API        | Django REST Framework (DRF)                                        |
| Frontend   | Django templates + Tailwind CSS                                    |
| Charts     | TradingView Lightweight Charts (candlestick), loaded by script tag |
| Database   | PostgreSQL 16                                                      |
| Containers | Docker + Docker Compose                                            |
| Config     | environment variables via `.env`                                   |

Approach: Django templates render the pages. Small JavaScript calls the DRF API for charts and for adding or editing data without a full page reload.

## 3. Proposed folder structure

```
stock-tracker/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── requirements.txt
├── manage.py
├── config/                # settings, urls, wsgi
├── apps/
│   ├── core/              # BaseModel (UUID id, created_at, updated_at)
│   ├── accounts/          # custom User model
│   ├── stocks/            # Sector, Stock, DailyPrice
│   ├── portfolio/         # Transaction, holdings calculation
│   └── watchlist/         # WatchlistItem, QuarterlyReport, Dividend
├── templates/
├── static/
└── PROJECT.md
```

## 4. Docker services

| Service               | Purpose                                                  |
| --------------------- | -------------------------------------------------------- |
| `web`                 | Django app (runserver in development)                    |
| `db`                  | PostgreSQL with a named volume so data survives restarts |
| `tailwind` (optional) | watches templates and builds CSS in development          |

## 5. Database design

All tables get `id` (UUID primary key), `created_at` and `updated_at` unless noted. Money values use `DecimalField` (never float). Every foreign key therefore also stores a UUID.

Every model inherits from one abstract base model so the rule is defined once:

```python
import uuid
from django.db import models

class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
```

Django's built-in `auth_user` still uses an integer id. Section 5.1 covers how to get a UUID there too.

### 5.1 `users`

Use a **custom user model** that inherits from Django's `AbstractUser` and `BaseModel`, so the user id is a UUID as well:

```python
from django.contrib.auth.models import AbstractUser

class User(AbstractUser, BaseModel):
    pass
```

and in `settings.py`: `AUTH_USER_MODEL = "accounts.User"`.

This must be set up **before the first migration**. Changing the user model after migrations exist is painful, so we do it in Phase 3 before creating any other model. Every user-owned table has a `user` foreign key, so the app can support more than one person later.

### 5.2 `sectors`

| Column | Type         | Notes                                     |
| ------ | ------------ | ----------------------------------------- |
| name   | varchar(100) | unique, e.g. Commercial Banks, Hydropower |

Seed with the common NEPSE sectors: Commercial Banks, Development Banks, Finance, Microfinance, Life Insurance, Non-Life Insurance, Hydropower, Manufacturing and Processing, Hotels and Tourism, Investment, Trading, Others.

### 5.3 `stocks`

| Column          | Type          | Notes                         |
| --------------- | ------------- | ----------------------------- |
| symbol          | varchar(20)   | unique, e.g. NABIL, NTC       |
| name            | varchar(200)  | full company name             |
| sector          | FK to sectors |                               |
| paid_up_capital | decimal(18,2) | nullable                      |
| listed_shares   | bigint        | nullable, used for market cap |

### 5.4 `transactions`

| Column   | Type          | Notes                                              |
| -------- | ------------- | -------------------------------------------------- |
| user     | FK            |                                                    |
| stock    | FK            |                                                    |
| type     | varchar(4)    | `BUY` or `SELL`                                    |
| quantity | integer       | greater than 0                                     |
| price    | decimal(12,2) | per unit                                           |
| fees     | decimal(12,2) | broker commission, SEBON fee, DP charge; default 0 |
| date     | date          |                                                    |
| note     | text          | optional                                           |

Holdings are **calculated from transactions**, not stored. This keeps the data correct if you edit or delete a transaction.

### 5.5 `daily_prices`

| Column | Type          | Notes             |
| ------ | ------------- | ----------------- |
| stock  | FK            |                   |
| date   | date          |                   |
| open   | decimal(12,2) |                   |
| high   | decimal(12,2) |                   |
| low    | decimal(12,2) |                   |
| close  | decimal(12,2) |                   |
| ltp    | decimal(12,2) | last traded price |
| volume | bigint        | optional          |

Constraints:

- `UNIQUE (stock, date)`: one row per stock per day. Adding the same day again updates it.
- `high >= low`, `high >= open`, `high >= close`, `low <= open`, `low <= close`.

### 5.6 `watchlist_items`

| Column               | Type          | Notes                     |
| -------------------- | ------------- | ------------------------- |
| user                 | FK            |                           |
| stock                | FK            | unique together with user |
| target_buy_price     | decimal(12,2) | optional                  |
| week52_high          | decimal(12,2) | optional, manual entry    |
| week52_low           | decimal(12,2) | optional, manual entry    |
| eps                  | decimal(10,2) | latest annual EPS         |
| book_value_per_share | decimal(12,2) | optional                  |
| net_worth_per_share  | decimal(12,2) | optional                  |
| notes                | text          | why you are watching it   |

PE ratio, PB ratio and similar values are **calculated**, not stored.

### 5.7 `quarterly_reports`

| Column      | Type                          | Notes                       |
| ----------- | ----------------------------- | --------------------------- |
| stock       | FK                            |                             |
| fiscal_year | varchar(9)                    | e.g. 2082/83                |
| quarter     | smallint                      | 1 to 4                      |
| net_profit  | decimal(18,2)                 |                             |
| eps         | decimal(10,2)                 | quarterly EPS (as reported) |
| reserves    | decimal(18,2)                 | optional                    |
| npl         | decimal(6,2)                  | optional, mainly for banks  |
| UNIQUE      | (stock, fiscal_year, quarter) |                             |

### 5.8 `dividends`

| Column            | Type         | Notes                               |
| ----------------- | ------------ | ----------------------------------- |
| stock             | FK           |                                     |
| fiscal_year       | varchar(9)   |                                     |
| cash_percent      | decimal(6,2) | cash dividend as % of paid-up value |
| bonus_percent     | decimal(6,2) | bonus shares as %                   |
| book_closure_date | date         | nullable                            |
| agm_date          | date         | nullable                            |

### 5.9 Relationships

```
Sector 1──* Stock 1──* DailyPrice
                  │──* QuarterlyReport
                  │──* Dividend
User 1──* Transaction *──1 Stock
User 1──* WatchlistItem *──1 Stock
```

## 6. Calculations

### Portfolio (weighted average method)

- Units held = total bought minus total sold
- Total investment = sum of (quantity x price + fees) of buys, reduced by the average cost of units sold
- Average cost = total investment / units held
- Current value = units held x latest LTP
- Unrealized profit/loss = current value - total investment
- Realized profit/loss on a sell = (sell price - average cost at that time) x quantity - fees

Example: 1 @ 500 then 100 @ 450 gives (500 + 45,000) / 101 = 450.50.

### Watchlist metrics

| Metric                     | Formula                                 |
| -------------------------- | --------------------------------------- |
| EPS (earnings per share)   | Net profit / Number of shares           |
| PE ratio                   | Market price / EPS                      |
| Book value per share       | Net worth / Number of shares            |
| PB ratio                   | Market price / Book value per share     |
| ROE                        | Net profit / Shareholders' equity x 100 |
| Dividend yield             | Dividend per share / Market price x 100 |
| Payout ratio               | Dividend per share / EPS x 100          |
| Market capitalization      | Market price x Listed shares            |
| Distance from 52-week high | (52W high - LTP) / 52W high x 100       |
| Distance from 52-week low  | (LTP - 52W low) / 52W low x 100         |

Notes:

- Quarterly EPS is for three months only. Annualize it (multiply by 4) as a rough estimate before computing PE, and treat that as an estimate.
- Dividend per share = (cash % x paid-up value per share) / 100. For a Rs. 100 par value, 10% cash is Rs. 10 per share.
- Bonus shares increase your units and lower your average cost. The app should record them as a transaction (type `BONUS`, price 0) in a later phase.

## 7. API endpoints (DRF)

| Method         | Endpoint                              | Purpose                             |
| -------------- | ------------------------------------- | ----------------------------------- |
| GET/POST       | `/api/stocks/`                        | list or create stocks               |
| GET/POST       | `/api/transactions/`                  | list or add transactions            |
| GET            | `/api/holdings/`                      | calculated holdings and totals      |
| GET/POST       | `/api/stocks/{id}/prices/`            | daily price history, add a day      |
| GET/PUT/DELETE | `/api/prices/{id}/`                   | open, edit or delete one day        |
| GET/POST       | `/api/watchlist/`                     | list or add watchlist items         |
| GET            | `/api/watchlist/{id}/metrics/`        | calculated PE, PB, yield and others |
| GET/POST       | `/api/stocks/{id}/quarterly-reports/` | quarterly data                      |
| GET/POST       | `/api/stocks/{id}/dividends/`         | dividend and book closure data      |

## 8. Pages (Django templates)

| Page             | URL                    | Content                                                            |
| ---------------- | ---------------------- | ------------------------------------------------------------------ |
| Dashboard        | `/`                    | totals, holdings table                                             |
| Stock detail     | `/stocks/<symbol>/`    | today's candle, daily data form, history table, clicked-day candle |
| Transactions     | `/transactions/`       | add and list buy/sell                                              |
| Watchlist        | `/watchlist/`          | table with sector and metrics                                      |
| Watchlist detail | `/watchlist/<symbol>/` | quarterly reports, dividends, metrics with formulas                |

## 9. Development plan

| Phase | Work                                                                                                                | Result                                              |
| ----- | ------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| 1     | Docker, Compose, Django project, Postgres connection                                                                | `docker compose up` shows the Django welcome page   |
| 2     | Tailwind setup, base template, navigation                                                                           | styled layout                                       |
| 3     | `accounts` app with UUID custom User, `BaseModel`, then Sector, Stock, DailyPrice, Transaction + migrations + admin | tables exist with UUID ids, data enterable in admin |
| 4     | Holdings calculation and Portfolio page                                                                             | units, average cost, total investment               |
| 5     | Daily price form and history table                                                                                  | daily data saved and listed                         |
| 6     | Candlestick charts (today's candle, click a row for that day)                                                       | charts working                                      |
| 7     | DRF serializers, viewsets and endpoints                                                                             | JSON API                                            |
| 8     | Watchlist, QuarterlyReport, Dividend models and pages                                                               | watchlist with fundamentals                         |
| 9     | Calculated metrics (EPS, PE, PB, yield and others)                                                                  | metrics on the watchlist                            |
| 10    | Authentication, validation, tests, backup (pg_dump)                                                                 | safe to use daily                                   |

## 10. Decisions to confirm

- Single user first, with the `user` field in place for later.
- Prices entered manually (no scraping or API feed) to start.
- Currency is NPR; fees are optional per transaction.
