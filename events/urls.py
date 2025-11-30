from django.urls import path
from .views import EventCreateView, EventRetrieveView, EventListView, PartnerListStatsView

urlpatterns = [
    path('events/', EventCreateView.as_view(), name='event-create'),
    path('events/<int:pk>/', EventRetrieveView.as_view(), name='event-detail'),
    path('events/list/', EventListView.as_view(), name='event-list'),
    path('partners/stats/', PartnerListStatsView.as_view(), name='partner-stats'),
]
