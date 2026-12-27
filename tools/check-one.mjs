import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
const read = name => readFileSync(new URL('../cloud/' + name, import.meta.url), 'utf8');
const html = read('index.html');
const scripts = read('annual.js') + read('plans.js');
const {plans, quotes, translations} = JSON.parse(runInNewContext(scripts + '\nJSON.stringify({plans,quotes,translations})'));
assert.deepEqual(plans, [{mb:300,download:600},{mb:500,download:1000},{mb:1000,download:2000}]);
assert.deepEqual(quotes.KR.amounts, [28500,41500,78000]);
assert.deepEqual(quotes.US.amounts, [1899,2799,5099]);
assert.equal(Object.keys(quotes).length, 53);
assert.equal(Object.values(quotes).flatMap(row=>row.amounts).filter(Boolean).length, 96);
assert.equal(Object.values(quotes).filter(row => row.amounts.some(Boolean)).length, 45);
for(const [country, row] of Object.entries(quotes)) {
  assert.match(country,/^[A-Z]{2}$/);
  assert.match(row.currency,/^[A-Z]{3}$/);
  assert.deepEqual(Object.keys(row).sort(), ['amounts','currency','decimals','taxPending']);
  assert.equal(row.amounts.length, 3);
  if (row.taxPending) assert(row.amounts.every(a => a === null));
  assert(row.amounts.every(a => a === null || Number.isSafeInteger(a) && a > 0));
}
assert.equal(Object.keys(translations).length, 13);
for(const words of Object.values(translations)) {
  for(const [, key] of html.matchAll(/data-copy="([a-zA-Z]+)"/g)) assert(words[key], key);
  assert.equal(words.names.length, 3);
  assert(words.download.includes('{size}'));
}
assert.doesNotMatch(scripts + html + read('view.js'), /id="monthly"|pagecoda|webFloor|[0-9]+0 GB|checkout\.|fetch\(|pri_[a-z0-9]+/i);
console.log("Checked annual estimates, currency units, language coverage and public fields.");
