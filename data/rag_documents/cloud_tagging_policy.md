# Cloud Tagging Policy

## Purpose
All cloud resources must include mandatory tags for cost allocation, ownership, and compliance.

## Mandatory Tags
- `team`: owning team name
- `env`: production, staging, or development
- `cost_center`: finance cost center code

## Untagged Resources
Resources without mandatory tags are flagged weekly. Owners have 14 days to remediate before chargeback to the unassigned cost center.

## AWS Specific
Apply tags at launch via IAM-scoped tag policies. Use AWS Config rules for enforcement.

## Enforcement
Non-compliant resources may be subject to automated shutdown in non-production environments after escalation.
