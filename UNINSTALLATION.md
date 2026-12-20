# Uninstallation

```powershell
python -m pip uninstall your-warden
```

Your Warden never deletes evidence automatically. Export `.your-warden/` first, then remove that selected directory manually if desired.
# Phase 7.5 uninstall note

Stop any project-created synthetic service before removing a selected project
state directory. Preserve `.your-warden` SQLite evidence if it is needed for
review; do not delete it automatically. The prototype never creates Windows
users, services, registry entries, firewall rules, or Docker resources without
an explicit user command. If a user ran the Compose demo, use `docker compose
-f compose.yaml down --volumes` only after confirming those resources are the
synthetic Your Warden project resources.
