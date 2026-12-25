// Re-measure, both sides in one browser: Jake replaces his AI-tailored résumé with his honest one (My Applications →
// Update résumé), Kafka workers re-analyse it, then the recruiter's view of Jake updates (score, echo flags gone).
import { open, recorder, installCursor, glide, clickEl, smoothTo, sleep, login, APP, IDS } from './lib.mjs';
const PDF = new URL('../../../backend/demo/resumes/jake.pdf', import.meta.url).pathname;
const { ctx, page } = await open({});
await installCursor(page);
const signout = async () => { await page.goto(APP + '/api/auth/signout', { waitUntil: 'networkidle' });
  const so = page.getByRole('button', { name: 'Sign out' }); if (await so.count()) { await so.click(); await sleep(1200); } };
await signout();
await page.goto(APP + '/signin', { waitUntil: 'networkidle' });
await page.getByPlaceholder('name@example.com').fill('jake.ryan@candidates.test');
await page.getByPlaceholder('••••••••').fill(process.env.DEMO_PASSWORD || 'HireX-demo-2026');
await page.getByRole('button', { name: 'Sign in', exact: true }).click(); await page.waitForURL(u => !u.pathname.startsWith('/signin'));
await page.goto(APP + '/dashboard/applications', { waitUntil: 'networkidle' }); await page.mouse.move(900, 300); await sleep(1500);
const rec = await recorder(page, new URL('../raw/remeasure/frames', import.meta.url).pathname);
await rec.start(); rec.mark('candidate'); await sleep(1000);
const chooserP = page.waitForEvent('filechooser');
await clickEl(page, page.getByText('Update résumé').first(), { ms: 900, pause: 300 });
const ch = await chooserP; await sleep(400); await ch.setFiles(PDF); rec.mark('uploaded');
await page.getByText(/updated analysis shortly|re-analys|updated/i).first().waitFor({ timeout: 60000 }).catch(() => {});
await sleep(2200); rec.mark('notice');
await rec.stop();
// recruiter side
await signout(); await login(page);
const url = APP + `/admin/companies/${IDS.company}/jobs/${IDS.pyjob}/applications/${IDS.jake}`;
await page.goto(url, { waitUntil: 'networkidle' }); await page.getByText('Evidence Score').first().waitFor(); await page.mouse.move(900, 300);
const rec2 = await recorder(page, new URL('../raw/remeasure_r/frames', import.meta.url).pathname);
await rec2.start(); rec2.mark('recruiter'); await sleep(1200);
const score = page.getByText('Evidence Score').first(); const b = await score.boundingBox(); if (b) await glide(page, b.x + 60, b.y + 60, 900);
await sleep(1500);
await smoothTo(page, page.getByText('Assessment Reliability').first(), 'start', 1300); rec2.mark('reliability'); await sleep(2000);
await smoothTo(page, page.getByText('Back to Applications').first(), 'start', 1000);
await clickEl(page, page.getByRole('button', { name: 'Evidence Analysis' }), { ms: 700, pause: 300 }); await sleep(1200);
await smoothTo(page, page.getByText('Writing automated tests').first(), 'center', 1300); rec2.mark('tests'); await sleep(2500);
await rec2.stop(); await ctx.close();
