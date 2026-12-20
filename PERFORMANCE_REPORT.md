# Phase 7.5 performance report

Measured with `benchmark_phase75.py --samples 10` on Windows 11, Python
3.13.15, temporary synthetic fixtures, and no Docker runtime. Median / p95:

| Operation | Median ms | p95 ms |
|---|---:|---:|
| Policy evaluation | 0.005 | 0.008 |
| SQLite audit record | 31.710 | 32.458 |
| Capability validation + protected read | 94.348 | 100.901 |
| Inter-process protected read | 102.283 | 117.678 |
| Verification profile execution | 1943.370 | 1943.370* |
| Offline HTML report | 5.282 | 6.014 |
| Dashboard API health | 20.841 | 21.930 |

`*` The profile measurement has three samples only; it is not a meaningful load
distribution. Peak `tracemalloc` during one verification was 85,669 bytes.
Results vary with Windows scheduling, antivirus, filesystem behavior and CPU
load. This is a prototype benchmark, not a capacity claim or Docker/OS isolation
measurement. Re-run the command before comparing a changed workload.
