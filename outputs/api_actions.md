# Executed Ad Manager API actions

The following calls were executed against the assignment's live mock API. Timestamps are UTC; headers omit no credentials because the mock requires none.

## 1. PATCH https://nb-ad-manager.free.beeceptor.com/api/v1/campaigns/ad_102

Executed: `2026-07-22T21:49:15Z`

Request body:

```json
{
  "action": "SCALE_UP",
  "reason": "Scale: 35-day LTV/eCAC 1.240x, D7 retention 31.7%, ARPDAU $0.221; increase 20% with monitoring guardrails.",
  "adjustment_percentage": 20
}
```

Response (HTTP 200):

```json
{
  "code": 200,
  "status": "success",
  "message": "Action executed successfully",
  "data": {
    "ad_id": "ad_102",
    "executed_action": "SCALE_UP",
    "reason": "Scale: 35-day LTV/eCAC 1.240x, D7 retention 31.7%, ARPDAU $0.221; increase 20% with monitoring guardrails.",
    "timestamp": "2026-07-22T21:49:15Z"
  }
}
```

## 2. PATCH https://nb-ad-manager.free.beeceptor.com/api/v1/campaigns/ad_103

Executed: `2026-07-22T21:49:15Z`

Request body:

```json
{
  "action": "PAUSE",
  "reason": "Pause: 35-day LTV/eCAC 0.074x, D7 retention 9.0%, ARPDAU $0.051; redeploy spend to higher-quality inventory.",
  "adjustment_percentage": 0
}
```

Response (HTTP 200):

```json
{
  "code": 200,
  "status": "success",
  "message": "Action executed successfully",
  "data": {
    "ad_id": "ad_103",
    "executed_action": "PAUSE",
    "reason": "Pause: 35-day LTV/eCAC 0.074x, D7 retention 9.0%, ARPDAU $0.051; redeploy spend to higher-quality inventory.",
    "timestamp": "2026-07-22T21:49:15Z"
  }
}
```
