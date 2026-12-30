# Errors, `defer`/`errdefer` & Runtime Contracts

## Failures (`fails`, `?`, `??`, `try`/`catch`)

```blood
@derive(Copy, Show)
pub struct TooBig { pub n: u64 }

pub fn checked(n: u64) -> u64 fails { TooBig } {
    if n > 100 { fail TooBig { n } } else { n }
}

pub fn safe_double(x: u64) -> u64 {
    let a = try { checked(x)? } catch { TooBig { .. } => 100 }
    a + (checked(x) ?? 100)
}
```

- Declare error types in `fails { ... }` (must satisfy `Discard`, else `invalid_error_type`). Tests infer `fails` automatically.
- Variant shorthand: `fail .NotFound`, `fail .Bad { code: 42 }`, `fail .Bad(42)` infer the enum from the unique `fails` row.
- `?` propagates: on `Result<T, E>` returns `.Err(e)` if enclosing fn returns `Result<_, E>`, else raises `e` (if `E` is an error type, not `str`). On `Option<T>` returns `.None` in an `Option`-returning fn.
- `try f()` / `try { ... }` (without `catch`) converts a single error type into `Result<T, E>`.
- `??` defaults failures or `.None` (right-associative: `a ?? b ?? c` = `a ?? (b ?? c)`).
- Postfix `expr catch { ... }` (same line) wraps the whole operand — so `f(g()?) catch { ... }` catches `g()?` too! Bind args into locals first if you only want to catch `f`.
- Exhaustiveness: cover every error type or end with `_ => ?` / `_ => v`. `|` combines patterns (with matching bindings). Trailing `e => ...` prints `"$e"` only when one error type remains (if multiple, `e` can only be re-raised via `fail e`, so match each type explicitly: `std.sys.IoError { path, kind } => ...`).
- `main` should always catch and print actionable errors to `Stdio.eprintln` and return `u8` exit status (uncaught failures only print `blood failure: <Type>` and exit `1`).

## `Option` vs `fails` vs `Result`

- **Normal absence** (lookup miss, EOF): return `Option<T>`.
- **Recoverable error path**: declare `fails { ErrorType }` (keeps happy path clean, composable with `?`).
- **`Result<T, E>`**: reserve for stored outcomes or returning unconsumed `move` input on failure (e.g., `Shared.try_unwrap_mutex(move s) -> Result<T, Shared<Mutex<T>>>`, `Channel.try_send`).

## `defer` and `errdefer`

```blood
pub fn write_line(path: str, line: str) needs { std.sys.Fs } fails { std.sys.IoError } {
    let fd: std.os.Fd = std.sys.Fs.open(path, std.sys.OpenHow.Truncate)?
    defer std.sys.Fs.close_quiet(move fd)
    std.sys.Fs.write_all(fd, line)?
}
```

- `defer` executes in **reverse order** on fallthrough, `return`, `?`, `fail`, `break`, `continue`.
- **Traps skip `defer`!** (Native binary exits `101` immediately.)
- `errdefer` runs only when exiting by failure, and **cannot fail**.
- `defer close(move fd)?` propagates cleanup failure on normal exit; on unwinding, the **original** failure wins. Handle cleanup errors locally before returning a linear value, or ownership transfer is cancelled (`linear_not_consumed`).
- Jumping out of a `defer` action (including `?` on `Option`/`Result`) fails `jump_out_of_defer`.
- Beware `for x in vec` inside `defer` when the enclosing scope mutates `vec` (`aliased_loop_source`): use index loops or `while (try vec.pop()).ok() is .Some(x)`.

## Contracts (`requires`, `ensures`, `where`)

- `type Percent = u64 where self <= 100`: integer refinement proved by literal or path guard (`if n <= 100`); otherwise `Percent(n)` traps and `Percent.check(n)` returns `Option<Percent>`.
- Free-function contracts: `requires n > 0`, `ensures { r => r >= n }` (pure, total `bool` clauses; unsupported on trait/impl/service/layer/intrinsic ops).
- **Honest limit:** `requires`/`ensures`/`where` are **runtime checks**, NOT static mathematical proofs. `requires_violation` blames the caller + call site; `ensures_violation` blames the callee (skipped on `fail`). They also feed the bounds prover & LLVM optimizer to remove redundant checks.
- Totality (`totality_violation`): contract helpers must be pure, bounded, non-recursive, no closures, no failing/mutating calls, only `for x in xs` / `for i in a..b` loops. Trivial static violations fail `contract_violation_static`.
