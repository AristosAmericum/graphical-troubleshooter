/**
 * Tesla Service Manual Crawler
 * Crawls service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/
 * Saves each page as JSON with metadata + raw HTML + extracted text.
 *
 * Usage:
 *   npm install playwright
 *   node crawl_tesla_manual.js
 *
 * Output: ./raw/tesla_service_manual/
 */

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE_URL = 'https://service.tesla.com/docs/ModelY/ServiceManual/2025/en-us/';
const INDEX_URL = BASE_URL + 'index.html';
const OUT_DIR = path.join(__dirname, 'raw', 'tesla_service_manual');
const DELAY_MS = 1200; // polite crawl — 1.2s between pages

const visited = new Set();
const queue = [INDEX_URL];
const manifest = [];

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

function sanitizeFilename(url) {
  return url
    .replace(/^https?:\/\/[^/]+/, '')
    .replace(/[^a-zA-Z0-9_\-\.]/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 200) + '.json';
}

function isInScope(url) {
  return url.startsWith(BASE_URL) || url.startsWith(BASE_URL.replace('https://', 'http://'));
}

async function extractPageData(page, url) {
  return await page.evaluate((url) => {
    const title = document.title || '';

    // Extract main content text
    const mainSelectors = ['main', 'article', '#content', '.content', '.topic', '.body'];
    let contentEl = null;
    for (const sel of mainSelectors) {
      contentEl = document.querySelector(sel);
      if (contentEl) break;
    }
    const textContent = (contentEl || document.body).innerText || '';

    // Extract all headings
    const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => ({
      level: parseInt(h.tagName[1]),
      text: h.innerText.trim(),
      id: h.id || null
    }));

    // Extract all internal links
    const links = Array.from(document.querySelectorAll('a[href]'))
      .map(a => ({
        text: a.innerText.trim(),
        href: a.href
      }))
      .filter(l => l.href.startsWith('https://service.tesla.com'));

    // Extract any tables (common in service manuals — torque specs, part numbers)
    const tables = Array.from(document.querySelectorAll('table')).map(t => {
      const rows = Array.from(t.querySelectorAll('tr')).map(r =>
        Array.from(r.querySelectorAll('th,td')).map(c => c.innerText.trim())
      );
      return rows;
    });

    // Extract images with alt text
    const images = Array.from(document.querySelectorAll('img')).map(i => ({
      src: i.src,
      alt: i.alt || '',
      title: i.title || ''
    }));

    // Extract any breadcrumb / navigation hierarchy
    const breadcrumbs = Array.from(
      document.querySelectorAll('nav[aria-label*="read"] li, .breadcrumb li, .crumb, nav ol li')
    ).map(b => b.innerText.trim()).filter(Boolean);

    return {
      url,
      title,
      headings,
      textContent: textContent.slice(0, 50000), // cap at 50k chars per page
      links,
      tables,
      images,
      breadcrumbs,
      rawHtml: document.documentElement.outerHTML.slice(0, 200000)
    };
  }, url);
}

async function crawl() {
  fs.mkdirSync(OUT_DIR, { recursive: true });

  const browser = await chromium.launch({ headless: false }); // headless:false = uses real browser rendering
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
  });
  const page = await context.newPage();

  let pageCount = 0;

  while (queue.length > 0) {
    const url = queue.shift();
    if (visited.has(url)) continue;
    visited.add(url);

    console.log(`[${pageCount + 1}] Fetching: ${url}`);

    try {
      const response = await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 });
      const status = response?.status();

      if (status === 403 || status === 401) {
        console.warn(`  → ${status} blocked: ${url}`);
        continue;
      }

      if (status && status >= 400) {
        console.warn(`  → HTTP ${status}: ${url}`);
        continue;
      }

      const data = await extractPageData(page, url);

      // Enqueue new in-scope links
      for (const link of data.links) {
        if (isInScope(link.href) && !visited.has(link.href)) {
          queue.push(link.href);
        }
      }

      // Save page data
      const filename = sanitizeFilename(url);
      const outPath = path.join(OUT_DIR, filename);
      fs.writeFileSync(outPath, JSON.stringify(data, null, 2));

      manifest.push({
        url,
        title: data.title,
        headings: data.headings.slice(0, 5),
        breadcrumbs: data.breadcrumbs,
        file: filename,
        crawled_at: new Date().toISOString()
      });

      pageCount++;
      console.log(`  ✓ Saved "${data.title}" (${data.headings.length} headings, ${data.links.length} links found)`);

    } catch (err) {
      console.error(`  ✗ Error: ${err.message}`);
    }

    await sleep(DELAY_MS);
  }

  // Write manifest
  const manifestPath = path.join(OUT_DIR, '_manifest.json');
  fs.writeFileSync(manifestPath, JSON.stringify({
    source: 'Tesla Model Y Service Manual 2025',
    base_url: BASE_URL,
    crawled_at: new Date().toISOString(),
    total_pages: pageCount,
    pages: manifest
  }, null, 2));

  console.log(`\nDone. ${pageCount} pages saved to ${OUT_DIR}`);
  console.log(`Manifest: ${manifestPath}`);

  await browser.close();
}

crawl().catch(console.error);
