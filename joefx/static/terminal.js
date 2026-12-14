import {$, node, text, number, money, date, table, human} from './ui.js';

let watchFilter = 'all', watchSignature = '', evidenceSignature = '';
const groups = {major: 'Majors', cross: 'Crosses', metal: 'Metals'};
const sourceName = kind => ({synthetic: 'Synthetic', csv: 'CSV', terminal: 'Terminal'}[kind] || 'No data');

function watchRow(option, data, activeSymbol) {
  const row = node('button', '', 'watch-row'); row.type = 'button';
  row.dataset[data ? 'watchOpen' : 'watchImport'] = option.id;
  row.title = data ? `Open ${option.id} research. Resets paper replay and disarms demo.` : `Import ${option.id} research data`;
  if (option.id === activeSymbol) row.setAttribute('aria-current', 'true');
  const instrument = node('span', '', 'watch-instrument');
  instrument.append(node('strong', option.id), node('small', option.name));
  const coverage = node('span', '', 'watch-data');
  coverage.append(node('span', data ? sourceName(data.kind) : 'Import'), node('small', data ? `${data.bars} bars` : 'No history'));
  row.append(instrument, coverage);
  return row;
}

// This is an explanation of recorded state, never a signal generator.
export function researchEvidence(state) {
  const market = state.market, decision = state.paper.last_decision;
  const risk = decision?.risk, side = decision?.signal?.side;
  return [
    {stage: 'Data', value: sourceName(market.source.kind),
      detail: `${market.candles.length} closed H1 bars. ${market.source.label}`, tone: market.source.kind === 'synthetic' ? 'caution' : ''},
    {stage: 'Setup', value: !decision ? 'Not evaluated' : side === 'hold' ? 'No setup' : `${human(side || 'hold')} setup`,
      detail: decision?.signal?.reason || decision?.reason || 'Step the replay to evaluate a historical closed bar.'},
    {stage: 'Sizing', value: !risk ? 'Not sized' : risk.accepted ? `${number(risk.volume, 2)} lots` : 'Vetoed',
      detail: risk ? `Budget ${money(risk.risk_budget)}. ${risk.reasons?.join(' · ') || `Estimated stop risk ${money(risk.risk_cash)}.`}` : 'A setup is required before risk sizing.',
      tone: risk && !risk.accepted ? 'caution' : ''},
    {stage: 'Decision', value: state.kill_switch ? 'Stop latched' : risk?.accepted ? 'Paper eligible' : 'No entry',
      detail: state.kill_switch ? 'New entries and replay progression are stopped.' : 'Paper research only. This evidence has no broker order authority.',
      tone: state.kill_switch ? 'caution' : risk?.accepted ? 'accepted' : ''}
  ];
}

export function renderWatch(state, force = false) {
  const query = $('#watch-search').value.trim().toLowerCase();
  const signature = JSON.stringify([state.library, state.market.symbol, query, watchFilter]);
  if (!force && signature === watchSignature) return;
  watchSignature = signature;
  const library = new Map(state.library.map(row => [row.symbol, row]));
  text('watch-coverage', `${library.size} / ${state.instrument_options.length} loaded`);
  const list = $('#watch-list'); list.replaceChildren();
  const active = state.instrument_options.find(option => option.id === state.market.symbol &&
    `${option.id} ${option.name}`.toLowerCase().includes(query));
  if (active) {
    list.append(node('h3', 'Active instrument', 'watch-group'));
    list.append(watchRow(active, library.get(active.id), state.market.symbol));
  }
  for (const [group, name] of Object.entries(groups)) {
    const options = state.instrument_options.filter(option => option.id !== active?.id && option.group === group &&
      (watchFilter !== 'loaded' || library.has(option.id)) &&
      `${option.id} ${option.name}`.toLowerCase().includes(query));
    if (!options.length) continue;
    list.append(node('h3', name, 'watch-group'));
    for (const option of options) {
      list.append(watchRow(option, library.get(option.id), state.market.symbol));
    }
  }
  if (!list.childElementCount) list.append(node('p', 'No instruments match. Try a pair code or change the filter.', 'watch-empty'));
}

export function setWatchFilter(value, state) {
  watchFilter = value === 'loaded' ? 'loaded' : 'all';
  for (const button of document.querySelectorAll('[data-watch-filter]')) {
    button.setAttribute('aria-pressed', String(button.dataset.watchFilter === watchFilter));
  }
  renderWatch(state, true);
}

export function renderTerminal(state) {
  renderWatch(state);
  const evidence = researchEvidence(state), signature = JSON.stringify(evidence);
  if (signature !== evidenceSignature) {
    evidenceSignature = signature;
    const target = $('#evidence-chain');
    const openStages = new Set([...target.querySelectorAll('details[open]')].map(item => item.dataset.stage));
    target.replaceChildren();
    evidence.forEach((item, index) => {
      const detail = node('details', '', `evidence-step ${item.tone || ''}`); detail.dataset.stage = item.stage;
      detail.open = openStages.has(item.stage);
      const summary = node('summary'), label = node('span', '', 'evidence-label');
      label.append(node('span', item.stage), node('strong', item.value));
      summary.append(node('span', String(index + 1), 'evidence-index'), label);
      detail.append(summary, node('p', item.detail)); target.append(detail);
    });
  }
  text('terminal-replay-mode', state.agent.automation ? 'Running · historical H1' : 'Paused · historical H1');
  table('dock-paper-trades', 'Closed paper trades · simulated USD', [
    {label: 'Entry (UTC)', value: row => date(row.entry_time, true)},
    {label: 'Side / lots', value: row => `${row.side} / ${row.volume}`},
    {label: 'Entry → exit', value: row => `${number(row.entry_price, state.paper.spec.digits)} → ${number(row.exit_price, state.paper.spec.digits)}`},
    {label: 'Net P/L', value: row => money(row.pnl)},
    {label: 'Exit reason', value: row => human(row.exit_reason)}
  ], [...state.paper.trades].reverse().slice(0, 30), 'No closed paper trades. Step the replay to evaluate setups; risk limits can correctly reject every entry.');
  table('dock-calendar', 'Operator-imported events · UTC', [
    {label: 'Time', value: row => date(row.time)}, {label: 'Currency', value: row => row.currency},
    {label: 'Event', value: row => row.name}, {label: 'Impact', value: row => row.impact}
  ], state.calendar.events.slice(0, 30), 'No events imported. This does not establish that market-moving events are absent.');
}

export function selectDock(key, focus = false) {
  for (const button of document.querySelectorAll('[data-dock]')) {
    const active = button.dataset.dock === key;
    button.setAttribute('aria-selected', String(active)); button.tabIndex = active ? 0 : -1;
    document.getElementById(button.getAttribute('aria-controls')).hidden = !active;
    if (active && focus) button.focus();
  }
}
