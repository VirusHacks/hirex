import { open, sleep, login, APP, IDS } from './lib.mjs';
const { ctx, page } = await open({ headless: true });
await login(page);
await page.goto(APP + `/admin/companies/${IDS.company}/jobs/${IDS.pyjob}/analytics`, { waitUntil: 'networkidle' }); await sleep(2500);
const cb = page.getByRole('combobox'); const n = await cb.count(); console.log('comboboxes', n);
for (let i = 0; i < n; i++) console.log(i, JSON.stringify(await cb.nth(i).innerText()), await cb.nth(i).isVisible());
await cb.nth(1).click(); await sleep(800);
console.log('options', await page.getByRole('option').allInnerTexts());
await ctx.close();
