// Which Park When — first-party event capture (no cookies, no PII; see /privacy/ and docs/DIRECTIVE.md)
(function(){
  var Q=[], T=null, V=2;
  function consent(){ try{ return localStorage.getItem("wpw.consent")||"none"; }catch(e){ return "none"; } }
  // session: random id kept in sessionStorage (this tab only, gone when it closes); a new one after 30 idle minutes
  var SID="", LANDING=0;
  try{ var ss=JSON.parse(sessionStorage.getItem("wpw.sid")||"null"), now=Date.now();
    if(ss&&ss.id&&now-ss.t<18e5){ SID=ss.id; } else { SID=Math.random().toString(36).slice(2,10); LANDING=1; }
    sessionStorage.setItem("wpw.sid",JSON.stringify({id:SID,t:now}));
  }catch(e){ SID="nostore"; LANDING=1; }
  var W=window.innerWidth||0, DEV=W&&W<768?"mobile":(W&&W<1100?"tablet":"desktop");
  function flush(){ if(!Q.length) return; var batch=Q.splice(0,20); try{ var body=JSON.stringify(batch); if(navigator.sendBeacon) navigator.sendBeacon("/api/e", new Blob([body],{type:"application/json"})); else fetch("/api/e",{method:"POST",headers:{"content-type":"application/json"},body:body,keepalive:true}); }catch(e){} }
  window.wpwTrack=function(t, data){ var e=Object.assign({t:t, v:V, page:location.pathname.slice(0,80), consent:consent(), sid:SID, dev:DEV}, data||{}); Q.push(e); clearTimeout(T); T=setTimeout(flush, 1500); if(Q.length>=20) flush(); try{ sessionStorage.setItem("wpw.sid",JSON.stringify({id:SID,t:Date.now()})); }catch(x){} };
  document.addEventListener("visibilitychange", function(){ if(document.visibilityState==="hidden") flush(); });
  window.addEventListener("pagehide", flush);
  // every page: a pageview with state (from the path), where the visit came from on its first page, and the coarse home base if set
  var st=(location.pathname.split("/")[1]||"home"); var home=null; try{ home=JSON.parse(localStorage.getItem("wpw.home")||"null"); }catch(e){}
  var pv={state:st, landing:LANDING};
  if(LANDING){ var r=""; try{ var u=new URL(document.referrer); if(u.hostname!==location.hostname) r=u.hostname; }catch(e){}
    var qs=new URLSearchParams(location.search); pv.ref=r; pv.utm=[qs.get("utm_source"),qs.get("utm_medium"),qs.get("utm_campaign")].map(function(x){return (x||"").slice(0,30);}).join("|").replace(/^\|\|$/,""); if(qs.get("ref")) pv.utm=pv.utm||("ref|rep|"+qs.get("ref").slice(0,24)); }
  if(home&&typeof home.lat==="number"){ pv.home_lat=+home.lat; pv.home_lon=+home.lon; }
  wpwTrack("pageview", pv);
  // clicks: partner listings, partner checkout/apply, and every link that leaves the site
  document.addEventListener("click", function(ev){ var a=ev.target.closest&&ev.target.closest("a[href]"); if(!a) return;
    var park=(document.body.dataset.park||"");
    if(a.dataset.partner){ wpwTrack("partner_click",{state:st, partner:a.dataset.partner, park:park}); flush(); return; }
    var h; try{ h=new URL(a.href, location.href); }catch(e){ return; }
    if(h.protocol!=="http:"&&h.protocol!=="https:") return;
    if(h.hostname===location.hostname){ if(/^\/partners\/(preview|badge)?/.test(h.pathname)&&location.pathname.indexOf("/partners/")!==0) wpwTrack("vendor",{state:st, kind:"partners_link", value:h.pathname.slice(0,60), park:park}); return; }
    var kind=h.hostname==="buy.stripe.com"?"checkout":/google\.[a-z.]+$|maps\.apple\.com|openstreetmap|osrm/.test(h.hostname)&&/dir|route|maps/.test(h.href)?"directions":(a.classList.contains("alt")||/Official/.test(a.textContent||"")?"official":"other");
    if(kind==="checkout") wpwTrack("vendor",{state:st, kind:"checkout", value:h.pathname.slice(0,60), park:park});
    wpwTrack("outbound",{state:st, kind:kind, value:h.hostname.slice(0,80), park:park}); flush();
  }, true);
  // vendor forms (partner applications): record the submit, never the contents
  document.addEventListener("submit", function(ev){ var f=ev.target; if(f&&f.action&&/\/api\/partner-apply/.test(f.action)){ var tier=(f.querySelector("[name=tier]")||{}).value||""; wpwTrack("vendor",{state:st, kind:"apply_submit", value:String(tier).slice(0,40)}); flush(); } }, true);
  // Core Web Vitals from real visits: LCP, CLS, INP (largest interaction), FCP, TTFB; sent once when the page is hidden
  try{
    var vit={}, sent=false, clsS=0, clsW=[], inp=0;
    var po=function(type,cb){ try{ var o=new PerformanceObserver(function(l){ l.getEntries().forEach(cb); }); o.observe({type:type, buffered:true}); }catch(e){} };
    po("largest-contentful-paint", function(e){ vit.LCP=e.startTime; });
    po("paint", function(e){ if(e.name==="first-contentful-paint") vit.FCP=e.startTime; });
    po("layout-shift", function(e){ if(e.hadRecentInput) return; var l=clsW[clsW.length-1]; if(l&&e.startTime-l.t<1000&&e.startTime-l.s<5000){ l.v+=e.value; l.t=e.startTime; } else clsW.push({s:e.startTime,t:e.startTime,v:e.value}); clsS=Math.max.apply(null,clsW.map(function(w){return w.v;})); vit.CLS=clsS; });
    try{ var o2=new PerformanceObserver(function(l){ l.getEntries().forEach(function(e){ if(e.interactionId&&e.duration>inp){ inp=e.duration; vit.INP=inp; } }); }); o2.observe({type:"event", buffered:true, durationThreshold:16}); }catch(e){}
    var nav=performance.getEntriesByType&&performance.getEntriesByType("navigation")[0]; if(nav) vit.TTFB=nav.responseStart;
    var send=function(){ if(sent) return; sent=true; Object.keys(vit).forEach(function(k){ wpwTrack("vital",{state:st, kind:k, metric:Math.round(vit[k]*(k==="CLS"?1000:1))/(k==="CLS"?1000:1)}); }); flush(); };
    document.addEventListener("visibilitychange", function(){ if(document.visibilityState==="hidden") send(); }, true);
    window.addEventListener("pagehide", send, true);
  }catch(e){}
})();
