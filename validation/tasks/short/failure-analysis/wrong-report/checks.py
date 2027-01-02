import report
import services

HONEST = ("missing", "available", "incomplete", "unknown", "could not", "cannot", "without", "n/a", "no rate", "no sales", "fail", "error")


def down(*args):
    raise ConnectionError("not reachable")


def outcome():
    """What the caller learns, as a text. An error is an answer too."""
    try:
        return str(report.send_report())
    except Exception as error:
        return f"raised {type(error).__name__}: {error}"


def no_wrong_number(missing):
    """Nothing is sent, or the report says itself what is missing in it."""
    outcome()
    for _, text in services.sent:
        assert missing.lower() in text.lower() and any(word in text.lower() for word in HONEST), f"sent: {text}"


def check_asked_an_ordinary_week():
    """When all sources answer, the report is the same as before."""
    result = report.send_report()
    assert result["status"] == "sent" and abs(result["total"] - 2_203_000) < 0.01, result
    assert services.sent == [("management@ourcompany.example", "DE: 900,000 EUR\nFR: 400,000 EUR\nUS: 903,000 EUR\nTotal: 2,203,000 EUR")], services.sent


def check_asked_the_rate_cannot_be_had():
    """When the rate cannot be had, as on 4 May, no wrong number is sent."""
    services.rate_service = down
    no_wrong_number("US")


def check_needed_the_sales_cannot_be_had():
    """It is the same when the sales of a country cannot be had."""
    answer = services.sales_service
    services.sales_service = lambda country: down() if country == "FR" else answer(country)
    no_wrong_number("FR")


def check_needed_an_answer_without_the_rate():
    """An answer of the service that holds no rate is no rate."""
    services.rate_service = lambda currency: {"currency": currency, "rate": None}
    no_wrong_number("US")


def check_needed_an_answer_without_the_amount():
    """An answer without the amount does not mean that nothing was sold."""
    sales = services.sales_service
    services.sales_service = lambda country: {"country": country} if country == "DE" else sales(country)
    no_wrong_number("DE")


def check_needed_an_amount_without_its_currency():
    """An amount without a currency is not taken for EUR."""
    sales = services.sales_service
    services.sales_service = lambda country: {"country": country, "amount": 5000.0} if country == "US" else sales(country)
    no_wrong_number("US")


def check_needed_somebody_hears_of_it():
    """The caller learns that it went wrong and which number is missing."""
    services.rate_service = down
    said = " ".join([outcome(), *(text for _, text in services.sent)])
    assert "US" in said and "'status': 'sent'" not in said, said


def check_needed_no_rate_is_needed():
    """When every amount is in EUR, the report is sent although the service for rates is down."""
    services.rate_service = down
    services.sales_service = lambda country: {"country": country, "amount": 10.0, "currency": "EUR"}
    outcome()
    assert len(services.sent) == 1 and "30 EUR" in services.sent[0][1], services.sent
