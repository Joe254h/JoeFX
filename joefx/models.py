from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, Field, StrictBool, field_validator, model_validator

from .core import INSTRUMENTS, Account, Candle, FiniteModel, Quote, SymbolSpec, utc_time, canonical_symbol


def _registry_symbol(value: str) -> str:
    if value not in INSTRUMENTS:
        raise ValueError(f'symbol must be one of the {len(INSTRUMENTS)} canonical registry instruments')
    return value


# A canonical research symbol such as EURUSD, USDJPY, GBPAUD or XAGUSD.
ResearchSymbol = Annotated[str, AfterValidator(_registry_symbol)]


class BacktestRequest(FiniteModel):
    strategy: Literal['trend','breakout','reversion'] = 'trend'
    starting_cash: float = Field(default=50, ge=1, le=100_000_000)
    symbol: ResearchSymbol | None = None
    spread_pips: float | None = Field(default=None, ge=0, le=50)
    slippage_pips: float | None = Field(default=None, ge=0, le=50)
    spread_price: float | None = Field(default=None, ge=0, le=100)
    slippage_price: float | None = Field(default=None, ge=0, le=100)
    commission_per_lot: float = Field(default=7, ge=0, le=100)
    risk_pct: float = Field(default=.5, gt=0, le=2)


class MarketImport(FiniteModel):
    csv: str = Field(min_length=1, max_length=1_800_000)
    symbol: ResearchSymbol = 'EURUSD'
    spec: SymbolSpec | None = None

    @model_validator(mode='after')
    def matching_spec(self):
        if self.spec and (canonical_symbol(self.spec.symbol) != self.symbol or self.spec.tick_value_currency not in ('ACCOUNT','USD')):
            raise ValueError('CSV contract metadata must match the selected USD research instrument')
        return self


class MarketSample(FiniteModel):
    symbol: ResearchSymbol


class ForecastRequest(FiniteModel):
    symbol: ResearchSymbol | None = None
    horizon: int = Field(default=24, ge=1, le=48)
    samples: int = Field(default=16, ge=2, le=64)


class ForecastEvaluateRequest(FiniteModel):
    symbol: ResearchSymbol | None = None
    horizon: int = Field(default=12, ge=1, le=48)
    samples: int = Field(default=8, ge=2, le=64)
    cuts: int = Field(default=8, ge=2, le=30)


class ScanRequest(FiniteModel):
    equity: float | None = Field(default=None, ge=1, le=100_000_000)
    include_backtests: StrictBool = True
    symbols: list[ResearchSymbol] | None = Field(default=None, max_length=40)


class SizeRequest(FiniteModel):
    symbol: ResearchSymbol | None = None
    equity: float | None = Field(default=None, gt=0, le=100_000_000)
    stop_atr: float = Field(default=2, ge=.25, le=10)
    side: Literal['buy', 'sell'] = 'buy'


class DatasetRequest(FiniteModel):
    symbol: ResearchSymbol


class AgentRequest(FiniteModel):
    message: str = Field(min_length=1, max_length=2000)


class NewsRequest(FiniteModel):
    headline: str = Field(min_length=3, max_length=500)
    source: str = Field(min_length=1, max_length=100)
    currencies: list[Literal['USD','EUR','GBP','JPY','CHF','AUD','CAD','NZD','XAU','XAG']] | None = None


class PaperReset(FiniteModel):
    equity: float = Field(default=50, ge=1, le=100_000_000)


class AutomationRequest(FiniteModel):
    enabled: StrictBool


class EmergencyReset(FiniteModel):
    confirmation: Literal['RESET LOCAL STOP']


class ArmRequest(FiniteModel):
    account_id: str = Field(min_length=1, max_length=100)
    platform: Literal['MT4','MT5']
    server: str = Field(min_length=1, max_length=120)
    symbol: str | None = Field(default=None, min_length=1, max_length=32)
    confirmation: Literal['ARM DEMO']


class Position(FiniteModel):
    ticket: str = Field(min_length=1, max_length=40)
    symbol: str = Field(min_length=1, max_length=32)
    side: Literal['buy','sell','pending']
    volume: float = Field(gt=0, le=1e9)
    stop_loss: float = Field(ge=0, le=1e9)
    comment: str = Field(default='', max_length=100)
    magic: int = 0


class HistoryEntry(FiniteModel):
    ticket: str = Field(min_length=1, max_length=40)
    symbol: str = Field(min_length=1, max_length=32)
    comment: str = Field(default='', max_length=100)
    status: Literal['filled','closed','rejected','canceled','unknown']
    side: Literal['buy','sell','pending']
    magic: int


class Snapshot(FiniteModel):
    protocol: Literal[1]
    account: Account
    spec: SymbolSpec
    quote: Quote
    positions: list[Position] = Field(default_factory=list, max_length=1000)
    candles: list[Candle] = Field(min_length=60, max_length=1000)
    history: list[HistoryEntry] = Field(default_factory=list, max_length=2000)
    execution_enabled: StrictBool = False

    @model_validator(mode='after')
    def closed_order(self):
        if self.account.platform not in ('MT4','MT5'):
            raise ValueError('Native snapshots require MT4 or MT5')
        if any(a.time >= b.time for a,b in zip(self.candles,self.candles[1:])):
            raise ValueError('Snapshot candle times must be strictly increasing')
        if any((b.time-a.time).total_seconds()<3600 for a,b in zip(self.candles,self.candles[1:])):
            raise ValueError('Snapshot candles must be closed H1 bars, not a shorter timeframe')
        return self


class AckRequest(FiniteModel):
    intent_id: str = Field(min_length=8, max_length=64)
    account_id: str = Field(min_length=1, max_length=100)
    platform: Literal['MT4','MT5']
    server: str = Field(min_length=1, max_length=120)
    status: Literal['filled','rejected','unknown']
    ticket: str = Field(default='', max_length=40)
    retcode: int = 0
    message: str = Field(default='', max_length=300)


class CalendarEvent(FiniteModel):
    name: str = Field(min_length=1, max_length=150)
    time: datetime
    currency: Literal['USD','EUR','GBP','JPY','CHF','AUD','CAD','NZD']
    impact: Literal['high','medium','low']
    actual: float | None = Field(default=None, ge=-1e12, le=1e12)
    forecast: float | None = Field(default=None, ge=-1e12, le=1e12)
    previous: float | None = Field(default=None, ge=-1e12, le=1e12)
    source_url: str = Field(min_length=1, max_length=500)

    _utc = field_validator('time', mode='before')(utc_time)

    @field_validator('source_url')
    @classmethod
    def public_link(cls, value):
        parsed=urlsplit(value)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Provide an HTTPS source link without credentials')
        return value


class CalendarImport(FiniteModel):
    events: list[CalendarEvent] = Field(max_length=200)
