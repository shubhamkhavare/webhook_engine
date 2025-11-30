from celery import shared_task
from .models import Event, DeliveryLog
from .utils import generate_signature
import requests
from django.utils import timezone
import json

@shared_task(bind=True, max_retries=5)
def deliver_event(self, event_id):
    try:
        event = Event.objects.get(pk=event_id)
    except Event.DoesNotExist:
        return
    
    headers = {
        'Content-Type': 'application/json',
        'X-WEBHOOK-SIGNATURE': generate_signature(event.payload)
    }
    
    try:
        response = requests.post(event.target_url, data=json.dumps(event.payload), headers=headers, timeout=10)
        success = response.status_code in [200, 201, 202]
        DeliveryLog.objects.create(
            event=event,
            status_code=response.status_code,
            response_body=response.text,
            attempt_no=event.attempts_count + 1,
            success=success
        )
        event.attempts_count += 1
        if success:
            event.status = 'DELIVERED'
            event.next_retry_at = None
        else:
            self.retry(countdown=60 * (2 ** (event.attempts_count - 1)))
            event.status = 'PENDING'
            event.next_retry_at = timezone.now() + timezone.timedelta(minutes=2 ** (event.attempts_count - 1))
        event.save()
    except requests.RequestException as e:
        DeliveryLog.objects.create(
            event=event,
            status_code=None,
            response_body=str(e),
            attempt_no=event.attempts_count + 1,
            success=False
        )
        event.attempts_count += 1
        if event.attempts_count >= 5:
            event.status = 'FAILED'
            event.next_retry_at = None
            event.save()
        else:
            event.status = 'PENDING'
            event.next_retry_at = timezone.now() + timezone.timedelta(minutes=2 ** (event.attempts_count - 1))
            event.save()
            self.retry(countdown=60 * (2 ** (event.attempts_count - 1)))

@shared_task
def retry_pending_events():
    now = timezone.now()
    pending_events = Event.objects.filter(status='PENDING', next_retry_at__lte=now)
    for event in pending_events:
        deliver_event.delay(event.id)
