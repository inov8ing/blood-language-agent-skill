# Blood Diagnostics, CLI JSON Shapes, Runtime Traps & Silent Clones

Quick lookup for `anomalyco/blood` `v0.0.28`. Fix the **first** fault first — `[lower] unsupported construct: callee_facts` is an echo of an earlier refused callee.

## CLI JSON Output Contracts

| Command | Shape | Exit |
|---|---|---|
| `blood --json check` / `load .` | `{ ok: bool, diagnostics: [str] }` (sorted compact strings, no separate code/span/fix fields) | `0` ok, `1` errors |
| Query-engine host refusal | `{ route: "query-v2", ok: false, error: "workspace_refused", message }` | `1` |
| Pre-store refusal (no project/store) | `{ ok: false, error: "no_project" \| "no_store" \| "cache_inside_checkout" \| "symlinked_store" \| ..., message }` | `2` |
| CLI parse / retired verb | `{ ok: false, error: "missing_command" \| "unknown_command" \| "retired_command" \| "unknown_flag" \| "missing_value" \| "missing_operand" \| "extra_operand" \| "bad_operand", message, verb?, flag? }` | `2` |
| `blood --json lint` | `{ schema_version: 1, count, errors, warnings, advice, findings }` | `0`/`1` |
| `blood test` | 0 matches exits `2` (never treat as passing); traps exit `1` (`blood trap: <code>`) | `0`/`1`/`2` |

Retired CLI verbs rejected as `retired_command`: `edit`, `status`, `forge`, `key`, `daemon`.

## High-Frequency Checker Error Codes

| Category | Codes & Direct Fixes |
|---|---|
| Syntax / names | `syntax_error` (no `/* */`; parenthesize closures in `if`/`while`/`for`/`match` headers), `old_syntax` (`let mut`, `as`), `unclosed_delimiter`, `unterminated_string`, `unbound_name` (bare `Some`/`None`, wrong visibility), `duplicate_definition`, `manifest_refused`, `undeclared_dep` (add `Dep` in `package.blood`) |
| Types / literals | `type_mismatch`, `untyped_literal` (annotate `let x: u64 = 5` or `5u64`), `literal_out_of_range`, `invalid_operator`, `invalid_index_type` (`u64`/`u32`/`u16`/`u8` only — no `i64`!), `type_argument`, `dot_call` (check `blood map --sig`), `trait_impl`, `derive_attr` (never `@derive(Clone)`), `orphan_impl`, `overlapping_impl`, `blanket_impl` (write `fn Trait.helper<T: Bound>` instead), `invalid_copy`, `invalid_repr`, `unsupported_type` (no `dyn`, no recursive inline struct without `Box`/`Vec`), `typed_hole` |
| Ownership / linear | `use_after_move`, `live_view` (write/move while borrowed), `view_escapes`, `moved_read_param` (take `move` or `.clone()`), `cannot_mutate_immutable_borrow`, `call_aliases` / `aliased_call_arguments`, `aliased_loop_source` (don't mutate `xs` inside `for x in mut xs` or `defer`), `move_from_index` (use `Vec.replace`/`Vec.take`/`std.mem.replace`), `mut_place_empty`, `convention_mismatch` (missing `mut`/`move` at call site), `copy_of_handle`, `not_copyable`, `reserved_copy`, `linear_copy`, `linear_not_consumed`, `region_escape_return`/`assign`/`loop_control`, `privacy_violation`, `sealed_field_read`/`write`, `ownership_uncertified` |
| Effects / failures | `service_wiring` (helper needs `needs`; only roots `provide` host layers), `effect_kind_mismatch` (`needs` takes services/composite layers, never concrete layer), `missing_provider`, `ambiguous_provider`, `provider_cycle`, `layer_service_mismatch`, `layer_captures_borrow` (no `mut` param in layer), `unhandled_failure`, `undeclared_failure`, `invalid_error_type` (must satisfy `Discard`), `unreachable_catch_arm`, `jump_out_of_defer` (no `?`/`return` inside `defer`), `worker_violation`, `invalid_pattern_guard` |
| Control / contracts | `loop_arity_mismatch`, `loop_break_type_mismatch`, `for_break_value_without_else`, `loop_fallthrough`, `infinite_loop_without_type`, `non_exhaustive_match`, `unreachable_match_arm`, `refutable_let`, `let_else_falls_through`, `totality_violation`, `contract_violation_static`, `second_class_closure` |
| Build / FFI / tests | `extern_signature`, `missing_runtime`, `emit`, `dbg_in_external`, `test_engine_unavailable` (fibers/`--fuzz`/`--trace`/extra-param tapes need `--engine vm`) |

## Runtime Traps (Native Binary Exits `101`, Skips `defer`!)

- `integer_overflow`: checked `+`, `-`, `*`, unary `-` in **both** dev and release. Use `checked_add`/`wrapping_add` or `@overflow(wrap)` (note `MIN / -1`, `MIN % -1`, `/ 0` still trap!).
- `division_by_zero`, `shift_out_of_bounds` (`rhs >= width`).
- `bounds_check`: `v[i]`/`xs[i]` out of range (`v.get_view(i)` returns `Option`, `v.get(i)` clones & fails `NotFound`).
- `utf8_boundary`: `s[a..b]` splits a scalar; `s.push_byte` traps on non-ASCII (`requires_violation`). Use `Bytes` + `.to_str()?`.
- `requires_violation` (blames caller) / `ensures_violation` (blames callee; skipped on `fail`).
- `assertion_failed`: failed `assert` outside test service.
- `empty_read`, `use_after_free`, `double_free`, `change_under_view`: pre-alpha ownership traps (report privately to `anomalyco/blood` if safe code hits them!).
- `step_budget_exceeded`, `heap_budget_exceeded`, `buffer_copy_budget_exceeded`: put `@budget(max_heap_allocs: 0)` on private test wrapper, not hot cross-unit leaf.
- **No guaranteed tail-call elimination:** convert unbounded recursion to `loop (state = ...) { ... continue(...) }`.
- **Non-blocking `Net.send`:** partial send + `WouldBlock` loses byte count — use `Net.send_from(fd, tx, from) -> u64`.
- **HashDoS:** `Map`/`Set`/`OrderedMap` are unseeded; use `std.SecureMap<K, V>` for untrusted keys.

## Silent-Clone Traps (Prefer Borrowing/Moving)

| Clones / Allocates | Prefer |
|---|---|
| `Vec.append_cloned(mut v, more)` | `Vec.append_move(mut v, move more)` / `Vec.append_copy` |
| `Vec.slice(v, a, b)` | `v.view_of()[a..b]` / `v.slice_mut(a, b)` |
| `v.get(i)` / `v.find(p)` / `v.filter(keep)` | `v.get_view(i)` or `v[i]` / `v.find_index(p)` / `v.retain(keep)` |
| `Map.get`, `get_str`, `lookup*`, `keys/values/entries` | `get_view`, `get_view_str`, `keys_view`, `values_view`, `for_each`, `into_entries()` |
| `OrderedMap.get`, `key_at`, `value_at`, `at_index` | `get_view`, `key_view_at`, `value_view_at`, `for_each`, `into_entries()` |
| `std.json.Value.get/at` | `Value.get_view/at_view` or `std.json.Cursor` |
| `b.to_str()?.clone()` | `b.to_str()?` (already owned!) |
| `let tail = s[a..b]` | `let tail: view str = s[a..b]` (avoids owned slice alloc) |
| `v.remove(0)` in loop | `v.reverse()` + `v.pop()`, cursor, or `std.VecDeque` |
| `match move` on implicit recursive enum | `Box<T>` (`.take()`) or `Vec` index arena (avoids O(N²) tail deep-clone) |
| `str.clear()` in pure test | fresh `let s = ""` or `Bytes.clear()` (`str.clear` taints `Pure` -> `HostEffectful`) |
| `generic get_view` + `.clone()` (`view_escapes`) | `Vec.get_cloned(i)` |
| `assertless_test` on helper | name cross-file helper `assert_*`, `expect_*`, `check_*`, or `verify_*` |
