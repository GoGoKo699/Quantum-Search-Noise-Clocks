#!/usr/bin/env node
'use strict';

// Read-only diagnosis of one exact public GitHub source. This does not replace
// the source-bound collector or turn an incomplete capture into a pass.
const fs=require('fs');
const path=require('path');
const {chromium}=require('playwright');

const URL='https://github.com/GoGoKo699/Quantum-Search-Noise-Clocks/blob/f4b56b8d1cd4ea1e9832461137e4405bac1f0bfb/science/critical-banks.md';
const EXPECTED=133;
const output=path.join(process.env.RUNNER_TEMP || process.cwd(),'search-diagnostic');
const clipped=(value,length=600)=>String(value).slice(0,length);

async function bounded(operation,label,milliseconds=10000) {
  let timer;
  try {
    return await Promise.race([
      operation(),
      new Promise((resolve,reject)=>{
        timer=setTimeout(()=>reject(new Error(label+' exceeded '+milliseconds+'ms')),milliseconds);
      })
    ]);
  } finally {clearTimeout(timer);}
}

// This returns direct DOM observations, including the same usable-MathML
// definition as the unchanged collector, with extra host-level diagnostics.
function snapshotPage(expected) {
  const root=document.querySelector('article.markdown-body');
  const brief=(value,n=600)=>String(value || '').slice(0,n);
  if(!root) return {article_present:false,url:location.href,title:document.title};
  const rendererHosts=[...root.querySelectorAll('math-renderer')];
  const allMath=[...root.querySelectorAll('math')];
  const topMath=allMath.filter(e=>!e.parentElement?.closest('math,annotation,annotation-xml'));
  const hosts=rendererHosts.length ? rendererHosts : topMath;
  const errors=[...root.querySelectorAll('merror,[data-mjx-error],.katex-error,math-renderer .flash-error')]
    .map(e=>({tag:e.localName,text:brief(e.textContent,1000)}));
  const records=hosts.map((host,i)=>{
    const rawNodes=host.localName==='math' ? [host] : [...host.querySelectorAll('math')];
    const nodes=rawNodes.filter(e=>!e.parentElement?.closest('math,annotation,annotation-xml'));
    let usable=false,plainText='',symbolNodes=0,totalNodes=0;
    if(nodes.length===1) {
      totalNodes=nodes[0].querySelectorAll('*').length;
      const copy=nodes[0].cloneNode(true);
      for(const node of copy.querySelectorAll('annotation,annotation-xml')) node.remove();
      plainText=copy.textContent.trim();
      symbolNodes=copy.querySelectorAll('mi,mo,mn,mtext,ms').length;
      usable=!!plainText && symbolNodes>0;
    }
    const attributes=Object.fromEntries([...host.attributes]
      .map(a=>[a.name,brief(a.value,600)]));
    const annotations=[...host.querySelectorAll('annotation')]
      .map(a=>({encoding:a.getAttribute('encoding'),text:brief(a.textContent,1000)}));
    return {index:i+1,tag:host.localName,attributes,
      raw_math_nodes:rawNodes.length,top_math_nodes:nodes.length,
      total_mathml_descendants:totalNodes,symbol_nodes:symbolNodes,usable,
      plain_mathml_text:brief(plainText,1000),host_text:brief(host.textContent,600),annotations};
  });
  const text=root.innerText || root.textContent || '';
  const usable=records.filter(x=>x.usable).length;
  return {article_present:true,url:location.href,title:document.title,
    article_text_length:text.length,article_start:brief(text,1200),article_end:text.slice(-1200),
    article_descendant_nodes:root.querySelectorAll('*').length,
    expected_hosts:expected,renderer_hosts:rendererHosts.length,
    all_math_nodes:allMath.length,top_math_nodes:topMath.length,
    observed_hosts:hosts.length,usable_hosts:usable,errors,
    collector_readiness_conditions:errors.length===0 && hosts.length===expected && usable===expected,
    nonusable_hosts:records.filter(x=>!x.usable),hosts:records};
}

(async()=>{
  fs.mkdirSync(output,{recursive:true});
  const browser=await chromium.launch({headless:true});
  const summary={diagnostic_only:true,source_url:URL,expected_math_hosts:EXPECTED,
    revision:'f4b56b8d1cd4ea1e9832461137e4405bac1f0bfb',
    started_at:new Date().toISOString(),runtime:{node:process.version,
      playwright:require('playwright/package.json').version,browser:browser.version()},
    widths:[]};
  try {
    for(const width of [1440,760]) {
      const context=await browser.newContext({viewport:{width,height:1000}});
      const page=await context.newPage();
      const record={width,url:URL,observed_at:new Date().toISOString(),
        status:null,page_errors:[],console_errors:[],snapshots:[],artifact_errors:[]};
      page.on('pageerror',error=>{if(record.page_errors.length<20) record.page_errors.push(clipped(error));});
      page.on('console',message=>{
        if(message.type()==='error' && record.console_errors.length<20)
          record.console_errors.push(clipped(message.text()));
      });
      try {
        const response=await page.goto(URL,{waitUntil:'domcontentloaded',timeout:60000});
        record.status=response?.status() ?? null;
        record.final_url=page.url();
        if(record.final_url!==URL) throw new Error('Navigation redirected away from exact pinned URL');
        await page.locator('article.markdown-body').first().waitFor({state:'visible',timeout:30000});
        await bounded(()=>page.evaluate(async()=>{
          for(let y=0,steps=0;y<document.body.scrollHeight && steps<200;y+=900,steps++) {
            window.scrollTo(0,y);
            await new Promise(resolve=>setTimeout(resolve,50));
          }
          window.scrollTo(0,0);
        }),'Scroll for lazy rendering',15000);
        for(const delayMs of [0,1000,3000,8000]) {
          if(delayMs) await page.waitForTimeout(delayMs);
          const at=new Date().toISOString();
          try {
            const snapshot=await bounded(()=>page.evaluate(snapshotPage,EXPECTED),'Read-only DOM snapshot');
            record.snapshots.push({observed_at:at,delay_ms:delayMs,...snapshot});
            if(snapshot.collector_readiness_conditions) break;
          } catch(error) {
            record.snapshots.push({observed_at:at,delay_ms:delayMs,error:clipped(error)});
            break;
          }
        }
      } catch(error) {record.error=clipped(error);}
      try {
        const html=await bounded(()=>page.content(),'Read-only HTML save');
        fs.writeFileSync(path.join(output,'critical-'+width+'.html'),html);
        record.html='critical-'+width+'.html';
      } catch(error) {record.artifact_errors.push(clipped(error));}
      try {
        await page.screenshot({path:path.join(output,'critical-'+width+'.png'),fullPage:true,timeout:30000});
        record.screenshot='critical-'+width+'.png';
      } catch(error) {record.artifact_errors.push(clipped(error));}
      fs.writeFileSync(path.join(output,'critical-'+width+'.json'),JSON.stringify(record,null,2)+'\n');
      const last=record.snapshots.at(-1) || {};
      summary.widths.push({width,http_status:record.status,final_url:record.final_url,
        error:record.error || last.error || null,snapshots:record.snapshots.length,
        article_present:last.article_present ?? null,expected_hosts:EXPECTED,
        observed_hosts:last.observed_hosts ?? null,usable_hosts:last.usable_hosts ?? null,
        renderer_errors:last.errors || null,nonusable_host_indices:(last.nonusable_hosts || []).map(x=>x.index),
        readiness_conditions_observed:last.collector_readiness_conditions ?? null,
        page_errors:record.page_errors,console_errors:record.console_errors,
        artifacts:['critical-'+width+'.json',record.html,record.screenshot].filter(Boolean),
        artifact_errors:record.artifact_errors});
      await context.close();
    }
  } finally {
    await browser.close();
    summary.finished_at=new Date().toISOString();
    fs.writeFileSync(path.join(output,'diagnostic-summary.json'),JSON.stringify(summary,null,2)+'\n');
    console.log(JSON.stringify(summary,null,2));
  }
})().catch(error=>{console.error(clipped(error,1200));process.exitCode=1;});

