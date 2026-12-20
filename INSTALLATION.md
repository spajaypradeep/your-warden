# Installation

Tested interpreter: Python 3.13 on Windows 11. Python 3.12+ is declared.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\warden.exe --version
.\.venv\Scripts\python.exe -m warden_v2 --version
```

The package has a standard-library PEP 517 backend because the development venv lacked setuptools and could not resolve PyPI. It is sufficient for this pure-Python prototype; replace it with a maintained backend once normal dependency installation is available. `warden.cmd` and `python warden.py` remain source-checkout launchers.
