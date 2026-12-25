// Recruiter take: Python job ranked list → Jake (72) → overview details → Evidence Analysis, cited lines, trace.
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, login, APP, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await page.goto(APP + '/api/auth/signout', { waitUntil: 'networkidle' });
const so = page.getByRole('button', { name: 'Sign out' }); if (await so.count()) { await so.click(); await sleep(1500); }
await login(page); await installCursor(page);
const base = `/admin/companies/${IDS.company}/jobs/${IDS.pyjob}`;
await page.goto(APP + base + '/applications', { waitUntil: 'networkidle' }); await page.mouse.move(900, 250); await sleep(3500);
const rec = await recorder(page, new URL('../raw/rec/frames', import.meta.url).pathname);
await rec.start(); rec.mark('list'); await sleep(1500);
await glide(page, 300, 620, 1100); await sleep(900);                         // over the ranking chart
const row = page.getByText('Jake Ryan').first();
await smoothTo(page, row, 'center', 1100); rec.mark('row');
const rb = await row.boundingBox(); await glide(page, rb.x + 60, rb.y + 10, 900); await sleep(600);
await clickEl(page, row, { ms: 500, pause: 300 });
await page.waitForURL(new RegExp(IDS.jake)); await page.getByText('Evidence Score').first().waitFor(); await sleep(700); rec.mark('overview');
await glide(page, 360, 470, 900); await sleep(1300);                          // evidence score card
await smoothTo(page, page.getByText('Key Observations').first(), 'center', 1300); rec.mark('observations'); await sleep(2200);
await smoothTo(page, page.getByText('Back to Applications').first(), 'start', 1100);
await clickEl(page, page.getByRole('button', { name: 'Evidence Analysis' }), { ms: 700, pause: 300 }); await sleep(1500); rec.mark('evidence');
for (const t of ['Building REST APIs in Python', 'Background jobs with Celery', 'Writing automated tests']) {
  const el = page.getByText(t).first(); await smoothTo(page, el, 'center', 1400); rec.mark('ev_' + t.split(' ')[0].toLowerCase());
  const b = await el.boundingBox(); if (b) await glide(page, b.x + 260, b.y + 42, 800); await sleep(1700);
}
await smoothTo(page, page.getByText('Agentic Pipeline Trace').first(), 'start', 1700); rec.mark('trace'); await sleep(3000);
await rec.stop(); await ctx.close();
