# Blood v0.0.28 Syntax & `std` Quick Reference

Pinned to `anomalyco/blood` `v0.0.28` (`skills/blood/SKILL.md` & `docs/guide/`).

## Write This, Not That

| Write (Blood v0.0.28) | Do Not Write | Why |
|---|---|---|
| `pub` exported items/fields; `priv` hidden | bare new helpers | Bare items currently parse public and trigger `unwired_export` in binary packages |
| `@derive(Copy)` / `linear struct` | `copy struct` | `Copy` is a derive marker; `Clone` is structural (never in `@derive`) |
| `let i: u64 = 0`; `i += 1` | `let mut i: u64 = 0` | `let` is mutable until borrowed; `let mut` fails `old_syntax` |
| `loop (i: u64 = 0) { ... continue(i + 1) }` | `recur(i + 1)` | `recur` is retired; `loop` needs a `break` or `return` exit |
| `provide { std.mem.Arena } { .. }` | `region { .. }` | `region` is a reserved keyword (`r#region` if naming a variable) |
| `s.len()`, `v.len()`, `m.len()` | `s.len` | Field form is legacy (note: `std.sys.Stat.len` IS a `u64` field) |
| `v.get_view(i)` / `v.get_cloned(i)` | `v.get(i)?` when optional | `v.get(i)` clones on hit and fails `NotFound`; `v[i]` traps out of bounds |
| `dbg(expr)` (dev only) | ad-hoc prints | Stripped in release / `--emit ir`; fails `dbg_in_external` inside fetched deps |
| `std.sys.Stdio.write_out(s)?` | `std.os.print(s)` | `std.os.print` requires `std.os.Libc` (FFI); `Stdio` is in `Host` |
| `pub fn main() -> u8` | `std.os.exit(1)` | Return exit code directly; `std.os.exit` skips `defer` and needs `Libc` |
| `std.os.args()[0]` | `std.os.args()[1]` | Blood args exclude program path (`argv[0]`) |
| `.Some(x)`, `.None`, `.Ok(x)`, `.Err(e)` | `Option.Some { value: x }`, bare `Some(x)` | Rule P′ puts sole named field at position 0; bare constructors fail `unbound_name` |
| `f()?`, `f() catch { E { .. } => v }`, `f() ?? v` | `match (try f())`, `catch { _ => () }` | `SilentCatch`/`EmptyCatchSwallow` warn on dropping failures |
| `f(mut x)`, `f(move x)` | `f(x)` for `mut`/`move` | Call site states access mode; dot receiver `v.push(x)` supplies `mut` automatically |
| `fn f(x: T) -> U needs { S } fails { E }` | `needs`/`fails` before `-> U` | Return type comes first |
| `if x is .Some(v)`, `let .Some(v) = x else { return }` | 2-arm `match` | Concise pattern narrowing |
| `std.u64.MAX`, `fail .BadInput` | `u64::MAX`, `fail MyError.BadInput` | Dot separator; `fail .Variant` infers unique `fails` enum |
| `'\n'`, `','`, `x + 1`, `[]`, `Vec.filled(n, 0)`, `Map.new()` | `b'x'`, `10u8`, `[0; n]` for `Vec`, `[:]` | Char literals take slot's int type (`<= 127` for `u8`/`i8`); `[:]` refused |
| `x.to_u64()`, `"hi $name (${u.age + 1})"`, `s.push(t)` | `x as u64`, `"$u.age"`, `s + t` | No `as` casts, no `+` on `str`; `$$` escapes literal `$` |
| `for i in 0..n`, `1..=n`; `x if cond` | `for i: u64 in 0..n` | Omit binder types; guards must be pure read-only |
| `xs.filter { x => x.ok }`, `A -> B`, `ensures { r => r > 0 }` | `\|x\|`, `\|A\| -> B`, `ensures \|r\|` | Canonical brace closures & arrow types; `retry() { ... }` for 0-arg |
| `// line` / `/// doc` | `/* block */` | Block comments are refused by the parser |
| `package.blood` / `workspace.blood` | `blood.toml` | Manifests are Blood data structs |
| `crypto.awslc` / `tls.awslc` | `crypto.openssl` / `tls.openssl` | OpenSSL packages removed in v0.0.28 |

## `@prelude` (No Qualification Needed)

`Vec`, `Box`, `Option`, `Result`, `Map`, `Set`, `Ordering`, `NotFound`, `Eq`, `Ord`, `Copy`, `Clone`, `Storable`, `Portable`, `Shareable`, `Discard`, `Shared`, `Mutex`, `Atomic`.

## Core `std` Signatures

- **`str` / `std.text`:** `.len()->u64`, `.byte(u64)->u8`, `.is_empty()->bool`, `.starts_with/ends_with/contains(str)->bool`, `.find/find_from(str,u64)->u64 fails { NotFound }`, `mut .push(str)`, `.trim()->str`, `.trim_view()->view str`, `.split(str)->Vec<str>`, `.lines()->Vec<str>`, `.replace(str,str)->str`, `.chars()->std.text.Chars`, `.is_char_boundary(u64)->bool`, `.floor_char_boundary(u64)->u64`. `std.text`: `join(Vec<str>,str)->str`, `show<T:Show>(T)->str`, `push_u64/push_i64(mut str, n)`, `from_utf8(Vec<u8>)/from_utf8_slice([u8])->str fails { Malformed }`, `from_utf8_lossy([u8])->str`, `split_views`, `ascii_lower_str`, `eq_ignore_ascii_case`.
- **`std.bytes.Bytes`:** `new()`, `with_capacity(u64)`, `zeroed(u64)`, `from_vec(move Vec<u8>)`, `.into_vec(move b)`, `.into_str(move b) fails { Malformed }`, `.len()`, `.is_empty()`, `.view_of()->[u8]`, `.view_range(from,to)`, `.slice_mut(from,to)->[u8]`, `mut .push_byte/push_bytes/push_str/push_u64/push_i64`, `mut .push_u{16,24,32,64}_{le,be}`, `mut .clear()`, `mut .truncate(len)`, `mut .consume(count)`, `.to_str() fails { Malformed }`. (`std.bytes.Reader.new([u8])` is zero-alloc `Copy`.)
- **`Vec<T>`:** `[]`, `Vec.new<T>()`, `Vec.with_capacity<T>(u64)`, `Vec.filled<T>(u64, move T)`, `Vec.new_linear<T>()`, `.len()`, `.is_empty()`, `.contains(T)`, `mut .push(move x)`, `mut .pop()->T fails { NotFound }`, `mut .clear()`, `mut .truncate(n)`, `mut .sort()`, `mut .sort_by((T,T)->Ordering fails E) fails E`, `mut .retain(pred)`, `.get_view(u64)->Option<view T>`, `.get_cloned(u64)->Option<T>`, `.get(u64)->T fails { NotFound }` (clones!), `.view_of()->[T]`, `Vec.append_move(mut v, move more)`, `Vec.append_copy(mut v, more)`, `Vec.replace/take(mut v, i, ...)`.
- **`Map<K,V>` / `OrderedMap<K,V>` / `Set<T>` / `SecureMap<K,V>`:** `Map.new()`, `mut .insert(move k, move v)`, `mut .remove(K)->Option<V>`, `mut .shift_remove(K)->Option<V>`, `.contains(K)`, `.get_view(K)->Option<view V>`, `.get_view_str(str)`, `.keys_view()`, `.values_view()`, `.for_each`, `.into_entries()`. **Untrusted keys:** always `std.SecureMap<K,V>` (SipHash-1-3, `needs { std.sys.Random }`) or `std.BTreeMap` in `caps: []`.
- **`std.num`:** `parse_u64/parse_i64(str) fails { Malformed, std.Overflow }`, `parse_f64(str) fails { Malformed }`, `min/max/clamp`, `.to_u8/u16/u32/u64/i8/i16/i32/i64/f32/f64()`.
- **`std.sys`:** `Fs` (`read_text`, `read`, `read_into`, `write`, `write_atomic`, `list`, `exists`, `make_dir_all`, `open`, `close_quiet`, `mmap_ro_os/fd`), `Stdio` (`read_in`, `read_all_bytes(cap)`, `write_out`, `write_out_or_broken_pipe`, `write_out_no_sigpipe`, `eprintln`), `Env` (`var`, `arg`), `Process` (`run(std.sys.command(str))`, `spawn_io`), `Clock`, `Random`, `Net` (`send_from`), `Poll`, `Signals`, `Dns`, `TlsRoots`, `Uring`, `Caps`.
- **`std.json`:** `@derive(std.Json)`, `encode<T>(T)->str`, `decode<T>(str)->T fails { std.json.Bad }`, `Cursor.new([u8])`, `format_pretty`, `MAX_DEPTH = 128`.
- **`std.path`:** `join`, `parent`, `normalize`, `relative`, `resolve` (`needs { Fs }`), `OsPath.from_str`.
- **Extras in `std` (no `pkg add`):** `std.sort`, `std.enc.{hex_str,base64_str}`, `std.time`, `std.mime`, `std.rand`, `std.url`, `std.uuid`, `std.compress.{gzip,deflate,zstd}`, `std.cli` (`@derive(cli.Command)`), `std.Redacted`, `std.sync.SingleFlight`, `std.r#test.TempDir`, `std.sys.MemFs`, `std.sys.Clock.{Test,Fixed}`, `std.sys.Stdio.{Capture,Null,BrokenPipe,Full}`, `std.sys.Env.Test`, `std.sim.{NetEnv,SimClock}`, `std.VecDeque`, `std.SlotMap`, `std.Arena`, `std.SoA` (`@derive(std.SoA)`), `std.Draw` (`@derive(std.Draw)`).

## Minimal Valid CLI Template

```blood
namespace hello

pub fn main() -> u8 needs { std.sys.Env, std.sys.Fs, std.sys.Stdio } {
    try {
        let args = std.os.args()
        let content = if args.len() > 0 {
            std.sys.Fs.read_text(args[0])?
        } else {
            std.sys.Stdio.read_all_bytes(16 * 1024 * 1024)?.to_str()?
        }
        std.sys.Stdio.write_out(content)?
        0
    } catch {
        std.sys.IoError { path, kind } => {
            std.sys.Stdio.eprintln("io error ($path): $kind")
            1
        }
        std.Malformed { at } => {
            std.sys.Stdio.eprintln("invalid utf-8 at byte $at")
            1
        }
    }
}
```
