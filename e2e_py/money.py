def total(order):
    return round(sum(order), 2)


def line_sum(order):
    return sum(order)


def rate(currency):
    return 1.00


class Order:
    def save(self):
        return "order"


class User:
    def save(self):
        return "user"


def traced(fn):
    return fn


@traced
def decorated(x):
    return x


def outer():
    def inner():
        return total([1])  # E:P12

    return inner()


def countdown(n):
    return countdown(n - 1) if n else 0  # E:P13
