from decimal import Decimal

from shop.catalog import price_of as unit_cost


def stock_value(sku: str, quantity: int) -> Decimal:
    return unit_cost(sku) * quantity
