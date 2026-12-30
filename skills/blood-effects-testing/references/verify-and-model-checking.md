# Testing, `std.Tape` Property Tests & `pkg/verify` Model Checking

## Built-In Test Layers (Fresh State Per `provide`)

| Host Service | Test Layer | Notes |
|---|---|---|
| `std.sys.Fs` | `std.sys.MemFs` (or `Fs.Empty`) | Supports virtual `open`/`read_at`/`write_all`/`stat_fd`/`close`; owned `std.r#test.MemFs.new()` |
| `std.sys.Clock` | `std.sys.Clock.Test` / `Clock.Fixed` | `Clock.Test.advance(std.time.nanos(5))`, `.reading()`, `Clock.TestControl` |
| `std.sys.Env` | `std.sys.Env.Test` | `Env.Test.set("MODE", "test")`, `.var_count()`, `Env.TestControl` |
| `std.sys.Stdio` | `std.sys.Stdio.{Capture,Null,BrokenPipe,Full}` | `Capture.feed_text`, `.stdout_text()?`, `.stdin_left()` |
| `std.sys.Process` | `std.sys.Process.Test` | Deterministic process doubles |
| `std.sys.Random` | `std.sys.Random.Fixed` | Reproducible bytes |
| `std.sys.Net` | `std.sim.NetEnv` | In-memory simulated sockets |
| `std.tasks.Tasks` | `std.tasks.Tasks.Deterministic` + `std.tasks.SimClock` | Cooperative fibers in virtual time under `--engine vm` |
| Real temp dir | `std.r#test.TempDir.with_prefix("t")?` | Always pair `defer std.r#test.TempDir.close_quiet(move t)` |

Attributes on tests: `@tag("slow")`, `@skip("why")`, `@timeout(ms: 500)`, `@target(os: "linux" | "macos" | "windows" | "wasm")`.
Split large sequential `{ ... }` test blocks into independent `test "..."` functions so they compile, cache, and run concurrently.

## `blood test` CLI & Replay

- `TARGET...`: non-test files run sibling `*_tests.blood` + 1-hop callers (`--all-reaching` lifts the >500 cap).
- `-k TEXT`, `--list`, `--tag A,B`, `--skip-tag A`, `--show-output`, `--slowest N`, `--last`, `--failed`.
- Property seeds: `(seed: u64)` runs seeds 0–7; `(seed: u64, mut t: std.Tape)` draws + shrinks (`--seed S`, `--seeds START:COUNT`, `--fuzz N|Ns`).
- `--replay TOKEN`: exact `bt1_` token (<=1,048,576 draws) alone (no targets/`-k`/tags).
- `--engine vm|native`: fibers, extra-param tapes, taped `--replay`, `--fuzz`, and `--trace` **require `--engine vm`** (`test_engine_unavailable` otherwise).
- `--dev` (-O0 default) / `--release` (-O3), `--guard`, `--asan`/`--tsan`/`--ubsan` (`--ubsan` is C/Obj-C only).
- **Exit `2` = zero matched tests** (never treat as passing!). Traps exit `1`.

## `pkg/verify` (Add via `blood pkg add verify --test`)

Pure verification library (`caps: []`). All drivers share `FailureId`, `std.Tape`, `bt1_` tokens, ShortLex `ShrinkCursor`, and `Proof<A>`:
- `.Proved { stats }` — exhaustive proof (only `.Proved` is a proof!)
- `.Bounded { states, edges, depth, reason }` — hit `MaxStates`/`MaxDepth`, NOT a proof
- `.Sampled { accepted, rejected, masked }` — randomized evidence, NOT a proof
- `.Violated { id, detail, witness, secondary }`
- `.Unknown { reason, detail }` (`NoTrials`, `AllRejected`, `EmptyProperties`, `IncompleteSpace`, `BudgetExceeded`, `DriftedReplay`, `FoldedLiveness`, `InvalidSpec`, `Internal`)

Core API pattern (fail-by-default shell vs pure `try_*` core):

```blood
test "zigzag round-trips" {
    verify.property(seed: 494, trials: 200) { mut t =>
        let bits = t.draw<u64>()
        zigzag_decode(zigzag_encode(bits)) == bits
    }
}

test "fast matches reference oracle" (seed: u64) {
    verify.compare<Vec<u64>, u64>(
        .{ name: "fast_max", seed, trials: 64, shrink_replays: 512 },
        { mut t: std.Tape => t.vec<u64>(16) { mut t => t.draw<u64>() } },
        { xs: Vec<u64> => max_fast(xs) },
        { xs: Vec<u64> => max_oracle(xs) },
    )
}
```

### `std.Tape` Methods
`t.draw<T>()`, `t.bool()`, `t.pick(n)`, `t.uint_span(lo, hi)`, `t.int_span(lo, hi)`, `t.bytes(max)`, `t.ascii(max)`, `t.utf8(max)`, `t.vec(max, elem)`, `t.assume(cond)`, `t.show(name, val)` (final replay only).

### Model Checking, Liveness, Refinement, Linearizability & Mutation Gates
- Implement `Model<S, A>` (`init`, `actions`, `step -> Option<S>`, `check`); bind `let sp = verify.spec<M, S, A>(model)`. Optional `Symmetric<S>` -> `sp.fold()` (concrete cap `32,768`).
- Exhaustive BFS: `let space = sp.explore(.{ name: "proto", deadlock: true })`.
- Temporal liveness (`<>P`, `[]<>P`, `<>[]P`, `P ~> Q` under `Weak`/`Strong` fairness via Tarjan SCCs; exact spaces only for `Proved`): `sp.liveness(space, .{ name: "proto" })`.
- Conformance & refinement (exact-only): `sp.conform(space, mut sut, .{ ... })`, `sp.refine(space, mut snap_sut, .{ max_stutter: 1 }) { i => i.to_model() }`, `sp.refine_out(...)` for per-step output checks.
- Linearizability (Wing–Gong + Lowe memo): `sp.linearizable(...)` with `Call.completed` / `Call.indeterminate` (`return_t: .None`).
- Vacuous-pass guard: `let rt = verify.ReachTracker.new()`, `rt.expect(.Sometimes, "hit_retry")`, record `.always`/`.sometimes`/`.reachable`/`.unreachable`, finish with `rt.assert_all()`.
- Fail-first mutation gate: verify your checker actually catches a planted bug!
  ```blood
  let mutant_proof = verify.spec<MyModel, MyState, MyAct>(MyModel { bug: true })
      .try_explore(.{ name: "proto", deadlock: true }).verdict
  verify.assert_all_break([
      verify.breaks("planted_bug", mutant_proof, op: .Some("state"), kind: .Some(.Deadlock)),
  ])
  ```
- Visualization: `@derive(verify.Statechart)` / `Spec.render_statechart` emits Mermaid `stateDiagram-v2` diagrams.
- Note: in-process `verify.*` replay tokens go back into `replay:`/`regress:` (not `blood test --replay`).
- Shrinking is heuristic (`ShrinkCursor` scan limit 64 + replay budget) — witnesses are small, not guaranteed globally minimal.
