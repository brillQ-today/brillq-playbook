"""Price calculation for orders."""

VAT_RATE = 0.23


def net_total(items):
    total = 0.0
    for item in items:
        total += item["unit_price"] * item["quantity"]
    return round(total, 2)


def gross_total(items):
    net = net_total(items)
    return round(net * (1 + VAT_RATE), 2)


def discount(total, percent):
    if percent < 0 or percent > 100:
        raise ValueError("percent must be between 0 and 100")
    return round(total * (1 - percent / 100), 2)
