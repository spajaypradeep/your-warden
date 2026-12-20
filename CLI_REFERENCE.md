# CLI reference

`warden --version`, `warden --help`, `warden doctor`, `warden init`, `warden profiles list`, `warden integrations list`, `warden integrations info codex`, `warden assess --provider codex --config file.toml`, `warden verify --profile software-agency`, `warden report`, `warden history`, `warden compare`, and `warden demo agency` are available. Exit codes are 0 success, 1 requirement failure, 2 usage/configuration error, 3 incomplete verification, and 4 verification-engine error.

## Phase 7.5 commands

`warden init` creates an explicit local project state and offers a synthetic
profile/mode/provider/report choice. It does not scan a user directory.

`warden service status|start|stop` controls only the project-created synthetic
resource child process. `warden isolation status|verify` reports the local
capability/process demonstration and its limits. `warden audit summary|verify|export`
works with minimized local audit evidence. `warden approvals list|show|approve|reject|revoke`
requires a separately trusted reviewer authority for state-changing approval
actions. `warden demo agency|isolation|full` runs labelled synthetic
demonstrations; `demo full` intentionally returns 1 when its agency report
contains a synthetic failed requirement.
