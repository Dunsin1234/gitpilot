def calculate_total(prices):
    total = sum(prices)

    return total + 10


def apply_discount(total, percentage):
    return total - (total * percentage / 100)


def remove_item(items, item):
    if item in items:
        items.remove(item)

    return items