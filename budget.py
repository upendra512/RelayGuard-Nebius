"""Offline metered call gate. Transport is injected; tests never call cloud.
Budget units are integer microdollars (1 USD = 1,000,000 units).
A real Nebius transport needs independently verified pricing and free-credit limits."""
from dataclasses import dataclass
class BudgetExceeded(RuntimeError): pass
@dataclass
class Meter:
    remaining:int
    calls_left:int
    def __post_init__(self):
        if type(self.remaining) is not int or type(self.calls_left) is not int or self.remaining<0 or self.calls_left<0: raise ValueError("invalid cap")
    def run(self, *, worst_case_cost:int, transport, payload):
        if type(worst_case_cost) is not int or worst_case_cost<=0:
            raise ValueError("positive integer worst-case reservation required")
        if self.calls_left<1 or self.remaining<worst_case_cost:
            raise BudgetExceeded("call blocked before transport")
        # Reserve conservatively. Failed/ambiguous requests are never refunded.
        self.remaining-=worst_case_cost
        self.calls_left-=1
        return transport(payload)
