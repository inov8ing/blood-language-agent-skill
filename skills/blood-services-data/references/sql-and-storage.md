# SQL (`pkg/sql`, `sql.sqlite`, `bsqlite`, `sql.pg`), Redis & KV

## Safe Parameterized Queries

```blood
@derive(sql.Row)
pub struct Item { pub id: i64, pub name: str }

pub fn demo() needs { std.sys.Clock, std.sys.Random } fails { sql.Error } {
    provide { sql.sqlite.Memory } {
        sql.exec_script("CREATE TABLE items(id INTEGER PRIMARY KEY, name TEXT NOT NULL)")?
        let name = "alpha"
        let created = sql"INSERT INTO items(name) VALUES($name) RETURNING id, name".returning_one<Item>()?
        let found = sql"SELECT id, name FROM items WHERE id = ${created.id}".query_one<Item>()?
        let _ = found
    }
}
```

- `$name` / `${expr}` inside `sql"..."` **always** become bound parameters (never string interpolation!). Placeholders auto-render per dialect (`?` SQLite/MySQL, `$1` Postgres/DuckDB).
- Clause helpers: `sql.list(xs)` (`IN` — empty records `Error.Usage`!), `sql.ident(name)` (`^[A-Za-z_][A-Za-z0-9_]*$`, <=128B, quoted per dialect), `sql.where_all([sql.opt(maybe, { n => sql.eq(sql.ident("name"), n) })])`, `sql.in_list` (empty -> `1 = 0`), `sql.not_in_list` (empty -> `1 = 1`).
- **Never** pass user input to `sql.frag` or `sql.unsafe_raw` (fixed allowlisted tokens like `"ASC"`/`"DESC"` only!).
- Query runners: `exec()`, `query_as<T>()`, `query_one<T>()` (0 -> `NotFound`, >1 -> `Decode`), `query_opt<T>()`, `scalar<T>()`, `scalar_opt<T>()`, `returning_{one,opt,all}<T>()`.
- `u64` > `std.i64.MAX` fails `Error.Usage`.

## Derives

- `@derive(sql.Row)`: non-linear structs, named fields, rename with `@sql.Row(column: "ord")`, single-level `Option<T>` (no `Option<Option<T>>`).
- `@derive(sql.Table)` (includes `sql.Row`): requires `@sql.Table(name: "users")` and `id` or `@sql.Table(pk: true)`. Emits `create_table_sql(dialect)`, `insert`, `find`, `update`, `delete`, `c()`, `cols()`, `table()`.
- `@derive(sql.Patch)`: partial updates with `std.FieldPatch<T>` / `sql.FieldPatch<T>` via `sql.patch_one` / `patch_opt`.
- `@derive(sql.Params)`: compiled reusable `Template<P>` with `Slot<P, T>`.

## Transactions, `InTx` & Poisoning (Major Bug Prevention!)

- Use brace closures `{ mut tx: sql.Tx => ... }` (canonical v0.0.17+ syntax; avoid legacy pipe syntax).
- `sql.tx` (Deferred), `sql.tx_write` (Immediate write lock on SQLite), `sql.tx_with(mode, ...)`.
- `sql.tx_retry(attempts, { mut tx: sql.Tx => try tx.exec(...) })?`: block MUST return `Result` (wrap in `try`; bare `?` fails immediately without retrying!). Operations must be idempotent (timeout on commit may already have committed).
- Calling existing `needs { sql.Db }` helpers inside a tx: wrap in `provide { sql.InTx(tx.id()) } { ... }` (inside a separate helper — not directly inside the inline `tx` closure!). Without `InTx`, SQLite fails `Busy` and Postgres uses a second connection!
- **Never swallow savepoint rollback errors:** if a savepoint rollback fails, `InTx` poisons itself (`Error.Transaction`); catching it lets an outer commit silently proceed!

## Migrations, Batches & Middleware

- `sql.migrate(migrations)`: positive ascending versions, checksummed in `schema_migrations` (`MigrationMismatch` if edited). No manual `BEGIN`/`COMMIT`. Forward-only.
- `sql.batch()` returns **linear `Batch`** (must call `run`, `run_in(tx)`, or `discard`). Not atomic on SQLite unless `run_in(tx)`.
- Middleware layers: `sql.ReadOnly` (does NOT parse SQL — a write inside `query_as` still executes!), `sql.QueryBudget(max)`, `sql.SlowLog(threshold_ms)`.
- `sql.Update.new("items")?` refuses missing `WHERE` unless `.allow_unbounded()`.

## Adapters, Pooling & Security

- `sql.sqlite`: built on pure-Blood `bsqlite` (`Memory`, `MemoryWith`, `OpenBytes`, `Open`). Power-loss durability needs `pragma_exec("synchronous = FULL")`. Fixed hash key in joins/groups — be cautious with adversarial datasets.
- `sql.pg`: **uses unaudited Blood crypto/TLS — do not use in production!** Behind PgBouncer tx/stmt pooling set `stmt_cache: sql.StmtCache.Off` and call `Pg.clear_stmt_caches()` after DDL.
- Bulk FK loading with untrusted keys: use `sql.load_many_with_key` / `load_many_chunked_with_key` with `std.crypto.SipKey.random()`.
- Other stores: `kv` (embedded linear `kv.KvDb`, `caps: [.Fs]`), `redis` (early, `caps: [.Clock, .Fs, .Net, .Random]`).
