# Local deployment

For a normal Windows local developer machine:

```powershell
.\start-warden.ps1
# visit http://127.0.0.1:5173
.\start-warden.ps1 -Stop
```

The launcher checks for the existing Python virtual environment and frontend
dependencies, binds the backend to `127.0.0.1`, writes only project-local state,
records the start time/PID of its own children, and refuses to stop a reused
PID. It does not require administrator privileges, change execution policy,
create a service, alter firewall rules, or publish a network endpoint.

Use `-Mode preview` only after `npm run build`; it starts Vite preview rather
than the development server. Inspect the generated `.your-warden` logs if a
process fails to start.
