// Recruiter take 2: Analytics & Talent Search for the Python job: company-pool semantic search across every résumé
// (with "why retrieved" lines) → compare two applicants' skill breakdowns.
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, login, APP, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await login(page); await installCursor(page);
const base = `/admin/companies/${IDS.company}/jobs/${IDS.pyjob}`;
await page.goto(APP + base + '/analytics', { waitUntil: 'networkidle' }); await page.mouse.move(900, 250); await sleep(3500);
const rec = await recorder(page, new URL('../raw/r2/frames', import.meta.url).pathname);
await rec.start(); rec.mark('analytics'); await sleep(1500);
const ts = page.getByText('Semantic Talent Search').first();
await smoothTo(page, ts, 'start', 1500); rec.mark('search_card'); await sleep(900);
await clickEl(page, page.getByRole('button', { name: /Find candidates/ }), { ms: 800, pause: 300 });
await page.getByText('Why it was retrieved').first().waitFor({ timeout: 60000 }); await sleep(600); rec.mark('results');
const first = page.getByText('Why it was retrieved').first(); const b = await first.boundingBox();
if (b) await glide(page, b.x + 200, b.y + 40, 900); await sleep(2200);
const other = page.getByText(/Applied to:/).first();
if (await other.count()) { await smoothTo(page, other, 'center', 1300); rec.mark('other_role'); const ob = await other.boundingBox(); if (ob) await glide(page, ob.x + 60, ob.y + 8, 800); await sleep(2400); }
await smoothTo(page, page.getByText('Applicant Skill Breakdown').first(), 'start', 1500); rec.mark('compare_card'); await sleep(800);
const cmp = page.getByRole('combobox').filter({ hasText: /Compare with|No comparison/ }).first();
await cmp.scrollIntoViewIfNeeded(); { const bb = await cmp.boundingBox(); await glide(page, bb.x + bb.width / 2, bb.y + bb.height / 2, 800); }
await sleep(250); await cmp.click(); await sleep(700);
const opt = page.getByRole('option').filter({ hasText: /Siddharth/ }).first();
await opt.waitFor({ timeout: 10000 }); { const ob = await opt.boundingBox(); await glide(page, ob.x + 60, ob.y + ob.height / 2, 500); }
await sleep(200); await opt.click(); await sleep(1400); rec.mark('compared');
await glide(page, 800, 600, 900); await sleep(2500); rec.mark('end');
await rec.stop(); await ctx.close();
