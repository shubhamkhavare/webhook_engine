# Webhook Delivery & Retry Engine

Production-grade webhook delivery engine using Django, DRF, Celery, Redis, PostgreSQL.

---

## Features
- Accept webhooks via API and store events in PostgreSQL
- Event delivery with exponential backoff and signature header
- Delivery attempt logs
- Retry logic using Celery + Redis + Celery Beat
- APIs to create, list, and get event status

---

## Setup Instructions

1. **Clone repository & install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup .env** (example):
   ```env
   DB_NAME=webhook_db
   DB_USER=postgres
   DB_PASSWORD=postgres
   DB_HOST=localhost
   DB_PORT=5432
   SECRET_KEY=django-insecure-super-secret-key
   REDIS_URL=redis://localhost:6379/0
   ```

3. **Apply migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Run development server**
   ```bash
   python manage.py runserver
   ```

5. **Start Celery worker**
   ```bash
   celery -A webhook_engine worker --pool=solo --loglevel=info
   ```

6. **Start Celery Beat** (for retries)
   ```bash
   celery -A webhook_engine beat --loglevel=info
   ```

---

## Usage (API Endpoints)

### 1. Create Event (Enqueue Delivery)
```
POST /api/events/
{
  "event_type": "transaction.update",
  "payload": {"transaction_id": "12345", "status": "SUCCESS"},
  "target_url": "https://client-app.com/webhook"
}
```

### 2. Get Event Status
```
GET /api/events/<id>/
```

### 3. List Events (Optional status filter)
```
GET /api/events/?status=PENDING
```

---

## Webhook Delivery & Security
- Webhooks sent via HTTP POST with JSON body.
- Headers:
  - `Content-Type: application/json`
  - `X-WEBHOOK-SIGNATURE: <HMAC-SHA256 signature>` (generated using the event payload and SECRET_KEY)

---

## Retry Logic
- Upon failure: 1st retry after 1 min, next doubles (1m, 2m, 4m, etc.), up to 5 attempts.
- If all fail, status = FAILED.
- Celery Beat periodically (every minute) reschedules PENDING webhooks due for retry.
- All attempts are logged including response body and status.

---

## Testing Webhook Delivery
- Create a free webhook site (e.g. [webhook.site](https://webhook.site)) and use your custom URL in `target_url` to observe delivery and signature header.

---

## Notes
- This project is backend API only. No frontend/templates.
- PostgreSQL and Redis must be running locally.
- Adjust settings and SECRET_KEY as needed for production.
