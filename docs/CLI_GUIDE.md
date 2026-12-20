# Your Warden CLI guide

The tested Windows command is `..venv\Scripts\python.exe warden.py`. `warden.cmd` wraps it for PowerShell as `.warden.cmd`. A future packaged installation may expose `warden` directly after build tooling is available.

```powershell
.\.venv\Scripts\python.exe warden.py --version
.\.venv\Scripts\python.exe warden.py init
.\.venv\Scripts\python.exe warden.py doctor
.\.venv\Scripts\python.exe warden.py profiles list
.\.venv\Scripts\python.exe warden.py verify --profile software-agency
.\.venv\Scripts\python.exe warden.py verify --profile software-agency --format json --output .\evidence.json
.\.venv\Scripts\python.exe warden.py verify --profile software-agency --format html --output .\evidence.html
.\.venv\Scripts\python.exe warden.py verify --profile software-agency --config .\examples\synthetic-agent-config.yaml
.\.venv\Scripts\python.exe warden.py compare .\old.json .\new.json
.\.venv\Scripts\python.exe warden.py report .\evidence.json --format html
.\.venv\Scripts\python.exe warden.py history
.\.venv\Scripts\python.exe warden.py integrations list
.\.venv\Scripts\python.exe warden.py demo
```

`--config` reads only the path supplied by the user and supports YAML/JSON. It never discovers configuration files or installed clients. It produces a redacted summary and fingerprint.

Exit-code precedence is: `4` verification engine error, `1` failed requirement, `3` incomplete/unverified (and warnings under `--strict`), `0` otherwise. The Northstar demo intentionally contains a synthetic `FAIL`, so it returns `1`.
