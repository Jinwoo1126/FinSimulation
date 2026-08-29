from app.services.poc_game_preparer import prepare_poc_game


def _day(day, close, flow=True):
    return {
        "trade_date": f"2026-08-{day:02d}", "open": close - 100,
        "high": close + 200, "low": close - 200, "close": close,
        "volume": 1_000, "trading_value": 100_000_000,
        "investor_flow": {"retail": 1_000} if flow else {},
        "investor_flow_scope": "stock" if flow else "missing",
    }


class FakeMarketData:
    def load_game_data(self, ticker, start, end):
        return {
            "ticker": ticker, "name": "삼성전자", "previous_close": 9_900,
            "market_days": [_day(1, 10_000), _day(2, 10_100), _day(3, 10_200, False)],
            "quality": {"trading_days": 3, "missing_flow_days": 1,
                        "market_flow_fallback_days": 0},
        }


def test_preparer_keeps_exact_recent_trading_day_limit_and_prior_close(tmp_path):
    game, preparation = prepare_poc_game({
        "ticker": "005930", "start_date": "2026-08-01", "end_date": "2026-08-03",
        "trading_day_limit": 2, "llm_enabled": True,
    }, FakeMarketData(), str(tmp_path))
    assert [day["trade_date"] for day in game["market_days"]] == [
        "2026-08-02", "2026-08-03"]
    assert game["initial_reference_price"] == 10_000
    assert game["market_data_quality"]["trading_days"] == 2
    assert game["settings"]["llm_enabled"] is True
    assert preparation["status"] == "completed"
