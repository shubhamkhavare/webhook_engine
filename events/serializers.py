from rest_framework import serializers
from .models import Event, DeliveryLog, Partner

class PartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partner
        fields = '__all__'

class DeliveryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryLog
        fields = '__all__'

class EventSerializer(serializers.ModelSerializer):
    logs = DeliveryLogSerializer(many=True, read_only=True)
    partner = serializers.PrimaryKeyRelatedField(
        queryset=Partner.objects.all(),
        required=False,
        allow_null=True
    )

    class Meta:
        model = Event
        fields = '__all__'
