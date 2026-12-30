---
name: blood-effects-testing
description: Expert guide for Blood typed effects and capabilities (`needs`/`provide`, `service`/`layer`, forwarding & stateful layers), error handling (`fails`, `?`, `??`, `try`/`catch`, `defer`/`errdefer`), runtime contracts (`requires`/`ensures`/`where`), built-in test doubles (`MemFs`, `Clock.Test`, `Env.Test`, `Stdio.Capture`, `TempDir`), `std.Tape` property tests with shrinking, and `pkg/verify` finite model checking, liveness, refinement, linearizability, and mutation gates. Use whenever designing testable architectures, error boundaries, contracts, or formal/property test suites in Blood.
---

# Blood Effects, Error Handling & Verification (v0.0.28)

Blood replaces ad-hoc mocking frameworks and hidden globals with **compile-time-resolved typed services (`needs`/`provide`)**, structured failure rows (`fails`), deterministic in-memory test layers, `std.Tape` shrinking property tests, and the pure `pkg/verify` verification suite.

## Progressive Disclosure

- Read [references/services-and-layers.md](references/services-and-layers.md) for `service`/`layer` design, default layers, composite layers, wrapping middleware, forwarding `..`, stateful layers, and capability roots (`main`, tests).
- Read [references/errors-defer-contracts.md](references/errors-defer-contracts.md) for `fails`, `?`, `??`, `try`/`catch`, `defer`/`errdefer`, `requires`/`ensures`/`where` totality rules, and honest contract boundaries.
- Read [references/verify-and-model-checking.md](references/verify-and-model-checking.md) for `blood test` flags (`--engine vm`, `--fuzz`, `--replay`, `--trace`), test doubles, `std.Tape`, `pkg/verify` (`Model`, `explore`, `liveness`, `conform`, `refine`, `linearizable`, `ReachTracker`, `breaks`), and mutation testing.

## Core Design Principles

1. **Narrowest `needs` possible:** declare only the specific `std.sys.*` or domain service a function calls (`needs { std.sys.Fs }`, never `Host` in libraries, never `std.os.Libc` when `std.sys.Stdio` suffices). Libraries declare `needs`; roots (`main`, `test`) call `provide`.
2. **Swap real I/O in tests, zero mocking frameworks:** use `provide { std.sys.MemFs }`, `std.sys.Clock.{Test,Fixed}`, `std.sys.Env.Test`, `std.sys.Stdio.{Capture,Null,BrokenPipe,Full}`, `std.sys.Process.Test`, `std.sim.{NetEnv,SimClock}`, `http.Client.Stub`, `http.Call.Loopback`, `sql.sqlite.Memory`, or `sql.Recorder`.
3. **Explicit failures, never swallow:** return `Option` for normal absence, declare `fails { E }` for recoverable errors (`E` must satisfy `Discard`), reserve `Result` for stored outcomes or unconsumed `move` inputs. `SilentCatch` / `EmptyCatchSwallow` warn on catch-alls dropping errors — re-propagate with `_ => ?`.
4. **Understand contract limits:** `requires`/`ensures`/`where` are **runtime checks** (not formal proofs!). `requires_violation` blames the caller; `ensures_violation` blames the callee (skipped on `fail`). Pure helpers inside contracts must pass totality checking (`totality_violation`).
5. **No vacuous verification:** use `verify.ReachTracker` (`.expect(.Sometimes/.Always/.Reachable)`) to catch dead branches, never treat `Bounded` or `Sampled` as `Proved`, and gate critical invariants with fail-first `verify.breaks(...)` mutation tests. Remember `blood test` exits **`2`** on 0 matched tests!
6. **Clean `defer` discipline:** `defer` runs on normal exit, `return`, `?`, `fail`, `break`, `continue` — **never on runtime traps** (native exit `101`). Never jump out of `defer` (`jump_out_of_defer`); `errdefer` cannot fail.

## Verification Loop

- Inner loop: `blood test -k 'name' path/to/file_tests.blood` (note: `--fuzz`, `--trace`, fibers, extra-param tapes, and taped `--replay` require `--engine vm`).
- Pre-flight check: `python ../blood-lang/scripts/validate_blood.py <files>`.
- Note `assertless_test` flags tests without `assert`/`fail`/`?` or helper calls prefixed `assert_`/`expect_`/`check_`/`verify_` (not `checked_add`/`checksum`).
