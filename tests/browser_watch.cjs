/* Real dataset switching through the watchlist, on isolated research data only. */
const assert = require('node:assert/strict');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.JOEFX_BROWSER_URL || 'http://127.0.0.1:8765';
(async () => {
  const browser = await chromium.launch({channel:process.env.JOEFX_BROWSER_CHANNEL || 'msedge',headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:900}});
    await page.goto(base);await page.waitForSelector('#panels:not([hidden])');
    const before = await page.evaluate(async()=>(await fetch('/api/state')).json());
    assert.equal(before.bridge.connected,false,'Use an isolated unconnected research runtime');
    const target = before.library.find(row=>row.symbol!==before.market.symbol);
    assert.ok(target,'Run the browser smoke suite first to populate two synthetic datasets');
    await page.locator(`[data-watch-open="${target.symbol}"]`).focus();await page.keyboard.press('Enter');
    await page.waitForFunction(symbol=>document.querySelector('#chart-symbol').textContent===symbol,target.symbol);
    await page.locator('#feedback:not([hidden])').waitFor();
    const after = await page.evaluate(async()=>(await fetch('/api/state')).json());
    assert.equal(after.market.symbol,target.symbol);
    assert.equal(after.paper.symbol,target.symbol);
    assert.equal(after.paper.cursor,100);
    assert.equal(after.agent.automation,false);
    assert.equal(after.bridge.armed,null);
    await page.waitForFunction(symbol=>document.activeElement?.dataset.watchOpen===symbol,target.symbol);
    assert.equal(await page.locator('.watch-row[aria-current="true"]').getAttribute('data-watch-open'),target.symbol);
    assert.ok((await page.locator('#evidence-chain').textContent()).includes('Not evaluated'));
    console.log('Watchlist keyboard activation, dataset change, paper reset, disarm and focus retention passed');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
