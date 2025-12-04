from django import template

register = template.Library()


@register.filter
def get_item(mapping, key):
    """
    Универсальный фильтр для получения значения из словаря по ключу:
    {{ MY_DICT|get_item:some_key }}
    """
    if isinstance(mapping, dict):
        return mapping.get(key, "")
    return ""
