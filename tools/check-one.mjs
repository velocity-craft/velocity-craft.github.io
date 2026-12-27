import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
const read = name => readFileSync(new URL('../cloud/' + name, import.meta.url), 'utf8');
const html = read('index.html');
const scripts = read('annual.js') + read('plans.js');
const {plans, quotes, translations} = JSON.parse(runInNewContext(scripts + '\nJSON.stringify({plans,quotes,translations})'));
assert.deepEqual(plans, [{mb:300,download:600},{mb:500,download:1000},{mb:1000,download:2000}]);
assert.deepEqual([...html.matchAll(/<bdi>([^<]+)<\/bdi><\/li>/g)].map(m=>m[1]),
  ['Draftly', 'Inscape', 'Andante', 'OmniWake', 'Jeter Player', 'Klave']);
assert.equal(Object.keys(quotes).length, 192);
for (const [store, count] of [['apple',175],['play',174]]) {
  assert.equal(Object.values(quotes).filter(pair=>pair[store]).length, count);
  assert.deepEqual(quotes.KR[store], {currency:'KRW',decimals:0,monthly:[2900,4300,8000],annual:[29000,43000,80000]});
  assert.deepEqual(quotes.US[store], {currency:'USD',decimals:2,monthly:[199,299,549],annual:[1999,2999,5499]});
  for(const cycle of ['monthly','annual']) assert(html.includes('class="'+store+'-'+cycle+'"'));
}
assert.equal(quotes.BD.apple, undefined);
assert.equal(quotes.CN.play, undefined);
assert.equal(quotes.AR.apple.currency, 'USD');
assert.equal(quotes.AR.play.currency, 'ARS');
assert.deepEqual(quotes.JP.apple.monthly, [310,470,900]);
assert.deepEqual(quotes.JP.play.monthly, [306,468,891]);
for(const [country, pair] of Object.entries(quotes)) {
  assert.match(country,/^[A-Z]{2}$/);
  assert(pair.apple || pair.play);
  for (const [store,row] of Object.entries(pair)) {
    assert(['apple','play'].includes(store));
    assert.match(row.currency,/^[A-Z]{3}$/);
    assert([0,2,3].includes(row.decimals));
    assert.deepEqual(Object.keys(row).sort(), ['annual','currency','decimals','monthly']);
    for(const cycle of ['monthly','annual']) {
      assert.equal(row[cycle].length, 3);
      assert(row[cycle].every((a,i,all) => Number.isSafeInteger(a) && a > (all[i-1] ?? 0)));
    }
  }
}
assert.equal(Object.keys(translations).length, 13);
for(const [locale,words] of Object.entries(translations)) {
  assert(html.includes('value="'+locale+'"'));
  for(const [, key] of html.matchAll(/data-copy="([a-zA-Z]+)"/g)) assert(words[key], key);
  assert.equal(words.names.length, 3);
  assert(words.download.includes('{size}'));
  assert(words.notice.includes('App Store') && words.notice.includes('Google Play'));
  assert(words.monthly && words.annual && words.monthly !== words.annual);
  assert(words.spark.includes('Spark') && words.spark.includes('Plus Pass'));
}
const policies = ['en', 'ko'].map(lang => read('policy/'+lang+'.html'));
for (const policy of policies) {
  for (const part of ['App Store','Google Play','Spark','Jeter Player','id="terms"','id="refunds"','id="privacy"']) assert(policy.includes(part), part);
}
assert.match(policies[0], /does not sell subscriptions/);
assert.match(policies[1], /웹사이트에서는 구독을 판매하거나 결제를 받지 않습니다/);
assert.doesNotMatch(scripts + html + read('view.js') + policies.join(''), /paddle|pagecoda|webFloor|webAnnual|web price|web plan|웹 연간|[0-9]+0 GB|checkout\.|fetch\(|pri_[a-z0-9]+/i);
console.log('Checked both stores, 192 regions, 13 languages, 6 public apps and in-app policies.');
