# Windows identity guide

Your Warden uses a replaceable identity boundary. `LocalCredentialStore` is a test/demo provider; it creates random tokens, retains only digests, and supports expiry/revocation. It is not Windows identity proof.

For stronger Windows deployment, an administrator should manually:

1. Create a dedicated non-administrator local or service account for the protected resource service.
2. Grant that identity read-only NTFS ACL access only to the protected workspace.
3. Grant the gateway identity access to its own private-key/state directory but not the protected workspace.
4. Use Windows Credential Manager/DPAPI, certificate store, or an approved enterprise secret solution for keys.
5. Use a named pipe with an ACL or mutually authenticated loopback transport between gateway and service.
6. Configure service recovery, event logging, key rotation, and revocation operations through approved administration.

Your Warden does not create accounts, modify ACLs/security policy, or request administrator access automatically. Those steps require manual review because incorrect ACLs can expose or lock users out of resources.

The replaceable interface is `authenticate(token, session_id)` and `authenticate_approver(token)`; production providers should return the existing `TrustedSession`/`Identity` types after OS-backed verification.
