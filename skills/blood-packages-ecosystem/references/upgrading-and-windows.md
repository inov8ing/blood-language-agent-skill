# Upgrading (`blood rewrite`), v0.0.28 Delta & Windows / WSL Setup

## Upgrade Workflow (Always In This Order)

1. **Compiler & pin:**
   ```sh
   blood update --check            # 0 current/no rollout, 1 available, 2 error
   blood update                    # POSIX only; updates ~/.blood/toolchains/
   blood toolchain use 0.0.28      # pins toolchain: "0.0.28" (no `v`)
   ```
   Windows does not yet support `blood update` auto-install or `blood toolchain install/default` — download each release ZIP and re-run `install.ps1`.
2. **Read migration notes & refresh skill:**
   - POSIX: `~/.blood/toolchains/v<X.Y.Z>/share/{migrations,skill}/`
   - Windows: `%LOCALAPPDATA%\Programs\Blood\share\blood\{migrations,skill}\`
   - Read `UPGRADE.md`, `api-diff.txt`, and `to-*.blood`.
3. **Update lockfile before rewriting:**
   ```sh
   blood pkg update                # updates package.lock (source: .Blood follows vX.Y.Z)
   blood pkg fetch                 # fetches & verifies hashes
   ```
4. **Preview & apply `blood rewrite` (POSIX only; Windows exits `2`):**
   ```sh
   blood rewrite --list
   blood rewrite --to 0.0.28 --from 0.0.27          # preview first!
   blood rewrite --to 0.0.28 --from 0.0.27 --apply  # needs clean Git tree (or --allow-dirty)
   ```
   Idempotent passes: `namespace-semicolon`, `explicit-visibility`, `bare-match-variant`, `leading-dot`, `callable-type`, `attribute-syntax`, `drop-batches`. (`flip-visibility` is disabled!)
5. **Autofix & verify:**
   ```sh
   blood lint --fix --dry-run
   blood lint --fix
   blood test && blood check && blood lint
   ```
   Autofixable lints (4): `redundant_self_copy`, `needless_clone`, `dead_provide_arena`, `needless_get_cloned`.

## Key v0.0.28 Breaking / Behavioral Changes (`to-0.0.28.blood`)

- **Removed:** `pkg/crypto/openssl` (`crypto.openssl.Live`, `crypto.openssl.Sys`) → replace with `crypto.awslc` (`allow_ffi: true`, `crypto.awslc.Sys`, `crypto.awslc.Live`; includes Argon2d/i/id).
- **Removed:** `pkg/tls/openssl` (`tls.openssl.Live`, `tls.openssl.Sys`) → replace with `tls.awslc` (`allow_ffi: true, caps: [.Fs, .Random]`, `tls.awslc.Sys`, `tls.awslc.Live`; TLS 1.3 client/server; `RsaPssPss*` unsupported).
- **Updated:** `ui.Input.Wheel` adds defaulted `notch: bool = false`, `page: bool = false`.
- **Updated:** `ui.engine.Ephemera` adds `pub wheel_kind: motion.WheelDeltaKind = motion.WheelDeltaKind.Idle`.
- **Updated:** `ui.engine.ScrollAt` adds `pub wheel: Option<motion.WheelEase> = .None`, `wheel_last_ns: u64 = 0u64`, `wheel_most: f32 = 0.0`.

## Windows 10/11 x86-64 (Experimental in 0.x) & WSL2 Guidance

- **Native Windows prerequisites:** Clang 16+, `lld-link.exe`, MSVC C++ Build Tools (Desktop C++ workload), Windows 10/11 SDK, PowerShell 5.1 or 7 (`install.ps1` installs to `%LOCALAPPDATA%\Programs\Blood\bin`). Set `BLOOD_CPU=x86-64` on CPUs without AVX2.
- **Line endings:** if cloning `anomalyco/blood` on Windows, use `git clone -c core.autocrlf=false -c core.eol=lf -c core.symlinks=false https://github.com/anomalyco/blood.git`.
- **When to prefer WSL2 (Linux):** `blood rewrite --to`, `blood update` in-place upgrades, and Linux-tested UI/browser workflows run with full parity under WSL2 Ubuntu.
- **Cache path:** `~/.cache/blood` (POSIX) or `%LOCALAPPDATA%\blood\cache` (Windows).
