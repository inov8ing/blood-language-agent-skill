---
name: blood-packages-ecosystem
description: Expert guide for Blood (v0.0.28) manifests (`package.blood`, `workspace.blood`, `package.lock`, `blood-lint.json`), capability least-privilege (`caps`, `test_caps`, `grants`, `allow_ffi`, `allow_callbacks`), `blood pkg` CLI, the full 93-package & 24-app catalog, security audits (HashDoS, unaudited crypto/TLS, `.blood/` cache trust), Windows/WSL setup, and pre-alpha upgrades (`blood update`, `blood toolchain`, `blood rewrite --to`, `v0.0.28` migrations). Use whenever scaffolding, configuring, auditing, discovering packages, or upgrading a Blood project.
---

# Blood Packages, Security Policy, Ecosystem & Upgrades (v0.0.28)

Blood has **no central registry** and **no `blood.toml`** — projects are declared in Blood data (`package.blood` / `workspace.blood`) and pinned by Git tags/SHAs in `package.lock`.

## Progressive Disclosure

- Read [references/catalog.md](references/catalog.md) for the complete verified `v0.0.28` **93-package catalog** (with `Authority` & `early`/`workspace-only` flags) and **24 built-in `apps/`** tools.
- Read [references/security-and-caps.md](references/security-and-caps.md) for least-privilege `caps`/`grants`/`allow_ffi`/`allow_callbacks`, HashDoS, `.blood/` cache hygiene, unaudited crypto/TLS list, and `BLOOD_CALLS`.
- Read [references/upgrading-and-windows.md](references/upgrading-and-windows.md) for `blood update`, `blood toolchain`, `blood rewrite --to`, `blood lint --fix`, `v0.0.28` breaking changes, and Windows `x86-64` (experimental) + WSL2 setup.

## Manifest Essentials (`package.blood` & `workspace.blood`)

```blood
Package {
    name: "app"
    entry: "app.main"
    caps: [.Fs, .Net, .Clock, .Random, .Process, .Scheduler, .Stdio]
    deps: [
        Dep { name: "regex", source: .Blood }
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
    test_deps: [Dep { name: "verify", source: .Blood }]
    grants: [
        Grant { via: ["http", "schedule"], source: .Blood, caps: [.Clock] }
        Grant { via: ["http", "tls"], source: .Blood, caps: [.Fs] }
        Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
    ]
}
```

- **Workspace rule:** put `grants:` in `workspace.blood` (not member `package.blood`). **Set `caps:` on EVERY workspace member** — omitting `caps:` in a local member allows ALL capabilities even if `Dep.caps` is `[]`!
- **Discovery first:** `blood pkg search <kw>` (offline catalog; `blood pkg info` inspects `package.lock`/workspace only!). Preview with `blood pkg add <name> --dry-run`.
- **Single-file scripts:** `blood run script.blood -- args` runs in an isolated `std`-only workspace. Inside a package root without `src:`, add `namespace`, list in `unloaded`, or put in its own `package.blood` to avoid `duplicate_definition` on `main`.
- **Retired CLI verbs (do not use):** `edit`, `status`, `forge`, `key`, `daemon`.
- **Manifest Windows PE metadata:** optional `windows: Windows { icon, product, description, company, copyright }` needs no `ffi` or `rc.exe`.
- **Package cache:** `~/.cache/blood/v1/pkgs` (`%LOCALAPPDATA%\blood\cache\v1\pkgs` on Windows); never commit `.blood/` to Git and never trust a `.blood/` folder from an untrusted repo!
