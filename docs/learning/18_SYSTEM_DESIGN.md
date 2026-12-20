# System design

System design is choosing boundaries and documenting what they do not protect.
Your Warden's main boundary is policy before registered adapter execution.

- Sources: `ARCHITECTURE.md`, `SECURITY_BOUNDARY.md`, `compose.yaml`.
- Trust: policy, identity map, gateway, approval authority, resource service, state stores.
- Common mistake: claim all local tools are contained when direct tools still exist.
- Debug: review `LIMITATIONS.md` before changing a security claim.
- Exercise: propose a stronger deployment with separate Windows identities.
- Interview: What assumption must hold for a denied request to remain harmless?
