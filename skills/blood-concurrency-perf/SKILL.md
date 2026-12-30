---
name: blood-concurrency-perf
description: "Expert guide for Blood structured concurrency (`std.tasks`: `scope`, `fork`, `all`, `race`, `race_ok`, `with_timeout`, `CancelToken`, `PoolTasks`, `Tasks.Deterministic`), parallel CPU combinators (`par_map`, `par_for_chunks_mut`), synchronization (`Shared`, `Mutex`, `Atomic`, `Channel`, `Sink`, `WaitFlag`, `SingleFlight`), SIMD (`std.simd`), cache padding, profiling (`blood profile`/`bench`), `@budget`, LTO, and PGO. Use whenever writing async/concurrent/parallel Blood code, diagnosing races/deadlocks/worker_violation, or optimizing throughput and allocations."
---

# Blood Concurrency & Performance (v0.0.28)

Blood enforces **structured concurrency** (`scope` waits for every child task before returning) and **thread-safety via `Shareable` + `Portable` bounds** checked at compile time.

## Progressive Disclosure

- Read [references/tasks-sync-channels.md](references/tasks-sync-channels.md) for `scope`/`fork`/`all`/`race`/`race_ok`, deterministic fiber testing vs `PoolTasks`, WASM32 single-thread rules, cancellation semantics, `Atomic`/`Mutex`/`Shared`/`Channel`/`Sink`/`WaitFlag`.
- Read [references/perf-simd-profiling.md](references/perf-simd-profiling.md) for `blood profile`/`bench`, `@budget`, `@overflow(wrap)`, `@inline`/`@cold`, `std.simd`, `CachePadded<T>`, LTO/PGO, `BLOOD_CPU`, `Poll`/`Uring`, and runtime allocator switches.

## Non-Negotiable Safety Rules

1. **Always check VM vs Native differences:** `std.tasks.Tasks.Deterministic` + `std.tasks.SimClock` runs cooperative fibers in virtual time under `blood test --engine vm`. **Natively, deterministic forks run inline** — the first `race` arm can beat a shorter sleep and `SimClock` stays at `0`!
2. **WASM32 is single-threaded (`Tasks.width() == 1`):** `PoolTasks` runs inline with no OS threads. A `Channel.recv` waiting on a later task **never returns**, even inside `with_timeout` — use `recv_timeout`!
3. **Never move non-`Copy` / linear outer locals into `fork` (`worker_violation`):** borrow if `Shareable`, transfer via a `Channel`, or call `x.share()` on `Shared<T>` inside `fork { ... }`. Parallel callbacks (`par_map`, `par_for`) require `shareable service` (or `std.tasks.Tasks`).
4. **Close channels before joining to prevent deadlocks:** close inputs before joining workers; close bounded outputs before joining blocked senders. Linear `Shared<T>`, `Channel<T>`, `Sink<T>`, `Task<T, E>` must be released/joined once.
5. **Know what cancellation does NOT wake:** `Semaphore.acquire`, `Latch.wait` (use `_timeout`), and `Barrier.wait` (no timeout) are NOT woken by scope cancellation.
6. **Measure before optimizing:** run `blood profile` (`--lines`, `--alloc`, `--heap-live`, `--asm`, `--static`, `--prove`, `--save`/`--compare`, `--against`) and `blood bench`. Remember `std.perf.heap_allocs()` / `heap_bytes()` / `buffer_copies()` are **cumulative monotonic per-thread counters** — compare deltas after warm-up!
7. **Keep `@budget` off hot cross-unit leaves:** `@budget(max_heap_allocs: 0)` emits TLS deadline frames and blocks inlining — wrap the hot function in a private test helper instead.
