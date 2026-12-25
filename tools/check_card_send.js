// The installer's "Load sprites", run against a made-up board that fails on purpose. node tools/check_card_send.js
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '../web/index.html'), 'utf8').replace(/\r\n/g, '\n');
const from = html.indexOf('let pendingRead = null;'), to = html.indexOf("document.getElementById('sendover').onclick");
const code = html.slice(from, to).replace(/6500|10000|15000|20000|30000/g, (t) => String(t / 100)).replace('readLine(200)', 'readLine(5)');   // the same waits, a hundred times shorter
let bad = 0;
const ck = (ok, what) => { console.log((ok ? 'PASS  ' : 'FAIL  ') + what); if (!ok) bad++; };

function board(card = new Map()) {
  const b = { card, puts: [], lists: 0, fail: () => false, mute: false, dead: false, loseAfter: null, out: [], wake: null, cur: null };
  const say = (l) => { b.out.push(new TextEncoder().encode(l + '\r\n')); if (b.wake) { b.wake(); b.wake = null; } };
  b.reader = { async read() { while (!b.out.length) await new Promise((r) => { b.wake = r; }); return { value: b.out.shift(), done: false }; } };
  b.writer = { async write(d) {
    if (b.dead) throw new Error('The device has been lost.');
    if (b.cur) {
      const c = b.cur; c.got.push(...d); say('#');
      if (c.got.length >= c.size) { b.cur = null; b.card.set(c.name, Uint8Array.from(c.got)); say('DONE'); if (b.lose === c.name) b.card.delete(c.name); }
      return;
    }
    const t = new TextDecoder().decode(d).trim();
    if (t === 'LS') { b.lists++; if (b.mute) return; say('some other line of the log'); for (const [n, v] of b.card) say(n + ' ' + v.length); say('DONE'); return; }
    const m = /^PUT animals\/(\S+) (\d+)$/.exec(t); b.puts.push(m[1]);
    if (b.fail(m[1], b.puts.filter((n) => n === m[1]).length)) { b.card.delete(m[1]); say('ERR'); return; }
    b.cur = { name: m[1], size: +m[2], got: [] }; say('OK');
  } };
  return b;
}
const store = {};
const localStorage = { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = v; } };
async function page(b, packs) {      // several packs loaded on one page, one after the other
  const lines = [], el = { style: {}, firstElementChild: { style: {} } };
  const f = new Function('reader', 'writer', 'log', 'document', 'localStorage', 'sleep', 'let lineBuf = "";' + code + '; return sendAll;');
  const sendAll = f(b.reader, b.writer, (m) => lines.push(m), { getElementById: () => el }, localStorage, (ms) => new Promise((r) => setTimeout(r, ms)));
  b.puts = []; b.lists = 0;
  let ok;
  for (const items of packs) ok = await sendAll(items);
  return { ok, log: lines.join('\n') };
}
const send = (b, items) => page(b, [items]);
const file = (n, fill, size = 5000) => ({ name: 'animals/' + n, data: new Uint8Array(size).fill(fill) });
const pack = () => ['p001.bin', 'c001.bin', 'j001.bin', 'thumbs.bin'].map((n, i) => file(n, i + 1));
const forget = () => { for (const k in store) delete store[k]; };

(async () => {
  let b = board(), r = await send(b, pack());
  ck(r.ok && b.card.size === 4 && /all 4 files are on the card/.test(r.log), 'an empty card gets every file');

  forget(); b = board(); b.fail = (n, a) => n === 'c001.bin' && a < 3; r = await send(b, pack());
  ck(r.ok && b.card.size === 4 && /trying animals\/c001.bin again \(3\/3\)/.test(r.log), 'a file that fails twice gets there the third time');

  forget(); b = board(); b.fail = (n) => n === 'c001.bin'; r = await send(b, pack());
  ck(!r.ok && b.card.size === 3 && b.puts.filter((n) => n === 'c001.bin').length === 3 && /missing on the card: c001.bin/.test(r.log) && !/Done/.test(r.log), 'one that never goes: the rest is sent, and it says which is missing, not "done"');
  b.fail = () => false; r = await send(b, pack());
  ck(r.ok && b.puts.join() === 'c001.bin' && /3 files were already/.test(r.log), 'the same button again sends only that one');

  forget(); b = board(); b.fail = (n) => n === 'c001.bin'; await send(b, pack()); b = board(); r = await send(b, pack());
  ck(r.ok && b.card.size === 4, 'a formatted card gets everything, whatever the page remembers');

  forget(); b = board(); b.lose = 'j001.bin'; r = await send(b, pack());
  ck(!r.ok && /missing on the card: j001.bin/.test(r.log), 'a file the board said DONE to but the card does not have is noticed');
  b.lose = null; r = await send(b, pack()); ck(r.ok && b.puts.join() === 'j001.bin', 'and it is the only one sent next');

  forget(); b = board(new Map([['p001.bin', new Uint8Array(5000).fill(99)]])); r = await send(b, pack());
  ck(r.ok && b.card.get('p001.bin')[0] === 1, 'a redrawn animal of the same size replaces the old one');

  forget(); b = board(); b.fail = () => true; r = await send(b, [...pack(), file('p002.bin', 7), file('c002.bin', 8)]);
  ck(!r.ok && b.puts.length === 9 && /in a row failed/.test(r.log), 'a full card stops after three files, not after all of them');

  forget(); b = board(); b.dead = true; r = await send(b, pack());
  ck(!r.ok && /connection was lost/.test(r.log), 'an unplugged board says so');

  forget(); b = board(); b.mute = true; r = await send(b, pack());
  ck(!r.ok && b.card.size === 4 && /did not answer the last check/.test(r.log), 'a board that does not list its card is never called done');

  forget(); b = board(); r = await page(b, [pack(), [file('p002.bin', 7)], [file('p003.bin', 8)]]);
  ck(r.ok && b.card.size === 6 && b.lists === 3, 'listing a full card takes 40 s: three packs list it three times, not six');
  console.log(bad ? bad + ' FAILED' : 'ALL PASSED'); process.exit(bad ? 1 : 0);
})();
