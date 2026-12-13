import argparse
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "vault.duckdb"
DDL = ROOT / "sql" / "vault_ddl.sql"
EXCHANGE = "binance"
RECORD_SOURCE = "binance.api.v3.exchangeInfo"
TABLES = ["hub_asset", "hub_exchange", "hub_pair", "link_pair", "sat_pair_rules"]

STAGE = """
create or replace temp table stg_pair as
select
    s.symbol as symbol,
    s.status as status,
    s.baseAsset as base_asset,
    s.quoteAsset as quote_asset,
    cast(list_filter(s.filters, lambda f: f.filterType = 'PRICE_FILTER')[1].tickSize as decimal(38, 18)) as tick_size,
    cast(list_filter(s.filters, lambda f: f.filterType = 'LOT_SIZE')[1].stepSize as decimal(38, 18)) as step_size,
    cast(list_filter(s.filters, lambda f: f.filterType = 'NOTIONAL')[1].minNotional as decimal(38, 18)) as min_notional
from (select unnest(symbols) as s from read_json('{path}', maximum_object_size = 100000000))
"""

KEYS = f"""
create or replace temp table stg_keys as
select
    *,
    sha256('{EXCHANGE}') as exchange_hk,
    sha256('{EXCHANGE}|' || symbol) as pair_hk,
    sha256(base_asset) as base_asset_hk,
    sha256(quote_asset) as quote_asset_hk,
    sha256('{EXCHANGE}|' || symbol || '|' || base_asset || '|' || quote_asset) as link_pair_hk,
    sha256(concat_ws('|',
        coalesce(status, ''),
        coalesce(cast(tick_size as varchar), ''),
        coalesce(cast(step_size as varchar), ''),
        coalesce(cast(min_notional as varchar), ''))) as hashdiff
from stg_pair
"""

INSERTS = [
    """
    insert into hub_asset
    select sha256(asset_code), asset_code, ?, ?
    from (select base_asset as asset_code from stg_keys union select quote_asset from stg_keys)
    where sha256(asset_code) not in (select asset_hk from hub_asset)
    """,
    f"""
    insert into hub_exchange
    select sha256('{EXCHANGE}'), '{EXCHANGE}', ?, ?
    where sha256('{EXCHANGE}') not in (select exchange_hk from hub_exchange)
    """,
    f"""
    insert into hub_pair
    select pair_hk, '{EXCHANGE}', symbol, ?, ?
    from stg_keys
    where pair_hk not in (select pair_hk from hub_pair)
    """,
    """
    insert into link_pair
    select link_pair_hk, pair_hk, base_asset_hk, quote_asset_hk, exchange_hk, ?, ?
    from stg_keys
    where link_pair_hk not in (select link_pair_hk from link_pair)
    """,
    """
    insert into sat_pair_rules
    select k.pair_hk, ?, k.hashdiff, k.status, k.tick_size, k.step_size, k.min_notional, ?
    from stg_keys k
    left join (
        select pair_hk, hashdiff
        from sat_pair_rules
        qualify row_number() over (partition by pair_hk order by load_ts desc) = 1
    ) cur on cur.pair_hk = k.pair_hk
    where cur.hashdiff is distinct from k.hashdiff
    """,
]


def counts(con: duckdb.DuckDBPyConnection) -> dict[str, int]:
    return {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLES}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()

    load_ts = datetime.now(timezone.utc).replace(tzinfo=None)
    path = str(args.snapshot).replace("'", "''")

    with duckdb.connect(str(args.db)) as con:
        con.execute(DDL.read_text())
        before = counts(con)
        con.begin()
        con.execute(STAGE.format(path=path))
        con.execute(KEYS)
        for sql in INSERTS:
            con.execute(sql, [load_ts, RECORD_SOURCE])
        con.commit()
        after = counts(con)

    print(f"{args.snapshot.name} load_ts={load_ts:%Y-%m-%d %H:%M:%S} UTC")
    for t in TABLES:
        print(f"  {t:<15} +{after[t] - before[t]:<5} total {after[t]}")


if __name__ == "__main__":
    main()
