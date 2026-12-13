import {text, date} from './ui.js';

// Presentation only. A recent quote does not make historical candles live.
export function quoteStatus(bridge, now = Date.now(), maxAgeSeconds = 15) {
  if (!bridge?.connected || !bridge.quote) {
    return {label: 'Not connected', detail: 'Connect a terminal to observe bid and ask.'};
  }
  const age = (now - Date.parse(bridge.quote.time)) / 1000;
  if (!Number.isFinite(age) || age < -2) {
    return {label: 'Timestamp unverified', detail: 'Check the terminal timestamp and computer clock.'};
  }
  if (age > Math.min(15, maxAgeSeconds)) {
    return {label: 'Stale quote', detail: `Last tick ${Math.floor(age)}s ago. Observation only.`};
  }
  return {label: 'Recent quote', detail: `${bridge.spec?.symbol || 'Terminal'} · tick ${Math.max(0, Math.floor(age))}s ago · observation only`};
}

export function renderDesk(state, now = Date.now()) {
  text('desk-library-count', state.library?.length ?? 0);
  text('desk-instrument', `${state.market.symbol} / H1`);
  const last = state.market.candles.at(-1);
  const source = state.market.source.kind === 'synthetic' ? 'Synthetic example' :
    state.market.source.kind === 'csv' ? 'Imported CSV' : 'Imported terminal history';
  text('desk-data-context', `${source} · ${state.market.candles.length} bars · ends ${date(last?.time)}`);
  const status = quoteStatus(state.bridge, now, state.policy.max_quote_age_seconds);
  text('desk-feed-status', status.label);
  text('desk-feed-detail', status.detail);
}

export function renderClock(now = new Date()) {
  text('desk-clock', new Intl.DateTimeFormat('en-GB', {
    timeZone: 'UTC', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'
  }).format(now));
}
