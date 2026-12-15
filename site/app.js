/* Evidence is immutable; selection, presentation and personal notes are local. */
(() => {
  const $ = id => document.getElementById(id);
  const arms = ['exact','point_64','point_128','point_256','point_512','fixed_confidence_64','fixed_confidence_128','fixed_confidence_256','fixed_confidence_512','adaptive_confidence'];
  const looks = [32,64,128,256,512];
  const names = arm => arm === 'exact' ? 'Exact feature cosine' : arm === 'adaptive_confidence' ? 'Adaptive confidence' : arm.startsWith('point_') ? `${arm.slice(6)}-bit point estimate` : `${arm.slice(17)}-bit confidence + fallback`;
  const fmt = (n,d=1) => n == null ? 'Undefined' : Number(n).toLocaleString('en-US',{maximumFractionDigits:d});
  const percent = n => n == null ? 'Undefined' : `${fmt(n*100,2)}%`;
  let index,summary,queryId=0,galleryId=0,page=0,stage=4,token=0,timer;
  let queryData,seedData,galleryData,prefixes,truth,currentTrace,undoNote;
  const cache = new Map();
  const hash = async bytes => [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(n=>n.toString(16).padStart(2,'0')).join('');
  const binary = text => Uint8Array.from(atob(text),c=>c.charCodeAt(0));
  const u16 = bytes => { const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);return Uint16Array.from({length:bytes.length/2},(_,i)=>view.getUint16(i*2,true)); };
  async function fetchChecked(item,compressed=true) {
    if(cache.has(item.path))return cache.get(item.path);
    const response=await fetch(`data/${item.path}`,{cache:'no-cache'});if(!response.ok)throw Error(`Evidence request failed (${response.status}).`);
    const bytes=new Uint8Array(await response.arrayBuffer());if(await hash(bytes)!==item.sha256)throw Error('Evidence checksum differs from the published manifest.');
    let raw=bytes;
    if(compressed){if(!('DecompressionStream' in window))throw Error('This browser cannot decompress the saved evidence. Use a current browser or inspect the repository.');raw=new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());}
    if(item.decoded_sha256 && await hash(raw)!==item.decoded_sha256)throw Error('Decoded evidence checksum differs.');
    const value=JSON.parse(new TextDecoder().decode(raw));cache.set(item.path,value);if(cache.size>30)cache.delete(cache.keys().next().value);return value;
  }
  function stop(){clearInterval(timer);timer=undefined;$('play').textContent='Play trace';}
  function showReview(){ $('review').hidden=false;$('desk-title').focus();$('review').scrollIntoView({block:'start'}); }
  $('open-desk').addEventListener('click',showReview);
  $('close-desk').addEventListener('click',()=>{stop();$('review').hidden=true;$('open-desk').focus();});
  $('theme').addEventListener('click',()=>document.body.classList.toggle('dark'));
  function queryList(){
    if(!index)return;
    const search=$('query-search').value.trim();let rows=index.query_index.filter(r=>!search||String(r.query+1).includes(search));
    const sort=$('sort').value;
    if(sort==='fallbacks')rows.sort((a,b)=>b.extra_fallbacks-a.extra_fallbacks||a.query-b.query);
    if(sort==='bits')rows.sort((a,b)=>a.mean_bits-b.mean_bits||a.query-b.query);
    if(sort==='errors')rows.sort((a,b)=>b.errors-a.errors||a.query-b.query);
    const maxPage=Math.max(0,Math.ceil(rows.length/6)-1);page=Math.min(page,maxPage);
    $('query-count').textContent=`${rows.length} queries · page ${page+1} of ${maxPage+1}`;
    $('query-list').replaceChildren();
    for(const row of rows.slice(page*6,page*6+6)){
      const button=document.createElement('button');button.type='button';button.setAttribute('aria-pressed',String(row.query===queryId));
      const title=document.createElement('span');title.textContent=`Query ${row.query+1}`;const info=document.createElement('small');info.textContent=`${fmt(row.mean_bits)} mean bits · ${fmt(row.errors,0)} errors`;
      button.append(title,info);button.addEventListener('click',()=>{queryId=row.query;queryList();loadPair();});$('query-list').append(button);
    }
    if(!rows.length){const p=document.createElement('p');p.textContent='No matching query. Clear the query number to restore the list.';$('query-list').append(p);}
    $('previous').disabled=page===0;$('next').disabled=page===maxPage;
  }
  $('query-search').addEventListener('input',()=>{page=0;queryList();});$('sort').addEventListener('change',()=>{page=0;queryList();});
  $('previous').addEventListener('click',()=>{page--;queryList();});$('next').addEventListener('click',()=>{page++;queryList();});
  const threshold = () => $('threshold').value==='cos_4_5' ? .8 : .9;
  function classify(count,n,numberOfLooks){const cutoff=Math.acos(threshold())/Math.PI,r=Math.sqrt(Math.log(200*numberOfLooks)/(2*n));const low=Math.max(0,count/n-r),high=Math.min(1,count/n+r);return {low,high,point:count/n,verdict:high+1e-12<=cutoff?'Accept':low-1e-12>cutoff?'Reject':'Continue'};}
  function exactPair(q,g){
    let dot=0n,qn=0n,gn=0n;
    for(let i=0;i<q.length;i++){const a=BigInt(q[i]),b=BigInt(g[i]);dot+=a*b;qn+=a*a;gn+=b*b;}
    if(qn===0n||gn===0n)return {valid:false,dot:String(dot),queryNormSquared:String(qn),galleryNormSquared:String(gn),verdict:'Invalid'};
    const a=$('threshold').value==='cos_4_5'?4n:9n,b=$('threshold').value==='cos_4_5'?5n:10n;
    return {valid:true,dot:String(dot),queryNormSquared:String(qn),galleryNormSquared:String(gn),verdict:dot>=0n&&b*b*dot*dot>=a*a*qn*gn?'Accept':'Reject',cosine:Number(dot)/Math.sqrt(Number(qn)*Number(gn))};
  }
  async function loadPair(){
    if(!index)return;
    const raw=Number($('gallery').value);if(!Number.isInteger(raw)||raw<1||raw>6238){$('load-status').textContent='Choose a whole gallery row from 1 to 6238.';return;}
    galleryId=raw-1;stop();const mine=++token;$('pair-content').hidden=true;$('retry').hidden=true;$('load-status').textContent='Checking saved query, sketch and gallery evidence…';
    $('selected-query').textContent=`Query ${queryId+1} / gallery ${galleryId+1}`;
    try{
      const si=index.seed_chunks.find(s=>String(s.seed)===$('seed').value);const chunk=Math.floor(queryId/16);
      const [qc,sc,gc]=await Promise.all([fetchChecked(index.query_chunks[chunk]),fetchChecked(si.queries[chunk]),fetchChecked(index.gallery_chunks[Math.floor(galleryId/64)])]);
      if(mine!==token)return;
      queryData=qc.find(r=>r.query===queryId);seedData=sc.find(r=>r.query===queryId);galleryData=gc.rows[galleryId-gc.start];
      if(!queryData||!seedData||!galleryData)throw Error('The saved evidence does not contain this pair.');
      const deltas=binary(seedData.prefix_deltas_u8_u8_u8_u8_u16le);prefixes=new Uint16Array(5*6238);const last=u16(deltas.slice(4*6238));for(let i=0;i<5;i++)for(let g=0;g<6238;g++)prefixes[i*6238+g]=(i?prefixes[(i-1)*6238+g]:0)+(i===4?last[g]:deltas[i*6238+g]);truth=binary(queryData.truth_bits_u8);
      const exact=exactPair(queryData.features,galleryData);const ti=$('threshold').value==='cos_4_5'?0:1;const width=Math.ceil(6238/8);
      const saved=Boolean(truth[ti*width+Math.floor(galleryId/8)]&(1<<(galleryId%8)));
      if(exact.valid && saved!==(exact.verdict==='Accept'))throw Error('Exact pair reconstruction disagrees with saved truth.');
      currentTrace=looks.map((n,i)=>({bits:n,mismatches:prefixes[i*6238+galleryId],...classify(prefixes[i*6238+galleryId],n,5)}));
      let selected=currentTrace.findIndex(r=>r.verdict!=='Continue');if(selected<0)selected=4;
      stage=selected;$('pair-content').hidden=false;$('load-status').textContent='Saved evidence checks passed. Exact pair predicate reconstructed in this browser.';
      renderPair(exact);loadNote();$('affected-setting').hidden=!queryData.metrics.some(r=>r.false_approvals+r.false_rejections>0);
      history.replaceState(null,'',`?query=${queryId+1}&gallery=${galleryId+1}&seed=${si.seed}&threshold=${$('threshold').value}#review`);
    }catch(error){if(mine!==token)return;$('load-status').textContent=error.message;$('retry').hidden=false;}
  }
  $('load-pair').addEventListener('click',loadPair);$('retry').addEventListener('click',loadPair);$('threshold').addEventListener('change',loadPair);$('seed').addEventListener('change',loadPair);
  $('gallery').addEventListener('keydown',e=>{if(e.key==='Enter')loadPair();});
  function renderPair(exact){
    const early=currentTrace.find(r=>r.verdict!=='Continue');const adaptive=early?early.verdict:`${exact.verdict} by exact fallback`;
    const fixed=classify(prefixes[4*6238+galleryId],512,1);const fixedVerdict=fixed.verdict==='Continue'?`${exact.verdict} by exact fallback`:fixed.verdict;
    $('verdicts').replaceChildren();for(const [label,value] of [['Exact reference',exact.verdict],['Adaptive rule',adaptive],['Fixed 512 confidence',fixedVerdict]]){const box=document.createElement('div');box.className='verdict';box.textContent=label;const strong=document.createElement('strong');strong.textContent=value;box.append(strong);$('verdicts').append(box);}
    $('exact-detail').textContent=exact.valid?`Exact cosine ≈ ${fmt(exact.cosine,6)}. The verdict uses arbitrary-precision integer products, with equality accepted; the displayed decimal is descriptive.`:'A zero norm has no defined cosine; this pair abstains.';
    const rows=seedData.records.filter(r=>r.threshold===$('threshold').value);
    $('cost-table').replaceChildren();for(const arm of arms){const r=rows.find(r=>r.arm===arm);const tr=document.createElement('tr');if(['fixed_confidence_512','adaptive_confidence'].includes(arm))tr.className='primary-row';for(const [i,v] of [names(arm),fmt(r.examined_bits/r.valid_pairs),fmt(r.exact_comparisons,0),fmt(r.fp,0),fmt(r.fn,0)].entries()){const cell=document.createElement(i===0?'th':'td');if(i===0)cell.scope='row';cell.textContent=v;tr.append(cell);}$('cost-table').append(tr);}
    drawTrace();drawCoordinates();
  }
  function drawTrace(){
    if(!currentTrace)return;
    const svg=$('trace'),cutoff=Math.acos(threshold())/Math.PI,x=p=>80+p*460;
    const visible=currentTrace.slice(0,stage+1);let html=`<line x1="80" y1="225" x2="640" y2="225" stroke="currentColor"/><line x1="${x(cutoff)}" y1="20" x2="${x(cutoff)}" y2="225" stroke="currentColor" stroke-dasharray="5 5"/><text x="${Math.min(510,x(cutoff)+8)}" y="16" fill="currentColor">Threshold mismatch</text>`;
    for(let i=0;i<5;i++){const r=currentTrace[i],y=48+i*36;html+=`<text x="8" y="${y+5}" fill="currentColor">${r.bits} bits</text>`;if(i<=stage){html+=`<line x1="${x(r.low)}" y1="${y}" x2="${x(r.high)}" y2="${y}" stroke="currentColor" stroke-width="${i===stage?5:2}"/><circle cx="${x(r.point)}" cy="${y}" r="5" fill="currentColor"/><text x="550" y="${y+5}" fill="currentColor">${r.verdict}</text>`;}}
    for(const value of [0,.2,.4,.6,.8,1])html+=`<text x="${x(value)}" y="250" fill="currentColor" text-anchor="middle">${value}</text>`;
    svg.innerHTML=html;svg.setAttribute('aria-label',`${visible.length} saved checkpoint intervals shown; current ${currentTrace[stage].bits} bits, ${currentTrace[stage].verdict}.`);
    const r=currentTrace[stage];$('stage-label').textContent=`${r.bits} bits · ${r.mismatches} mismatches`;
    const stopped=currentTrace.find(r=>r.verdict!=='Continue');
    $('trace-caption').textContent=`Mismatch-probability interval: ${fmt(r.low,4)} to ${fmt(r.high,4)}; cutoff ${fmt(cutoff,4)}. ${stopped?`The adaptive kernel stops at ${stopped.bits} bits. Later prefixes remain available from the separately executed fixed controls.`:'No sketch interval settles this pair; the adaptive kernel computes a fresh exact dot product after 512 bits.'}`;
    $('back-stage').disabled=stage===0;$('next-stage').disabled=stage===4;
    $('bit-ribbon').replaceChildren();currentTrace.forEach((r,i)=>{const el=document.createElement('span');el.textContent=`${r.mismatches}/${r.bits}`;if(i===stage)el.className='current';$('bit-ribbon').append(el);});
  }
  $('back-stage').addEventListener('click',()=>{stop();stage=Math.max(0,stage-1);drawTrace();});$('next-stage').addEventListener('click',()=>{stop();stage=Math.min(4,stage+1);drawTrace();});
  $('play').addEventListener('click',()=>{if(timer){stop();return;}stage=0;drawTrace();if(matchMedia('(prefers-reduced-motion: reduce)').matches){$('trace-caption').textContent+=' Reduced motion is enabled; use Next stage to inspect the remaining checkpoints.';return;}$('play').textContent='Stop trace';timer=setInterval(()=>{stage++;drawTrace();if(stage>=4)stop();},950);});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
  const noteKey=()=>`sketch-stop/note/${queryId}/${galleryId}/${$('seed').value}/${$('threshold').value}`;
  function loadNote(){undoNote=undefined;$('undo-note').disabled=true;try{$('note').value=localStorage.getItem(noteKey())||'';$('note-status').textContent='';}catch{$('note').value='';$('note-status').textContent='Browser storage is unavailable; export still includes your typed note.';}}
  $('save-note').addEventListener('click',()=>{try{localStorage.setItem(noteKey(),$('note').value);$('note-status').textContent='Note saved in this browser.';}catch{$('note-status').textContent='Could not save locally. Export the review to keep your note.';}});
  $('clear-note').addEventListener('click',()=>{undoNote=$('note').value;try{localStorage.removeItem(noteKey());}catch{}$('note').value='';$('undo-note').disabled=false;$('note-status').textContent='Note cleared. Undo is available until another pair is loaded.';});
  $('undo-note').addEventListener('click',()=>{if(undoNote===undefined)return;$('note').value=undoNote;try{localStorage.setItem(noteKey(),undoNote);}catch{}undoNote=undefined;$('undo-note').disabled=true;$('note-status').textContent='Previous note restored.';});
  function drawCoordinates(){
    const q=queryData.features,g=galleryData;const path=values=>values.map((v,i)=>`${i?'L':'M'}${(16+i*648/616).toFixed(2)} ${(85-v*.006).toFixed(2)}`).join('');
    $('coordinates').innerHTML=`<path d="M16 85H664" stroke="currentColor" opacity=".25"/><path d="${path(q)}" fill="none" stroke="#31584c" stroke-width="1.5"/><path d="${path(g)}" fill="none" stroke="#8b6528" stroke-width="1.5"/>`;coordinateValue();
  }
  function coordinateValue(){if(!queryData)return;const c=Number($('coordinate').value)-1;$('coordinate-value').textContent=Number.isInteger(c)&&c>=0&&c<617?`Query ${(queryData.features[c]/10000).toFixed(4)}; gallery ${(galleryData[c]/10000).toFixed(4)}`:'Choose a coordinate from 1 to 617.';}
  $('coordinate').addEventListener('input',coordinateValue);
  function pairDecision(gid){
    for(let i=0;i<looks.length;i++){const r=classify(prefixes[i*6238+gid],looks[i],5);if(r.verdict!=='Continue')return {verdict:r.verdict,early:looks[i]<512,fallback:false};}
    const ti=$('threshold').value==='cos_4_5'?0:1,width=Math.ceil(6238/8);const value=Boolean(truth[ti*width+Math.floor(gid/8)]&(1<<(gid%8)));
    return {verdict:value?'Accept':'Reject',early:false,fallback:true};
  }
  function nextQueue(kind){
    if(!currentTrace)return;
    const ti=$('threshold').value==='cos_4_5'?0:1,width=Math.ceil(6238/8);let found;
    for(let offset=1;offset<=6238;offset++){const gid=(galleryId+offset)%6238,d=pairDecision(gid),expected=Boolean(truth[ti*width+Math.floor(gid/8)]&(1<<(gid%8)));if((kind==='error'&&(d.verdict==='Accept')!==expected)||(kind==='fallback'&&d.fallback)||(kind==='stop'&&d.early)){found=gid;break;}}
    if(found===undefined){$('queue-status').textContent=`No ${kind==='error'?'adaptive error':kind==='fallback'?'exact fallback':'early stop'} for this query, seed and threshold. Choose another query or seed to inspect other cases.`;return;}
    $('gallery').value=found+1;$('queue-status').textContent=`Selected gallery row ${found+1} from the saved ${kind} queue.`;loadPair();
  }
  $('affected-setting').addEventListener('click',async()=>{const affected=queryData?.metrics.find(r=>r.false_approvals+r.false_rejections>0);if(!affected)return;$('threshold').value=affected.threshold;$('seed').value=affected.seed;await loadPair();nextQueue('error');});
  $('next-error').addEventListener('click',()=>nextQueue('error'));$('next-fallback').addEventListener('click',()=>nextQueue('fallback'));$('next-stop').addEventListener('click',()=>nextQueue('stop'));

  $('export').addEventListener('click',()=>{if(!currentTrace)return;const report={application:'Sketch Stop',scope:index.scope,query:queryId+1,gallery:galleryId+1,seed:seedData.seed,threshold:$('threshold').value,input_freeze_sha256:index.inputs_sha256,manifest_sha256:document.querySelector('meta[name=evidence-sha256]').content,query_features_scaled_10000:queryData.features,gallery_features_scaled_10000:galleryData,exact:exactPair(queryData.features,galleryData),saved_trace:currentTrace,query_records:seedData.records.filter(r=>r.threshold===$('threshold').value),personal_note:$('note').value,limitations:'Saved corpus replay, not deployment certification or measured latency. Personal note is not a study outcome.'};const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`sketch-stop-q${queryId+1}-g${galleryId+1}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('note-status').textContent='Review JSON prepared for download.';});
  function renderSummary(){
    $('all-results').replaceChildren();for(const r of summary.arms){const tr=document.createElement('tr');if(['adaptive_confidence','fixed_confidence_512'].includes(r.arm))tr.className='primary-row';for(const v of [r.threshold==='cos_4_5'?'0.8':'0.9',names(r.arm),fmt(r.mean_examined_bits),percent(r.fallback_fraction),percent(r.balanced_accuracy),fmt(r.fp,0),fmt(r.fn,0)]){const td=document.createElement('td');td.textContent=v;tr.append(td);}$('all-results').append(tr);}
    const primary=summary.primary_paired_comparisons;
    $('finding').textContent=primary.map(p=>{const bits=p.metrics.examined_bits.mean_difference_per_pair,extra=p.metrics.exact_comparisons.mean_difference_per_pair;return `At ${p.threshold==='cos_4_5'?'0.8':'0.9'}, adaptive uses ${fmt(Math.abs(bits))} ${bits<=0?'fewer':'more'} bits per pair and ${fmt(Math.abs(extra)*100,2)} percentage points ${extra>=0?'more':'fewer'} exact comparisons.`;}).join(' ')+' At 0.8, adaptive makes 125 false rejections versus 93 for the fixed control. This is no measured speedup.';
    $('overview').replaceChildren();$('intervals').replaceChildren();for(const p of primary){const a=summary.arms.find(r=>r.threshold===p.threshold&&r.arm==='adaptive_confidence');const line=document.createElement('div');line.className='finding-line';const strong=document.createElement('strong');strong.textContent=`${fmt(a.mean_examined_bits)} bits per pair`;const text=document.createElement('p');text.textContent=`At cosine ${p.threshold==='cos_4_5'?'0.8':'0.9'}: ${percent(a.fallback_fraction)} exact fallback; ${fmt(a.fp,0)} false approvals and ${fmt(a.fn,0)} false rejections over eight repeated seeds.`;line.append(strong,text);$('overview').append(line);const detail=document.createElement('p');detail.textContent=`Threshold ${p.threshold==='cos_4_5'?'0.8':'0.9'}, adaptive minus fixed 512: `+Object.entries(p.metrics).map(([key,m])=>`${key.replaceAll('_',' ')} ${fmt(m.mean_difference_per_pair,6)}, descriptive 95% interval [${m.descriptive_percentile_interval_95.map(v=>fmt(v,6)).join(', ')}]`).join('; ')+'. Gallery fixed; query/seed resampling is descriptive.';$('intervals').append(detail);}
  }
  async function init(){
    try{
      const response=await fetch('data/index.json',{cache:'no-cache'});if(!response.ok)throw Error(`Study manifest request failed (${response.status}).`);const bytes=new Uint8Array(await response.arrayBuffer());if(await hash(bytes)!==document.querySelector('meta[name=evidence-sha256]').content)throw Error('Study manifest checksum differs.');index=JSON.parse(new TextDecoder().decode(bytes));summary=await fetchChecked(index.summary,false);
      for(const seed of index.seeds){const option=document.createElement('option');option.value=seed;option.textContent=seed;$('seed').append(option);}
      const params=new URLSearchParams(location.search);const q=Number(params.get('query')),g=Number(params.get('gallery'));if(Number.isInteger(q)&&q>=1&&q<=1559)queryId=q-1;if(Number.isInteger(g)&&g>=1&&g<=6238)$('gallery').value=g;if(index.seeds.map(String).includes(params.get('seed')))$('seed').value=params.get('seed');if(index.thresholds.includes(params.get('threshold')))$('threshold').value=params.get('threshold');
      renderSummary();queryList();await loadPair();if(params.has('query'))showReview();
    }catch(error){$('finding').textContent=`The saved study could not load: ${error.message}`;$('load-status').textContent=error.message;$('retry').hidden=false;$('retry').onclick=()=>location.reload();}
  }
  const ticks=$('ruler-ticks');for(let i=0;i<=36;i++){const a=Math.PI+i*Math.PI/36,r=i%6?157:150;const line=document.createElementNS('http://www.w3.org/2000/svg','line');for(const [key,value] of Object.entries({x1:210+165*Math.cos(a),y1:270+165*Math.sin(a),x2:210+r*Math.cos(a),y2:270+r*Math.sin(a)}))line.setAttribute(key,value);ticks.append(line);}
  init();
})();
