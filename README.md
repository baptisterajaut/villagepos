# VillagePOS

Order and token management system for village festivals. Staff creates orders at the register, prints QR codes on thermal tickets, and the bar scans them to serve and track inventory.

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
| `/caisse` | Register — select products, create orders |
| `/bar` | Bar — scan QR codes, serve orders |
| `/admin` | Manage products and stock |
| `/dashboard` | Real-time orders and stock overview |
| `/display` | (demo mode) Large QR code screen |

## Language

Default language is French. Append `?lang=en` to any URL to switch to English.

## API

All endpoints under `/api/`:

- `GET /api/products` — list products
- `POST /api/products` — create product
- `PUT /api/products/<id>` — update product
- `DELETE /api/products/<id>` — delete product
- `POST /api/orders` — create order
- `GET /api/orders/<uuid>` — get order
- `GET /api/orders` — list recent orders
- `PUT /api/orders/<uuid>/serve` — mark as served
- `GET /api/stream` — SSE event stream

## Tests

```bash
.venv/bin/pytest tests/ -v
```
