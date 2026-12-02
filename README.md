# Cepa Cero

Cepa Cero is an Ecuador-inspired wine storefront where visitors can browse a catalog and place demo orders. Built with Python, FastAPI, and SQLite, it validates orders, calculates totals, and saves them without collecting payment data. Tests cover validation, persistence, and duplicate prevention.

A Spanish-language wine storefront and a Python portfolio project. Browse three wines, select a quantity, and submit a demonstration order. The original storefront photos and monochrome layout inform the interface. Sample prices are in USD. The application does not collect payment or contact details.

## Screenshots

### Wine catalog

![Wine catalog with prices and purchase buttons](docs/screenshots/catalog.png)

### Demo order confirmation

![Demo order with a confirmed total and reference](docs/screenshots/order-confirmation.png)

## Run locally

Use Python 3.12. Node.js is optional and used only for the JavaScript syntax check.

```sh
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python -m pip install -r requirements-dev.txt
python -m uvicorn app:app
```

Open <http://127.0.0.1:8000>. FastAPI serves the frontend and API from the same origin. Use localhost or HTTPS so the browser can generate order UUIDs. The default database is `data/orders.sqlite3`. Set `WINE_DB_PATH` to use a different writable path.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/wines` | Return the catalog with prices in integer cents. |
| POST | `/api/orders` | Save a demonstration order and return its server-calculated total. |
| GET | `/openapi.json` | Return the OpenAPI schema. |

Example JSON payload for `POST /api/orders`:

```json
{"request_id":"37b024dd-ff25-442c-95f9-aa635e2d64be","wine_id":1,"quantity":2}
```

A new order returns HTTP 201. Repeating the same UUID and order details returns HTTP 200 with the original order. Changing the details for an existing UUID returns HTTP 409. Unknown wines return HTTP 404, and invalid payloads return HTTP 422. Quantities are integers from 1 to 12.

## Design and review notes

SQLite stores orders across restarts. A unique request ID and a transaction make an identical retry safe after a lost response. Prices come from the server-side catalog. The API rejects extra fields, uses parameterized SQL, and exposes no order listing. Static files are served from a dedicated directory, separate from database files. The frontend renders API text using DOM text nodes. The application sends a same-origin content security policy.

This is a local portfolio demo. Public hosting would require HTTPS, request limits, abuse controls, persistent storage, and confirmation that the original photos can be redistributed. Their licenses were not supplied with the source project.

## Verification

```sh
python -m compileall -q app.py tests
node --check static/popup.js
python -m pytest -q
```

There is no bundling step. FastAPI serves the checked-in HTML, CSS, and JavaScript directly. GitHub Actions runs the same checks on pushes and pull requests. Tests use isolated temporary databases and exercise persistence, retries, request validation, and asset delivery.
