from django import template
register = template.Library()



@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter
def get_nested(value, arg1):
    try:
        return value[arg1]
    except (IndexError, KeyError, TypeError):
        return None

@register.simple_tag
def get_nested2(matrix, i, j):
    try:
        return matrix[i][j]
    except (IndexError, KeyError, TypeError):
        return None
