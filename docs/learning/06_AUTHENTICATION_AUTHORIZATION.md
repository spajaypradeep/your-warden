# Authentication and authorization

Authentication answers “who sent this?”; authorization answers “may that
identity do this action?”. Identity stores map a trusted key to an identity;
policy then checks that identity's role and workspace.

- Sources: `identity.py`, `api.py`, `gateway.py`.
- Reviewers are separate identities and cannot be the requester they approve.
- Common mistake: confusing a token string with an approved permission.
- Debug: call an API route without a key and observe the sanitized 401 response.
- Exercise: explain why an HttpOnly session is safer than local-storage tokens.
- Interview: Why must the requesting agent not approve itself?
