from django.db import models

class Partner(models.Model):
    name = models.CharField(max_length=255, unique=True)
    api_key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Event(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed')
    ]
    event_type = models.CharField(max_length=255)
    payload = models.JSONField()
    target_url = models.URLField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='PENDING')
    attempts_count = models.IntegerField(default=0)
    next_retry_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    partner = models.ForeignKey(Partner, on_delete=models.SET_NULL, null=True, blank=True, related_name='events')
    
    def __str__(self):
        return f"{self.event_type} ({self.id})"

class DeliveryLog(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='logs')
    status_code = models.IntegerField(null=True, blank=True)
    response_body = models.TextField(null=True, blank=True)
    attempt_no = models.IntegerField()
    success = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Log for Event {self.event.id} Attempt {self.attempt_no}"
