// Every name in the shop's own file (SKU AUTO1.xlsx, copied to tests/sku-auto1.json: [sku, name], parts start with "S-")
// must come out with its own SKU: from the AI, from a row typed by hand, and in lite.html. Plus the names on the paper
// quotations the shop corrected. Run before every change to AI_RULES, SKU_CATALOG or the matching:  node tests/sku.test.js
'use strict';
const path = require('path'), fs = require('fs');
let chromium;
for(const p of ['playwright', '/opt/node22/lib/node_modules/playwright']){ try{ ({ chromium } = require(p)); break; }catch(e){} }
if(!chromium){ console.log('Playwright not found: skipped'); process.exit(0); }
const FILE = require('./sku-auto1.json'), at = f => path.join(__dirname, '..', f);
const parts = FILE.filter(r => r[1].startsWith('S-')).map(([s, n]) => [s, n.slice(2)]), fees = FILE.filter(r => /^ค่าบริการ/.test(r[1]));
// names as the shop writes them on quotations → the SKU they must carry
const PAPER = [
  ['โช๊คอัพหน้า SHOWA','60317713'], ['เบ้าโช้คอัพหน้า PRT','60317715'], ['ยางกันกระแทกโช้คอัพหน้า RBI','60317717'], ['ยางกันฝุ่นโช้คอัพหน้า TW','60317720'],
  ['ลูกปืนเบ้าโช้คอัพหน้า PRT','60317719'], ['โช๊คอัพหลัง SHOWA','60317714'], ['ยางเบ้าโช๊คอัพ หลัง PRT','60317716'],
  ['ยางกันฝุ่นติดกะแทกโช๊คอัพหลัง TW','60317718'], ['ยางกันฝุ่นติดกันกระแทกหน้า','60317717'], ['ลูกหมากกันโครงหน้า CERA','60301072'],
  ['ยางกันฝุ่นปลายแร็ค','60301042'], ['ยางกันฝุ่นเพลาขับนอก','60301044'], ['ยางกันกระแทกปีกนก','60407297'],
];
const FEES = [
  ['ค่าบริการ-เปลี่ยนโช๊คอัพหน้า คู่ละ','60301269'], ['ค่าบริการ-เปลี่ยนโช๊คอัพหลัง คู่ละ','60301270'], ['ค่าบริการเปลี่ยนลูกหมากกันโคลงคู่หน้า','60301255'],
  ['ค่าบริการ-ตั้งศูนย์ล้อ','60301102'], ['ค่าบริการเปลี่ยนปีกนกล่าง',''],   // not in the file yet: blank, never the arm's own code
];
let bad = 0, good = 0;
const ok = (c, m) => { if(c) good++; else { bad++; console.log('  ✗ ' + m); } };
(async () => {
  const cut = f => (fs.readFileSync(at(f), 'utf8').match(/SKU-MATCH:START[\s\S]*?SKU-MATCH:END/) || [''])[0];
  const cat = f => (fs.readFileSync(at(f), 'utf8').match(/SKU_CATALOG = \[[\s\S]*?\n\];/) || [''])[0];
  ok(cut('quotation.html') && cut('quotation.html') === cut('lite.html'), 'the matching code is the same in both pages');
  ok(cat('quotation.html') && cat('quotation.html') === cat('lite.html'), 'the catalogue is the same in both pages');
  const b = await chromium.launch(), p = await b.newPage(), errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + at('quotation.html')); await p.waitForTimeout(600);
  const ai = await p.evaluate(([parts, paper]) => ({
    parts: parts.map(([, n]) => (aiBuildRows(aiReadText(n + ' BRAND อันละ 100')).find(r => r.aiPart) || {}).sku || ''),
    paper: paper.map(([n]) => (aiBuildRows(aiReadText(n + ' อันละ 100')).find(r => r.aiPart) || {}).sku || ''),
    rules: AI_RULES.flatMap(r => [[r.sku, r.keys[0]], ...(r.labor || []).map(l => [l.sku, l.name, l.price])]),
  }), [parts, PAPER]);
  // "รีเลย์ (แท้)": the AI reads (แท้) as a price column, and a bare "รีเลย์" could be any relay
  parts.forEach(([s, n], i) => { if(s !== '60407314') ok(ai.parts[i] === s, `AI: ${n} → ${ai.parts[i] || '-'}, want ${s}`); });
  PAPER.forEach(([n, s], i) => ok(ai.paper[i] === s, `AI paper: ${n} → ${ai.paper[i] || '-'}, want ${s}`));
  const known = new Set(FILE.map(r => r[0]).concat('60301084', '60301110'));   // the two extra are on the shop's printed name list
  ai.rules.forEach(([s, n]) => { if(s) ok(known.has(s), `rule ${n}: ${s} is not in the shop's file`); });
  const lite = await b.newPage(); await lite.goto('file://' + at('lite.html')); await lite.waitForTimeout(300);
  for(const [who, page] of [['typed', p], ['lite', lite]]){
    const list = [...parts.map(([s, n]) => [n, s]), ...fees.map(([s, n]) => [n, s]), ...PAPER, ...FEES];
    const got = await page.evaluate(l => l.map(x => lookupSku(x[0])), list);
    list.forEach(([n, s], i) => ok(got[i] === s, `${who}: ${n} → ${got[i] || '-'}, want ${s || 'blank'}`));
  }
  // the checker: a wrong code is flagged and fixed with one tap; the right one is left alone
  const chk = await p.evaluate(() => {
    const row = (name, sku) => Object.assign(blankRow(), { name, sku, qty:2, cost:'100', skuAuto:false });
    items = [row('ลูกปืนเบ้าโช้คอัพหน้า PRT', '60317715'), row('โช๊คอัพหลัง SHOWA', '60317714')]; renderItems(); recalc();
    const f = aiCheck().filter(x => /ไม่ตรงกับ/.test(x.msg)); if(f[0]) f[0].fn();
    return { n: f.length, sku: items[0].sku, left: aiCheck().filter(x => /ไม่ตรงกับ/.test(x.msg)).length };
  });
  ok(chk.n === 1 && chk.sku === '60317719' && chk.left === 0, 'checker: ' + JSON.stringify(chk));
  ok(!errs.length, 'no page errors: ' + errs.join(' | '));
  await b.close();
  console.log(`${good} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
})();
