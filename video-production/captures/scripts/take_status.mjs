// Take: the decision stays with a person: the recruiter's status control on Dev's page.
import { open, recorder, installCursor, clickEl, glide, sleep, login, APP, JOB_URL, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await login(page); await installCursor(page);
await page.goto(APP + JOB_URL + '/applications/' + IDS.dev, { waitUntil: 'networkidle' });
await page.getByText('Evidence Score').first().waitFor(); await page.mouse.move(800, 500); await sleep(1500);
const rec = await recorder(page, new URL('../raw/status/frames', import.meta.url).pathname);
await rec.start(); rec.mark('page'); await sleep(1000);
const sel = page.locator('select, [role=combobox]').first();
await clickEl(page, sel, { ms: 900, pause: 300 }); rec.mark('open'); await sleep(2600);
await page.keyboard.press('Escape'); await sleep(800); await rec.stop(); await ctx.close();
