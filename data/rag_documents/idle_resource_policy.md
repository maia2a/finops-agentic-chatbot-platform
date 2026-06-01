# Idle Resource Policy

## Definition
An EC2 instance is considered idle when average CPU utilization is below 5% for 14 consecutive days.

## Actions
1. Notify resource owner via email
2. Recommend rightsizing or termination
3. Create optimization ticket after 7 days without response

## Exceptions
Instances tagged `keep_alive=true` are excluded from automated recommendations.

## Expected Savings
Terminating idle instances typically saves 100% of instance compute cost for that resource.
