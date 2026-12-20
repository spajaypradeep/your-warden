# Packaging

The project has a small PEP 517 wheel backend. The wheel includes Python
modules, profiles, policies, and synthetic provider fixtures.

- Sources: `pyproject.toml`, `warden_build.py`, `requirements.py`.
- Run: `pip wheel . --no-deps --wheel-dir dist`.
- Common mistake: test a console command from the source directory only.
- Debug: install a wheel into a disposable venv and run outside the checkout.
- Exercise: inspect a wheel zip and locate a profile YAML file.
- Interview: Why must metadata version and wheel filename agree?
