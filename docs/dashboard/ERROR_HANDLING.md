# Error handling

Handled HTTP and validation errors use a sanitized envelope:

```json
{"error":"invalid_request","message":"Request fields are invalid.","request_id":"api_example"}
```

Never echo document text, credentials, bearer values, capabilities, or request
bodies into the UI. Use `X-Request-ID` to correlate a support/debug request.

| Status | UI behavior |
|---|---|
| 401 | Show local authorisation state; never retry with a stored credential. |
| 404 | Show an empty/deleted state; do not fabricate a record. |
| 422 | Highlight bounded input fields without rendering the rejected body. |
| 500/connection error | Show a local-service-unavailable state and diagnostics. |
| Unsupported/unverified | Keep the limitation visible; do not draw a green card. |
