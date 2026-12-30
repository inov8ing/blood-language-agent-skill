# Desktop, Mobile & WebAssembly UI (`pkg/ui`, `ui.app`, `ui.web`, `ui.android`)

## Platform Prerequisites

- **macOS:** Xcode Command Line Tools 16.3+ (Metal + UIKit for iOS).
- **Linux:** Clang 19+, Vulkan driver, `wgpu-native` v29 in `/usr/local`, dev packages for Wayland, XCB, xkbcommon, FreeType, HarfBuzz, Fontconfig.
- **Windows:** experimental in `0.x` (Direct3D 12 + DirectWrite). For web previews, WSL2 Linux works cleanly.
- **Browser (`ui.web`):** `caps: []`, pure Blood WASM surface + JS modules (`js/host.js`, `js/window.js`, `js/render.js`, `js/editor.js`, `js/trap.js`).

## Target Entry Points

| Target | Entry |
|---|---|
| Desktop (1 window) | `ui.app.run(title, w, h, move state, draw, on) -> u8` (`0` clean, `2` open failed) |
| Desktop (multi-window) | `ui.app.Runner.open<WinId, Msg>()`, `defer r.close()`, `r.next(mut state, shell, draw, update) -> bool` (`ui.app.Shell`: `window`, `window_with`, `on_close`, `on_change`, `on_quit`, `every`, `at`, `fd`, `frame`) |
| iOS / Web | `ui.App<Msg>` via `ui.ios.Surface<Msg>` / `ui.web.Surface<Msg>` + `ui.dispatch(mut w, mut app, msg)` |
| UI kit & OS helpers | `ui.kit` (`switch`, `segments`, `field`, `rolling_number`, `button`, `divider_h`); `ui.desktop.Host` (`.Live`/`.Memory`) |

## Minimal Desktop App (v0.0.28)

```blood
namespace app

@derive(Copy, Eq) pub enum Msg { Flip }
@derive(Copy) pub struct Prefs { checked: bool = false }

priv fn draw(s: Prefs, mut v: ui.View<Msg>) {
    v.col("s", ui.Box { gap: 8.0 }) { mut v =>
        ui.kit.switch(mut v, "s", "On", s.checked, Msg.Flip, .Dark)
    }
}

priv fn on(mut s: Prefs, move msg: Msg, mut _cmds: ui.Cmds<Msg>) {
    match move msg {
        Msg.Flip => s.checked = !s.checked
    }
}

pub fn main() -> u8 {
    provide { ui.WindowHost } {
        ui.app.run("Prefs", 320.0, 200.0, Prefs {}, draw, on)
    }
}
```

Use an inline closure for `draw` / `on` when calling a `needs` function (callback types cannot declare `needs`). Call `w.invalidate()` when updating state outside `on`.

## Layout, Styles & Input

- Scoped `defer`-backed containers: `v.col`, `row`, `stack`, `scroll`, `row_ix`/`col_ix`, `vstack`/`hstack`/`zstack`, `grid`, `list`, memoized `col_rev`/`row_rev` (avoid wrapping `v.canvas` or live text fields).
- Leaves: `text`, `button`, `label`, `toggle`, `field`/`text_field`, `editor`, `image`, `canvas`, `rect`.
- `Box.pad` defaults to `Insets.unset()` (inherits `Style.pad`); use `Insets.zero()` to clear default padding!
- `pressed_bg` wins on press or keyboard focus-visible (fallback `hover_bg`). Setting `bg: .Some(c)` disables auto-tinting (no `hover_color`/`hover_border`).
- `v.on_click(move msg)` / `v.on_right_click(move msg)`; `v.on_input { move e => ... }` (always end `match e.kind` with `_ => .Pass` for future variants!). Use `v.on_input_masked(mask, ...)` to skip probe draws for unused event kinds.
- Key precedence: `on_key` > non-`Hotkey` `on_input` > focused single-line field > `key` > built-in keys.
- Motion: `v.spring(name, target, token)`, `v.spring_size()`, `Style.transition`/`animate`/`fade_enter`/`exit`, `w.prefer(.Full|.Reduced|.Instant)`. Retarget mid-flight springs from current `(x, v)`.

## v0.0.28 Breaking/Defaulted Changes

- `ui.Input.Wheel` adds `notch: bool = false`, `page: bool = false`.
- `ui.engine.Ephemera` adds `pub wheel_kind: motion.WheelDeltaKind = .Idle`.
- `ui.engine.ScrollAt` adds `pub wheel: Option<motion.WheelEase> = .None`, `wheel_last_ns: u64 = 0u64`, `wheel_most: f32 = 0.0`.
- `TextRun.size_milli` / `IconRun.size_milli` = 1/64 pt (use `.size_pt()`); `EV_MOVE`/`EV_DOWN`/`EV_UP`/`EV_RESIZE`/`EV_SCROLL` remain 1/16 pt.

## Testing Headlessly

- `ui.FakeShell {}`, `ui.Window.headless(.Dark)`, `ui.OutlineText {}`, `ui.Tape`, `audit_frame_panes`.
- `ui.web`: verify JS wire contract with `node pkg/ui/web/js/window_render_test.js` (or `bun`) and `abi_check.js`.
- Note: `ui.app.Runner`'s older `Windows`/`Wakes`/`WakeId`/`Runner.new_wake`/`woke`/`close_requested` helpers were removed — use `ui.app.Shell`.
