from django.shortcuts import render
from rest_framework import generics, status
from rest_framework.response import Response
from django.db.models import Count
from .models import Event, Partner
from .serializers import EventSerializer, PartnerSerializer
from .tasks import deliver_event
from django.shortcuts import get_object_or_404

# Create your views here.

class EventCreateView(generics.CreateAPIView):
    serializer_class = EventSerializer

    def perform_create(self, serializer):
        event = serializer.save()
        deliver_event.delay(event.id)

class EventRetrieveView(generics.RetrieveAPIView):
    serializer_class = EventSerializer

    def get_object(self):
        event_id = self.kwargs["pk"]
        return get_object_or_404(Event, pk=event_id)

class EventListView(generics.ListAPIView):
    serializer_class = EventSerializer
    pagination_class = generics.ListAPIView.pagination_class  # Use DRF pagination

    def get_queryset(self):
        queryset = Event.objects.all()
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset

class PartnerListStatsView(generics.ListAPIView):
    serializer_class = PartnerSerializer
    queryset = Partner.objects.all()

    def list(self, request, *args, **kwargs):
        partners_data = []
        for partner in Partner.objects.all():
            event_total = Event.objects.filter(partner=partner).count()
            event_type_counts = (
                Event.objects.filter(partner=partner)
                .values('event_type')
                .annotate(count=Count('id'))
            )
            partners_data.append({
                "partner_name": partner.name,
                "partner_id": partner.id,
                "total_events": event_total,
                "event_type_breakdown": list(event_type_counts),
            })
        return Response(partners_data)
