// Which Park When — first-party event capture (no cookies, no PII; see /about/ and docs/DIRECTIVE.md)
(function(){
  var Q=[], T=null, V=1;
  function consent(){ try{ return localStorage.getItem("wpw.consent")||"none"; }catch(e){ return "none"; } }
  function flush(){ if(!Q.length) return; var batch=Q.splice(0,20); try{ var body=JSON.stringify(batch); if(navigator.sendBeacon) navigator.sendBeacon("/api/e", new Blob([body],{type:"application/json"})); else fetch("/api/e",{method:"POST",headers:{"content-type":"application/json"},body:body,keepalive:true}); }catch(e){} }
  window.wpwTrack=function(t, data){ var e=Object.assign({t:t, v:V, page:location.pathname.slice(0,80), consent:consent()}, data||{}); Q.push(e); clearTimeout(T); T=setTimeout(flush, 1500); if(Q.length>=20) flush(); };
  document.addEventListener("visibilitychange", function(){ if(document.visibilityState==="hidden") flush(); });
  window.addEventListener("pagehide", flush);
  // every page: a pageview with state (from the path) and the user's coarse home base if they have set one
  var st=(location.pathname.split("/")[1]||"home"); var home=null; try{ home=JSON.parse(localStorage.getItem("wpw.home")||"null"); }catch(e){}
  var pv={state:st}; if(home&&typeof home.lat==="number"){ pv.home_lat=+home.lat; pv.home_lon=+home.lon; }
  wpwTrack("pageview", pv);
  // partner link clicks on static pages
  document.addEventListener("click", function(ev){ var a=ev.target.closest&&ev.target.closest("a[data-partner]"); if(a){ wpwTrack("partner_click",{state:st, partner:a.dataset.partner, park:(document.body.dataset.park||"")}); flush(); } });
})();
