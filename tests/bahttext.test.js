// Plain node, no dependencies:  node tests/bahttext.test.js
// Extracts the SHARED-HELPERS block (roundMoney, bahtText, tax ID, dates, doc numbers) from
// quotation.html and lite.html, checks the two copies are identical, and tests the real code of each.
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const ROOT = path.join(__dirname, '..');
const FILES = ['quotation.html', 'lite.html'];

function extract(file){
  const html = fs.readFileSync(path.join(ROOT, file), 'utf8');
  const m = html.match(/\/\* SHARED-HELPERS:START[\s\S]*?\/\* SHARED-HELPERS:END \*\//);
  if(!m) throw new Error(file + ': SHARED-HELPERS block not found');
  return m[0];
}

function load(src){
  const store = {};
  const localStorage = {
    getItem: k => (k in store ? store[k] : null),
    setItem: (k, v) => { store[k] = String(v); },
    removeItem: k => { delete store[k]; },
  };
  const ctx = { localStorage, JSON, Math, Number, String, Date, isFinite, parseInt };
  vm.createContext(ctx);
  vm.runInContext(src, ctx);
  ctx.__store = store;
  return ctx;
}

let pass = 0, fail = 0;
function t(name, fn){
  try{ fn(); pass++; }
  catch(e){ fail++; console.log('  FAIL ' + name + '\n       ' + (e && e.message)); }
}

const blocks = FILES.map(extract);
t('shared block is identical in both files', () => assert.strictEqual(blocks[0], blocks[1]));

FILES.forEach((file, idx) => {
  console.log(file);
  const H = load(blocks[idx]);
  const eq = (name, got, want) => t(name, () => assert.strictEqual(got, want));

  // bahtText: the cases from the issue
  const words = [
    [0.01, 'หนึ่งสตางค์'],
    [1, 'หนึ่งบาทถ้วน'],
    [11, 'สิบเอ็ดบาทถ้วน'],
    [21, 'ยี่สิบเอ็ดบาทถ้วน'],
    [101, 'หนึ่งร้อยเอ็ดบาทถ้วน'],
    [1000001, 'หนึ่งล้านเอ็ดบาทถ้วน'],
    [1000000, 'หนึ่งล้านบาทถ้วน'],
    [11000000, 'สิบเอ็ดล้านบาทถ้วน'],
    [0, 'ศูนย์บาทถ้วน'],
    [20.21, 'ยี่สิบบาทยี่สิบเอ็ดสตางค์'],
    // more
    [10, 'สิบบาทถ้วน'],
    [20, 'ยี่สิบบาทถ้วน'],
    [100, 'หนึ่งร้อยบาทถ้วน'],
    [111, 'หนึ่งร้อยสิบเอ็ดบาทถ้วน'],
    [1001, 'หนึ่งพันเอ็ดบาทถ้วน'],
    [0.5, 'ห้าสิบสตางค์'],
    [10.01, 'สิบบาทหนึ่งสตางค์'],
    [3247.72, 'สามพันสองร้อยสี่สิบเจ็ดบาทเจ็ดสิบสองสตางค์'],
    [16274.7, 'หนึ่งหมื่นหกพันสองร้อยเจ็ดสิบสี่บาทเจ็ดสิบสตางค์'],
    [21000000, 'ยี่สิบเอ็ดล้านบาทถ้วน'],
    [101000000, 'หนึ่งร้อยเอ็ดล้านบาทถ้วน'],
    [2500000.5, 'สองล้านห้าแสนบาทห้าสิบสตางค์'],
    [1000000000000, 'หนึ่งล้านล้านบาทถ้วน'],
    [12345678.9, 'สิบสองล้านสามแสนสี่หมื่นห้าพันหกร้อยเจ็ดสิบแปดบาทเก้าสิบสตางค์'],
  ];
  words.forEach(([n, w]) => eq('bahtText(' + n + ')', H.bahtText(n), w));

  // roundMoney: half up, robust to float noise
  const rounds = [
    [0.665, 0.67], [1.005, 1.01], [10.165, 10.17], [2.675, 2.68], [1.255, 1.26],
    [9.5 * 0.07, 0.67], [0.1 + 0.2, 0.3], [212.4675, 212.47], [1064.7, 1064.7],
    [-1.005, -1.01], [0, 0], [123456789.125, 123456789.13], ['12.345', 12.35], [NaN, 0], [undefined, 0],
  ];
  rounds.forEach(([x, want]) => eq('roundMoney(' + x + ')', H.roundMoney(x), want));

  // number and words agree: 9.50 -> VAT 0.67 -> 10.17 -> สิบบาทสิบเจ็ดสตางค์
  t('9.50 + VAT: number and words match', () => {
    const after = H.roundMoney(9.5);
    const vat = H.roundMoney(after * H.VAT_RATE);
    const grand = H.roundMoney(after + vat);
    assert.strictEqual(vat, 0.67);
    assert.strictEqual(grand, 10.17);
    assert.strictEqual(H.bahtText(grand), 'สิบบาทสิบเจ็ดสตางค์');
    assert.strictEqual(H.bahtText(after + after * H.VAT_RATE), 'สิบบาทสิบเจ็ดสตางค์');   // raw 10.165 rounds the same way
  });
  t('CLAUDE.md sample: 2,220 + 975, 5% off, VAT -> 3,247.72', () => {
    const sub = H.roundMoney(1480 * 1.5) + H.roundMoney(650 * 1.5);
    const disc = H.roundMoney(sub * 5 / 100);
    const after = H.roundMoney(sub - disc);
    const vat = H.roundMoney(after * H.VAT_RATE);
    assert.deepStrictEqual([sub, after, vat, H.roundMoney(after + vat)], [3195, 3035.25, 212.47, 3247.72]);
  });

  // tax ID checksum (mod 11)
  eq('taxIdValid valid 0105536090983', H.taxIdValid('0105536090983'), true);
  eq('taxIdValid valid with dashes', H.taxIdValid('0-1055-36090-98-3'), true);
  eq('taxIdValid valid 3101700123452', H.taxIdValid('3101700123452'), true);
  eq('taxIdValid bad check digit', H.taxIdValid('1234567890123'), false);
  eq('taxIdValid short', H.taxIdValid('12345'), false);
  eq('taxIdProblem empty', H.taxIdProblem(''), '');
  t('taxIdProblem messages', () => {
    assert.ok(/13 หลัก/.test(H.taxIdProblem('12345')));
    assert.ok(/ไม่ถูกต้อง/.test(H.taxIdProblem('1234567890123')));
    assert.strictEqual(H.taxIdProblem('0105536090983'), '');
  });
  eq('fmtTaxId', H.fmtTaxId('0105536090983'), '0-1055-36090-98-3');

  // dates: local calendar, Buddhist year
  eq('thaiDate', H.thaiDate(new Date(2026, 10, 30)), '30 พฤศจิกายน 2569');
  eq('localISO', H.localISO(new Date(2026, 0, 5)), '2026-01-05');
  eq('parseLocalDate ISO', H.thaiDate(H.parseLocalDate('2026-11-30')), '30 พฤศจิกายน 2569');
  eq('parseLocalDate d/m/CE', H.thaiDate(H.parseLocalDate('30/11/2026')), '30 พฤศจิกายน 2569');
  eq('parseLocalDate d/m/BE', H.thaiDate(H.parseLocalDate('30/11/2569')), '30 พฤศจิกายน 2569');
  eq('parseLocalDate invalid', H.parseLocalDate('31/02/2026'), null);
  eq('valid-until crosses month', H.thaiDate(H.addDays(H.parseLocalDate('2026-11-30'), 7)), '7 ธันวาคม 2569');
  eq('valid-until crosses year', H.thaiDate(H.addDays(H.parseLocalDate('2026-12-28'), 7)), '4 มกราคม 2570');

  // item types
  eq('guess labour', H.guessItemType('ค่าแรงถอดเปลี่ยนโช๊คอัพ'), 'labor');
  eq('guess service', H.guessItemType('บริการล้างแอร์'), 'labor');
  eq('guess part', H.guessItemType('โช๊คอัพหน้า TOKICO'), 'part');
  eq('itemTypeOf keeps a set type', H.itemTypeOf({ name: 'ค่าแรง', type: 'other' }), 'other');
  eq('itemTypeOf guesses old rows', H.itemTypeOf({ name: 'ค่าแรงเปลี่ยนน้ำมัน' }), 'labor');

  // doc numbers: per-day series, no collision with saved history
  t('doc number series', () => {
    const now = new Date(2026, 10, 30, 23, 30);          // late evening local time: still the 30th
    assert.strictEqual(H.nextDocNo(now), 'QT-20261130-001');
    H.commitDocNo('QT-20261130-001');
    assert.strictEqual(H.nextDocNo(now), 'QT-20261130-002');
    H.commitDocNo('QT-20261130-001');                    // re-printing the same number does not advance
    assert.strictEqual(H.nextDocNo(now), 'QT-20261130-002');
    H.localStorage.setItem('autoPartsQuoteHistory', JSON.stringify([{ docNo: 'QT-20261130-007' }, { docNo: 'QT-20261129-020' }]));
    assert.strictEqual(H.nextDocNo(now), 'QT-20261130-008');
    H.commitDocNo('my own number');                      // hand-typed: ignored
    H.commitDocNo('QT-20261129-030');                    // an older day never rolls back the counter
    assert.strictEqual(JSON.parse(H.localStorage.getItem('auto1DocSeq')).day, '20261130');
    assert.strictEqual(H.nextDocNo(new Date(2026, 11, 1, 0, 5)), 'QT-20261201-001');   // new day restarts at 001
  });
});

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
