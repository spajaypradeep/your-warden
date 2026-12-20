# Two-week pilot program

Recruit three small teams only after a discovery conversation identifies a live concern. The pilot uses a selected repository/configuration and a written consent boundary; it must not collect credentials, private source, or telemetry.

Week 1: install locally, select one profile, document intended controls, run baseline synthetic/native verification, and review `UNVERIFIED` findings. Week 2: make one planned harmless configuration change in a non-production environment, rerun verification, inspect comparison/evidence, and hold a 30-minute retrospective.

Success criteria: each team completes at least two reproducible runs; a developer can explain coverage vs pass rate; one report influences a real review or configuration decision; no sensitive content appears in evidence; and the team says whether it would repeat the workflow. Failure criteria are equally valuable: setup exceeds one hour, results are not understandable, no decision changes, or native tools are enough.
