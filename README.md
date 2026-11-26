# Food Delivery Customer Support Chatbot

A Django chatbot for food-delivery customer support. Users can track orders, view coupons, and open support tickets from natural-language messages. Sentiment is classified with the NVIDIA NIM API.

This is a **demo application**. There is **no database**. Orders and coupons are predefined Python data. Tickets are stored in memory and **disappear when the container restarts**.

## Prerequisites

- Docker
- Docker Compose
- An NVIDIA API key from [NVIDIA Build](https://build.nvidia.com/settings) (optional; the app still runs without it)

## Configuration

Copy the example environment file and add your key:

```bash
cp .env.example .env
```

`.env` example:

```env
DEBUG=True
SECRET_KEY=change-me
NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_MODEL=meta/llama-3.1-8b-instruct
```

`NVIDIA_API_KEY` is never hardcoded. If it is empty or the NVIDIA API is down, sentiment falls back to `NEUTRAL` and the chatbot continues to answer.

Docker Compose interpolates these variables from `.env` when you run `docker compose up`.

## Run

```bash
docker compose up --build
```

Then open:

```text
http://localhost:8000
```

The container installs Python dependencies and starts Django automatically. No migrate step is required.

## API documentation

All endpoints are JSON. The chat UI uses `POST /api/chat/`.

### POST `/api/chat/`

Request:

```json
{
  "message": "Where is my order 123?"
}
```

Response:

```json
{
  "message": "Your order #123 is currently Out for Delivery.\n\nRestaurant: Pizza Palace\nItems: Margherita Pizza, Garlic Bread\nEstimated delivery: 20 minutes",
  "intent": "ORDER_STATUS",
  "sentiment": "NEUTRAL",
  "ticket_created": false
}
```

Complaint example:

```json
{
  "message": "I'm really sorry about this. I understand how frustrating it is to wait for an order that hasn't arrived.\n\nI've created a support ticket for you.\n\nTicket ID: TKT-1001\nIssue: Delivery delay\nOrder: #123\nPriority: HIGH\nStatus: Open\n\nOur support team will look into this.",
  "intent": "DELIVERY_ISSUE",
  "sentiment": "ANGRY",
  "ticket_created": true,
  "ticket_id": "TKT-1001"
}
```

Empty message:

```json
{
  "message": "Please enter a message so I can help you.",
  "intent": "UNKNOWN",
  "sentiment": "NEUTRAL",
  "ticket_created": false
}
```

### GET `/api/orders/`

Returns the predefined mock orders keyed by order ID.

### GET `/api/coupons/`

Returns the available coupon list (`WELCOME50`, `FOOD20`, `FREEDEL`, `WEEKEND30`).

### GET `/api/tickets/`

Returns tickets created during the current process lifetime:

```json
[
  {
    "ticket_id": "TKT-1001",
    "order_id": "123",
    "issue_type": "DELIVERY_DELAY",
    "description": "My order 123 is extremely late. This is ridiculous!",
    "sentiment": "ANGRY",
    "priority": "HIGH",
    "status": "OPEN"
  }
]
```

## Architecture

```text
User
 ↓
Chat UI
 ↓
Django Chat API
 ↓
Intent Detection
 ↓
 ├── Order Service
 ├── Coupon Service
 ├── Ticket Service
 └── NVIDIA Sentiment Analysis
 ↓
Response
 ↓
Chat UI
```

Business logic lives in `chatbot/services/`. Django views only accept HTTP requests and return JSON or the chat page.

### Intent detection

Rule-based keywords map messages to:

- `ORDER_STATUS`
- `COUPON`
- `COMPLAINT`
- `DELIVERY_ISSUE`
- `ORDER_NOT_READY`
- `GENERAL_QUERY`
- `UNKNOWN`

Order IDs are extracted with a small regular expression (`order 123`, `#123`, `track 123`).

### Sentiment and ticket priority

NVIDIA chat completions classify sentiment as `POSITIVE`, `NEUTRAL`, `NEGATIVE`, or `ANGRY`. Ticket priority:

| Sentiment | Priority |
|-----------|----------|
| ANGRY     | HIGH     |
| NEGATIVE  | MEDIUM   |
| NEUTRAL   | LOW      |
| POSITIVE  | LOW      |

## Tests

Run inside the project (with dependencies installed) or in Docker:

```bash
docker compose run --rm web python manage.py test
```

Covered cases include order tracking, unknown orders, coupons, delivery complaints (ticket creation), sentiment labels, NVIDIA failure fallback, and empty input.

## Notes

- No PostgreSQL, SQLite, Redis, Celery, or other backing services.
- Tickets are in-memory only.
- Sample order IDs include `123`, `456`, `1`, `2`, `3`, `789`, and `321`.
