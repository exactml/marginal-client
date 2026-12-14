from e2e_py.money import (  # E:P5
    Order,
    User,
    decorated,
    rate,
    line_sum,
    total,
)
from e2e_py.money import total as t  # E:P5b


def plain():
    return line_sum([1, 2])  # E:P1


def name_clash():
    return total([1, 2])  # E:P1c


def aliased():
    return t([3])  # E:P2


def order_save():
    return Order().save()  # E:P3a


def user_save():
    return User().save()  # E:P3b


def by_reference(items):
    return sorted(items, key=rate)  # E:P4


def deco():
    return decorated(1)  # E:P6


MODULE_LEVEL = total([0])  # E:P14
