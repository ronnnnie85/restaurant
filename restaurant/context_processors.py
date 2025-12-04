from .models import RestaurantInfo


def restaurant_info(request):
    """Контекстный процессор для информации о ресторане."""
    info = RestaurantInfo.objects.first()
    return {
        'restaurant_info': info
    }