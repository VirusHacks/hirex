// Capture helpers (from gen-ed/ClearAir lib.mjs): headed Chrome w/ persistent HireX demo profile, CDP screencast, net log.
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
export const APP = 'http://localhost:3001';
export const PROFILE = new URL('../.browser-profile', import.meta.url).pathname;
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
export async function open({ w = 1600, h = 900, dpr = 2, headless = false, url, extraArgs = [] } = {}) {
  const ctx = await chromium.launchPersistentContext(PROFILE, {
    executablePath: CHROME, headless, viewport: { width: w, height: h }, deviceScaleFactor: dpr,
    locale: 'en-IN', timezoneId: 'Asia/Kolkata', colorScheme: 'light',
    args: [`--window-size=${w + 20},${h + 140}`, '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
      '--disable-backgrounding-occluded-windows', '--hide-scrollbars', '--disable-features=Translate', '--use-fake-ui-for-media-stream', ...extraArgs],
    permissions: ['camera', 'microphone'],
  });
  const page = ctx.pages()[0] || await ctx.newPage();
  page.on('pageerror', e => console.log('pageerror', String(e).slice(0, 200)));
  if (url) await page.goto(APP + url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  return { ctx, page };
}
export function netlog(page, dir) {
  mkdirSync(dir, { recursive: true }); let n = 0;
  page.on('response', async r => {
    const u = r.url(); if (!/localhost:3001\/api\//.test(u) || /_next|auth/.test(u)) return;
    const ct = r.headers()['content-type'] || '';
    let body = null; try { body = ct.includes('json') ? await r.json() : (await r.text()).slice(0, 20000); } catch {}
    writeFileSync(join(dir, `${String(++n).padStart(3, '0')}-${new URL(u).pathname.replace(/\W+/g, '_').slice(0, 60)}.json`),
      JSON.stringify({ url: u, method: r.request().method(), status: r.status(), at: new Date().toISOString(), body }, null, 1));
  });
}
export async function recorder(page, dir, { quality = 90 } = {}) {
  mkdirSync(dir, { recursive: true });
  const cdp = await page.context().newCDPSession(page); const frames = []; let i = 0;
  cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
    const f = join(dir, `f${String(i++).padStart(6, '0')}.jpg`); writeFileSync(f, Buffer.from(data, 'base64'));
    frames.push({ f, t: metadata.timestamp }); cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
  });
  const vp = page.viewportSize(); const dpr = await page.evaluate(() => devicePixelRatio);
  let t0 = 0; const marks = [];
  return {
    start: async () => { t0 = Date.now() / 1000; await cdp.send('Page.startScreencast', { format: 'jpeg', quality, maxWidth: Math.round(vp.width * dpr), maxHeight: Math.round(vp.height * dpr), everyNthFrame: 1 }); },
    mark: (name) => { marks.push({ name, t: +(Date.now() / 1000 - t0).toFixed(2) }); console.log('mark', name, marks.at(-1).t); },
    stop: async () => { await cdp.send('Page.stopScreencast'); await new Promise(r => setTimeout(r, 300)); writeFileSync(join(dir, 'frames.json'), JSON.stringify({ t0, end: Date.now() / 1000, frames, marks }, null, 1)); return frames; },
  };
}
export const sleep = ms => new Promise(r => setTimeout(r, ms));
// smooth human-ish cursor: injected visible cursor element for footage + real mouse moves
export async function installCursor(page) {
  await page.addInitScript(() => {
    const mk = () => { if (document.getElementById('__cur')) return; const c = document.createElement('div'); c.id = '__cur';
      c.style.cssText = 'position:fixed;z-index:2147483647;left:0;top:0;width:26px;height:26px;pointer-events:none;transform:translate(-100px,-100px);transition:none';
      c.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M4 2l15 9.5-6.6 1.4 3.9 7.2-2.6 1.4-3.9-7.2L5 19z" fill="#111" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
      document.documentElement.appendChild(c);
      addEventListener('mousemove', e => { c.style.transform = `translate(${e.clientX - 3}px,${e.clientY - 2}px)`; }, true);
      addEventListener('mousedown', () => { c.firstChild.style.transform = 'scale(.85)'; }, true);
      addEventListener('mouseup', () => { c.firstChild.style.transform = ''; }, true); };
    if (document.readyState === 'loading') addEventListener('DOMContentLoaded', mk); else mk();
  });
}
let cur = { x: 800, y: 450 };
export async function glide(page, x, y, ms = 650) {
  const steps = Math.max(12, Math.round(ms / 16)); const sx = cur.x, sy = cur.y;
  for (let i = 1; i <= steps; i++) { const k = i / steps, e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
    await page.mouse.move(sx + (x - sx) * e, sy + (y - sy) * e); await sleep(ms / steps); }
  cur = { x, y };
}
export async function clickEl(page, loc, { ms = 650, pause = 180 } = {}) {
  await loc.scrollIntoViewIfNeeded(); const b = await loc.boundingBox(); if (!b) throw new Error('no box');
  await glide(page, b.x + b.width / 2, b.y + b.height / 2, ms); await sleep(pause); await page.mouse.down(); await sleep(70); await page.mouse.up();
}
export async function typeHuman(page, text, cps = 22) { for (const ch of text) { await page.keyboard.type(ch); await sleep(1000 / cps * (0.6 + Math.random() * 0.8)); } }
// Redact the signed-in account's real email wherever it renders (blur, like a post-production mask).
export async function redact(page) {
  await page.addInitScript(() => {
    const run = () => { for (const el of document.querySelectorAll('body *')) { if (el.children.length === 0 && /@(?!example\.com)[\w-]+\.\w+/.test(el.textContent || '') && !/demo/i.test(el.textContent)) { el.style.filter = 'blur(7px)'; el.dataset.redacted = '1'; } } };
    new MutationObserver(run).observe(document, { subtree: true, childList: true, characterData: true }); addEventListener('DOMContentLoaded', run);
  });
}
// HireX additions
export const IDS = JSON.parse((await import('node:fs')).readFileSync(new URL('../../data/demo_ids.json', import.meta.url)));
export const JOB_URL = `/admin/companies/${IDS.company}/jobs/${IDS.job}`;
export async function smoothTo(page, loc, block = 'center', ms = 1400) {
  await loc.evaluate((el, b) => el.scrollIntoView({ behavior: 'smooth', block: b }), block); await sleep(ms);
}
export async function login(page) {
  await page.goto(APP + '/signin', { waitUntil: 'networkidle' });
  if (!page.url().includes('/signin')) return;
  await page.getByPlaceholder('name@example.com').fill('recruiter@tarang.test');
  await page.getByPlaceholder('••••••••').fill(process.env.DEMO_PASSWORD || 'HireX-demo-2026'); // seeded local demo credential (backend/demo/dataset.py)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await page.waitForURL(u => !u.pathname.startsWith('/signin'), { timeout: 30000 });
}
