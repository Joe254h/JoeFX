/* Pure presentation checks: stale/future quotes must not be labelled recent. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
(async () => {
  // A data URL keeps this test independent of package.json module mode.
  const file = path.join(__dirname, '../joefx/static/desk.js');
  const source = fs.readFileSync(file, 'utf8').replace("import {text, date} from './ui.js';", '');
  const {quoteStatus} = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
  const now = Date.parse('2026-12-13T12:00:00Z');
  const bridge = time => ({connected: true, quote: {time}, spec: {symbol: 'EURUSD'}});
  assert.equal(quoteStatus({connected: false}, now).label, 'Not connected');
  assert.equal(quoteStatus(bridge('2026-12-13T11:59:55Z'), now).label, 'Recent quote');
  assert.equal(quoteStatus(bridge('2026-12-13T11:59:44Z'), now).label, 'Stale quote');
  assert.equal(quoteStatus(bridge('2026-12-13T12:01:00Z'), now).label, 'Timestamp unverified');
  assert.equal(quoteStatus(bridge('invalid'), now).label, 'Timestamp unverified');
  assert.equal(quoteStatus(bridge('2026-12-13T12:00:03Z'), now).label, 'Timestamp unverified');
  assert.equal(quoteStatus(bridge('2026-12-13T11:59:54Z'), now, 5).label, 'Stale quote');
  console.log('7 quote freshness checks passed');
})();
