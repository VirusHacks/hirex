// Candidate take 1 (Jake, fresh account): sign in → dashboard → upload résumé → parse result → recommendations →
// "Why this match?" → Check my résumé → scroll the verdicts. Run `python -m demo.seed_jake --reset` first.
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, typeHuman, APP } from './lib.mjs';
const PDF = new URL('../../../backend/demo/resumes/jake_tailored.pdf', import.meta.url).pathname;
const { ctx, page } = await open({});
await installCursor(page);
// start signed out
await page.goto(APP + '/api/auth/signout', { waitUntil: 'networkidle' });
const so = page.getByRole('button', { name: 'Sign out' }); if (await so.count()) { await so.click(); await sleep(1500); }
await page.goto(APP + '/signin', { waitUntil: 'networkidle' }); await page.mouse.move(800, 300); await sleep(1200);
const rec = await recorder(page, new URL('../raw/cand1t/frames', import.meta.url).pathname);
await rec.start(); rec.mark('signin'); await sleep(900);
await clickEl(page, page.getByPlaceholder('name@example.com'), { ms: 700 }); await typeHuman(page, 'jake.ryan@candidates.test', 26);
await clickEl(page, page.getByPlaceholder('••••••••'), { ms: 500 }); await typeHuman(page, process.env.DEMO_PASSWORD || 'HireX-demo-2026', 26);
await clickEl(page, page.getByRole('button', { name: 'Sign in', exact: true }), { ms: 600 });
await page.waitForURL(u => !u.pathname.startsWith('/signin'), { timeout: 30000 }); await sleep(1200);
await clickEl(page, page.getByRole('link', { name: 'Dashboard' }).first(), { ms: 800 });
await page.waitForURL(/dashboard/); await page.getByText('Your Résumé').first().waitFor(); await sleep(1200); rec.mark('dashboard');
const chooserP = page.waitForEvent('filechooser');
await clickEl(page, page.getByRole('button', { name: /Upload résumé|Upload resume|Replace résumé/i }).first(), { ms: 800, pause: 300 });
const chooser = await chooserP; await sleep(500); await chooser.setFiles(PDF); rec.mark('uploading');
await page.getByText(/parsed · \d+ excerpts/).waitFor({ timeout: 90000 }); await sleep(600); rec.mark('parsed');
await glide(page, 560, 520, 900); await sleep(2400);
const rec_h = page.getByText('Recommended for you').first();
await page.getByText('Software Engineer — Python Backend').first().waitFor({ timeout: 60000 });
await smoothTo(page, rec_h, 'start', 1500); rec.mark('recs'); await sleep(1500);
const card = page.locator('div.border.rounded-lg.p-4').filter({ has: page.getByRole('heading', { name: 'Software Engineer — Python Backend' }) }).first();
await clickEl(page, card.getByText('Why this match?'), { ms: 800, pause: 250 }); rec.mark('why'); await sleep(2800);
await clickEl(page, card.getByRole('button', { name: /Check my résumé/ }), { ms: 800, pause: 300 }); rec.mark('check');
await page.getByTestId('resume-check-result').waitFor({ timeout: 120000 }); await sleep(800); rec.mark('result');
await glide(page, 1080, 300, 800); await sleep(1800);
const dlg = page.locator('[role=dialog]');
for (const t of ['Background jobs with Celery', 'Writing automated tests', 'Deploying to a cloud platform', 'Production monitoring']) {
  const el = dlg.getByText(t).first(); await smoothTo(page, el, 'center', 1300);
  if (t.startsWith('Writing')) { rec.mark('improve'); const b = await el.boundingBox(); if (b) await glide(page, b.x + 200, b.y + 50, 700); await sleep(2200); }
  else await sleep(900);
}
rec.mark('end'); await sleep(1500);
await rec.stop(); await ctx.close();
