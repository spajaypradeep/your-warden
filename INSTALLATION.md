# Installation

Target: Python 3.12+ on Windows 11. Development evidence used Python 3.13.15.
Use a project-local virtual environment, never a system-wide install.

```powershell
python -m venv .venv
.\venv\Scripts\python.exe -m pip install .
.\venv\Scripts\warden.exe --version
.\venv\Scripts\warden.exe doctor
.\venv\Scripts\warden.exe init --directory . --non-interactive
```

Phase 7.5 built `your_warden-0.7.0-py3-none-any.whl` and installed it with
`--no-deps`. The installed console and module were exercised outside the source
checkout using already available dependencies. The package includes profiles,
policies and synthetic provider fixtures.

## Offline workflow

This environment could not resolve PyPI, so clean dependency installation is
unverified. On a connected trusted machine, create a reviewed wheelhouse:

```powershell
python -m pip download --dest .\wheelhouse -r requirements.txt
.\venv\Scripts\python.exe -m pip install --no-index --find-links .\wheelhouse .\your_warden-0.7.0-py3-none-any.whl
```

Do not claim a clean install passed until that workflow succeeds on the target.
