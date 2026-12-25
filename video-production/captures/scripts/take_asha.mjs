// Take: Asha's evidence: R2 "prevent duplicate payments" ← "idempotent checkout retries" (paraphrase, cited).
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, login, APP, JOB_URL, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await login(page); await installCursor(page);
await page.goto(APP + JOB_URL + '/applications/' + IDS.asha, { waitUntil: 'networkidle' });
await page.getByText('Evidence Score').first().waitFor(); await page.mouse.move(700, 300); await sleep(1500);
const rec = await recorder(page, new URL('../raw/asha/frames', import.meta.url).pathname);
await rec.start(); rec.mark('overview'); await sleep(1200);
await clickEl(page, page.getByRole('button', { name: 'Evidence Analysis' }), { ms: 700, pause: 300 });
await sleep(1500); rec.mark('tab');
await smoothTo(page, page.getByText('Design payment APIs that prevent duplicate payments').first(), 'center', 1600);
rec.mark('r2'); await glide(page, 560, 470, 900); await sleep(3800);
await rec.stop(); await ctx.close();
