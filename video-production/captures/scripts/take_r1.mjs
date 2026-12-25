// Recruiter take 1: Python job ranked list → Jake (AI-tailored, 88.9) → reliability note → Clarify in interview
// (job-ad echo items) → Evidence ("Mirrors the job ad") → Notes + status change (audit trail).
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, login, typeHuman, APP, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await page.goto(APP + '/api/auth/signout', { waitUntil: 'networkidle' });
const so = page.getByRole('button', { name: 'Sign out' }); if (await so.count()) { await so.click(); await sleep(1500); }
await login(page); await installCursor(page);
const base = `/admin/companies/${IDS.company}/jobs/${IDS.pyjob}`;
await page.goto(APP + base + '/applications', { waitUntil: 'networkidle' }); await page.mouse.move(900, 250); await sleep(3500);
const rec = await recorder(page, new URL('../raw/r1/frames', import.meta.url).pathname);
const hover = async (loc, dx = 0, dy = 0, ms = 800) => { const b = await loc.boundingBox(); if (b) await glide(page, b.x + Math.min(b.width / 2, 260) + dx, b.y + b.height / 2 + dy, ms); };
await rec.start(); rec.mark('list'); await sleep(1600);
await glide(page, 300, 620, 1000); await sleep(800);
const row = page.getByText('Jake Ryan').first(); await smoothTo(page, row, 'center', 1000); rec.mark('row');
await hover(row, 0, 0, 800); await sleep(500); await clickEl(page, row, { ms: 400, pause: 300 });
await page.waitForURL(new RegExp(IDS.jake)); await page.getByText('Evidence Score').first().waitFor(); await sleep(800); rec.mark('overview');
await hover(page.getByText('Evidence Score').first(), 0, 40, 800); await sleep(1300);
await smoothTo(page, page.getByText('Assessment Reliability').first(), 'start', 1300); rec.mark('reliability');
await hover(page.getByText(/repeats distinctive phrases/).first(), 0, 0, 900); await sleep(2600);
await smoothTo(page, page.getByText('Back to Applications').first(), 'start', 1000);
await clickEl(page, page.getByRole('button', { name: 'Evidence Analysis' }), { ms: 700, pause: 300 }); await sleep(1500); rec.mark('evidence');
for (const t of ['Writing automated tests', 'Deploying to a cloud platform']) {
  const el = page.getByText(t).first(); await smoothTo(page, el, 'center', 1300); rec.mark('ev_' + t.split(' ')[0].toLowerCase());
  await hover(page.getByTestId('jd-echo').filter({ hasText: t.startsWith('Writing') ? 'pytest' : 'cloud' }).first(), 0, 0, 800); await sleep(1900);
}
await smoothTo(page, page.getByText('Clarify in Interview').first(), 'start', 1500); rec.mark('clarify');
await hover(page.getByText(/repeats the job ad's wording/).first(), 0, 0, 900); await sleep(3000);
await smoothTo(page, page.getByText('Back to Applications').first(), 'start', 1000);
await clickEl(page, page.getByRole('button', { name: 'Notes' }), { ms: 700, pause: 300 }); await sleep(800); rec.mark('notes');
const box = page.getByPlaceholder('Add your notes about this candidate...');
await clickEl(page, box, { ms: 600 }); await typeHuman(page, 'Ask for the pytest suite and the AWS/GCP deployment in the technical interview.', 30);
await clickEl(page, page.getByRole('button', { name: 'Save Note' }), { ms: 600, pause: 300 }); await sleep(1400); rec.mark('saved');
const sel = page.locator('[role=combobox]').first(); await clickEl(page, sel, { ms: 800, pause: 300 }); await sleep(900);
await clickEl(page, page.getByRole('option', { name: /reviewing/i }).first(), { ms: 600, pause: 200 }); await sleep(1500); rec.mark('status');
const hist = page.getByText(/Status history|Status History/).first(); if (await hist.count()) { await smoothTo(page, hist, 'center', 1200); }
await sleep(2500); rec.mark('end');
await rec.stop(); await ctx.close();
