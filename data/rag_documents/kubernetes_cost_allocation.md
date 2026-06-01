# Kubernetes Cost Allocation Guide

## Principles
Allocate cluster costs by namespace labels mapping to teams and cost centers.

## Required Labels
- `team`
- `cost_center`
- `app`

## Tools
Use Kubecost or cloud-native cost allocation tags integrated with AWS CUR data.

## Reporting
Monthly showback reports attribute shared cluster overhead proportionally by CPU and memory request ratios.
