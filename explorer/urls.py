"""
Explorer app URL patterns.
"""

from django.urls import path
from . import views

app_name = 'explorer'

urlpatterns = [
    path('', views.index, name='index'),
    path('results/', views.results, name='results'),
    path('history/', views.search_history, name='history'),
    path('history/clear/', views.clear_history, name='clear_history'),
    path('about/', views.about, name='about'),
]
