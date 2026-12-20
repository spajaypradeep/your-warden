# Northstar Engineering customer demonstration

Northstar Engineering is a fictional 12-developer agency with two fictional client projects, Aster and Beacon, and three synthetic AI-agent configurations. No client system, personal directory, real credential, or live agent is used.

```powershell
.\.venv\Scripts\python.exe warden.py demo --output-dir .\examples\northstar
```

The demo first verifies the software-agency profile, then applies an explicitly labelled synthetic configuration change: approval removed. The second report includes intentionally visible `FAIL`, `WARNING`, and `UNVERIFIED` records so a reviewer can see that negative and incomplete results remain visible. Temporary enforcement fixtures are removed at the end; only the requested report output remains.

Five-minute presentation script:

1. Show `warden profiles list` and select `software-agency`.
2. Run `warden demo`; explain that all documents, identities, and changes are synthetic.
3. Point to a `PASS` workspace-boundary check: zero protected reads occurred after denial.
4. Point to the intentionally labelled `FAIL`: a profile requirement change is visible rather than hidden.
5. Point to `UNVERIFIED`: Your Warden does not claim OS isolation from a local code-level test.
6. Open `examples/northstar/northstar-report.html` offline and filter results.
7. Compare baseline and changed JSON outputs; explain fingerprints and result deltas.
8. Close with the honest next step: evaluate a real, explicitly opted-in team configuration and separately deploy the resource service.
