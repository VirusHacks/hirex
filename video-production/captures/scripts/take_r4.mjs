// Take: on Dev's page the recruiter asks the assistant about the hidden skill; it answers from cited evidence (A1:E8).
import { open, recorder, installCursor, clickEl, smoothTo, sleep, login, typeHuman, APP, JOB_URL, IDS } from './lib.mjs';
const { ctx, page } = await open({});
await login(page); await installCursor(page);
await page.goto(APP + `/admin/companies/${IDS.company}/jobs/${IDS.pyjob}` + '/applications/' + IDS.jake, { waitUntil: 'networkidle' });
await page.getByText('Evidence Score').first().waitFor(); await page.mouse.move(900, 300); await sleep(1500);
const rec = await recorder(page, new URL('../raw/r4/frames', import.meta.url).pathname);
await rec.start(); rec.mark('page'); await sleep(900);
await clickEl(page, page.getByRole('button', { name: /Ask AI Assistant/ }).first(), { ms: 800, pause: 300 });
const box = page.getByPlaceholder(/Ask about candidates/); await box.waitFor(); await sleep(400);
await smoothTo(page, page.getByText('AI Recruitment Assistant').first(), 'start', 1100); rec.mark('open');
const sel = 'div.items-start.gap-3.text-sm'; const before = await page.locator(sel).count();
await clickEl(page, box, { ms: 600, pause: 200 });
await typeHuman(page, 'Which of Jake\'s claims should I verify in the interview?', 24);
await sleep(400); await page.keyboard.press('Enter'); rec.mark('asked');
const title = page.getByText('AI Recruitment Assistant').first();
await sleep(300); await smoothTo(page, title, 'start', 700);
for (let i = 0; i < 180; i++) {
  const n = await page.locator(sel).count(); const last = n ? await page.locator(sel).nth(n - 1).innerText() : '';
  if (n >= before + 2 && last.length > 60 && !/thinking/i.test(last)) break; await sleep(500);
}
await smoothTo(page, title, 'start', 900); await page.mouse.move(1250, 700);
await sleep(600); rec.mark('answered'); await sleep(4500);
await rec.stop(); await ctx.close();
