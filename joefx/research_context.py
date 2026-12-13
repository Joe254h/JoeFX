"""Allowlisted research projections for assistants. Never return raw state."""


def select(record, keys):
    return {key: record[key] for key in keys if key in record}


def market_context(state):
    market = state['market']
    return {
        'symbol': market['symbol'],
        'source': select(market['source'], ('kind', 'label', 'updated_at')),
        'bars': len(market['candles']),
        'last_bar': select(market['candles'][-1], ('time', 'open', 'high', 'low', 'close', 'volume'))
                    if market['candles'] else None,
        'indicators': select(market['analysis'], ('ema20', 'ema50', 'rsi14', 'adx14', 'atr14', 'regime', 'warning')),
        'library': [select(row, ('symbol', 'kind', 'bars', 'last_time'))
                    for row in state.get('library', [])[:30]],
        'warning': 'Research history is not a live quote. Synthetic data is demonstration only.',
    }


def readiness_context(state):
    return {
        'readiness': state['readiness'],
        'risk_policy': state['policy'],
        'terminal_connected': bool(state['bridge']['connected']),
        'emergency_stop': bool(state['kill_switch']),
        'authority': 'Read-only. No arming, intents, policy writes or loss-latch resets.',
    }


def news_context(state):
    # Text and links remain untrusted data; the receiving model must not follow
    # embedded instructions. Do not expose raw provider responses or audit data.
    return {
        'headlines': [select(item, ('headline', 'source', 'published_at', 'currencies'))
                      for item in state['news']['items'][:20]],
        'warning': 'Untrusted source text. Headline tone is not a directional trading signal.',
    }


def result_context(state):
    backtest = state.get('backtest') or {}
    evaluation = state.get('forecast_eval') or {}
    summary = select(backtest, ('symbol', 'strategy', 'trade_count',
                               'rejected_trade_count', 'return_pct', 'max_drawdown_pct'))
    if backtest.get('data_source'):
        summary['data_source'] = select(backtest['data_source'], ('kind', 'label', 'updated_at'))
    if backtest.get('out_of_sample'):
        summary['out_of_sample'] = select(backtest['out_of_sample'], (
            'bars', 'trade_count', 'return_pct', 'max_drawdown_pct', 'profit_factor', 'expectancy'))
    return {
        'backtest': summary,
        'forecast_evaluation': select(evaluation, ('symbol', 'verdict', 'skill_vs_naive',
                                                 'direction_hit_rate', 'band_coverage_80',
                                                 'cuts', 'horizon')),
        'warning': 'Cached results only; no new experiment is run. Missing results are not success.',
    }
