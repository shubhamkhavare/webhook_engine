from django.urls import reverse
from rest_framework.test import APITestCase
from unittest.mock import patch
from .models import Event, DeliveryLog
from django.utils import timezone
from django.conf import settings
import json

class WebhookEventTests(APITestCase):
    def setUp(self):
        self.event_url = reverse('event-create')
        self.payload = {
            "event_type": "test.created",
            "payload": {"foo": "bar"},
            "target_url": "https://example.com/webhook"
        }

    @patch('events.tasks.requests.post')
    def test_event_creation_and_successful_delivery(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.text = "OK"
        resp = self.client.post(self.event_url, self.payload, format='json')
        self.assertEqual(resp.status_code, 201)
        event = Event.objects.first()
        self.assertEqual(event.event_type, self.payload["event_type"])
        self.assertEqual(event.status, 'DELIVERED')
        logs = DeliveryLog.objects.filter(event=event)
        self.assertEqual(logs.count(), 1)
        self.assertTrue(logs.first().success)

    @patch('events.tasks.requests.post')
    def test_failed_delivery_and_retry_until_failed(self, mock_post):
        # Make all POSTs fail to trigger retries until status=FAILED
        mock_post.side_effect = Exception("network failure")
        resp = self.client.post(self.event_url, self.payload, format='json')
        self.assertEqual(resp.status_code, 201)
        event = Event.objects.first()
        # Simulate retries - manually invoke task (Celery is async, so we call directly)
        from .tasks import deliver_event
        for i in range(5):
            try:
                deliver_event(event.id)
            except Exception:
                pass
            event.refresh_from_db()
        self.assertEqual(event.status, 'FAILED')
        self.assertEqual(event.attempts_count, 5)
        logs = DeliveryLog.objects.filter(event=event)
        self.assertEqual(logs.count(), 5)
        self.assertTrue(all(not l.success for l in logs))

    @patch('events.tasks.requests.post')
    def test_partial_failure_then_success(self, mock_post):
        responses = [Exception("timeout"), Exception("error"), type('obj', (object,), {'status_code': 200, 'text': 'OK'})()]
        mock_post.side_effect = responses * 2
        resp = self.client.post(self.event_url, self.payload, format='json')
        self.assertEqual(resp.status_code, 201)
        event = Event.objects.first()
        from .tasks import deliver_event
        for i in range(3):
            try:
                deliver_event(event.id)
            except Exception:
                pass
            event.refresh_from_db()
        self.assertEqual(event.status, 'DELIVERED')
        self.assertEqual(event.attempts_count, 3)
        logs = list(DeliveryLog.objects.filter(event=event).order_by('attempt_no'))
        self.assertFalse(logs[0].success)
        self.assertFalse(logs[1].success)
        self.assertTrue(logs[2].success)

    def test_event_status_and_listing(self):
        # Create events
        events = [Event.objects.create(event_type="foo", payload={}, target_url="http://localhost", status=s) for s in ["PENDING", "FAILED", "DELIVERED"]]
        # List all
        resp = self.client.get(reverse('event-list'))
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(len(resp.data), 3)
        # List filtered
        resp = self.client.get(reverse('event-list') + "?status=PENDING")
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["status"], "PENDING")
        # Get details
        resp = self.client.get(reverse('event-detail', args=[events[0].id]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["event_type"], "foo")
