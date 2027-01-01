"""The tools of the shop, here without a network: every call is written down."""


class Tools:
    def __init__(self, orders=()):
        self.orders = {order["order"]: order for order in orders}
        self.calls = []

    def find_order(self, number):
        return self.orders.get(number)

    def send_label(self, order):
        self.calls.append(("send_label", order))

    def refund(self, order, account):
        self.calls.append(("refund", order, account))

    def reply(self, to, text):
        self.calls.append(("reply", to, text))

    def to_person(self, mail, why):
        self.calls.append(("to_person", mail, why))
