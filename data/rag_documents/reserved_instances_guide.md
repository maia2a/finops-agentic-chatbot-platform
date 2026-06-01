# Reserved Instances Recommendation Guide

## When to Recommend
Recommend Reserved Instances (RIs) or Savings Plans when EC2 on-demand spend is stable for 60+ days and utilization exceeds 70%.

## Savings Estimate
Typical savings range from 30% to 45% compared to on-demand pricing for standard instances.

## Risk Factors
Do not recommend RIs for bursty workloads, short-lived batch jobs, or services planned for decommission within 6 months.

## Process
1. Analyze 90-day EC2 spend trend
2. Confirm instance family consistency
3. Create optimization ticket with estimated monthly savings
