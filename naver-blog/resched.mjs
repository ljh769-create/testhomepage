// resched.mjs — 네이버 예약 글의 날짜만 옮김. node resched.mjs <port> <blogId> "<제목 앞부분>" "YYYY-MM-DD HH:MM" [--go]
import { chromium } from 'playwright';
const [port, blogId, title, when, go] = process.argv.slice(2);
const [, Y, Mo, D, H, Mi] = when.match(/(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d)/).map((x, i) => (i ? Number(x) : x));
const br = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
const page = br.contexts()[0].pages().filter((p) => !p.url().startsWith('devtools')).at(-1);
page.on('dialog', (d) => { console.log('dialog:', d.message()); d.accept().catch(() => {}); });
const wait = (ms) => page.waitForTimeout(ms);
const open = async () => {
  await page.goto(`https://blog.naver.com/PostWriteForm.naver?blogId=${blogId}`, { waitUntil: 'domcontentloaded' }); await wait(5000);
  const f = page.frames().find((x) => x.name() === 'mainFrame') || page.mainFrame();
  const cancel = f.locator('.se-popup-button-cancel'); if (await cancel.count()) { await cancel.first().click(); await wait(800); }
  const help = f.locator('.se-help-panel-close-button'); if (await help.count()) await help.first().click().catch(() => {});
  await f.locator('button', { hasText: /예약 발행/ }).first().click(); await wait(1500);
  return f;
};
const list = (f) => f.evaluate(() => [...document.querySelectorAll('button[data-click-area="tpb*t.schedulelist"]')].map((b) => b.querySelector('span[class*=date]').textContent + ' ' + b.querySelector('strong').textContent));
try {
  let f = await open();
  const before = await list(f);
  await f.locator('button[data-click-area="tpb*t.schedulelist"]', { hasText: title }).first().click(); await wait(2000);
  const ok = f.locator('.se-popup-button-confirm'); if (await ok.count()) await ok.first().click(); await wait(6000);
  const st = await f.evaluate(() => ({ t: document.querySelector('.se-title-text')?.innerText, img: document.querySelectorAll('.se-component.se-image, .se-component.se-imageStrip, .se-component.se-imageGroup').length, len: document.querySelector('.se-content')?.innerText.length }));
  console.log('불러온 글', JSON.stringify(st));
  if (!st.t?.includes(title) || st.len < 2000) throw new Error('글이 제대로 안 열림 — 중단');
  await f.locator('button[data-click-area="tpb.publish"]').first().click(); await wait(2000);
  const isRes = await f.locator('input[class*=input_date]').count();
  if (!isRes) { await f.locator('label:has-text("예약")').first().click(); await wait(1000); }
  await f.click('input[class*=input_date]'); await wait(700);
  for (let i = 0; i < 12; i++) {
    const [cy, cm] = await f.evaluate(() => [document.querySelector('.ui-datepicker-year')?.textContent, document.querySelector('.ui-datepicker-month')?.textContent].map((x) => parseInt(x, 10)));
    if (cy === Y && cm === Mo) break;
    await f.click((cy * 12 + cm) < (Y * 12 + Mo) ? '.ui-datepicker-next' : '.ui-datepicker-prev'); await wait(400);
  }
  await f.click(`.ui-datepicker button.ui-state-default:text-is("${D}")`); await wait(500);
  await f.selectOption('select[class*=hour_option]', String(H).padStart(2, '0'));
  await f.selectOption('select[class*=minute_option]', String(Mi).padStart(2, '0'));
  const got = await f.evaluate(() => ({ d: document.querySelector('input[class*=input_date]').value, h: document.querySelector('select[class*=hour_option]').value, m: document.querySelector('select[class*=minute_option]').value, radio: document.querySelector('input[type=radio]:checked[id*=time], input[type=radio]:checked[name*=time]')?.id }));
  console.log('설정', JSON.stringify(got));
  await page.screenshot({ path: `shots/resched-${blogId}.png` });
  if (Number(got.d.replace(/\D/g, '').slice(-2)) !== D || Number(got.h) !== H) throw new Error('날짜 설정 확인 실패 — 중단');
  if (go !== '--go') { console.log('시험만 함(발행 안 누름)'); }
  else {
    await f.locator('button[data-testid="seOnePublishBtn"], button[class*="confirm_btn"]').first().click(); await wait(8000);
    f = await open();
    console.log('전:', before.join(' | ')); console.log('후:', (await list(f)).join(' | '));
  }
} catch (e) { console.error('❌', e.message.split('\n')[0]); process.exitCode = 1; }
process.exit();
