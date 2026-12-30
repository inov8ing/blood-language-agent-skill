# Performance, SIMD, Profiling, Budgets & Runtime Tuning

## Profiling Workflow (Measure First!)

| Question | Command |
|---|---|
| Compiler stage bottleneck | add `--self-profile` / `--self-profile-json` / `--self-profile-trace FILE` |
| CPU hotspots & callers | `blood profile ENTRY --lines` / `--callers SUBSTR` |
| Generated assembly | `blood profile ENTRY --fn SUBSTR --asm` |
| Allocations & leaks | `blood profile ENTRY --alloc` / `--heap-live` |
| Remaining traps & spills | `blood profile ENTRY --static` / `--prove` (checks before LLVM) |
| PGO hotness | `blood profile --profdata PATH` (needs matching host `llvm-profdata` via `BLOOD_LLVM_BIN`) |
| Regression gate | `--save TAG`, then `--compare TAG` (exits `2` if instructions, allocs, or copies rise) |
| Head-to-head rival | `--against CMD` (`--runs` even, >= 6; add `--no-checksum` if stdout varies) |

## Benchmarks (`blood bench`)

`pub fn bench_name(mut b: std.perf.Bencher) -> u64` — **no `needs`, `fails`, `requires`, or type params** (`unsupported_service_needs` exits `1` before running if any matched bench declares `needs`).

```blood
pub fn bench_sum(mut b: std.perf.Bencher) -> u64 {
    let acc: u64 = 0u64
    while b.step() {
        acc = acc.wrapping_add(1u64)
    }
    acc
}
```

Keep values live with `x.black_box()`. Release builds keep overflow checks — compare fairly against rivals with overflow checks enabled (`rustc -O -C overflow-checks=yes`).

## Build Flags & Environment Knobs

- `--opt 3`, `--lto thin` (Linux needs `ld.lld`), `--pgo generate` → merge `.profraw` → `--pgo use=merged.profdata`.
- `BLOOD_CPU`: default `x86-64-v3` (AVX2), `apple-m1` on Macs, `armv8.2-a`+dotprod/LSE on Linux arm64, `simd128` on WASM. Override with `native`, `generic`, `x86-64-v4`, `no-simd128`, or Clang `-march=...` flags.
- `BLOOD_JOBS`: compiler worker count. `BLOOD_OBJ_CACHE=0`: disable object cache.
- Allocator debugging: `BLOOD_RT_SCRUB=1` (fill freed memory `0xDD`), `BLOOD_RT_NOCACHE=1` (bypass thread free lists/slabs for `leaks`/Instruments), `BLOOD_RT_GUARD=1` (guard pages).
- Note: `BLOOD_STD_STORE=0` disables prebuilt `std-store` (only useful inside the compiler repo with local `std/package.blood`).

## Hot-Path Craft

- **Budgets:** `@budget(max_steps: .., max_heap_allocs: .., max_buffer_copies: ..)` traps at runtime (`step_budget_exceeded`, `heap_budget_exceeded`, `buffer_copy_budget_exceeded`). Compile-time VM defaults: 50M steps, 1M allocs, 64 MiB (fixed), 4,096 call depth (fixed). Put `@budget` on private test wrappers, not hot cross-unit leaves.
- **Inlining:** `@inline` (hint), `@inline(always)`, `@inline(never)`. Split `@inline` fast path from `@cold` slow path (never both on one fn).
- **SIMD (`std.simd`):** `load_slice`/`store_slice`. On `x86-64-v3`, prefer **two `u8x32` with `boolx32.bitmask()`** over `u8x64`; avoid `pdep`/`pext` (slow on AMD Zen 1/2).
- **False sharing:** pad cross-thread atomics with `@align(128)` or `std.sync.CachePadded<T>`.
- **Data layout:** `@derive(std.SoA)` stores each field in its own `Vec`. `@derive(Eq, Ord)` compares tags first.
- **Buffers:** pre-size `Vec.with_capacity`/`Bytes.with_capacity`, reuse with `.clear()`, batch writes via `push_bytes(d[a..b])` and `write_spare`.

## OS I/O Fast Paths

- `std.sys.Poll`: `epoll` (Linux), `kqueue` (macOS), `WSAPoll` (Windows).
- `std.sys.Uring.open`: returns `.None` when `io_uring` is blocked — always fall back to `Poll`!
- `std.sys.Net.connect_start` (non-blocking connect); `Net.send_from` (returns partial byte count on `WouldBlock`).
- `std.sys.caps_snapshot()` (needs `std.sys.Caps`, not in `Host`) probes live kernel features — don't branch on OS version numbers.
- `std.os.SyncMode.Stable` vs `.Ordered` (on macOS, `.Ordered` preserves order without full power-loss barrier).
- `mmap_ro_os`/`mmap_ro_fd` are for immutable files only; use `mmap_shm_ro_fd` for memory another process may mutate.
