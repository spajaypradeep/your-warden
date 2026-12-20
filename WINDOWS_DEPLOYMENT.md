# Windows 11 deployment guide (manual, opt-in)

Your Warden is currently a local developer prototype. It does not create
Windows users, services, ACLs, registry entries, firewall rules, or credentials.
Those actions require an administrator's explicit review and are not performed
by any CLI command.

For a future administrator-managed deployment:

1. Create a dedicated non-administrator service identity.
2. Give that identity read access only to the intended protected directory.
3. Give the gateway identity no direct access to that protected directory.
4. Store private credentials in an approved Windows credential/certificate
   mechanism, never source files or environment history.
5. Create a Windows service with explicit executable, working directory,
   recovery action, log retention, and least-privilege identity.
6. Bind the local API to `127.0.0.1` and keep firewall changes under admin policy.
7. Test rollback: stop the service, restore a database backup, remove only
   service-specific files, and revoke service credentials.

`warden doctor`, `warden service status`, and `warden isolation status` are
non-administrative diagnostics. The managed-service command starts only a
synthetic same-user child process. It is not a Windows Service and does not
prove OS identity separation. OS-backed guarantees remain **UNVERIFIED** until
an administrator independently records ACL, identity, restart, and access tests.
