# Burn-rate rules for Prometheus

Example: `checkout`, 99.9% availability over 30 days, so the budget is `0.001`. Replace the selector, the service label, and the budget.

The first two rules record request and error rates. Every window is then built from those two, which keeps the 30-day query cheap and weights each window by traffic. Averaging ratios instead would let a quiet hour count as much as a busy one.

## Rules

```yaml
# slo-rules.yml
groups:
  - name: slo_checkout
    interval: 1m
    rules:
      - record: slo:requests:rate5m
        labels: { service: checkout }
        expr: sum(rate(http_requests_total{job="checkout"}[5m]))
      - record: slo:errors:rate5m
        labels: { service: checkout }
        # vector(0): with no 5xx series yet, the ratio is 0, not missing.
        expr: sum(rate(http_requests_total{job="checkout",code=~"5.."}[5m])) or vector(0)

      - record: slo:error_ratio:5m
        expr: slo:errors:rate5m / slo:requests:rate5m
      - record: slo:error_ratio:30m
        expr: sum_over_time(slo:errors:rate5m[30m]) / sum_over_time(slo:requests:rate5m[30m])
      - record: slo:error_ratio:1h
        expr: sum_over_time(slo:errors:rate5m[1h]) / sum_over_time(slo:requests:rate5m[1h])
      - record: slo:error_ratio:6h
        expr: sum_over_time(slo:errors:rate5m[6h]) / sum_over_time(slo:requests:rate5m[6h])
      - record: slo:error_ratio:3d
        expr: sum_over_time(slo:errors:rate5m[3d]) / sum_over_time(slo:requests:rate5m[3d])
      - record: slo:error_ratio:30d
        expr: sum_over_time(slo:errors:rate5m[30d]) / sum_over_time(slo:requests:rate5m[30d])
      - record: slo:error_budget_left:ratio
        expr: 1 - (slo:error_ratio:30d{service="checkout"} / 0.001)

      - alert: CheckoutBudgetBurnFast
        expr: |
          slo:error_ratio:1h{service="checkout"} > (14.4 * 0.001)
          and
          slo:error_ratio:5m{service="checkout"} > (14.4 * 0.001)
        labels: { severity: page }
        annotations:
          summary: "checkout is spending its 30-day error budget 14x too fast"
          runbook_url: "https://REPLACE/runbooks/checkout-errors"
      - alert: CheckoutBudgetBurnMedium
        expr: |
          slo:error_ratio:6h{service="checkout"} > (6 * 0.001)
          and
          slo:error_ratio:30m{service="checkout"} > (6 * 0.001)
        labels: { severity: page }
        annotations:
          summary: "checkout is spending its 30-day error budget 6x too fast"
          runbook_url: "https://REPLACE/runbooks/checkout-errors"
      - alert: CheckoutBudgetBurnSlow
        expr: |
          slo:error_ratio:3d{service="checkout"} > (1 * 0.001)
          and
          slo:error_ratio:6h{service="checkout"} > (1 * 0.001)
        labels: { severity: ticket }
        annotations:
          summary: "checkout will miss its SLO at the current rate"
      - alert: CheckoutTelemetryMissing
        expr: absent(slo:requests:rate5m{service="checkout"})
        for: 10m
        labels: { severity: page }
        annotations:
          summary: "no checkout request metrics, so burn alerts cannot fire"
          runbook_url: "https://REPLACE/runbooks/checkout-telemetry"
```

The windows fill as history accumulates. Until 30 days exist, `error_budget_left` covers only the data recorded so far.

For a latency SLI, count slow requests as errors: total rate minus the rate of the histogram bucket at the threshold. The threshold must be an existing bucket boundary.

## Test

```yaml
# slo-rules.test.yml
rule_files: [slo-rules.yml]
evaluation_interval: 1m
tests:
  # 60 of 960 per minute is 1/16. Exact in binary, so the equality check is stable.
  - name: 6.25% errors pages
    interval: 1m
    input_series:
      - series: 'http_requests_total{job="checkout",code="200"}'
        values: "0+900x120"
      - series: 'http_requests_total{job="checkout",code="500"}'
        values: "0+60x120"
    promql_expr_test:
      - expr: slo:error_ratio:1h
        eval_time: 2h
        exp_samples:
          - labels: 'slo:error_ratio:1h{service="checkout"}'
            value: 0.0625
    alert_rule_test:
      - eval_time: 2h
        alertname: CheckoutBudgetBurnFast
        exp_alerts:
          - exp_labels: { severity: page, service: checkout }
            exp_annotations:
              summary: "checkout is spending its 30-day error budget 14x too fast"
              runbook_url: "https://REPLACE/runbooks/checkout-errors"
  - name: healthy traffic with no 5xx series stays quiet
    interval: 1m
    input_series:
      - series: 'http_requests_total{job="checkout",code="200"}'
        values: "0+1000x120"
    promql_expr_test:
      - expr: slo:error_ratio:1h
        eval_time: 2h
        exp_samples:
          - labels: 'slo:error_ratio:1h{service="checkout"}'
            value: 0
    alert_rule_test:
      - { eval_time: 2h, alertname: CheckoutBudgetBurnFast, exp_alerts: [] }
      - { eval_time: 2h, alertname: CheckoutTelemetryMissing, exp_alerts: [] }
  - name: lost telemetry pages
    interval: 1m
    input_series:
      - series: 'up{job="other"}'
        values: "1x60"
    alert_rule_test:
      - eval_time: 30m
        alertname: CheckoutTelemetryMissing
        exp_alerts:
          - exp_labels: { severity: page, service: checkout }
            exp_annotations:
              summary: "no checkout request metrics, so burn alerts cannot fire"
              runbook_url: "https://REPLACE/runbooks/checkout-telemetry"
```

```bash
promtool check rules slo-rules.yml
promtool test rules slo-rules.test.yml
```
