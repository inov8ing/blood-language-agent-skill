# Types, Visibility, Derives, `std.SoA` & Closures

## Files, Namespaces & Visibility

- `namespace pkg.sub` (no trailing `;`) applies until the next `namespace` or EOF. **No imports**: use qualified paths; `@prelude` items (`Vec`, `Box`, `Option`, `Result`, `Map`, `Set`, `Ordering`, `NotFound`, `Eq`, `Ord`, `Copy`, `Clone`, `Storable`, `Portable`, `Shareable`, `Discard`, `Shared`, `Mutex`, `Atomic`) resolve bare.
- Comments: `//` line, `///` doc above definition (`/* */` refused). One statement per line (`;` optional). Empty block is `{}` (`{ () }`).
- Visibility rules: write `pub` on exported items and `pub struct` fields, `priv` on hidden ones. Each package may declare `p.helper` only once (regardless of visibility). Free `priv fn` is visible to sibling files in the same package/namespace; `priv fn Type.method` is visible **only in its own file**. Inside a type, `priv` field writes/construction/patterns stay in `(same package, home namespace/type)`.
- Naming (`docs/guide/naming.md`): `UpperCamel` for types/variants/traits/services, `snake_case` for functions/fields/files, `kebab-case` for app folders/packages, `*_tests.blood` for tests. No stutter (`csv.parse`, not `csv.parse_csv`). Prefix meanings: `as_*` borrows, `to_*` copies, `into_*` consumes, `from_*` constructs/validates (never `try_from_*`). `try_*` is reserved for immediate non-blocking/non-growing calls.

## Variants (Rules P & P′) & Narrowing

- Positional (Rule P): `Shape.Pt(3, 4)` or `.Pt(3, 4)`; match `.Pt(x, _)` (no `..` in positional patterns — use `_`!).
- Single-field named (Rule P′): `.Some(x)`, `Option.Some(x)`, `.Ok(x)`, `.Err(e)`, `.Paid(ts)` (sole field takes position 0). Multi-field named keeps braces: `.Note { tag: "ok", score: 1 }`. Unit: `.None`, `.Empty`.
- Expressions forbid bare `Some(x)`/`None`/`Ok(x)`/`Err(e)` (`unbound_name`); patterns (`match`, `is`, `let ... else`) accept `.Some(v)`, `Option.Some(v)`, and bare `Some(v)`.
- `is` binds tighter than `??`: write `(a ?? .None) is .Some(_)`. Keep `is` on the left of `&&` (`if x is .Some(v) && v > 0`). `if mut ... is ...` is unsupported.
- `while step() is .Some(v) { ... }` and `let .Some(v) = x else { return }` (`let ... else` must diverge).

## Derives, Structural Markers & `std.SoA`

- Supported derives: `@derive(Copy, Eq, Ord, Hash, Show, Default, std.SoA, std.Draw, bind.Pack, cli.Command, abi.C, abi.Metal, abi.Wgsl, abi.Hlsl, sql.Row, sql.Table, sql.Patch, sql.Params, http.Api, http.Route, std.Json, verify.Statechart)`.
- **Never** write `@derive(Clone)` (`derive_attr`) or explicit `impl` for `Clone`, `Copy`, `Discard`, `Storable`, `Portable`, or `Shareable` (`unsupported_type`) — all six are structural. `@interior_mut` is restricted to `std`/compiler; app code uses `std.sync`.
- Generic `struct`/`enum` derives (e.g., `@derive(Eq, Show) pub struct Duo<T> { a: T, b: T }`) work per instantiation; inside generic code bound `T: std.Clone` or `std.Copy` when cloning.
- **No blanket impls** (`impl<T> Trait for T` fails `blanket_impl`): write `fn Trait.helper<T: Bound>(x: T)` or default trait methods (`impl<T> Trait for Vec<T>` has a concrete head and is valid). No orphan impls (`orphan_impl`), no `dyn Trait`, no associated types, no generic trait methods.
- **Operator traits:** only `Eq` (`==`, `!=`) and `Ord` (`< <= > >=`). Arithmetic/bitwise/unary ops are non-overloadable built-ins.
- **`@derive(std.SoA)`** emits `{T}.SoA` with `priv std.Vec<F>` columns sealed to `T`'s home namespace, `{T}.SoA.View` (`view_of`/`view_of_mut`), `{T}.SoA.Ref` (`get_view`), `{T}.SoA.Iter` (`iter`/`next`), `push(move v)`, `pop() -> Option<T>`, `swap_remove(i) -> T fails { NotFound }`, `set(i, move v) fails { NotFound }`, `new`/`with_capacity`/`len`/`is_empty`/`reserve`/`clear`/`truncate`, and `Default`.

## Closures & Function Pointers (v0.0.17+)

- Brace closures: `xs.filter { x => x.ok }`, `v.sort_by { a, b => b.n.cmp(a.n) }`. Legacy `|x|` still parses — avoid writing it.
- Explicit return type requires parens: `{ (a: Row, b: Row) -> Ordering => b.n.cmp(a.n) }`, `{ () -> u64 => 1 }`. (`{ (x, y) => ... }` without `-> R` is rejected!)
- Zero-arg closures: `retry() { refresh() }` or `schedule({ => refresh() })` (`{ refresh() }` is an eager block).
- Inside `if`, `while`, `for`, `match` headers, parenthesize: `if (xs.any { x => x > 0 }) { ... }` or `if xs.any({ x => x > 0 }) { ... }`. A newline before `{` does NOT attach a trailing closure.
- Closure types: `A -> B` (right-associative: `A -> B -> C` = `A -> (B -> C)`), `() -> R`, `(A, B) -> R`, `(mut T) -> R`, `(move T) -> R`, `A -> B from { x } fails E`. `fn(A) -> B` is a storable function pointer (no captures, `needs`, or `fails`).
- Unannotated params inherit `mut` from expected parameter type; explicit `: T` stays immutable unless `{ mut x: T => ... }` or `{ move x: T => ... }`.
- Second-class callback params can forward `fails E` directly (e.g., `Shared.with_mutex`, `sort_by`).
- `break`/`continue` inside a closure cannot leave an enclosing loop (`region_escape_loop_control`).

## Loops & Guards

- Stateful `loop`: `loop (i: u64 = 0, acc: u64 = 0) { if i > n { break acc }; continue(i + 1, acc + i) }`. Must have `break` or `return` (`infinite_loop_without_type`).
- `for` with value `break` requires an `else` clause (`for_break_value_without_else`).
- `match`/`catch` guards (`pat if cond => ...`) must be pure and read-only (`invalid_pattern_guard`: no assign, mut, move, `defer`, `fail`, or `needs`).
