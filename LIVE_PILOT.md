# Zero-spend live pilot gate
The Token Factory HTTP request is implemented in token_factory.py; mocked tests verify request shape only. No live inference was performed.

1. Apply for the official free Builder Program at https://dev.nebius.com/builders.
2. Verify actual approved credits, model availability, current token rates and whether paid overages are prevented at the provider. If the provider cannot enforce zero paid overage, do not run.
3. Create a limited API key in your own account, configure it privately in the execution environment, never commit it or paste it in chat.
4. Compute a conservative per-request worst-case reservation using official pricing and context/output limits, including reasoning tokens if applicable.
5. Use a small synthetic pilot; ledger cap must be substantially below verified free credits. Do not retry ambiguous responses.
6. Preserve real response usage and evaluate the fixed cases with the existing scoring CLI. Clearly distinguish synthetic fixtures, mocked requests and actual provider inference.
