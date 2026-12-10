// holdall.mjs — 4개 블로그의 2026년 예약 글을 모두 2027-06 로 미룸(삭제 안 함). resched.mjs 사용.
import { chromium } from 'playwright';
import { execFileSync } from 'child_process';
const BLOGS = [[9334, 'dream7510'], [9336, 'dreampass7510'], [9333, 'cham_sr'], [9335, 'hcning20']];
const list = async (port, id) => {
  const br = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
  const page = br.contexts()[0].pages().filter((p) => !p.url().startsWith('devtools')).at(-1);
  const h = (d) => d.accept().catch(() => {}); page.on('dialog', h);
  await page.goto(`https://blog.naver.com/PostWriteForm.naver?blogId=${id}`); await page.waitForTimeout(5000);
  const f = page.frames().find((x) => x.name() === 'mainFrame') || page.mainFrame();
  const c = f.locator('.se-popup-button-cancel'); if (await c.count()) await c.first().click();
  await page.waitForTimeout(800);
  await f.locator('button', { hasText: /예약 발행/ }).first().click(); await page.waitForTimeout(1500);
  const r = await f.evaluate(() => [...document.querySelectorAll('button[data-click-area="tpb*t.schedulelist"]')].map((b) => ({ when: b.querySelector('span[class*=date]').textContent, title: b.querySelector('strong').textContent })));
  page.off('dialog', h); await br.close();
  return r;
};
for (const [port, id] of BLOGS) {
  const due = (await list(port, id)).filter((x) => x.when.startsWith('2026')).sort((a, b) => a.when.localeCompare(b.when));
  console.log(`== ${id}: ${due.length}건`);
  for (const [i, x] of due.entries()) {
    const when = `2027-06-${String(10 + i).padStart(2, '0')} ${x.when.slice(11)}`;
    try { execFileSync('node', ['resched.mjs', String(port), id, x.title, when, '--go'], { stdio: ['ignore', 'pipe', 'pipe'], timeout: 180000 }); console.log('  옮김', x.when, '→', when, x.title.slice(0, 24)); }
    catch (e) { console.log('  ❌ 실패', x.when, x.title.slice(0, 24), String(e.stdout || e.message).split('\n').filter((l) => l.includes('❌'))[0] || ''); }
  }
  console.log('  남은 2026 예약:', (await list(port, id)).filter((x) => x.when.startsWith('2026')).length);
}
console.log('HOLD_DONE');
