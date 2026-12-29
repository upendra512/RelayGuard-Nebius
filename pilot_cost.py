"""Conservative integer microdollar reservation from verified price inputs.
No network, no hardcoded rates and no provider billing guarantee.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING, localcontext


def _price(value):
    if type(value) is not str:
        raise ValueError("prices must be verified decimal strings, in USD per million tokens")
    try:
        price = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("invalid price") from exc
    if not price.is_finite() or price < 0 or price > Decimal("1000000"):
        raise ValueError("invalid price")
    return price


@dataclass(frozen=True)
class PilotBudget:
    input_rate: str
    output_rate: str
    max_input_tokens: int
    max_output_tokens: int
    max_reasoning_tokens: int
    requests: int

    def reservation_microdollars(self):
        counts = (self.max_input_tokens, self.max_output_tokens, self.max_reasoning_tokens, self.requests)
        if any(type(count) is not int or not 0 <= count <= 10**9 for count in counts):
            raise ValueError("invalid token or request count")
        if not self.max_input_tokens or not self.max_output_tokens or not self.requests:
            raise ValueError("positive input, output and request limits required")
        with localcontext() as ctx:
            ctx.prec = 60
            cost = (_price(self.input_rate) * self.max_input_tokens +
                    _price(self.output_rate) * (self.max_output_tokens + self.max_reasoning_tokens))
            return max(1, int(cost.to_integral_value(rounding=ROUND_CEILING)))

    def check_free_credit_cap(self, free_credit_microdollars, *, verified_zero_paid_overage=False):
        if verified_zero_paid_overage is not True:
            raise PermissionError("verify provider-side paid overage is prevented")
        if type(free_credit_microdollars) is not int or free_credit_microdollars < 0:
            raise ValueError("invalid confirmed free-credit balance")
        reservation = self.reservation_microdollars()
        total = reservation * self.requests
        # Preserve at least half of verified credits against unmetered overhead.
        if total * 2 > free_credit_microdollars:
            raise ValueError("pilot exceeds conservative free-credit budget")
        return {"per_request_microdollars": reservation, "pilot_microdollars": total, "requests": self.requests}
