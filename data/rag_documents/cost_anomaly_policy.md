# Cost Anomaly Policy

## Definition
A cost anomaly is detected when month-over-month spend increases by more than 10% for a provider or top service.

## Response SLA
- P1 anomaly (>25% increase): investigate within 4 hours
- P2 anomaly (10-25%): investigate within 1 business day

## Investigation Steps
1. Compare top services by spend
2. Identify new resources or usage spikes
3. Validate against approved change requests
4. Document root cause in the FinOps ticket system

## Automation
The agentic chatbot may auto-open optimization tickets when idle or untagged resources contribute to the spike.
