# Bytes, Slices, Text & Checked Numbers

## Text (`str` & `std.text`)

- `str` is UTF-8 (24B, <=23B inline SSO). No `+` concatenation: use `"hi $name (${u.age + 1})"` (`$$` = literal `$`; `\$` is NOT an escape), `.push(t)`, `push_u64`/`push_i64`, or `std.text.join`.
- Watch bare interpolation: `"$user.name"` parses `$user` + `".name"` — write `"${user.name}"`. `"$if"` refused — write `"${r#if}"`.
- Raw strings `r"..."` / `r#"..."#`: verbatim (no escapes/interpolation). Block strings `"""` need newline after opener, strip closing-line indent, still interpolate.
- Slice UTF-8 carefully: `s[a..b]` traps `utf8_boundary` if splitting a scalar! Use `.is_char_boundary(i)`, `.floor_char_boundary(i)`, `.chars()`, or `std.text.decode_char(s, i)`.
- **Zero-alloc slice rule:** write `let tail: view str = s[a..b]` (without `: view str`, synthesis may allocate an owned `str` >23B).
- `s.push_byte(b)` accepts ASCII only (`requires_violation` otherwise). Collect arbitrary bytes in `std.bytes.Bytes`, then `.to_str()?` or `std.text.from_utf8_lossy([u8])`.
- `str.clear()` taints `Pure` tests to uncacheable `HostEffectful` — use a fresh `let s = ""` or `Bytes.clear()` in pure code.
- Repeated `s.byte(i)` checks storage origin each iteration — bind `let b: [u8] = s` once first.

## Bytes, Slices & Zero-Copy Framing (`std.bytes`)

- `b"AB\x00"` is `[u8; 3]`. Arrays, `const`s, `str`, `Vec<T>`, and `Bytes` auto-borrow directly to `[T]`/`[u8]` parameters without `.view_of()`. `mut [T; N]` coerces to `mut [T]`.
- Open/bounded slicing: `a[0..2]`, `a[..2]`, `a[1..]`, `b"AB"[..]`. `[u8]` has **no** `.slice(i, j)` method — range-index it! `Bytes` uses `Bytes.view_range(from, to)`, `Bytes.view_span(span)`, `b.slice_mut(from, to)`.
- Zero-copy ownership handoff: `Bytes.from_vec(move v)`, `b.into_vec()`, `Bytes.into_str(move b) fails { Malformed }` (validates & reuses buffer). `b.to_str()?` already returns an owned `str` — never chain `.clone()`.
- Line scanning without alloc:
  ```blood
  let at: u64 = 0
  while at < src.len() {
      let start = at
      let end = std.bytes.next_line(src, mut at)
      let line = src[start..end]
      // handles LF and CRLF, keeps empty lines, zero alloc
  }
  ```
- Framing & `consume`: `let at = out.len(); out.push_u32_be(0); /* payload */ out.put_u32_be(at, len)`. `b.consume(count)` shifts tail to 0 — subtract `count` from saved offsets/`Span`s.
- `std.bytes.Reader.new(src)`: zero-alloc `Copy` cursor (`u8`, `u{16,32,64}_{le,be}`, `take(n) -> Option<[u8]>`, `skip(n)`, `pos()`, `remaining()`). Copy the cursor to bookmark.
- LEB128: use `binfmt` (`read_uleb128`/`push_uleb128`). Canonical varints & ZigZag: use `@derive(bind.Pack)`.

## Character Literals & Numbers

- No `b'x'`! Char literals (`'\n'`, `','`, `'0'`, `'\0'`, `'\u{e9}'`) take their integer slot type (`u8`/`i8` reject values > 127). Bind untyped char arithmetic before calling methods: `let gap: u8 = '?' - ' '`.
- **Checked by default in dev AND release:** `+`, `-`, `*`, unary `-`, `/ 0`, `MIN / -1`, `MIN % -1`, shift `>= width`. Use `checked_add`/`checked_div` (fail) or `wrapping_add` (wrap). `@overflow(wrap)` wraps `+ - *` / unary `-` and masks shift counts, while `/ 0` and `MIN / -1` still trap!
- Integer `to_*()` conversions keep low bits when narrowing and widen by **source** signedness (signed sign-extends, unsigned zero-extends); never trap. Float `to_*()` truncates toward zero and **saturates** (NaN -> `0`); check `is_nan()` and bounds first when format requires erroring.
- `rotate_left`/`rotate_right`/`reverse_bits` work on 8–64-bit signed/unsigned without trapping; `swap_bytes` is unsigned only (`u8`–`u64`).
- Implicit widening: **only** unsigned comparisons (`i < x`) and unsigned shift counts (`x >> i`) where left is unsigned and count is narrower. Arithmetic, `&`/`^`/`|`, and signed operands require exact matching types. Blood has NO `usize`/`isize`!
- Precedence (tightest first): `-x !x ~x`, `* / %`, `+ -`, `<< >>`, `&`, `^`, `|`, `< <= > >=`, `== !=`, `is`, `&&`, `||`, `??` (right-assoc), `=` (right-assoc).
- Watch unary `-x` / `|x|` immediately after a line break — add a space (`- x`) if continuing the previous expression.
