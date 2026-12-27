import { test, expect } from '@playwright/test'
test('dashboard and independent replay', async ({ page }) => {
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('response', r => { if (r.status() >= 500) errors.push(r.url()) })
  await page.goto('/')
  await expect(page.locator('nav button')).toHaveCount(9)
  for (let i = 0; i < 9; i++) {
    await page.locator('nav button').nth(i).click()
    await expect(page.locator('#page')).not.toBeEmpty()
    if (i === 2) {
      await expect(page.locator('#conversation .person')).toBeVisible()
      await page.locator('#msg').fill('कल सुबह डिलीवरी कर दीजिए')
      await page.locator('#msg').press('Enter')
      await expect(page.locator('.thread .bubble').last()).toContainText('पुष्टि')
    }
    if (i === 7) {
      await expect(page.locator('#chatlog .bubble')).toHaveCount(1)
      await page.locator('#aiLab').uncheck({ force: true }).catch(() => { })
      await page.locator('#sampleLab').selectOption('0')
      await page.locator('#loadLab').click()
      await expect(page.locator('#sessionTitle')).toContainText('CONV001')
      await page.locator('#playLab').click()
      await expect(page.locator('#chatlog .bubble')).toHaveCount(5)
      await page.locator('#compareLab').click()
      await expect(page.locator('#comparison')).toContainText('"passed": true')
    }
    if (i === 8) {
      await page.locator('#runLab').click()
      await expect(page.locator('#casesLab details')).toHaveCount(300, { timeout: 50000 })
      await expect(page.locator('.scoregrid')).toContainText('100')
    }
    await page.screenshot({ path: 'reports/page-' + i + '.png' })
  }
  expect(errors).toEqual([])
  await page.setViewportSize({ width: 390, height: 844 })
  await page.locator('nav button').nth(7).click()
  await expect(page.locator('#labForm')).toBeVisible()
  expect(await page.locator('nav button').evaluateAll(els => els.every((e, i) => !i || e.getBoundingClientRect().left >= els[i - 1].getBoundingClientRect().right))).toBeTruthy()
  await page.screenshot({ path: 'reports/mobile.png', fullPage: true })
})
