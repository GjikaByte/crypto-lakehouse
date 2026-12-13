select
    s.symbol,
    list_filter(s.filters, lambda f: f.filterType = 'PRICE_FILTER')[1].tickSize as tick_size,
    list_filter(s.filters, lambda f: f.filterType = 'LOT_SIZE')[1].stepSize as step_size,
    list_filter(s.filters, lambda f: f.filterType = 'NOTIONAL')[1].minNotional as min_notional
from (
    select unnest(symbols) as s
    from read_json('data/bronze/exchange_info/*144602Z.json', maximum_object_size = 100000000)
)
where s.symbol = 'BTCUSDT';
