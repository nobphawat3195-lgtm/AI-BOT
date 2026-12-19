// The shop's AI quotation rules, as agreed in chat, checked against the real page.
// Run before every change that touches pricing, AI_RULES, sets or service fees:
//   node tests/ai-rules.test.js
// Needs Playwright with Chromium (preinstalled in the Claude Code cloud sandbox; elsewhere `npm i -g playwright`).
// Opens quotation.html from disk, so no server is needed. Each case: the text the shop pastes → the rows it must give.
'use strict';
const path = require('path');
let chromium;
for(const p of ['playwright', '/opt/node22/lib/node_modules/playwright']){
  try{ ({ chromium } = require(p)); break; }catch(e){}
}
if(!chromium){ console.log('Playwright not found: skipped'); process.exit(0); }

const URL = 'file://' + path.join(__dirname, '..', 'quotation.html');

// expect: list of [name fragment, qty, net] for rows that must exist; `none`: name fragments that must NOT appear;
// `sets`: [name fragment, set name]; `car`: expected car text
const CASES = [
  { title:'front shocks: pair, fee 600 net (1,200 −50%), alignment 450',
    text:'โช้คอัพหน้า อันละ 2000',
    expect:[['โช้คอัพหน้า',2,6000],['เปลี่ยนโช๊คอัพหน้า',1,600],['ตั้งศูนย์ล้อ',1,450]] },
  { title:'rear shocks: fee 200 for the pair, no alignment',
    text:'โช้คอัพหลัง อันละ 2200',
    expect:[['โช้คอัพหลัง',2,6600],['เปลี่ยนโช๊คอัพหลัง',1,200]], none:['ตั้งศูนย์'] },
  { title:'lower arms: pair, fee 1 × 800 −50% = 400',
    text:'ปีกนกล่าง อันละ 4000',
    expect:[['ปีกนกล่าง',2,12000],['เปลี่ยนปีกนกล่าง',1,400],['ตั้งศูนย์ล้อ',1,450]] },
  { title:'wheel bearing 600, stabiliser link 200',
    text:'ลูกปืนล้อหน้า อันละ 1266\nลูกหมากกันโคลงหน้า อันละ 693',
    expect:[['ลูกปืนล้อคู่หน้า',1,600],['ลูกหมากกันโคลงคู่หน้า',1,200]] },
  { title:'front pads: grinding 400, spray 2 cans 780, no repair-kit fee',
    text:'ผ้าเบรคหน้า 1200',
    expect:[['ผ้าเบรคหน้า',1,1800],['เจียร์จาน',1,400],['สเปรย์ทำความสะอาดเบรค',2,780]], none:['ชุดซ่อมเบรค'] },
  { title:'front + rear pads: grinding 800, spray 4 cans',
    text:'ผ้าเบรคหน้า 1200\nผ้าเบรคหลัง 900',
    expect:[['เจียร์จาน',2,800],['สเปรย์ทำความสะอาดเบรค',4,1560]], none:['ชุดซ่อมเบรค'] },
  { title:'pads + new discs on that axle: no grinding',
    text:'ผ้าเบรคหน้า 1200\nจานดิสเบรคหน้า อันละ 1500',
    none:['เจียร์จาน'] },
  { title:'one lower arm (a side): 1 × 400 −50% = 200',
    text:'ปีกนกล่าง ซ้าย 4000',
    expect:[['ปีกนกล่าง',1,6000],['เปลี่ยนปีกนกล่าง',1,200]] },
  { title:'grinding row prints as 1 job at 800 (−50%), not 2 × 400',
    text:'ผ้าเบรคหน้า 1200', price:[['เจียร์จาน',800]] },
  { title:'rear shoes: spray, no grinding',
    text:'ก้ามเบรคหลัง 700',
    expect:[['สเปรย์ทำความสะอาดเบรค',2,780]], none:['เจียร์จาน','ชุดซ่อมเบรค'] },
  { title:'typed service with a price is one fee, less 50%, no markup, no duplicate',
    text:'เจียรจานแบบประชิด 800',
    expect:[['เจียรจานแบบประชิด',1,400]], count:1 },
  { title:'typed lower-arm fee 800 → 400',
    text:'ค่าบริการเปลี่ยนปีกนกล่าง 800',
    expect:[['ค่าบริการเปลี่ยนปีกนกล่าง',1,400]], none:['ข้างละ'] },
  { title:'brake fluid stays a part (×1.5) with its own fee',
    text:'น้ำมันเบรค 266',
    expect:[['น้ำมันเบรค',1,399],['เปลี่ยนน้ำมันเบรค',1,200]] },
  { title:'dust boots: หน้า → front set, unmarked/หลัง → rear set',
    text:'ยางกันฝุ่นโช้คอัพหน้า อันละ 150\nยางกันฝุ่นติดกันกระแทกหน้า อันละ 150\nปลอกกันฝุ่น อันละ 200\nยางกันฝุ่นโช้คอัพหลัง อันละ 200\nยางกันฝุ่นแร็ค อันละ 200',
    sets:[['ยางกันฝุ่นโช้คอัพหน้า','ชุดโช้คอัพหน้า'],['ยางกันฝุ่นติดกันกระแทกหน้า','ชุดโช้คอัพหน้า'],['ปลอกกันฝุ่น','ชุดโช้คอัพหลัง'],
          ['ยางกันฝุ่นโช้คอัพหลัง','ชุดโช้คอัพหลัง'],['ยางกันฝุ่นแร็ค','ชุดปีกนก / ลูกหมากช่วงล่าง']] },
  { title:'scrambled supplier list: every shock accessory lands in its own shock set',
    text:'ยางรองสปริง 150\nผ้าเบรคหน้า 1200\nโช้คอัพหลัง อันละ 2200\nลูกปืนเบ้าโช้ค อันละ 590\nปีกนกล่าง อันละ 4000\nยางกันกระแทก อันละ 250\nเบ้าโช้ค อันละ 650\nโช้คอัพหน้า อันละ 2900\nยางรองเบ้า อันละ 250\nกันฝุ่น อันละ 200\nเบ้าโช้คหลัง อันละ 300\nยางกันกระแทกหลัง 200',
    sets:[['ยางรองสปริง','ชุดโช้คอัพหน้า'],['ลูกปืนเบ้าโช้ค','ชุดโช้คอัพหน้า'],['ยางกันกระแทก','ชุดโช้คอัพหน้า'],['เบ้าโช้ค','ชุดโช้คอัพหน้า'],
          ['ยางรองเบ้า','ชุดโช้คอัพหน้า'],['กันฝุ่น','ชุดโช้คอัพหลัง'],['เบ้าโช้คหลัง','ชุดโช้คอัพหลัง'],['ยางกันกระแทกหลัง','ชุดโช้คอัพหลัง']],
    none:['ยางกันกระแทกปีกนก'] },
  { title:'only rear shocks: unmarked accessories follow them to the rear set, paired',
    text:'ยางกันกระแทก อันละ 250\nโช้คอัพหลัง อันละ 2200\nเบ้าโช้ค อันละ 300\nยางรองสปริง 150\nกันฝุ่นโช้ค 200',
    expect:[['เบ้าโช้ค',2,900],['ยางกันกระแทก',2,750]],
    sets:[['ยางกันกระแทก','ชุดโช้คอัพหลัง'],['เบ้าโช้ค','ชุดโช้คอัพหลัง'],['ยางรองสปริง','ชุดโช้คอัพหลัง'],['กันฝุ่นโช้ค','ชุดโช้คอัพหลัง']],
    none:['ยางกันกระแทกปีกนก'] },
  { title:'a line that is only a car model fills the car, not an item',
    text:'วีออส08\nโช้คอัพหน้า อันละ 2000', car:'วีออส08', none:['วีออส'] },
  { title:'calculations: 650x2, 1,200/2, supplier −20%',
    text:'ลูกหมากแร็ค 650x2\nโช้คอัพหน้า 1,200/2\nโช้คอัพหลัง\t2890.00\t3720.00\ttociko-20%',
    expect:[['ลูกหมากแร็ค',2,1950],['โช้คอัพหน้า',2,1800]] },
  { title:'supplier quotation line: net ÷ qty is the cost',
    text:'โช้คอัพหน้า TERRA ใช้ 2 อันละ 923.4',
    expect:[['โช้คอัพหน้า',2,2770.2]], car:'TERRA' },
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto(URL);
  await page.waitForFunction(() => typeof aiBuildRows === 'function');
  let pass = 0, fail = 0;
  const ok = (cond, msg) => { if(cond) pass++; else { fail++; console.log('  ✗ ' + msg); } };

  for(const c of CASES){
    const r = await page.evaluate(t => {
      const read = aiReadText(t);
      const rows = aiBuildRows(read);
      return { car: read.car, rows: rows.map(x => ({ name: x.name, qty: +x.qty, net: lineNet(x), price: +x.price, grp: x.grp || '' })) };
    }, c.text);
    console.log((c.title));
    for(const [frag, qty, net] of (c.expect || [])){
      const row = r.rows.find(x => x.name.includes(frag));
      ok(row, `missing row «${frag}»`);
      if(row){ ok(row.qty === qty, `«${frag}» qty ${row.qty}, want ${qty}`); ok(Math.abs(row.net - net) < 0.005, `«${frag}» net ${row.net}, want ${net}`); }
    }
    for(const frag of (c.none || [])) ok(!r.rows.some(x => x.name.includes(frag)), `unexpected row «${frag}»`);
    for(const [frag, set] of (c.sets || [])){
      const row = r.rows.find(x => x.name.includes(frag));
      ok(row && row.grp === set, `«${frag}» in «${row && row.grp}», want «${set}»`);
    }
    for(const [frag, price] of (c.price || [])){
      const row = r.rows.find(x => x.name.includes(frag));
      ok(row && row.price === price, `«${frag}» price ${row && row.price}, want ${price}`);
    }
    if(c.car) ok(r.car === c.car.toUpperCase() || r.car === c.car, `car «${r.car}», want «${c.car}»`);
    if(c.count) ok(r.rows.length === c.count, `${r.rows.length} rows, want ${c.count}`);
  }

  // page-level rules
  console.log('page rules');
  const p = await page.evaluate(() => ({
    vat: document.getElementById('vatToggle').checked,
    nameHint: (validateFields(), document.getElementById('hintCust').hidden),
  }));
  ok(p.vat === false, 'VAT must be off by default (prices include VAT)');
  ok(p.nameHint === true, 'customer name must be optional (no hint)');
  ok(errors.length === 0, 'page errors: ' + errors.join(' | '));

  await browser.close();
  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})();
