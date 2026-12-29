# Live Token Factory comparison: zero out-of-pocket only

At the latest check the Token Factory portal was signed out, and no API key or confirmed promotional-credit balance was accessible. No inference request was made. Do not substitute an offline fixture for a live model response.

1. Sign in to the existing Token Factory account, or explicitly authorize account creation after reviewing terms. Confirm promotional credit balance, no billing card/paid overage or auto-top-ups, and the per-million rates and token/usage limitations of two public serverless models. Avoid dedicated endpoints and post-training.
2. Use the account's API key securely in the local environment variable NEBIUS_API_KEY. Do not post it to GitHub, chat, or shared logs. Never use an expired or unknown credit balance.
3. The paired CLI uses only the official global or EU South regional API origins; it refuses arbitrary URLs, compares two *public* catalog IDs on matched fictional cases, and reserves a combined maximum of four calls before dispatch. Supply verified rates (USD per million tokens) and a conservative reasoning token bound, plus the verified remaining free credits in microdollars. If any usage counters are absent, exceed reservation assumptions, or a request errors, it stops without retrying.
4. Example command template (replace all uppercase placeholders with verified values):
   `python paired_live.py --model MODEL_A INPUT_RATE_A OUTPUT_RATE_A REASONING_BOUND_A --model MODEL_B INPUT_RATE_B OUTPUT_RATE_B REASONING_BOUND_B --region eu-south1 --free-credit-microdollars VERIFIED_BALANCE --ledger private-pilot.sqlite --confirmed-zero-paid-overage`.
5. Save only sanitized aggregate result/usage and quality observations once genuine. Preserve the ledger and check account balance afterwards. Do not reset the ledger to bypass limits. Ledger is a secondary local cap, not an assurance of provider billing.

Official API: https://docs.tokenfactory.nebius.com/api-reference/introduction
Billing: https://docs.tokenfactory.nebius.com/other-capabilities/billing
