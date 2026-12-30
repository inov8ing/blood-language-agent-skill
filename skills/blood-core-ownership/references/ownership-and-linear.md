# Ownership, Zero-RC Memory, Linear Types & Clone Elimination

Pinned to `anomalyco/blood` `v0.0.28` (`docs/guide/ownership.md`, `skills/blood/references/language.md`, `traps.md`).

## Memory Layout (64-bit)

- `buf<T>` / `Vec<T>`: 24 bytes `{ ptr, len, cap }` — single owner, zero refcount, zero CoW.
- `str`: 24 bytes — up to 23 bytes inline (SSO, zero heap allocation). Static/borrowed text (`cap == 0`) is never freed.
- `Box<T>`: 8 bytes (4B on 32-bit) — unique heap owner (`Box.new`, `.get()`, `.view()`, `.into_inner()`, `.set()`, `.take()`). `Box` breaks inline self-referential cycles (`unsupported_type` otherwise, even inside `Option`).
- `Map<K, V>`: 5 buffers + growth counter.
- Recursive enum cells: headerless, uniquely owned, deep-copied on `.clone()`.
- Atomic RC types (explicitly opt-in sharing only): `Shared<T>`, `Channel<T>`, `Sink<T>`, `std.sys.Waker`.

## Call-Site Modes

| Signature | Call Site | Meaning |
|---|---|---|
| `x: T` | `f(x)` | Read borrow (write = `cannot_mutate_immutable_borrow`, move out = `moved_read_param`) |
| `mut x: T` | `f(mut x)` | Exclusive borrow; dot call `v.push(x)` supplies `mut` automatically |
| `move x: T` | `f(move x)` | Transfers ownership; local gone until reassigned (`use_after_move`) |

Note: `total([r])` moves non-`Copy` `r` because `[r]` constructs an owned `[T; 1]` temporary before borrowing as `[T]`.

## The 14 Ownership Rules

1. Direct arg-0 `mut` evaluates first (`v.push(v.len())`); other arguments reserve against aliasing (`call_aliases`, `aliased_call_arguments`).
2. `move s` consumes `s`; moving one struct field leaves the rest valid until whole struct is used (refill first).
3. Loans end at the holder's last use (not end of lexical block — for C pointers, pin with `defer keep(v)` where `priv fn keep<T>(_v: T) {}`).
4. Live view blocks writes to its place; sibling fields remain writable (`live_view`).
5. `mut` calls conflict only with places the callee changes.
6. `rows[i].n = v` mutates in place; `let r = rows[i]` creates a view (`live_view`).
7. `mut` places may be temporarily empty between statements but must be full at every exit (`mut_place_empty`).
8. Never `move v[i]` (`move_from_index`); copy plain bits or use `Vec.replace`/`Vec.take`/`std.mem.replace`.
9. Returned views carry sources' origins (`from { a, b }` sets the ceiling); locals cannot escape (`view_escapes`).
10. Arena slices (`provide { std.mem.Arena }`) cannot escape the block (`region_escape_return`, `region_escape_assign`, `region_escape_loop_control`).
11. A `view T` struct field keeps its lender alive through moves/clones of the holder.
12. `Vec<view str>` is allowed (`std.text.split_views`); `Vec<str>` owns every element.
13. Capturing closures pass directly to `T -> R` parameters; only capture-free, `needs`-free, `fails`-free functions/closures can be stored as `fn(T) -> R` (`second_class_closure`).
14. Views cannot outlive their lender's block.

## Linear Types & `?Discard`

- `linear struct` / `linear enum`: must be consumed exactly once (`linear_not_consumed`, `linear_copy`). Construction, variant calls, and destructuring are **sealed** to `(same package, exact same namespace, same realm)`. Export `pub` constructors & consuming methods.
- Examples in `std`: `std.os.Fd`, `std.os.DirFd`, `std.ReadMap`, `std.r#test.TempDir`, `std.sync.Shared<T>`, `std.sync.Mutex<T>`, `std.sync.Channel<T>`, `std.sync.Sink<T>`, `std.tasks.Task<T, E>`, `kv.KvDb`, `sql.Tx`, `sql.Batch`, `http.OpenedResponse`, `http.HttpStream`, `http.BoundServer`.
- `fn pass<T: ?Discard>(move x: T) -> T { x }`: plain `<T>` on `fn`/`impl`/`trait` implies `Discard` (rejecting linear args). Data declarations (`struct`/`enum`) carry NO implicit `Discard` (do not write `?Discard` on them; add `<T: Discard>` if opting in). Failure types (`fails { E }`) always require `Discard`.
- Linear collections: `Vec.new_linear<T>()`, `push_linear`, `pop_linear`, `drain_with(move v) { move x => ... }`.
- `Option<linear T>`: `if expr is .Some(v)` / `while expr is .Some(v)` moves fresh temporaries; on a named local write `if move x is .Some(v)`. Nested `Option<Option<Fd>>` needs `match move x`.
- `Shared<Mutex<T>>` with linear `T`: use `Shared.release_mutex_with(move s) { move v => ... }` or `Shared.try_unwrap_mutex(move s) -> Result<T, Shared<Mutex<T>>>`.

## Loops, Indexing & Clone-Elimination Ladder

- `for x in xs` borrows; `for x in mut xs` edits elements in place (forbids aliasing `xs`: `aliased_loop_source`, including inside `defer`!); `for x in move xs` consumes a `Vec`.
- Clone ladder: (1) borrow via `view` / `get_view` / `get_view_str` / `view_of` / `view_of_mut`, (2) `std.mem.{take, replace, swap}` and `Vec.{replace, take}` (O(1) slot recycle), (3) `Vec.append_move` over `append_cloned` (skip `with_capacity` when `v` is empty so it steals O(1)), (4) `Map.push_entry` and push+`truncate(saved)` scope guards, (5) `.to_owned()` / `.to_vec()` / `.clone()` only when two owners truly exist.
- FIFO draining: `v.reverse()` + `v.pop()`, or `std.VecDeque` (avoid `v.remove(0)` in loops).
- Never stamp `// hand:` comments on clones.
- Generic `.clone()` through `get_view` can hit `view_escapes`: call `Vec.get_cloned(i)` or bounds-check and index directly.
- Large read-only `const` fixed arrays slice straight from `.rodata` with no stack copy (when unmutated & free of interior mutability).
