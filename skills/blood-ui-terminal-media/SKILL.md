---
name: blood-ui-terminal-media
description: Expert guide for building graphical desktop, iOS, Android, and WebAssembly browser UIs (`pkg/ui`, `ui.app`, `ui.kit`, `ui.desktop`, `ui.web`, `ui.android`, `ui.ios`), cell-based terminal apps (`pkg/tui`, `pkg/terminal`, `pkg/vt`, `pkg/pty`), and graphics/audio/media pipelines (`gpu`, `shader`, `materials`, `motion`, `noise`, `color`, `image`, `svg`, `audio`, `flac`, `ffv1`, `timeline`) in Blood (v0.0.28). Use whenever building native windows, web UIs, TUIs, shaders, animations, or media tools in Blood.
---

# Blood Native UI, Terminal UI & Media (v0.0.28)

Blood ships a retained-frame GPU UI engine (`pkg/ui` over Metal / Vulkan / Direct3D 12 / DirectWrite / UIKit / Android NDK / WebAssembly), a zero-C cell-based terminal UI (`pkg/tui` over `pkg/terminal`), shared design tokens (`pkg/ui/tokens`), and media/shader libraries.

## Progressive Disclosure

- Read [references/desktop-mobile-web-ui.md](references/desktop-mobile-web-ui.md) for `ui.app.run` / multi-window `Runner`, scoped `View<Msg>` builders, `ui.Box` vs `ui.Style`, `on_click`/`on_input`, `FakeShell` headless tests, `ui.web`, `ui.android`, `ui.ios`, and the **v0.0.28 `ui.Input.Wheel` delta**.
- Read [references/tui-terminal-media.md](references/tui-terminal-media.md) for `pkg/tui`, `pkg/terminal` (and terminal-hazard sanitization!), `pkg/vt`, `pkg/pty`, `ui.terminal`, and graphics/audio/shader packages.

## Core Rules & Traps

1. **Always use scoped builders:** never mutate `Window.core.fb` or `sh.a11y_*` directly — declared frames preserve hit targets and accessibility (`A11yNode`) trees.
2. **Mind `ui.Box` vs `tui.Box` defaults:** `ui.Box` defaults to `w: .Fill, h: .Hug`; `tui.Box` defaults to `width: .Hug, height: .Hug, align: .Stretch`!
3. **Never cache `ui.StyleId` across frames:** `StyleId` is 4-byte frame-scoped; `ui.Style` is reusable across frames. Hoist `let st = v.style(...)` outside loops.
4. **Sanitize untrusted terminal text:** always render external strings with `v.text_untrusted` in `pkg/tui` (or `terminal.sanitize` / check `terminal.has_term_hazard`) to block terminal escape-injection attacks!
5. **Color & units precision:** `ui.Color` stores **linear RGBA** — blend in encoded sRGB using `Color.over_srgb` / `mix_srgb`. `TextRun.size_milli` and `IconRun.size_milli` encode **1/64 pt** (changed from 1/16 pt in v0.0.26!) — decode with `.size_pt()`, never `/ 16.0`!
6. **Manifest FFI callback requirement:** desktop `ui` requires:
   `Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }`
   `Dep { name: "ui.app", source: .Blood, allow_ffi: true }`.
7. **Stage headless first:** test frames via `ui.FakeShell {}`, `ui.Window.headless(.Dark)`, and `ui.OutlineText {}` (warm twice + `invalidate()` before checking `@budget(max_heap_allocs: 0)` / `heap_allocs()` delta!).
8. **v0.0.28 migration note:** `ui.Input.Wheel` added defaulted `notch: bool = false` and `page: bool = false`; `ui.engine.Ephemera` added `wheel_kind`; `ui.engine.ScrollAt` added `wheel`, `wheel_last_ns`, `wheel_most`. Update exhaustive patterns without `..`!
