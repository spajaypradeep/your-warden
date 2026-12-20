# Real filesystem adapter

`warden_v2.adapters.RealFilesystemAdapter` is the Phase 3 read-only adapter. It receives only canonical arguments that have already passed identity, validation, and policy evaluation.

## Controls

1. Each workspace has an explicit root, permitted extensions, and maximum byte limit in `FilesystemWorkspace`.
2. The client supplies a workspace label plus relative path. `validation.py` resolves it and rejects a result outside the trusted identity's workspace root.
3. The adapter re-checks containment, lstat-checks the root and all path components, rejects symbolic links and detected `FILE_ATTRIBUTE_REPARSE_POINT` values, verifies permitted extension, opens read-only, then verifies the opened object is a regular file with `fstat`.
4. It reads at most `max_bytes + 1`, rejects over-limit files, accepts UTF-8 only, and returns no write operation.

```mermaid
flowchart LR
  R[relative path] --> C[canonical containment]
  C --> L[lstat each component]
  L --> O[read-only OS open]
  O --> F[fstat regular file and size]
  F --> T[bounded UTF-8 read]
  T --> G[Gateway result]
```

## Race and operating-system limits

On platforms with `O_NOFOLLOW`, the adapter requests it and validates the opened descriptor with `fstat`. Python on Windows does not provide a portable `openat` or directory-handle API equivalent to a fully race-resistant POSIX traversal. A privileged local process can race path changes or alter the workspace. Your Warden therefore does not claim complete TOCTOU resistance on Windows. Stronger enforcement requires OS ACLs, a dedicated account/container/VM, and a handle-based filesystem API.

The demonstration workspace is created only under the supplied temporary/local state directory and contains only synthetic documents. It never searches Desktop, Downloads, Documents, drive roots, or credentials.
