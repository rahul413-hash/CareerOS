(function(){
 var API_BASE_URL = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
  ? 'http://127.0.0.1:8000'
  : 'https://careeros-api-rahul.onrender.com';
 var $=function(i){return document.getElementById(i)},resume=$("resume"),job=$("job"),go=$("go");
 var reduce=false;try{reduce=matchMedia("(prefers-reduced-motion: reduce)").matches}catch(e){}
 var NL='\n';

 /* ---------- per-word split ---------- */
 function split(el){var i=0;(function walk(n){Array.prototype.slice.call(n.childNodes).forEach(function(c){
  if(c.nodeType===3){var f=document.createDocumentFragment();c.textContent.split(/(\s+)/).forEach(function(p){if(!p)return;
   if(/^\s+$/.test(p)){f.appendChild(document.createTextNode(' '))}else{var s=document.createElement('span');s.className='w';s.style.setProperty('--i',Math.min(i++,30));s.textContent=p;f.appendChild(s)}});n.replaceChild(f,c)}
  else if(c.nodeType===1&&c.tagName!=='BR')walk(c)})})(el)}
 var mTop=$('mTop'),mBase=$('mBase');mTop.innerHTML=mBase.innerHTML;
 document.querySelectorAll('[data-split],#mTop').forEach(split);

 /* ---------- reveal observer ---------- */
 var io=null;
 if(!reduce&&'IntersectionObserver' in window){io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('on');io.unobserve(e.target)}})},{threshold:.12})}
 function watch(el){if(io)io.observe(el);else el.classList.add('on')}
 function watchAll(){document.querySelectorAll('[data-split],[data-rev],#mStack').forEach(function(el){if(!el.__w){el.__w=1;watch(el)}})}

 /* ---------- platforms, rail cards ---------- */
 var PLATS=[['Workday','Single column'],['Taleo','Exact match'],['iCIMS','Plain text'],['Greenhouse','Clarity first'],['Lever','Searchable'],['SuccessFactors','Clean dates']];
 var GEN='General guidance';var TIPS={'General guidance':'Use a simple single-column layout, standard section headings, plain text, and the same wording the job posting uses. Pick a platform above for a more specific tip.',Workday:'Workday parses best from a simple single-column layout with standard section headings.',Taleo:'Taleo leans on exact keyword matches, so mirror the posting’s wording and avoid tables.',iCIMS:'iCIMS reads plain text well. Keep key details out of headers, footers and text boxes.',Greenhouse:'Greenhouse keeps your resume readable for recruiters, so clarity beats keyword stuffing.',Lever:'Lever makes resumes searchable, so put role titles and skills in plain text.',SuccessFactors:'SuccessFactors favors clean formatting and clearly dated work history.'};
 var PLAT=GEN,track=$('railTrack'),cards=[];
 PLATS.forEach(function(p,i){var b=document.createElement('button');b.type='button';b.className='card';b.setAttribute('data-rev','');b.style.setProperty('--d',(i*70)+'ms');
  b.innerHTML='<canvas class="plate" data-kind="'+i+'" aria-hidden="true"></canvas><div class="card-b"><h3 class="disp"></h3><div class="row lab"><span class="muted">ATS 0'+(i+1)+' / 06</span><span class="red"></span></div><p></p></div>';
  b.querySelector('h3').textContent=p[0];b.querySelector('.red').textContent=p[1];b.querySelector('p').textContent=TIPS[p[0]];
  b.setAttribute('aria-label','Target '+p[0]+' in the analyzer');
  b.addEventListener('click',function(){pb[i+1].click();$('analyze').scrollIntoView({behavior:reduce?'auto':'smooth'})});
  b.addEventListener('focus',function(){var span=S.rail.offsetHeight-S.rail.firstElementChild.offsetHeight;if(!railMax||span<=0)return;
   var need=Math.min(railMax,Math.max(0,b.offsetLeft-parseFloat(getComputedStyle(track).paddingLeft))),rp=need/railMax,top=S.rail.getBoundingClientRect().top+window.scrollY;
   window.scrollTo({top:top+(.06+.88*rp)*span+inset,behavior:'auto'})});
  track.appendChild(b);cards.push(b)});
 function syncCards(){cards.forEach(function(c,i){c.classList.toggle('sel',PLATS[i][0]===PLAT)})}

 /* ---------- generated plates ---------- */
 function rng(s){return function(){s=(s*1664525+1013904223)%4294967296;return s/4294967296}}
 function fit(c){var d=Math.min(2,window.devicePixelRatio||1),w=c.clientWidth,h=c.clientHeight;if(!w||!h)return null;
  c.width=Math.round(w*d);c.height=Math.round(h*d);var x=c.getContext('2d');x.setTransform(d,0,0,d,0,0);return{x:x,w:w,h:h}}
 function drawPlate(c,k){var f=fit(c);if(!f)return;var x=f.x,w=f.w,h=f.h;x.fillStyle='#e7e2d8';x.fillRect(0,0,w,h);
  var r=rng(k*97+11),sx=w*.12,sy=h*.08,sw=w-2*sx,sh=h-2*sy,INK='#171717',RED='#ef493c',LN='rgba(23,23,23,.3)';
  x.fillStyle='#fffdf8';x.fillRect(sx,sy,sw,sh);x.strokeStyle=INK;x.lineWidth=1.5;x.strokeRect(sx+.75,sy+.75,sw-1.5,sh-1.5);
  function bar(a,b,cw,ch,col){x.fillStyle=col;x.fillRect(sx+a*sw,sy+b*sh,cw*sw,ch*sh)}
  function lines(a,b,n,wmax,gap){for(var j=0;j<n;j++){var yy=b+j*gap,ww=wmax*(.72+r()*.28);bar(a,yy,ww,.011,LN);if(r()>.68)bar(a+r()*ww*.6,yy,.1,.011,RED)}}
  if(k===0){bar(.08,.06,.5,.045,INK);bar(.08,.125,.3,.014,LN);for(var s=0;s<4;s++){var y0=.2+s*.2;bar(.08,y0,.2,.022,INK);lines(.08,y0+.05,4,.84,.032)}}
  else if(k===1){x.strokeStyle=LN;x.lineWidth=1;var gx=.08,gy=.08,gw=.84,gh=.84,cs=3,rs=6;
   for(var a=0;a<=cs;a++){x.beginPath();x.moveTo(sx+(gx+gw/cs*a)*sw,sy+gy*sh);x.lineTo(sx+(gx+gw/cs*a)*sw,sy+(gy+gh)*sh);x.stroke()}
   for(var b2=0;b2<=rs;b2++){x.beginPath();x.moveTo(sx+gx*sw,sy+(gy+gh/rs*b2)*sh);x.lineTo(sx+(gx+gw)*sw,sy+(gy+gh/rs*b2)*sh);x.stroke()}
   for(var rr=0;rr<rs;rr++)for(var cc=0;cc<cs;cc++){var wcell=gw/cs;bar(gx+wcell*cc+.02,gy+gh/rs*rr+.035,wcell*(.3+r()*.45),.014,r()>.8?RED:(rr===0?INK:LN))}}
  else if(k===2){bar(0,0,1,.12,'rgba(23,23,23,.1)');bar(0,.88,1,.12,'rgba(23,23,23,.1)');bar(.08,.04,.4,.03,RED);bar(.6,.045,.3,.02,LN);bar(.08,.92,.5,.02,RED);
   bar(.08,.19,.46,.04,INK);bar(.08,.25,.3,.014,LN);for(var t=0;t<3;t++){bar(.08,.34+t*.18,.2,.022,INK);lines(.08,.39+t*.18,3,.84,.032)}}
  else if(k===3){bar(.08,.08,.7,.06,INK);bar(.08,.17,.4,.016,LN);for(var u=0;u<2;u++){var y1=.3+u*.34;bar(.08,y1,.36,.03,INK);lines(.08,y1+.075,5,.84,.045)}}
  else if(k===4){bar(.08,.08,.56,.05,INK);bar(.08,.15,.34,.014,LN);for(var q=0;q<8;q++){var cx=.08+(q%4)*.215,cy=.24+Math.floor(q/4)*.07;x.strokeStyle=q%3===0?RED:INK;x.lineWidth=1.5;x.strokeRect(sx+cx*sw,sy+cy*sh,.19*sw,.045*sh)}
   for(var m=0;m<2;m++){bar(.08,.46+m*.26,.2,.022,INK);lines(.08,.51+m*.26,4,.84,.034)}}
  else{x.fillStyle=LN;x.fillRect(sx+.3*sw,sy+.1*sh,1.5,.8*sh);for(var n=0;n<5;n++){var yy2=.12+n*.17;bar(.08,yy2,.16,.014,INK);bar(.285,yy2-.005,.03,.024,n===0?RED:INK);bar(.38,yy2,.46,.02,INK);lines(.38,yy2+.045,2,.52,.03)}}}
 function drawAllPlates(){track.querySelectorAll('.plate').forEach(function(c){drawPlate(c,+c.dataset.kind)})}

 /* ---------- hero and season canvases ---------- */
 var cH=$('cHero'),cS=$('cSeason'),fH=null,fS=null;
 function sizeCanvases(){fH=fit(cH);fS=fit(cS)}
 function drawHero(t){if(!fH)return;var x=fH.x,W=fH.w,H=fH.h;x.clearRect(0,0,W,H);x.lineWidth=1.5;x.lineCap='butt';
  var sx=44,sy=22,cols=Math.ceil(W/sx)+1,rows=Math.ceil(H/sy)+1;
  for(var r=0;r<rows;r++)for(var c=0;c<cols;c++){var i=r*cols+c,px=c*sx+(r%2)*sx*.5+Math.sin(t*.0004+i*.37)*10,py=r*sy+Math.sin(t*.0003+i*.21+r)*6,
   len=10+(Math.sin(i*1.7)*.5+.5)*28,a=.05+(Math.sin(t*.0005+i*.9)*.5+.5)*.14;
   x.strokeStyle='rgba(239,73,60,'+a.toFixed(3)+')';x.beginPath();x.moveTo(px,py);x.lineTo(px+len,py+Math.sin(t*.0006+i)*3);x.stroke()}}
 function drawSeason(t){if(!fS)return;var x=fS.x,W=fS.w,H=fS.h;x.clearRect(0,0,W,H);
  for(var i=0;i<22;i++){var base=H*(.06+i/21*.88),amp=12+i*1.1,red=i%5===0;x.beginPath();
   for(var px=0;px<=W+12;px+=12){var y=base+Math.sin(px*.004+i*.6+t*.0002)*amp+Math.sin(px*.011+i*.3-t*.00015)*amp*.4;if(px===0)x.moveTo(px,y);else x.lineTo(px,y)}
   x.lineWidth=red?1.5:1;x.strokeStyle=red?'rgba(239,73,60,.85)':'rgba(23,23,23,.2)';x.stroke()}}

 /* ---------- scroll engine: one handler writes CSS variables on :root ---------- */
 var R=document.documentElement.style,vc={};
 function sv(k,v){if(vc[k]!==v){vc[k]=v;R.setProperty(k,v)}}
 function cl(x){return x<0?0:x>1?1:x}
 function sm(a,b,x){return cl((x-a)/(b-a))}
 function ease(x){return 1-Math.pow(1-x,3)}
 var S={};['hero','manifesto','rail','season'].forEach(function(n){S[n]=document.querySelector('[data-stage="'+n+'"]')});
 var featBand=$('works'),inset=0,railMax=0,lastChap=-1,heroCopy=document.querySelector('.hero-copy');
 function measure(){inset=parseFloat(getComputedStyle(S.hero.firstElementChild).top)||0;railMax=Math.max(0,track.scrollWidth-window.innerWidth)}
 function prog(st){var pin=st.firstElementChild,r=st.getBoundingClientRect(),span=st.offsetHeight-pin.offsetHeight;return span>0?cl((inset-r.top)/span):0}
 var chaps=document.querySelectorAll('#chapters .chap');
 function chapter(i){chaps.forEach(function(c,j){c.classList.toggle('cur',j===i)})}
 function update(){
  var p=prog(S.hero);
  sv('--hero-type-y',(-90*p).toFixed(2)+'px');sv('--hero-type-scale',(1-.26*ease(p)).toFixed(4));
  var ha=1-sm(.16,.78,p);sv('--hero-type-alpha',ha.toFixed(3));heroCopy.style.visibility=ha<.02?'hidden':'';sv('--hero-meta-alpha',(1-sm(.5,.9,p)).toFixed(3));
  p=prog(S.manifesto);sv('--manifesto-wipe',(sm(.08,.82,p)*100).toFixed(2)+'%');sv('--manifesto-scale',(1+.05*p).toFixed(4));
  p=prog(S.rail);var rp=sm(.06,.94,p);sv('--rail-x',(-rp*railMax).toFixed(1)+'px');sv('--rail-p',rp.toFixed(4));
  p=prog(S.season);sv('--season-y',(-4+8*p).toFixed(3)+'%');sv('--season-scale',(1.10-.045*p).toFixed(4));
  var ci=Math.min(2,Math.floor(p*3));if(ci!==lastChap){lastChap=ci;chapter(ci)}
  var fr=featBand.getBoundingClientRect(),fp=cl((window.innerHeight-fr.top)/(window.innerHeight+fr.height));sv('--feat-shift',((.5-fp)*90).toFixed(1)+'px')}
 var dirty=true,heroVis=true,seasonVis=true;
 window.addEventListener('scroll',function(){dirty=true},{passive:true});
 window.addEventListener('resize',function(){measure();sizeCanvases();drawAllPlates();dirty=true;if(reduce){drawHero(0);drawSeason(0)}});
 if('IntersectionObserver' in window){new IntersectionObserver(function(es){heroVis=es[0].isIntersecting},{threshold:0}).observe(S.hero);new IntersectionObserver(function(es){seasonVis=es[0].isIntersecting},{threshold:0}).observe(S.season)}
 function loop(t){if(dirty){dirty=false;update()}if(heroVis)drawHero(t);if(seasonVis)drawSeason(t);requestAnimationFrame(loop)}
 function boot(){
  watchAll();measure();sizeCanvases();
  if(reduce){drawHero(0);drawSeason(0);drawAllPlates();return}
  drawAllPlates();update();requestAnimationFrame(loop)}
 /* the rail, canvases and measurements depend on layout; wait for fonts, then re-measure */
 boot();
 if('ResizeObserver' in window)new ResizeObserver(function(){measure();dirty=true}).observe(track);
 if(document.fonts&&document.fonts.ready)document.fonts.ready.then(function(){measure();sizeCanvases();drawAllPlates();dirty=true});
 window.addEventListener('load',function(){measure();sizeCanvases();drawAllPlates();dirty=true});

 /* chapter buttons open a toolkit tab */
 document.querySelectorAll('#chapters .linkbtn').forEach(function(b){b.addEventListener('click',function(){
  var t=document.querySelector('#tabs button[data-t="'+b.dataset.t+'"]');if(t)t.click();$('toolkit').scrollIntoView({behavior:reduce?'auto':'smooth'})})});

 /* ---------- clock ---------- */
 function tick(){var n=new Date(),h=n.getHours(),m=("0"+n.getMinutes()).slice(-2),a=h>=12?"PM":"AM";h=h%12||12;$("clk").textContent=h+":"+m+" "+a}
 tick();setInterval(tick,60000);

 /* ---------- analyzer (original logic) ---------- */
 function check(){go.disabled=!(resume.value.trim().length>30&&job.value.trim().length>30)}
 resume.addEventListener("input",check);job.addEventListener("input",check);
 if(window.pdfjsLib){pdfjsLib.GlobalWorkerOptions.workerSrc="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js"}
 $("upload").addEventListener("click",function(){$("file").click()});
 $("file").addEventListener("change",function(e){
  var f=e.target.files[0];if(!f)return;var st=$("fstat"),nm=f.name.toLowerCase(),ends=function(x){return nm.slice(-x.length)===x};
  var isPdf=f.type==='application/pdf'||ends('.pdf'),isImg=f.type.indexOf('image/')===0,isOff=['.ppt','.pptx','.doc','.docx'].some(ends);
  if(isOff){resume.value='Native file uploaded. Full text extraction for PPT/Word documents will activate once the backend is connected.';go.disabled=true;st.textContent='Uploaded '+f.name;e.target.value='';return}
  if(isImg){if(!window.Tesseract){st.textContent='OCR engine failed to load. Paste the text instead.';e.target.value='';return}
   var stale=false;st.textContent='Scanning screenshot…';$("fstat").classList.add("scanning-active");var to=setTimeout(function(){stale=true;$("fstat").classList.remove("scanning-active");st.textContent='The scan is taking too long or was blocked. Paste the text instead.'},45000);
   scanImage(f,function(p){if(!stale)st.textContent='Scanning screenshot… '+p+'%'}).then(function(r){clearTimeout(to);if(stale)return;$("fstat").classList.remove("scanning-active");var t=((r.data&&r.data.text)||'').trim();
    if(t.length<30){st.textContent='Couldn’t find readable text. Try a clearer screenshot or paste it.';return}
    resume.value=t;check();st.textContent='Scanned '+f.name;if(job.value.trim().length>30&&!go.disabled){st.textContent+=' — analyzing…';go.click()}}).catch(function(err){console.error('Screenshot scan error (resume):',err);clearTimeout(to);$("fstat").classList.remove("scanning-active");if(!stale)st.textContent='Couldn’t scan the screenshot here (details in console). Paste the text instead.'});
   e.target.value='';return}
  if(!isPdf){st.textContent='Unsupported file type. Use a PDF, image, PPT or Word file.';e.target.value='';return}
  st.textContent="Reading "+f.name+"…";$("fstat").classList.add("scanning-active");
  if(!window.pdfjsLib){st.textContent="PDF reader failed to load.";return}
  var rd=new FileReader();
  rd.onload=function(){pdfjsLib.getDocument({data:new Uint8Array(rd.result),verbosity:0}).promise.then(function(d){
   var j=[];for(var i=1;i<=d.numPages;i++){j.push(d.getPage(i).then(function(p){return p.getTextContent()}).then(function(t){return t.items.map(function(x){return x.str}).join(" ")}))}
   return Promise.all(j)}).then(function(pg){var t=pg.join("\n\n").trim();
   if(t.length<30){$("fstat").classList.remove("scanning-active");st.textContent="No selectable text found (scanned PDF?). Paste the text instead.";return}
   $("fstat").classList.remove("scanning-active");resume.value=t;check();st.textContent="Loaded "+f.name;if(job.value.trim().length>30&&!go.disabled){st.textContent+=" — analyzing…";go.click()}}).catch(function(err){console.error("PDF read error:",err);$("fstat").classList.remove("scanning-active");st.textContent="Couldn’t read that PDF. Try pasting the text."})};
  rd.readAsArrayBuffer(f);e.target.value=""});
 var KEYS=["react","typescript","javascript","next.js","graphql","rest","ci/cd","accessibility","wcag","jest","testing","performance","mentoring","node","docker","aws","agile","git","design systems","python","sql","leadership","kubernetes","tailwind"];
 function analyze(r,j){r=r.toLowerCase();j=j.toLowerCase();
  var w=KEYS.filter(function(k){return j.indexOf(k)>-1});
  if(!w.length){w=j.split(/[^a-z0-9+#.]+/).filter(function(x,i,a){return x.length>5&&a.indexOf(x)===i}).slice(0,8)}
  var m=w.filter(function(k){return r.indexOf(k)>-1}),x=w.filter(function(k){return r.indexOf(k)===-1});
  var s=w.length?Math.min(Math.round(m.length/w.length*82+10),96):20;
  return{score:s,matched:m,missing:x,summary:s>=75?"Strong alignment with the role. Tighten a few missing keywords to clear stricter filters.":s>=50?"Solid base, but several required keywords are absent. Add them where they honestly apply.":"Low keyword overlap. Tailor your resume to the posting’s language before applying."}}
 function chips(el,l,c){el.innerHTML="";l.forEach(function(k,i){var s=document.createElement("span");s.className="chip "+c;s.textContent=k;s.style.animationDelay=(.6+i*.06)+"s";el.appendChild(s)});if(!l.length)el.innerHTML='<span class="chip '+c+'">none</span>'}
 var errEl = $('analyzeError');
 function clearError(){ if(errEl){ errEl.style.display='none'; errEl.textContent=''; } }
 function showError(msg){ if(errEl){ errEl.textContent=msg; errEl.style.display='block'; errEl.scrollIntoView({behavior:'smooth',block:'center'}); } }

 go.addEventListener("click",function(){
  var rVal = resume.value.trim(), jVal = job.value.trim();
  clearError();
  if(!rVal || !jVal){
   showError("Please enter both resume text and a job description before analyzing.");
   return;
  }
  var res=$("result"),ld=$("loader");res.classList.remove("pop");res.style.display="none";$("fill").style.width="0";fbReset();
  var ragStatus = $("ragStatus"), ragItems = $("ragAdviceItems"), ragSources = $("ragSources"), ragSourceList = $("ragSourceList");
  if(ragItems) ragItems.innerHTML = "";
  if(ragSourceList) ragSourceList.innerHTML = "";
  if(ragSources) ragSources.hidden = true;
  if(ragStatus){
   ragStatus.textContent = "Generating grounded advice…";
   ragStatus.style.display = "block";
   ragStatus.style.color = "var(--muted)";
  }
  ld.classList.add("on");go.disabled=true;go.textContent="Analyzing…";ld.scrollIntoView({behavior:"smooth",block:"center"});

  var targetAts = (PLAT === GEN ? "General" : PLAT);

  fetch(API_BASE_URL + "/api/analyze", {
   method: "POST",
   headers: { "Content-Type": "application/json" },
   body: JSON.stringify({
    resume_text: rVal,
    job_description: jVal,
    target_ats: targetAts
   })
  })
  .then(function(response){
   if(!response.ok){
    return response.json().then(function(errData){
     var msg = (errData && errData.detail) || ("Server error (" + response.status + ")");
     if(Array.isArray(msg)) msg = msg.map(function(m){ return m.msg || JSON.stringify(m) }).join(", ");
     throw new Error(msg);
    }).catch(function(e){
     if(e instanceof Error && e.message) throw e;
     throw new Error("Backend responded with HTTP " + response.status);
    });
   }
   return response.json();
  })
  .then(function(data){
   ld.classList.remove("on");
   var score = (data.match_score !== undefined) ? data.match_score : (data.score || 0);
   var matched = data.matched_keywords || [];
   var missing = data.missing_keywords || [];
   var summary = (data.ats_feedback && data.ats_feedback.summary) || data.summary || "Analysis complete.";

   window.LAST = {
    score: score,
    match_score: score,
    matched: matched,
    matched_keywords: matched,
    missing: missing,
    missing_keywords: missing,
    summary: summary,
    ats_feedback: data.ats_feedback
   };

   render(window.LAST);
   $("summary").textContent = summary;
   chips($("matched"), matched, "g");
   chips($("missing"), missing, "b");

   res.style.display = "";
   void res.offsetWidth;
   res.classList.add("pop");
   res.scrollIntoView({behavior:"smooth",block:"center"});

   requestAnimationFrame(function(){
    $("fill").style.width = score + "%";
   });

   var t0 = null;
   (function f(t){
    if(!t0) t0 = t;
    var p = Math.min((t - t0 - 250) / 1100, 1);
    if(p < 0){ requestAnimationFrame(f); return; }
    $("num").textContent = Math.round(score * (1 - Math.pow(1 - p, 3)));
    if(p < 1) requestAnimationFrame(f);
   })(performance.now());

   go.textContent = "Analyze match";
   check();
   measure();
   dirty = true;

   // Load grounded advice asynchronously without altering match score display
   loadGroundedAdvice(rVal, jVal, targetAts);
  })
  .catch(function(err){
   ld.classList.remove("on");
   go.textContent = "Analyze match";
   check();
   measure();
   dirty = true;
   console.error("CareerOS analyze error:", err);
   var msg = (err && err.message) ? err.message : "Network error";
   if(msg.indexOf("Failed to fetch") > -1 || msg.indexOf("NetworkError") > -1 || msg.indexOf("Load failed") > -1){
    msg = "Backend is not running at " + API_BASE_URL + ". Please ensure the FastAPI server is running.";
   }
   showError(msg);
  });
 });

 function escapeHtml(str){
  if(!str) return "";
  return String(str)
   .replace(/&/g, "&amp;")
   .replace(/</g, "&lt;")
   .replace(/>/g, "&gt;")
   .replace(/"/g, "&quot;")
   .replace(/'/g, "&#39;");
 }

 function loadGroundedAdvice(resumeText, jobText, platformAts){
  var ragStatus = $("ragStatus"), ragItems = $("ragAdviceItems"), ragSources = $("ragSources"), ragSourceList = $("ragSourceList");
  if(!ragStatus) return;

  fetch(API_BASE_URL + "/api/rag/advise", {
   method: "POST",
   headers: { "Content-Type": "application/json" },
   body: JSON.stringify({
    resume_text: resumeText,
    job_description: jobText,
    target_ats: platformAts,
    top_k: 3
   })
  })
  .then(function(resp){
   if(!resp.ok){
    throw new Error("HTTP " + resp.status);
   }
   return resp.json();
  })
  .then(function(ragData){
   ragStatus.style.display = "none";
   var advice = ragData.grounded_guidance || [];
   var chunks = ragData.retrieved_chunks || [];

   if(!advice.length || (advice.length === 1 && advice[0].cited_chunk_id === "NONE")){
    ragStatus.textContent = "Not enough verified guidance available for this recommendation.";
    ragStatus.style.display = "block";
    ragStatus.style.color = "var(--muted)";
    return;
   }

   var chunkMap = {};
   chunks.forEach(function(c){ chunkMap[c.chunk_id] = c; });

   if(ragItems) ragItems.innerHTML = "";
   advice.forEach(function(item){
    var el = document.createElement("div");
    el.style.display = "flex";
    el.style.flexDirection = "column";
    el.style.gap = "4px";

    var cat = document.createElement("p");
    cat.className = "eb";
    cat.style.margin = "0";
    cat.style.color = "var(--ink)";
    cat.textContent = item.category;

    var rec = document.createElement("p");
    rec.style.margin = "0";
    rec.style.fontSize = "15px";
    rec.style.color = "var(--soft)";
    rec.textContent = item.recommendation;

    el.appendChild(cat);
    el.appendChild(rec);

    var srcChunk = chunkMap[item.cited_chunk_id];
    var srcTitle = srcChunk ? srcChunk.title : (item.cited_chunk_id !== "NONE" ? item.cited_chunk_id : "");
    if(srcTitle || item.chunk_quote_or_paraphrase){
     var srcEl = document.createElement("div");
     srcEl.style.fontSize = "13px";
     srcEl.style.color = "var(--muted)";
     srcEl.style.marginTop = "2px";
     var quoteText = item.chunk_quote_or_paraphrase ? " — “" + item.chunk_quote_or_paraphrase + "”" : "";
     srcEl.innerHTML = '<span style="font-weight:600">Source:</span> ' + escapeHtml(srcTitle) + '<span style="font-style:italic">' + escapeHtml(quoteText) + "</span>";
     el.appendChild(srcEl);
    }

    if(ragItems) ragItems.appendChild(el);
   });

   if(chunks.length && ragSources && ragSourceList){
    ragSourceList.innerHTML = "";
    chunks.forEach(function(c){
     var sEl = document.createElement("div");
     sEl.style.fontSize = "13.5px";
     sEl.style.color = "var(--soft)";
     sEl.style.padding = "8px 12px";
     sEl.style.background = "var(--hair2)";
     sEl.style.borderLeft = "2px solid var(--ink)";
     sEl.innerHTML = '<strong style="color:var(--ink)">' + escapeHtml(c.title) + '</strong> <small class="lab" style="color:var(--muted)">(' + escapeHtml(c.chunk_id) + " · Rank " + c.relevance_rank + ')</small><p style="margin:4px 0 0;font-size:13px;color:var(--soft)">' + escapeHtml(c.content) + "</p>";
     ragSourceList.appendChild(sEl);
    });
    ragSources.hidden = false;
   }
   measure();
   dirty = true;
  })
  .catch(function(err){
   console.error("CareerOS RAG advise error:", err);
   ragStatus.textContent = "We couldn’t generate advice right now. Please try again.";
   ragStatus.style.display = "block";
   ragStatus.style.color = "var(--red-deep)";
  });
 }
 $('uploadImg').addEventListener('click',function(){$('img').click()});
 $('img').addEventListener('change',function(e){var f=e.target.files[0];if(!f)return;var st=$('jstat'),stale=false;
  if(!window.Tesseract){st.textContent='OCR engine failed to load. Paste the text instead.';return}
  st.textContent='Scanning screenshot…';
  var to=setTimeout(function(){stale=true;st.textContent='The scan is taking too long or was blocked. Paste the text instead.'},45000);
  scanImage(f,function(p){if(!stale)st.textContent='Scanning screenshot… '+p+'%'}).then(function(r){clearTimeout(to);if(stale)return;var t=((r.data&&r.data.text)||'').trim();
   if(t.length<30){st.textContent='Couldn’t find readable text. Try a clearer screenshot or paste it.';return}
   job.value=t;check();st.textContent='Scanned '+f.name}).catch(function(err){console.error('Screenshot scan error (job):',err);clearTimeout(to);if(!stale)st.textContent='Couldn’t scan the screenshot here (details in console). Paste the text instead.'});
  e.target.value=''});
 function scanImage(file,onP){return new Promise(function(res,rej){var url=URL.createObjectURL(file),im=new Image();
  im.onload=function(){URL.revokeObjectURL(url);var M=1800,s=Math.min(1,M/Math.max(im.naturalWidth,im.naturalHeight)),c=document.createElement('canvas');
   c.width=Math.round(im.naturalWidth*s);c.height=Math.round(im.naturalHeight*s);c.getContext('2d').drawImage(im,0,0,c.width,c.height);
   console.log('OCR: image '+im.naturalWidth+'x'+im.naturalHeight+' -> '+c.width+'x'+c.height);var w;
   Tesseract.createWorker('eng',1,{logger:function(m){console.log(m);if(m.status==='recognizing text'&&onP)onP(Math.round(m.progress*100))}})
    .then(function(x){w=x;return w.recognize(c)}).then(res).catch(function(e){console.error('OCR failed:',e);rej(e)})
    .then(function(){return w&&w.terminate()}).catch(function(){})};
  im.onerror=function(e){URL.revokeObjectURL(url);console.error('OCR: could not decode image',e);rej(new Error('Could not decode image'))};im.src=url})}
 var pb=document.querySelectorAll('#plat button');pb.forEach(function(b){b.addEventListener('click',function(){pb.forEach(function(x){x.classList.toggle('on',x===b)});PLAT=b.textContent;syncCards();if(window.LAST)render(window.LAST)})});
 function render(r){
  var tip = (r.ats_feedback && r.ats_feedback.platform_tip) || (PLAT===GEN?TIPS[GEN]:PLAT+' tip: '+TIPS[PLAT]);
  $('ptip').textContent = tip;
  var recs = (r.ats_feedback && r.ats_feedback.recommendations) || [];
  if(!recs.length){
   var f=[];(r.missing||[]).slice(0,4).forEach(function(k){f.push('Add “'+k+'” to a skills line or bullet where it honestly applies.')});
   if(!/[0-9]/.test(resume.value))f.push('Quantify results with numbers such as percentages, team sizes or timelines.');if(resume.value.length>3500)f.push('Trim to the most relevant one or two pages.');f.push('Mirror the posting’s exact job title in your headline.');
   recs = f;
  }
  $('fb').innerHTML='';recs.forEach(function(x){var li=document.createElement('li');li.textContent=x;$('fb').appendChild(li)})
 }

 /* ---------- feedback ---------- */
 var FEEDBACK_URL=API_BASE_URL+'/api/feedback'; /* connected to FastAPI backend */
 var fbRec=null,fbBtns=document.querySelectorAll('#fbk .rate'),fbMore=$('fbMore'),fbThanks=$('fbThanks');
 function fbSave(){try{var all=JSON.parse(localStorage.getItem('cos_feedback')||'[]');var i=all.findIndex(function(x){return x.id===fbRec.id});if(i<0)all.push(fbRec);else all[i]=fbRec;localStorage.setItem('cos_feedback',JSON.stringify(all))}catch(e){}
  if(FEEDBACK_URL){try{fetch(FEEDBACK_URL,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(fbRec)}).catch(function(){})}catch(e){}}}
 function fbReset(){fbRec=null;fbBtns.forEach(function(b){b.classList.remove('on')});fbMore.hidden=true;fbThanks.hidden=true;$('fbText').value=''}
 fbBtns.forEach(function(b){b.addEventListener('click',function(){var L=window.LAST||{};
  fbRec=fbRec||{id:Date.now(),score:L.score,platform:PLAT,at:new Date().toISOString()};fbRec.rating=b.dataset.v;
  fbBtns.forEach(function(x){x.classList.toggle('on',x===b)});fbMore.hidden=false;fbSave();fbThanks.textContent='Thanks for the feedback.';fbThanks.hidden=false})});
 $('fbSend').addEventListener('click',function(){if(!fbRec)return;fbRec.comment=$('fbText').value.trim().slice(0,600);fbSave();fbThanks.textContent='Thanks, your comment was added.';fbThanks.hidden=false});

 /* ---------- toolkit (original logic) ---------- */
 var tb=document.querySelectorAll('#tabs button');tb.forEach(function(b){b.addEventListener('click',function(){tb.forEach(function(x){x.classList.toggle('on',x===b)});document.querySelectorAll('.pane').forEach(function(p){p.classList.toggle('on',p.id==='p-'+b.dataset.t)})})});
 function mt(){return window.LAST?window.LAST.matched:[]}
 $('doOpt').onclick=function(){var L=window.LAST;if(!L){$('oOpt').textContent='Run the analyzer first, then come back here.';return}
  $('oOpt').textContent='Suggested summary:'+NL+'Results-driven professional with hands-on experience in '+(L.matched.join(', ')||'your core skills')+(L.missing.length?'. Building depth in '+L.missing.slice(0,3).join(', ')+' (add only if true).':'.')+NL+NL+'Bullet formula:'+NL+'Strong verb + what you did + keyword + measurable result.'};
 $('doLi').onclick=function(){var m=mt().slice(0,3).join(' · ')||'Your top skills';var r=$('liRole').value.trim()||'Your role';
  $('oLi').textContent='Headline:'+NL+r+' | '+m+NL+NL+'About:'+NL+'I work as a '+r+' focused on '+(mt().slice(0,5).join(', ')||'what I do best')+'. I turn complex problems into shipped results and I’m open to roles that value that.'};
 function bld(){var s=$('bSk').value.split(',').map(function(x){return x.trim()}).filter(Boolean).join(' · ');
  $('oBuild').textContent=($('bName').value||'YOUR NAME').toUpperCase()+NL+($('bRole').value||'Target role')+NL+NL+'SKILLS'+NL+(s||'Skill · Skill · Skill')+NL+NL+'HIGHLIGHT'+NL+'• '+($('bEx').value||'Achievement with a measurable result')}
 ['bName','bRole','bSk','bEx'].forEach(function(i){$(i).addEventListener('input',bld)});bld();
 function cvr(){$('oCover').textContent='Dear Hiring Manager at '+($('cCo').value||'[Company]')+','+NL+NL+'I’m excited to apply for the '+($('cRole').value||'[Role]')+' role. '+($('cStr').value||'[One strength or win].')+NL+NL+'I’d welcome the chance to discuss how I can contribute.'+NL+NL+'Sincerely,'+NL+($('cName').value||'[Your name]')}
 ['cName','cCo','cRole','cStr'].forEach(function(i){$(i).addEventListener('input',cvr)});cvr();
 var apps=[],ST=['Saved','Applied','Interview','Offer','Rejected'];try{apps=JSON.parse(localStorage.getItem('cos_apps')||'[]')}catch(e){}
 function sv2(){try{localStorage.setItem('cos_apps',JSON.stringify(apps))}catch(e){}}
 function tl(){var el=$('tList');el.innerHTML='';if(!apps.length){el.innerHTML='<p class="d">No applications yet.</p>';return}
  apps.forEach(function(a,i){var d=document.createElement('div');d.className='tr';var s=document.createElement('span');s.textContent=a.c+' — '+a.r;var sel=document.createElement('select');sel.setAttribute('aria-label','Status for '+a.c);ST.forEach(function(t){var o=document.createElement('option');o.textContent=t;o.selected=t===a.s;sel.appendChild(o)});
   sel.onchange=function(){a.s=sel.value;sv2()};var x=document.createElement('button');x.textContent='×';x.setAttribute('aria-label','Remove '+a.c);x.onclick=function(){apps.splice(i,1);sv2();tl()};d.appendChild(s);d.appendChild(sel);d.appendChild(x);el.appendChild(d)})}
 $('tAdd').onclick=function(){var c=$('tCo').value.trim(),r=$('tRole').value.trim();if(!c||!r)return;apps.unshift({c:c,r:r,s:'Applied'});$('tCo').value='';$('tRole').value='';sv2();tl()};tl();
 var RES=[['Reverse-chronological resume','Best default for ATS: name, summary, experience, skills, education.','NAME'+NL+'Summary'+NL+'Experience (newest first)'+NL+'Skills'+NL+'Education'],['Hybrid resume','Skills block first, then experience. Good for career changes.','NAME'+NL+'Summary'+NL+'Core skills'+NL+'Experience'+NL+'Education'],['Bullet example','A clear format for achievements.','• Cut page load time by 35% by migrating to Next.js, lifting conversions.'],['Formal cover letter','Three short paragraphs: hook, proof, close.','Dear [Name],'+NL+NL+'Hook: why this role.'+NL+'Proof: one measurable win.'+NL+'Close: next step.'+NL+NL+'Sincerely,'+NL+'[You]'],['Cover letter example','Short and specific beats long.','I’m applying for the [Role]. At [Company], I [result with number]. I’d love to bring that to your team.']];
 var rl=$('resList');RES.forEach(function(r){var d=document.createElement('div');d.className='res';var t=document.createElement('div');t.innerHTML='<b></b><small></small>';t.firstChild.textContent=r[0];t.lastChild.textContent=r[1];var b=document.createElement('button');b.className='b';b.type='button';b.textContent='Copy';b.onclick=function(){try{var pr=navigator.clipboard.writeText(r[2]);if(pr&&pr.catch)pr.catch(function(){})}catch(e){}b.textContent='Copied';setTimeout(function(){b.textContent='Copy'},1200)};d.appendChild(t);d.appendChild(b);rl.appendChild(d)});

 /* ---------- ruled table rows ---------- */
 var ROWS=[['Match score','Keyword overlap between your resume and the job description, scored 0 to 100.','Live'],['Keyword gaps','Matched and missing keywords, with a line on where to add each.','Live'],['ATS tips','One formatting tip each for Workday, Taleo, iCIMS, Greenhouse, Lever and SuccessFactors.','Live'],['PDF reading','Pulls selectable text out of a PDF resume.','Live'],['Screenshot scan','Reads text from a resume or job posting screenshot in your browser.','Live'],['Word and PowerPoint','Text extraction from .doc, .docx, .ppt and .pptx files.','Soon'],['AI Optimizer','A summary and bullet formula built from your matched keywords.','Live'],['LinkedIn Optimizer','A headline and About blurb from your matched keywords.','Live'],['Builder and letter','Resume and cover letter drafts that update as you type.','Live'],['Job Tracker','Every application and its status, saved on this device.','Live'],['Library','Five copy-ready resume and cover letter formats.','Live']];
 var tbl=document.querySelector('.tbl');ROWS.forEach(function(r,i){var d=document.createElement('div');d.className='tr-row';d.setAttribute('role','row');d.setAttribute('data-rev','');d.style.setProperty('--d',Math.min(i,5)*60+'ms');
  d.innerHTML='<span class="n" role="cell" data-rev></span><span class="c" role="cell"></span><span class="s lab" role="cell"></span>';
  d.children[0].textContent=r[0];d.children[1].textContent=r[1];d.children[2].textContent=r[2];if(r[2]==='Soon')d.children[2].classList.add('soon');tbl.appendChild(d)});
 watchAll();
})();
