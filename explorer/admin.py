from django.contrib import admin
from .models import SearchHistory, SavedAttraction


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = ('query', 'results_count', 'searched_at', 'ip_address')
    list_filter = ('searched_at',)
    search_fields = ('query',)
    readonly_fields = ('searched_at',)
    ordering = ('-searched_at',)


@admin.register(SavedAttraction)
class SavedAttractionAdmin(admin.ModelAdmin):
    list_display = ('name', 'location_query', 'address', 'saved_at')
    list_filter = ('location_query', 'saved_at')
    search_fields = ('name', 'location_query', 'address')
    readonly_fields = ('saved_at',)
    ordering = ('-saved_at',)
