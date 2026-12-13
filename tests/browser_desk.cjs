/* Read-only presentation fixtures: freshness, provenance and data navigation. */
const assert = require('node:assert/strict');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.JOEFX_BROWSER_URL || 'http://127.0.0.1:8765';
(async () => {
  const browser = await chromium.launch({channel: process.env.JOEFX_BROWSER_CHANNEL || 'msedge', headless: true});
  try {
    const context = await browser.newContext({viewport: {width: 1440, height: 1000}});
    const page = await context.newPage();
    await page.goto(base);
    await page.waitForSelector('#panels:not([hidden])');
    const fixture = await page.evaluate(async () => (await fetch('/api/state')).json());
    const posts = [];
    fixture.bridge.connected = true;
    fixture.bridge.quote = {time: new Date(Date.now() - 12000).toISOString(), bid: 1.08, ask: 1.081};
    // Reuse the disconnected presentation elsewhere; the desk alone is under test.
    await context.route(`${base}/api/**`, async route => {
      if (route.request().method() !== 'GET') {posts.push(route.request().url());return route.abort();}
      if (new URL(route.request().url()).pathname === '/api/state') {
        return route.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify(fixture)});
      }
      return route.continue();
    });
    // Test the pure presentation renderer with real modules, without inventing
    // a full terminal account or uploading a broker snapshot.
    const recent = await page.evaluate(async data => {
      const {renderDesk} = await import('/static/desk.js');
      renderDesk(data);
      return document.querySelector('#desk-feed-status').textContent;
    }, fixture);
    assert.equal(recent, 'Recent quote');
    fixture.bridge.quote.time = new Date(Date.now() - 60000).toISOString();
    const stale = await page.evaluate(async data => {
      (await import('/static/desk.js')).renderDesk(data);
      return document.querySelector('#desk-feed-status').textContent;
    }, fixture);
    assert.equal(stale, 'Stale quote');
    assert.match(await page.locator('#desk-data-context').textContent(), /Synthetic example/);
    assert.match(await page.locator('#desk-clock').textContent(), /^\d{2}:\d{2}:\d{2}$/);
    // Disconnected fixture is valid for all normal renders during navigation.
    fixture.bridge.connected = false;
    await page.getByRole('button', {name: 'Manage research data', exact: true}).click();
    await page.getByRole('heading', {name: 'Strategy lab', exact: true}).waitFor();
    assert.equal(posts.length, 0);
    console.log('Desk freshness, source, UTC clock and data navigation passed; no POSTs');
  } finally {await browser.close();}
})().catch(error => {console.error(error);process.exitCode = 1;});
