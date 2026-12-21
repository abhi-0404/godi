// Screenshot the storyboard: node shoot.cjs
const { chromium } = require('D:/personal/hackathons/WINTER HACKS/demo/video/node_modules/playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto('file:///' + path.join(__dirname, 'storyboard.html').replace(/\\/g, '/'));
  await page.waitForLoadState('load');
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(__dirname, 'storyboard.png'), fullPage: true });
  await browser.close();
  console.log('wrote storyboard.png');
})();
