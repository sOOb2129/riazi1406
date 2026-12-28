// ساخت نسخه‌ی نهایی خلاصه: فرمول‌ها از قبل با KaTeX ساخته می‌شوند و فونت‌هایشان داخل فایل قرار می‌گیرد،
// تا صفحه در نمایشگر فایل تلگرام، بدون اینترنت و بدون جاوااسکریپت هم درست دیده شود.
// استفاده: node rahnama/build.js manba/S16.Integral1.html kholase/S16.Integral1.html
'use strict';
const fs = require('fs');
const path = require('path');

const here = __dirname;
const katex = require(path.join(here, 'katex', 'katex.min.js'));

const [src, out] = process.argv.slice(2);
if (!src || !out) {
  console.error('usage: node rahnama/build.js <source.html> <output.html>');
  process.exit(2);
}

let html = fs.readFileSync(src, 'utf8');

// هر ارجاع به KaTeX از اینترنت حذف می‌شود
html = html.replace(/<link[^>]*katex[^>]*>\s*/gi, '');
html = html.replace(/<script[^>]*src="[^"]*katex[^"]*"[^>]*><\/script>\s*/gi, '');
html = html.replace(/<script>(?:(?!<\/script>)[\s\S])*renderMathInElement(?:(?!<\/script>)[\s\S])*<\/script>\s*/gi, '');

const decode = s => s
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"')
  .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&');

let count = 0;
const errors = [];
const render = (tex, displayMode) => {
  try {
    count++;
    return katex.renderToString(decode(tex).trim(), { displayMode, throwOnError: true, output: 'html', strict: 'ignore' });
  } catch (e) {
    errors.push(`${displayMode ? '\\[' : '\\('} ${tex} : ${e.message}`);
    return tex;
  }
};

// فقط متن صفحه پردازش می‌شود، نه داخل <script> و <style>
const parts = html.split(/(<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>)/i);
for (let i = 0; i < parts.length; i += 2) {
  parts[i] = parts[i]
    .replace(/\\\[([\s\S]+?)\\\]/g, (_, t) => render(t, true))
    .replace(/\\\(([\s\S]+?)\\\)/g, (_, t) => render(t, false));
}
html = parts.join('');

if (errors.length) {
  console.error('فرمول‌های خراب:\n' + errors.join('\n'));
  process.exit(1);
}

// CSS کاتکس با فونت‌های woff2 به‌صورت data URI
let css = fs.readFileSync(path.join(here, 'katex', 'katex.min.css'), 'utf8');
css = css.replace(/src:url\(fonts\/([^)]+?)\.woff2\)[^;}]*/g, (_, name) => {
  const data = fs.readFileSync(path.join(here, 'katex', 'fonts', name + '.woff2')).toString('base64');
  return `src:url(data:font/woff2;base64,${data}) format("woff2")`;
});
if (/url\(fonts\//.test(css)) {
  console.error('CSS کاتکس هنوز به فایل فونت بیرونی اشاره می‌کند');
  process.exit(1);
}
html = html.replace(/<\/head>/i, `<style id="katex-inline">${css}</style>\n</head>`);

fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html);
console.log(`ساخته شد: ${out} (${count} فرمول، ${(Buffer.byteLength(html) / 1024).toFixed(0)} KB)`);
