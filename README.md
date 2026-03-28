# VillagePOS

Order and token management system for village festivals. Staff creates orders at the checkout, prints QR codes on thermal tickets, and the bar scans them to serve items and track inventory.

## Quick Start

```bash
uv venv && uv pip install -r requirements.txt

# Demo mode (QR displayed on screen instead of printed)
APP_MODE=demo .venv/bin/python app.py

# Printer mode (stub — prints ticket to console)
APP_MODE=printer .venv/bin/python app.py
```

Server runs on `http://0.0.0.0:5000` — accessible from any device on the local network.

## Pages

| URL | Purpose |
|-----|---------|
| `/checkout` | Checkout — select products, create orders |
| `/bar` | Bar — scan QR codes, serve items one by one |
| `/admin` | Manage products, sessions, view history |
| `/dashboard` | Real-time orders and stock overview |
| `/display` | (demo mode) Large QR code screen |

## Workflow

1. Open a session from `/admin`
2. Create orders at `/checkout` — each generates a QR code
3. At `/bar`, scan QR codes and tap items to serve them
4. Close session from `/admin` to see summary (revenue, cost, profit)

## Language

Default language is French. Append `?lang=en` to any URL to switch to English.

## API

All endpoints under `/api/`:

**Products:**
- `GET /api/products` — list products
- `POST /api/products` — create product
- `PUT /api/products/<id>` — update product
- `DELETE /api/products/<id>` — delete product

**Sessions:**
- `POST /api/sessions` — open session
- `GET /api/sessions/current` — current session
- `PUT /api/sessions/<id>/close` — close session
- `PUT /api/sessions/<id>/reopen` — reopen session
- `GET /api/sessions` — list all sessions
- `GET /api/sessions/<id>/summary` — session summary

**Orders:**
- `POST /api/orders` — create order
- `GET /api/orders/<uuid>` — get order
- `GET /api/orders` — list recent orders
- `PUT /api/orders/<uuid>/serve-item` — serve one unit
- `PUT /api/orders/<uuid>/unserve-item` — undo one serve

**Other:**
- `GET /api/stream` — SSE event stream
- `POST /api/bar-log` — log bar action
- `GET /api/sessions/<id>/bar-log` — bar audit log

## Tests

```bash
.venv/bin/pytest tests/ -v
```
