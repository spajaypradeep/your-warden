# Your Warden design system

The dashboard uses a local, monochromatic token system: dark `#09090B` is the
default application background, with restrained neutral surfaces and borders.
The light theme is token-switched rather than a separate component library.

- Status colour is always paired with text and an icon.
- Spacing follows 4, 8, 12, 16, 20, 24, 32, 40, and 48px increments.
- Panels use 8–10px radii, one-pixel borders, and no decorative gradients.
- System and monospace font fallbacks avoid remote font loading.
- Mobile uses off-canvas navigation and stacked grids; dense tables retain an
  intentional horizontal-scroll container.
- `prefers-reduced-motion` disables animation durations.

The shield/W symbol is an original inline SVG in `frontend/src/App.tsx`; it is
usable as a compact sidebar mark and has no external asset dependency.
