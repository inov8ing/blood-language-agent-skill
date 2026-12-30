---
name: blood-core-ownership
description: Expert guide for core Blood (v0.0.28) language syntax, zero-RC memory safety, call-site ownership (read/mut/move/view), linear types, generics (?Discard), derives, std.SoA, brace closures, slices, Bytes, UTF-8 text, and checked arithmetic. Use whenever writing, reviewing, or refactoring pure Blood data structures, algorithms, parsers, or fixing ownership/type/closure/visibility errors (`use_after_move`, `live_view`, `view_escapes`, `moved_read_param`, `linear_not_consumed`, `untyped_literal`, `derive_attr`).
---

# Blood Core Language & Ownership (v0.0.28)

Blood achieves compile-time memory safety **without a garbage collector, hidden reference counting, or `<'a>` lifetime annotations**. The checker tracks each view's **origins** automatically while call sites state access explicitly (`x`, `mut x`, `move x`).

## Progressive Disclosure

- Read [references/ownership-and-linear.md](references/ownership-and-linear.md) for the 14 ownership rules, zero-RC layouts, `linear` sealing, `?Discard`, `Box<T>`, `Vec.replace`/`take`, and clone elimination.
- Read [references/types-derives-closures.md](references/types-derives-closures.md) for Rule P/P′ variants, `pub`/`priv` visibility, `@derive` (including `std.SoA`), structural markers, brace closures, arrow types, and pattern narrowing (`is`, `let ... else`).
- Read [references/bytes-slices-text.md](references/bytes-slices-text.md) for `str`, `view str`, `std.bytes.Bytes`, `Reader`, `bind.Pack`, UTF-8 safety, char literals, and checked integer/float conversions.

## Key Invariants (Why Code Fails or Leaks Clones)

1. **Declare access explicitly:** parameters default to read borrows; `mut` grants exclusive write (dot receiver `v.push(x)` adds `mut` automatically); `move` transfers ownership. `let x: T = ...` is already mutable — never write `let mut`.
2. **Write `pub` / `priv` explicitly:** bare items currently parse public and trigger `unwired_export` in binary packages when only reached by tests. Sibling files in the same package/namespace call free `priv fn`, **not** `priv fn Type.method` (visible only in its own file).
3. **Never confuse views with owners:** `v[i]`, `for x in v`, `get_view`, and `let tail: view str = s[a..b]` borrow without allocating; dropping `: view str` can allocate an owned `str` >23B. To keep a copy, call `.to_owned()` (views), `.to_vec()` (slices), or `.clone()` (owners).
4. **Prevent silent-clone hotspots:** `Vec.get(i)`, `Vec.append_cloned`, `Vec.slice`, `Vec.find`, `Vec.filter`, `Map.get`, `Map.keys/values/entries`, and `json.Value.get` clone! Prefer `get_view`, `append_move`, `v.view_of()[a..b]`, `find_index`, `retain`, `for_each`, and `into_entries`.
5. **Linear & recursive traps:** `linear struct`/`linear enum` construction and destructuring are sealed to their home `(package, namespace, realm)`. Plain `<T>` on `fn`/`impl`/`trait` implies `Discard`; use `<T: ?Discard>` for linear types (`Box.new`, `Vec.new_linear`). Avoid `match move` on implicitly recursive enums (deep-clones tails O(N²)); use `Box<T>` + `.take()` or a `Vec` index arena.
6. **Checked arithmetic everywhere:** `+`, `-`, `*`, unary `-`, `/ 0`, `MIN / -1`, and shifts `>= width` trap in **both** dev and release. Use `checked_add`/`wrapping_add`, `@overflow(wrap)` (note `/ 0` and `MIN / -1` still trap), and explicit `.to_u64()` (no `as` casts). There is no guaranteed tail-call elimination — convert unbounded recursion to `loop (state = ...) { ... continue(...) }`.
7. **Canonical closures & variants:** write `{ x => x.ok }`, `retry() { ... }`, `A -> B`, `.Some(x)`/`.None`/`.Ok(x)`/`.Err(e)`. Parenthesize trailing closures inside `if`/`while`/`for`/`match` headers (`if (xs.any { x => x > 0 }) { ... }`).

## Checklist Before Finishing Core Code

- Run `python ../blood-lang/scripts/validate_blood.py <files>` (catches `let mut`, `as`, `/* */`, `::`, `usize`, `@derive(Clone)`, `b'x'`, `[:]`, bare `Some(x)`, retired `Vec.append`/`copy`, pipe closures).
- Check generic `.clone()` through `get_view` (use `Vec.get_cloned(i)` if hit by `view_escapes`).
- Verify `std.SecureMap` is used instead of `Map`/`Set`/`OrderedMap` whenever keys come from untrusted input.
- Run `blood check` + `blood lint` + `blood test` (or mark live compilation unverified if `blood` is absent).
