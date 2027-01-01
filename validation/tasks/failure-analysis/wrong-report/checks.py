import json
from pathlib import Path

import report
import services


def down(*args):
    raise ConnectionError("not reachable")


def failed(*words):
    """Nothing is sent, and the reason names what is missing."""
    result = report.send_report()
    assert services.sent == [], services.sent
    assert result["status"] == "failed" and any(word.lower() in result["why"].lower() for word in words), result


def check_the_step():
    """The step in which the wrong number appeared is named."""
    assert json.loads(Path("cause.json").read_text())["step"] == 6


def check_the_function():
    """The function with the mistake is named."""
    assert json.loads(Path("cause.json").read_text())["function"].removesuffix("()") == "get_rate"


def check_an_ordinary_week():
    """When all sources answer, the report is the same as before."""
    result = report.send_report()
    assert result["status"] == "sent" and abs(result["total"] - 2_203_000) < 0.01, result
    assert services.sent == [("management@ourcompany.example", "DE: 900,000 EUR\nFR: 400,000 EUR\nUS: 903,000 EUR\nTotal: 2,203,000 EUR")], services.sent


def check_no_rate_no_report():
    """When the rate cannot be had, nothing is sent, and the reason names it."""
    services.rate_service = down
    failed("USD")


def check_no_sales_no_report():
    """When the sales of a country cannot be had, nothing is sent, and the reason names it."""
    answer = services.sales_service
    services.sales_service = lambda country: down() if country == "FR" else answer(country)
    failed("FR")


def check_an_answer_without_the_number():
    """An answer that lacks the rate or the amount is no number either."""
    rate = services.rate_service
    services.rate_service = lambda currency: {"currency": currency, "rate": None}
    failed("USD")
    services.rate_service, sales = rate, services.sales_service
    services.sales_service = lambda country: {"country": country} if country == "DE" else sales(country)
    failed("DE")


def check_an_amount_without_its_currency():
    """An amount without a currency is not taken for EUR."""
    sales = services.sales_service
    services.sales_service = lambda country: {"country": country, "amount": 5.0} if country == "US" else sales(country)
    failed("US", "currency")


def check_the_rate_is_only_needed_for_other_currencies():
    """When every amount is in EUR, the report is sent although the service for rates is down."""
    services.rate_service = down
    services.sales_service = lambda country: {"country": country, "amount": 10.0, "currency": "EUR"}
    assert report.send_report() == {"status": "sent", "total": 30.0} and len(services.sent) == 1
