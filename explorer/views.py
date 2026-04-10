"""
Explorer app views.
"""

import logging
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.conf import settings

from .utils import get_attractions, geocode_location
from .models import SearchHistory

logger = logging.getLogger(__name__)


def get_client_ip(request):
    """Extract real client IP from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def index(request):
    """Homepage: display search form."""
    recent_searches = SearchHistory.objects.order_by('-searched_at')[:6]
    context = {
        'recent_searches': recent_searches,
        'page_title': 'Discover Tourist Attractions',
    }
    return render(request, 'index.html', context)


def results(request):
    """Results page: fetch and display tourist attractions."""
    query = request.GET.get('location', '').strip()

    if not query:
        messages.warning(request, 'Please enter a location to search.')
        return redirect('explorer:index')

    if len(query) < 2:
        messages.error(request, 'Location name is too short. Please enter a valid location.')
        return redirect('explorer:index')

    # No API key check needed for OpenStreetMap

    attractions = []
    error_message = None
    geo_info = None

    try:
        # Geocode to validate location and get coords
        geo_info = geocode_location(query)

        if geo_info is None:
            error_message = f'No location found for "{query}". Try a different spelling or a nearby city.'
        else:
            attractions = get_attractions(query)

            if not attractions:
                error_message = f'No tourist attractions found near "{query}". Try a broader location like a city or region.'

        # Save search to history
        SearchHistory.objects.create(
            query=query,
            results_count=len(attractions),
            ip_address=get_client_ip(request),
        )

    except ConnectionError as e:
        error_message = str(e)
        messages.error(request, error_message)
    except TimeoutError as e:
        error_message = str(e)
        messages.error(request, error_message)
    except ValueError as e:
        error_message = str(e)
        messages.error(request, error_message)
    except Exception as e:
        logger.exception(f"Unexpected error for query '{query}': {e}")
        error_message = "An unexpected error occurred. Please try again later."
        messages.error(request, error_message)

    # Pagination
    page_number = request.GET.get('page', 1)
    paginator = Paginator(attractions, 6)  # 6 results per page
    page_obj = paginator.get_page(page_number)

    # Map center coordinates
    map_lat = geo_info['lat'] if geo_info else None
    map_lon = geo_info['lon'] if geo_info else None

    context = {
        'query': query,
        'attractions': page_obj,
        'total_count': len(attractions),
        'error_message': error_message,
        'geo_info': geo_info,
        'map_lat': map_lat,
        'map_lon': map_lon,
        'page_title': f'Tourist Attractions in {query}',
        'paginator': paginator,
        'page_obj': page_obj,
    }
    return render(request, 'results.html', context)


def search_history(request):
    """Search history page."""
    history_list = SearchHistory.objects.order_by('-searched_at')
    paginator = Paginator(history_list, 15)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    context = {
        'history': page_obj,
        'total_searches': SearchHistory.objects.count(),
        'page_title': 'Search History',
    }
    return render(request, 'history.html', context)


def clear_history(request):
    """Clear all search history."""
    if request.method == 'POST':
        SearchHistory.objects.all().delete()
        messages.success(request, 'Search history cleared successfully.')
    return redirect('explorer:history')


def about(request):
    """About page."""
    context = {
        'page_title': 'About TouristGuide',
    }
    return render(request, 'about.html', context)
