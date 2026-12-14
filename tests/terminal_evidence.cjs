/* Evidence is derived from recorded replay state, not invented recommendations. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
(async () => {
  const source = fs.readFileSync(path.join(__dirname, '../joefx/static/terminal.js'), 'utf8')
    .replace(/^import .*?;\r?\n/, 'const human = value => String(value); const number = value => String(value); const money = value => String(value);\n');
  const {researchEvidence} = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
  const state = {market: {source: {kind: 'synthetic', label: 'Synthetic test'}, candles: [1, 2]}, paper: {last_decision: null}, kill_switch: false};
  assert.deepEqual(researchEvidence(state).map(row => row.value), ['Synthetic', 'Not evaluated', 'Not sized', 'No entry']);
  state.paper.last_decision = {signal: {side: 'hold', reason: 'No closed-bar setup'}};
  assert.equal(researchEvidence(state)[1].value, 'No setup');
  state.paper.last_decision = {signal: {side: 'buy'}, risk: {accepted: false, volume: 0, risk_budget: .25, reasons: ['Minimum lot exceeds budget']}};
  assert.equal(researchEvidence(state)[2].value, 'Vetoed');
  assert.match(researchEvidence(state)[2].detail, /Minimum lot exceeds budget/);
  assert.equal(researchEvidence(state)[3].value, 'No entry');
  state.paper.last_decision.risk.accepted = true;
  assert.equal(researchEvidence(state)[3].value, 'Paper eligible');
  assert.match(researchEvidence(state)[3].detail, /no broker order authority/);
  state.kill_switch = true;
  assert.equal(researchEvidence(state)[3].value, 'Stop latched');
  console.log('8 research evidence assertions passed');
})().catch(error => {console.error(error);process.exitCode = 1;});
