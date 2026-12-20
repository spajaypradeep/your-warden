# Demo troubleshooting

| Symptom | Safe response |
|---|---|
| `warden demo agency` exits 1 | Expected: it includes a labelled synthetic FAIL. Read the report. |
| `warden demo isolation` fails | Run `pytest -q tests/test_phase7.py` and confirm package imports. |
| Docker permission error | Start Docker Desktop or obtain normal daemon access; do not use privileged workarounds. |
| pip cannot resolve PyPI | Use the documented offline wheelhouse workflow; do not claim clean install passed. |
| audit chain invalid | Preserve the database copy and investigate before replacement. |
| provider assessment error | Supply one explicit valid JSON/TOML/YAML synthetic file. |

```powershell
.\venv\Scripts\warden.exe doctor
.\venv\Scripts\warden.exe isolation verify
.\venv\Scripts\warden.exe audit verify
.\venv\Scripts\python.exe -m pytest -q
```
