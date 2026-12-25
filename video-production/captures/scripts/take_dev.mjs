// Take: applications list → Dev's page (score 77) → Evidence Analysis → R5/R6/R7 cite E8 → pipeline trace. One continuous take.
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, login, APP, JOB_URL, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await login(page);
await installCursor(page);
await page.goto(APP + JOB_URL + '/applications', { waitUntil: 'networkidle' });
await page.mouse.move(800, 450); await sleep(3500);                     // charts settle
const rec = await recorder(page, new URL('../raw/dev/frames', import.meta.url).pathname);
await rec.start(); rec.mark('list'); await sleep(1800);
const row = page.getByText('Dev Malhotra').first();
await smoothTo(page, row, 'center', 1200); rec.mark('row');
await glide(page, 1100, 520, 700); await sleep(500);
await clickEl(page, row, { ms: 800, pause: 350 });
await page.waitForURL(new RegExp(IDS.dev)); await page.getByText('Evidence Score').first().waitFor();
await sleep(600); rec.mark('dev_overview'); await sleep(2600);
await clickEl(page, page.getByRole('button', { name: 'Evidence Analysis' }), { ms: 750, pause: 300 });
await sleep(1600); rec.mark('evidence_tab');
await smoothTo(page, page.getByText('Design payment APIs that prevent duplicate payments').first(), 'start', 1600);
rec.mark('r2'); await sleep(1500);
await smoothTo(page, page.getByText('Production observability: metrics, tracing and alerting').first(), 'center', 1600);
rec.mark('r5'); await glide(page, 520, 470, 900); await sleep(3200);
await smoothTo(page, page.getByText('Kubernetes', { exact: true }).first(), 'center', 1400);
rec.mark('r7'); await sleep(2200);
await smoothTo(page, page.getByText('Agentic Pipeline Trace').first(), 'start', 1800);
rec.mark('trace'); await sleep(3500);
await rec.stop(); await ctx.close();
