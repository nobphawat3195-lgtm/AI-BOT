// Every AUTO 1 branch can use the site: branch details, the one phone number, and the look picker.
//   node tests/branch-look.test.js     (Playwright; serves the repo itself)
// Served over http on purpose: Chromium sometimes loses file:// localStorage on a reload, http never did.
'use strict';
const fs = require('fs');
const path = require('path');
let chromium;
for(const p of ['playwright', '/opt/node22/lib/node_modules/playwright']){
  try{ ({ chromium } = require(p)); break; }catch(e){}
}
if(!chromium){ console.log('Playwright not found: skipped'); process.exit(0); }
const ROOT = path.join(__dirname, '..');
const TYPES = { '.html':'text/html', '.webp':'image/webp', '.mp4':'video/mp4', '.js':'text/javascript' };
const server = require('http').createServer((q, r) => {
  const f = path.join(ROOT, path.normalize(decodeURIComponent(q.url.split('?')[0])));
  if(!f.startsWith(ROOT) || !fs.existsSync(f)){ r.statusCode = 404; return r.end(); }
  r.setHeader('content-type', TYPES[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r);
});
const url = f => `http://localhost:${server.address().port}/${f}`;
let pass = 0, fail = 0;
const ok = (c, m) => { if(c) pass++; else { fail++; console.log('  ✗ ' + m); } };

(async () => {
  await new Promise(res => server.listen(0, res));
  const browser = await chromium.launch();
  const errors = [];
  // seed: localStorage before the first load; the intro is marked as already played
  const open = async (seed = {}, file = 'quotation.html') => {
    const ctx = await browser.newContext({ viewport:{ width:1180, height:820 } });
    const page = await ctx.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await page.addInitScript(s => {
      const d = new Date(), z = n => String(n).padStart(2, '0');
      localStorage.setItem('auto1IntroDay', `${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())}`);
      if(!localStorage.getItem('seeded')){ localStorage.setItem('seeded', '1'); for(const k in s) localStorage.setItem(k, JSON.stringify(s[k])); }
    }, seed);
    await page.goto(url(file)); await page.waitForTimeout(500);
    return page;
  };
  const q0 = async () => { const a = await open(); await a.evaluate(() => showView('settings')); const h = await a.isHidden('#lookPhotoRow'); await a.context().close(); return h; };
  const sheet = p => p.evaluate(() => { buildPrintSheet(); return document.getElementById('printSheet').textContent; });

  // no page shows the first branch to a new device
  for(const f of ['quotation.html', 'lite.html', 'guide.html']){
    const p = await open({}, f);
    const t = await p.evaluate(() => document.body.innerText + [...document.querySelectorAll('input,textarea')].map(e => e.value).join(' '));
    ok(!/ฟิวเจอร์|รังสิต|future park|025508104/i.test(t), f + ' still names one branch');
    await p.context().close();
  }

  // a new branch fills in its details once
  const p = await open();
  ok(await p.evaluate(() => !document.getElementById('branchNudge').hidden), 'home must ask a new device for its branch');
  await p.evaluate(() => showView('settings'));
  await p.fill('#bfBranch', 'สาขาบางนา'); await p.fill('#bfPhone', '02-111-2222'); await p.fill('#bfAddress', '1 ถนนบางนา');
  let t = await sheet(p);
  ok(t.includes('สาขาบางนา') && t.includes('02-111-2222') && t.includes('1 ถนนบางนา'), 'branch details must reach the printed sheet');
  ok(await p.evaluate(() => document.getElementById('heroBranch').textContent) === 'AUTO 1 · สาขาบางนา', 'home shows the branch');
  ok(await p.evaluate(() => document.getElementById('branchNudge').hidden), 'the reminder goes away');
  await p.fill('#bfPhone', '02-333-4444');
  t = await sheet(p);
  ok(t.includes('02-333-4444') && !t.includes('02-111-2222'), 'changing the phone replaces the printed one');
  await p.waitForTimeout(1500); await p.reload(); await p.waitForTimeout(500);
  ok(await p.inputValue('#bfBranch') === 'สาขาบางนา' && await p.inputValue('#bfPhone') === '02-333-4444', 'details survive a reload');
  // the header of the quotation form is the same number
  await p.evaluate(() => { const e = document.getElementById('shopBranchPhone'); e.textContent = '02-555-6666'; e.dispatchEvent(new Event('input', { bubbles:true })); });
  ok((await sheet(p)).includes('02-555-6666') && await p.inputValue('#bfPhone') === '02-555-6666', 'editing the header phone updates the sheet and the settings');

  // the look: switching never loses the quotation in progress
  await p.evaluate(() => { items = [Object.assign(blankRow(), { name:'งานค้าง' })]; renderItems(); showView('settings'); });
  const state = () => p.evaluate(() => ({
    look: bgLook(), on: document.querySelector('.look-opt[aria-pressed="true"]').dataset.look,
    film: document.querySelector('.hero-film').getAttribute('src') || '', poster: document.querySelector('.hero-film').getAttribute('poster') || '',
    hasFilm: document.querySelector('.hero').classList.contains('has-film'), root: document.getElementById('liveBg').className, item: items[0].name }));
  await p.waitForTimeout(600);
  for(const l of ['shop3d', 'lift', 'oil', 'shop', 'suspension', 'wheel3d']){
    await p.click(`.look-opt[data-look=${l}]`); await p.waitForTimeout(200);
    const s = await state();
    ok(s.look === l && s.on === l && (['shop3d', 'lift', 'suspension', 'wheel3d'].includes(l) ? s.film.includes(l) : !s.film) && s.poster.includes(l), `look ${l}: ${JSON.stringify(s)}`);
  }
  await p.click('.look-opt[data-look=plain]'); await p.waitForTimeout(200);
  let s = await state();
  ok(s.look === 'plain' && !s.film && !s.hasFilm && /bg-plain/.test(s.root), 'plain: ' + JSON.stringify(s));
  await p.setInputFiles('#lookFile', path.join(ROOT, 'assets/bg/auto1-oil.webp')); await p.waitForTimeout(900);
  s = await state();
  ok(s.look === 'photo' && !s.film && s.poster.startsWith('data:image/jpeg') && s.hasFilm && /bg-custom/.test(s.root), 'photo look');
  ok(await p.evaluate(() => localStorage.getItem('auto1BgPhoto').length) < 560000, 'the stored photo stays small');
  ok(s.item === 'งานค้าง', 'the quotation in progress is kept');
  // backup → a new device
  const draft = await p.evaluate(() => ({ app:'AUTO1-quotation', history:[], draft: collectState(), prefs:{ liveBg: readJSON(LB_KEY), bgPhoto: bgPhoto() } }));
  const n = await open();
  await n.evaluate(d => mergeBackup(d), draft); await n.waitForTimeout(1500); await n.reload(); await n.waitForTimeout(500);
  ok(await n.inputValue('#bfBranch') === 'สาขาบางนา' && await n.evaluate(() => bgLook()) === 'photo', 'backup carries the branch and the photo');
  // restoring from a file shows the look at once, without reopening the page
  const m = await open();
  await m.setInputFiles('#backupFile', { name:'b.json', mimeType:'application/json', buffer: Buffer.from(JSON.stringify(draft)) });
  await m.waitForTimeout(600);
  ok(await m.evaluate(() => document.querySelector('.look-opt[aria-pressed="true"]').dataset.look) === 'photo' && await m.inputValue('#bfBranch') === 'สาขาบางนา', 'an in-app restore applies at once');
  ok(await m.isHidden('#lookPhotoRow') === (await m.isHidden('#lookCard')), 'photo buttons follow the photo');
  ok(await q0(), 'photo buttons are hidden without a photo');
  await p.click('#lookRemove'); await p.waitForTimeout(200);
  ok((await state()).look === 'shop3d', 'removing the photo returns to the cover');
  await p.click('.look-tone[data-tone=dark]');
  ok(await p.evaluate(() => document.documentElement.dataset.theme) === 'dark', 'tone button');
  const tone = () => p.evaluate(() => { const d = document.documentElement.dataset; return [d.theme, d.brand || '', getComputedStyle(document.querySelector('.topnav')).backgroundColor, localStorage.getItem('auto1UiTheme')].join(); });
  await p.click('.look-tone[data-tone=auto1]');
  ok(await tone() === 'light,auto1,rgb(29, 86, 167),auto1', 'AUTO1 tone: blue bar, saved');
  await p.reload(); await p.waitForTimeout(300);
  ok(await tone() === 'light,auto1,rgb(29, 86, 167),auto1', 'AUTO1 tone survives a reload');
  await p.evaluate(() => applyTheme('light'));
  ok((await tone()).startsWith('light,,'), 'the pearl and gold tone is still there');
  const fresh = await open();
  ok(await fresh.evaluate(() => uiTone()) === 'auto1', 'a device that never chose opens in the AUTO1 tone');
  await fresh.evaluate(() => applyTheme('dark')); await fresh.reload(); await fresh.waitForTimeout(300);
  ok(await fresh.evaluate(() => uiTone()) === 'dark', 'a saved dark tone is kept');
  await fresh.evaluate(() => applyTheme('auto1'));
  // the shop is changed on the settings page only
  await fresh.evaluate(() => showView('quote'));
  ok(await fresh.isHidden('#shopTaxId') && await fresh.isVisible('#shopSummary') && !(await fresh.$('#view-quote [contenteditable=true]')), 'the quotation form only shows the shop');
  await fresh.click('#shopFold'); await fresh.waitForTimeout(300);
  await fresh.fill('#bfName', 'AUTO 1 ทดสอบ'); await fresh.fill('#bfBranch', 'สาขา <b>เอ</b>'); await fresh.fill('#bfTax', '123');
  ok((await fresh.textContent('#bfStatus')).includes('ไม่ถูกต้อง'), 'a wrong tax number is flagged in settings');
  ok(await fresh.textContent('#shopName') === 'AUTO 1 ทดสอบ' && (await fresh.textContent('#shopSummary')).includes('สาขา <b>เอ</b>'), 'settings reach the form, as plain text');

  for(const old of ['auto', 'workshop']){
    const o = await open({ auto1LiveBg: { look: old } });
    ok(await o.evaluate(() => bgLook()) === 'shop3d', `an older saved look "${old}" opens on the cover film`);
  }

  // devices already in use keep what they had
  let q = await open({ autoPartsQuotationDraft: { shopBranch:'สาขาฟิวเจอร์รังสิต', shopBranchPhone:'025508104', shopPhone:'', shopAddress:'ที่อยู่เดิม', shopLegalName:'บริษัทเดิม' } });
  t = await sheet(q);
  ok(t.includes('สาขาฟิวเจอร์รังสิต') && t.includes('025508104') && t.includes('ที่อยู่เดิม') && t.includes('บริษัทเดิม'), 'an existing branch is unchanged');
  q = await open({ autoPartsQuotationDraft: { shopBranch:'สาขาฟิวเจอร์รังสิต' } });
  ok((await sheet(q)).includes('94/6'), 'a draft older than the address field keeps its address');
  const lite = await open({ autoPartsQuotationDraft: { shopBranchPhone:'02-999-0000', shopAddress:'ที่อยู่สาขา' } }, 'lite.html');
  ok(await lite.inputValue('#sPhone') === '02-999-0000' && await lite.inputValue('#sAddr') === 'ที่อยู่สาขา', 'LITE picks up the branch of this device');

  ok(!errors.length, 'page errors: ' + errors.join(' | '));
  await browser.close(); server.close();
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
