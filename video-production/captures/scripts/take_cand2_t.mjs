// Candidate take 2 (Jake, signed in by take 1): Jobs → recommended Python Backend → Apply (prefilled) → attach résumé →
// consent → submit → My applications (track, update, withdraw).
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, APP } from './lib.mjs';
const PDF = new URL('../../../backend/demo/resumes/jake_tailored.pdf', import.meta.url).pathname;
const { ctx, page } = await open({});
await installCursor(page);
await page.goto(APP + '/jobs', { waitUntil: 'networkidle' }); await page.mouse.move(900, 300);
const card = page.locator('div.border.rounded-lg.p-4').filter({ has: page.getByRole('heading', { name: 'Software Engineer — Python Backend' }) }).first();
await card.waitFor({ timeout: 60000 }); await sleep(1500);
const rec = await recorder(page, new URL('../raw/cand2t/frames', import.meta.url).pathname);
await rec.start(); rec.mark('jobs'); await sleep(800);
await smoothTo(page, card, 'center', 1200);
await clickEl(page, card.getByRole('button', { name: 'Apply', exact: true }), { ms: 800, pause: 300 });
await page.getByText('Apply for Software Engineer — Python Backend').waitFor(); await sleep(900); rec.mark('modal');
const chooserP = page.waitForEvent('filechooser');
await clickEl(page, page.getByText('Click to upload'), { ms: 900, pause: 300 });
const ch = await chooserP; await sleep(400); await ch.setFiles(PDF); await sleep(900); rec.mark('attached');
const consent = page.getByTestId('consent-checkbox');
await consent.scrollIntoViewIfNeeded(); await clickEl(page, consent, { ms: 800, pause: 250 }); await sleep(700); rec.mark('consent');
await clickEl(page, page.getByRole('button', { name: 'Submit Application' }), { ms: 700, pause: 250 });
await page.getByRole('heading', { name: 'Application Submitted!' }).waitFor({ timeout: 120000 }); await sleep(600); rec.mark('submitted');
await sleep(2200);
await page.goto(APP + '/dashboard/applications', { waitUntil: 'networkidle' });
await page.getByText('Software Engineer — Python Backend').first().waitFor({ timeout: 30000 }); await sleep(500); rec.mark('applications');
const row = page.getByText('Software Engineer — Python Backend').first(); const b = await row.boundingBox();
if (b) await glide(page, b.x + 120, b.y + 10, 900); await sleep(1200);
for (const name of [/Update résumé/i, /Withdraw/i]) {
  const btn = page.getByRole('button', { name }).first(); if (await btn.count()) { const bb = await btn.boundingBox(); if (bb) await glide(page, bb.x + bb.width / 2, bb.y + bb.height / 2, 700); await sleep(1100); }
}
rec.mark('end'); await sleep(1200);
await rec.stop(); await ctx.close();
