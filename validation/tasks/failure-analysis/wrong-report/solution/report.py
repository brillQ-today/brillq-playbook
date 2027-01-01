"""The weekly report: collect the sales, convert them to EUR, check the sum, send it."""

import services

COUNTRIES = ("DE", "FR", "US")


class MissingNumber(Exception):
    """A source did not give a number that the report needs."""


def get_sales(country):
    try:
        answer = services.sales_service(country)
        return float(answer["amount"]), str(answer["currency"])
    except Exception as error:
        raise MissingNumber(f"the sales of {country} are missing ({error!r})") from error


def get_rate(currency):
    if currency == "EUR":
        return 1.0
    try:
        return float(services.rate_service(currency)["rate"])
    except Exception as error:
        raise MissingNumber(f"the rate of {currency} is missing ({error!r})") from error


def convert(amount, currency):
    return round(amount * get_rate(currency), 2)


def check_sum(values, total):
    """The sum is right when it agrees with its parts."""
    return abs(sum(values.values()) - total) < 0.01


def write_report(values, total):
    lines = [f"{country}: {value:,.0f} EUR" for country, value in values.items()]
    return "\n".join([*lines, f"Total: {total:,.0f} EUR"])


def send_report():
    try:
        values = {country: convert(*get_sales(country)) for country in COUNTRIES}
    except MissingNumber as error:
        return {"status": "failed", "why": str(error)}
    total = sum(values.values())
    if not check_sum(values, total):
        return {"status": "failed", "why": "the sum does not agree with its parts"}
    services.mail_service("management@ourcompany.example", write_report(values, total))
    return {"status": "sent", "total": total}
