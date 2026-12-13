# crypto-lakehouse

Lakehouse on public Binance spot market data: raw snapshots in a bronze layer, a data vault for
integration, Delta tables and marts on top. Python, DuckDB, delta-rs; PySpark for distributed workloads.

All data comes from Binance's public, keyless endpoints (`data-api.binance.vision`) and
`data.binance.vision` dumps. Download scripts are in the repo; data is not.

## Setup

```bash
python -m venv venv
source venv/Scripts/activate        # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

## Market metadata vault

Market reference data (assets, exchange, trading pairs and their trading rules) modelled as a data vault
from `GET /api/v3/exchangeInfo` snapshots.

| Table            | Type      | Business key / content                                        |
|------------------|-----------|---------------------------------------------------------------|
| `hub_asset`      | hub       | asset code (`BTC`)                                            |
| `hub_exchange`   | hub       | exchange code (`binance`)                                     |
| `hub_pair`       | hub       | exchange + symbol (`binance\|BTCUSDT`)                         |
| `link_pair`      | link      | pair → base asset, quote asset, exchange                      |
| `sat_pair_rules` | satellite | status, tick size, step size, min notional, keyed by `(pair_hk, load_ts)` |

```bash
python scripts/download_exchange_info.py
python scripts/load_vault.py data/bronze/exchange_info/<snapshot>.json
```

**Design decisions**

- **Bronze is immutable.** Responses are stored byte-for-byte with a UTC timestamp in the file name;
  files are opened in exclusive-create mode and never overwritten.
- **Insert-only vault.** Hubs and links insert unseen keys only. The satellite inserts a row only when the
  `hashdiff` differs from the key's latest version, so history is kept without updates.
- **Deterministic hash keys.** `sha256` of the business key (DuckDB's `hash()` is not stable across
  versions). Hubs, links and satellites have no lookups between them and can load in parallel.
- **Change detection per key, not per file.** Two snapshots minutes apart differ byte-wise (`serverTime`)
  while no market changed; the hashdiff covers only the tracked attributes.
- **Exact numerics.** Binance sends prices and sizes as strings; they are cast to `DECIMAL(38,18)`.
  Floating-point rounding would produce false changes in the hashdiff.
- **Idempotent, atomic loads.** Staging and inserts run in one transaction; reloading a snapshot inserts nothing.
- **Large single-object JSON.** The response is one ~18 MB object, above DuckDB's default
  `maximum_object_size` (16 MB); the reader limit is raised explicitly.

**Result** on two snapshots six minutes apart:

| Load       | hub_asset | hub_exchange | hub_pair | link_pair | sat_pair_rules |
|------------|----------:|-------------:|---------:|----------:|---------------:|
| snapshot 1 |       892 |            1 |     3768 |      3768 |           3768 |
| snapshot 2 |         0 |            0 |        0 |         0 |              0 |

**Known limitations**

- Loads must run in snapshot order; an out-of-order load records the wrong latest version.
- A delisted pair is not end-dated: absence from a snapshot is not recorded yet.

References: [exchangeInfo](https://developers.binance.com/en/docs/products/spot/rest-api/general#exchange-info) ·
[symbol filters](https://developers.binance.com/en/docs/products/spot/filters) ·
[DuckDB JSON](https://duckdb.org/docs/2.0/data/json/loading_json.html) ·
[DuckDB unnest](https://duckdb.org/docs/2.0/sql/query_syntax/unnest.html)
