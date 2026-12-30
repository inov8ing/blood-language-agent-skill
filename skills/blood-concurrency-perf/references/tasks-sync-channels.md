# Structured Concurrency, Synchronization & Channels

## Services & Layers

- Concurrency code declares `needs { std.tasks.Tasks }`.
- `main`/tests provide `std.tasks.PoolTasks` (OS threads, 8 MiB worker stacks; inline with `width() == 1` on `wasm32`). `main` omits `Tasks` from `needs`.
- `BLOOD_THREADS` (`1..=4096`) overrides `PoolTasks` width up to `Tasks.carrier_limit()`.
- Worker loops, joins, and scope exits may execute queued work on the **calling thread** — size host stacks accordingly!

## Scoped Combinators

```blood
priv fn conc_add(x: u64, y: u64) -> u64 needs { std.tasks.Tasks } {
    let (a, b) = all { x * 2, y + 3 }
    a + b
}

test "race_ok keeps first success" {
    provide { std.tasks.Tasks.Deterministic } {
        let winner: u64 = race_ok {
            { fail ArmError { code: 1 } },
            41,
        }
        assert winner == 41
    }
}
```

- `scope { ... }` joins every child on exit. `scope(max_concurrency = N)` takes integer literal `N`; for runtime bounds use `std.tasks.for_n_bounded` / `for_n_unordered` (max 64 workers).
- `fork { expr }` -> linear `Task<T, E>`: `Task.is_finished(t)` (non-blocking; `false` if trapped — never spin!), `Task.join(move t) -> Result<T, E>`, `Task.join_ok(move t) -> T` (infallible), `Task.cancel(move t)` (scope still joins).
- `all { a(), b() }`: returns tuple; first failure cancels/joins siblings and propagates.
- `race { a(), b() }`: first value **or** typed failure cancels/joins siblings.
- `race_ok { a(), b() }`: first success wins; failures do not cancel siblings; if all fail, raises the **first error in source order**.
- `with_timeout(d) { ... }`: cancels, joins, fails `std.tasks.Timeout` (`d <= 0` immediately); blocked work needs concurrent `Tasks`.

## Cancellation

- `std.tasks.scope_token() -> CancelToken` (`is_cancelled`, `cancel`, `wait`).
- Standalone: `CancelSource` (`new`, `token`, `share`, `cancel`, `close`).
- **Woken on cancel:** `sleep`, `CancelToken.wait`, `WaitFlag.wait_cancel`, `Channel.recv`/`send`, (non-VM) `wait_any`, and `std.sys.Net`/`Unix` peer waits outside `defer`/`errdefer` (`IoError` with `ECANCELED`).
- **NOT woken on cancel:** `Semaphore.acquire`, `Latch.wait` (use `_timeout`), `Barrier.wait` (no timeout).

## Parallel CPU Work

- `par_map(items, f) -> Vec<U>` (order-preserving), `par_for(items, f)` (visits all even if cancelled).
- `par_map_dynamic(items, chunk_len, f)` (work-stealing), `par_for_chunks_mut(items, chunk_len, f)` (`(chunk_index, disjoint mut slice)`; `chunk_len == 0` traps; cancelling skips no chunk).
- Worker captures: `Shareable` viewed captures or plain-bits snapshots; `std.os.Fd`/`DirFd` may be borrowed immutably into `fork`. `shareable extern service` allows thread-safe C calls from workers. Most `std.os`, `Bytes.read_from_fd`, and non-shareable C calls are forbidden in workers.

## Sync Primitives (`std.sync`)

- **`Atomic<T>`** (inline `Portable + Shareable` int/bool): `new`, `load`, `store`, `into_inner`, `fetch_add`, `compare_exchange(expected, desired, ok, fail) -> (T, bool)`; `Ordering.{Relaxed,Acquire,Release,AcqRel,SeqCst}`. Use `Shared.new_atomic<u64>(0)` when escaping a scope.
- **`Mutex<T>`** (inline linear zero-heap lock): `new`, `m.with { mut v => ... }`, `Mutex.into_inner(move m)`. Re-entry and poison trap; ordinary failure unlocks and preserves writes!
- **`Shared<T>`** (linear atomic-RC): `new(v)`, `share()` (call inside `fork`), `with(f)`, `new_mutex(v)`, `Shared.with_mutex(s, f)` (forwards `fails E`), `try_with_mutex` (`.None` on contention, traps if poisoned). Release: `release`, `release_mutex`, `release_atomic`, or for linear payloads `release_with` / `release_mutex_with` / `try_unwrap_mutex`.
- **`Channel<T>`** (linear MPMC FIFO, `T: ?Discard + Portable`): `Channel.new(cap)` (`0` = unbounded). `try_send`/`try_recv` (non-blocking), `send`/`recv` (blocking; `recv` fails `ChannelClosed`). `Channel.close(ch)` borrows & wakes waiters; consume via `Channel.release(move ch)` (discardable) or `close_drain`/`into_vec` (linear `T`). Multi-producer via `ch.sink()`, `Sink.share(s)`, `Sink.release(move s)`.
- **`WaitFlag`**: fd-free signaling (`new`, `notify_all`, `wait_timeout(ns)`, `wait_cancel`, `close(move f)`).
- **`SingleFlight`**: built-in `std.sync.SingleFlight` deduplicates concurrent in-flight loads.
