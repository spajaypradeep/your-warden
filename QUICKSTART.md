# Five-minute quickstart

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
warden doctor
warden init
warden integrations list
warden assess --provider codex --config .\examples\providers\codex-config.toml
warden verify --profile software-agency --format html --output .\your-warden\reports\agency.html
warden demo agency --output-dir .\examples\northstar-phase6
```

You select every configuration file. Your Warden reads it without executing it, never searches your computer for it, and writes evidence only under the selected project. Configuration assessment records declarations; runtime effects remain unverified unless an explicit behavioural test exists.
## Phase 7.5 quick start

```powershell
.\venv\Scripts\warden.exe init --directory . --non-interactive --profile software-agency
.\venv\Scripts\warden.exe verify --profile software-agency --format html --output .\work\agency.html
.\venv\Scripts\warden.exe isolation verify --output .\work\isolation.json
.\venv\Scripts\warden.exe audit summary
.\venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8001
```

All commands use synthetic/local state. `warden demo full` intentionally returns
exit code 1 because the demonstration includes a labelled synthetic failure.
