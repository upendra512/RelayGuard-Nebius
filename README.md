# RelayGuard 2.0 — Nebius checkpoint
Separated from the existing RelayGuard-Sentry submission: https://github.com/upendra512/RelayGuard-Sentry
The existing README reports 40 synthetic cases across 3 variants with actual local CPU inference, not confirmed cloud traces. All new Nebius work must be distinguished and substantial. This checkpoint adds a new offline conservative reservation gate, not a completed Nebius adapter.
Next: apply for free Builder Program credits, confirm no paid overage/credit card requirements; verify current API documentation and model price; connect Nebius inference to genuine evaluation/incident diagnosis; use public or synthetic data; cap all calls and keep secrets out of Git. In-memory reservations here are single-process only, not a provider billing guarantee. Remote calls disabled until credit and hard-cap verification.
Target overall awards and NVIDIA special award only if Nemotron model genuinely supports multimodal incident analysis. Submit by 12 March 01:30 IST, aim 10 March. Rules: https://nebiusaibuilderhackathon.devpost.com/rules
Run: python -m unittest discover -s . -v

## Persistent reservation and benchmark
`ledger.py` uses SQLite to preserve local reservations across processes and restarts. It is not yet connected to live provider transport, nor a provider-side billing cap.
`benchmark_cli.py` scores a JSON mapping from synthetic incident case ID to response string; missing entries count as errors rather than being omitted.
```sh
python benchmark_cli.py responses.json
python -m unittest discover -v
```
23 local tests passed, including concurrent reservation limits and benchmark command-line integration. No actual cloud inference results are claimed.

## Real provider request boundary
`token_factory.py` implements the official HTTPS chat-completions request and reserves budget atomically before dispatch. It blocks until provider-side free-credit-only conditions are confirmed. 26 local tests pass (including mocked transport); no real inference yet. See [live pilot checklist](LIVE_PILOT.md).

## 29 December verification
30 Python tests passed locally. `pilot_cost.PilotBudget` calculates upward-rounded integer microdollar reservations using explicitly verified prices and token limits, including bounded reasoning tokens. The gate blocks unverified paid overage and reserves no more than half of confirmed free credits. This is not a live provider billing cap or actual cloud inference evidence.
