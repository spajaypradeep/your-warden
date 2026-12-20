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
