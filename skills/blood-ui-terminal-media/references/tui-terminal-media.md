# Terminal UI (`pkg/tui`, `terminal`, `vt`, `pty`) & Graphics / Audio / Media

## Terminal UI (`pkg/tui`)

Pure integer-cell retained UI (`caps: [.Env]`, `ffi` for TTY; zero GPU/desktop `pkg/ui` dependency). Shares `pkg/ui/tokens`!

- **Box default contrast:** `tui.Box` defaults to `width: .Hug, height: .Hug, align: .Stretch` (opposite of `ui.Box` `w: .Fill`!).
- **Builders:** `defer`-scoped trailing brace closures `v.col`/`row`/`box`/`scroll`/`overlay`/`rich { v => ... }`, plus `keyed`/`indexed`. Use `*_keyed` when focusable or hovered sibling containers appear/disappear dynamically.
- **Hover gotcha:** `v.scope_hovered()` returns `false` directly under `keyed`/`indexed` — use `v.is_hovered(v.child_id(k))` or `is_hovered_exact`.
- **Untrusted strings:** ALWAYS render external/user/network strings with `v.text_untrusted` (never raw `v.text`) to prevent ANSI escape injection! Check/clean with `terminal.has_term_hazard(s)` and `terminal.sanitize(s)`.
- **Virtual lists:** `tui.VList.new(cap)` + `visible_range(viewport_h, overscan)` mounted in `v.scroll` at `vr.offset_y - vr.first_y`.
- **Width & wrapping:** `s.str_width()`, `ui.tokens.fit(s, w, .Middle)`, `ui.tokens.wrap_break(...)`.
- **Runtime:** `tui.Runtime.new<Msg>(cols, rows, theme, caps, cfg)` + `tui.run(...)`. Low-level `pkg/terminal`: call `u.keys_from_start()` before reads, drain `u.read_event(input)` until `.None`, pass `u.present(rev)` byte count to `h.show(mut u, bytes)` every turn.
- **Headless emulation & subprocesses:** `pkg/vt` (pure terminal emulator without window), `pkg/pty` (pseudo-terminal runner, `ffi`), `pkg/ui/terminal` (embeddable terminal pane inside desktop `ui`).

## Graphics, Shaders, Motion & Media Packages

| Package | Purpose | Authority |
|---|---|---|
| `gpu` | GPU host building blocks + simulator for tests | pure |
| `shader` | WGSL fragment shaders that also execute on CPU | pure |
| `materials` | 20 OpenPBR materials & procedural surfaces | pure |
| `motion` | Closed-form springs, easing curves, sequences | pure |
| `noise` | Seeded procedural noise | pure |
| `color` | Color spaces, corrections, `.cube` LUTs | pure |
| `image` / `image.cabi` | Decode, resize, encode images (also C / WASM) | pure / `ffi` |
| `svg` | Parse SVG & render on CPU | pure |
| `audio` / `audio.sfx` | Sound synthesis, scores, ready-made effects | pure |
| `flac` (early) | FLAC audio read/write | pure |
| `ffv1` (early) | FFV1 lossless video frames | pure |
| `timeline` | Frame & shutter timing for video | pure |
| `math` / `math.tex` | 2D/3D vectors, matrices, quaternions, LaTeX layout | pure |
| `text.font` (early) | TrueType/OpenType parser | pure |
| `abi` | `@derive(abi.Metal, abi.Wgsl, abi.Hlsl)` shader struct headers | pure |
