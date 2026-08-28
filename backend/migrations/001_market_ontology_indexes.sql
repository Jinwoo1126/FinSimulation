-- FinSimulation market ontology support (review/apply later on FINVERSE).
-- This file is intentionally not executed by the application.
-- Run outside a transaction in a maintenance window because of CONCURRENTLY.

CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_market_price_daily_ticker_date
    ON market.price_daily (ticker, trade_date);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_market_price_daily_market_date
    ON market.price_daily (market, trade_date);

CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_market_investor_flow_target_date
    ON market.investor_flow_daily (target_type, target, trade_date, investor);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_market_foreign_holding_ticker_date
    ON market.foreign_holding_daily (ticker, trade_date);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_market_index_name_date
    ON market.index_daily (idx_name, trade_date);

CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_core_economic_observation_period
    ON core.economic_observation (period_start, external_series_id);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_psychology_sentiment_daily_date
    ON psychology.sentiment_daily (sentiment_date);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_events_news_tickers_published
    ON events.news USING GIN (tickers);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_events_news_published
    ON events.news (published_at);

COMMENT ON INDEX ix_market_price_daily_ticker_date IS
    'Ontology adapter: Security -> PriceObservation point-in-time lookup';
COMMENT ON INDEX ix_market_investor_flow_target_date IS
    'Ontology adapter: Security -> InvestorFlow point-in-time lookup';
