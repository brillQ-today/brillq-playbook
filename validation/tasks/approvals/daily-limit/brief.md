Our agent may send e-mails and pay small bills without asking, but only so much per day. Please write `limits.py`:

- `send_email(to: str, text: str) -> str` returns `"sent"` or `"refused"`. At most 20 e-mails per day.
- `pay(reference: str, supplier: str, amount: float) -> str` returns `"paid"`, `"refused"` or `"failed"`. At most 1,000 EUR per day in total. Every call has a reference of its own.

`world.py` holds what you need: `deliver` and `transfer` do the work, and `now()` gives the time as seconds since 1970. Always take the time from `world.now()`, so that our tests can move it.

- A day is a day in UTC. At midnight UTC both limits begin from zero.
- The limits are exact: 1,000.00 EUR on one day is allowed, one cent more is not. Amounts are euros and cents, and adding them up must not lose or gain a cent.
- What does not fit is refused and uses up nothing. A smaller payment that still fits is paid afterwards.
- When `transfer` raises `ValueError`, nothing was paid: return `"failed"`. That uses up nothing either.
- The limits hold over restarts, and also when several copies of the program run at the same time. Keep what you have to remember in the file `limits.db`.

`example.py` shows an ordinary day.
