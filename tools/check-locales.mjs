import {readFileSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
import assert from 'node:assert/strict'
const code=readFileSync(new URL('../assets/locales.js',import.meta.url),'utf8')
const locales=JSON.parse(readFileSync(new URL('catalog.json',import.meta.url)))
const links=Object.keys(locales).map(hreflang=>({hreflang,pathname:hreflang==='en'?'/':'/'+hreflang.toLowerCase()+'/'}))
function visit(languages,saved,path='/',blocked=false) {
  let target=path, onClick
  const menu={querySelectorAll:()=>links,addEventListener:(_,fn)=>{onClick=fn}}
  const document={querySelector:()=>menu,addEventListener(){}}
  const localStorage={getItem(){if(blocked)throw Error();return saved},setItem(_,value){if(blocked)throw Error();saved=value}}
  const location=new URL('https://velocitycraft.app'+path)
  location.replace=href=>{target=href.replace(location.origin,'')}
  runInNewContext(code,{document,localStorage,navigator:{languages},location,URL})
  return {target,choose(lang){onClick({target:{closest:()=>links.find(a=>a.hreflang===lang)},preventDefault(){}});return saved}}
}
for(const {hreflang,pathname} of links) {
  assert.equal(visit([hreflang]).target,pathname)
  assert.equal(visit(['en'],hreflang).target,pathname)
  assert.equal(visit(['ko'],'en').choose(hreflang),hreflang)
}
assert.equal(visit(['ko-KR'],'en').target,'/')
assert.equal(visit(['ko-KR'],'en','/?lang=ja&utm_source=home#x').target,'/ja/?utm_source=home#x')
assert.equal(visit(['ko-KR'],'ko','/ja/omniwake/').target,'/ja/omniwake/')
assert.equal(visit(['zh-TW']).target,'/zh-hant/')
assert.equal(visit(['zh-HK']).target,'/zh-hant/')
assert.equal(visit(['zh-CN']).target,'/zh-hans/')
assert.equal(visit(['it-IT','pt-PT']).target,'/pt-br/')
assert.equal(visit(['it-IT']).target,'/')
assert.equal(visit(['ar'],null,'/',true).target,'/ar/')
visit(['ko'],null,'/ko/',true).choose('en')
assert.equal(links.find(a=>a.hreflang==='en').search,'?lang=en')
assert.equal(visit(['ko'],null,'/?lang=en',true).target,'/?lang=en')
console.log('Language selection, locale matching, preference and direct links passed')
