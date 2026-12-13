CREATE TABLE IF NOT EXISTS hub_asset (
    asset_hk      VARCHAR PRIMARY KEY,
    asset_code    VARCHAR NOT NULL,
    load_ts       TIMESTAMP NOT NULL,
    record_source VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS hub_exchange (
    exchange_hk   VARCHAR PRIMARY KEY,
    exchange_code VARCHAR NOT NULL,
    load_ts       TIMESTAMP NOT NULL,
    record_source VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS hub_pair (
    pair_hk       VARCHAR PRIMARY KEY,
    exchange_code VARCHAR NOT NULL,
    symbol        VARCHAR NOT NULL,
    load_ts       TIMESTAMP NOT NULL,
    record_source VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS link_pair (
    link_pair_hk   VARCHAR PRIMARY KEY,
    pair_hk        VARCHAR NOT NULL,
    base_asset_hk  VARCHAR NOT NULL,
    quote_asset_hk VARCHAR NOT NULL,
    exchange_hk    VARCHAR NOT NULL,
    load_ts        TIMESTAMP NOT NULL,
    record_source  VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS sat_pair_rules (
    pair_hk       VARCHAR NOT NULL,
    load_ts       TIMESTAMP NOT NULL,
    hashdiff      VARCHAR NOT NULL,
    status        VARCHAR,
    tick_size     DECIMAL(38, 18),
    step_size     DECIMAL(38, 18),
    min_notional  DECIMAL(38, 18),
    record_source VARCHAR NOT NULL,
    PRIMARY KEY (pair_hk, load_ts)
);
