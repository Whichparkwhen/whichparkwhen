
(function(){
  var KEY="wpw.consent"; var c=null; try{c=localStorage.getItem(KEY);}catch(e){}
  function loadAds(personalized){ if(!window.WPW_ADSENSE_CLIENT) return; var s=document.createElement("script"); s.async=true; s.src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client="+window.WPW_ADSENSE_CLIENT; s.crossOrigin="anonymous"; document.head.appendChild(s); if(!personalized){ (window.adsbygoogle=window.adsbygoogle||[]).requestNonPersonalizedAds=1; } document.querySelectorAll(".ad").forEach(function(el){ el.style.display="block"; }); }
  function banner(){ var d=document.createElement("div"); d.id="consent"; d.innerHTML='<div style="position:fixed;left:0;right:0;bottom:0;z-index:9999;background:#1e2a2b;color:#fff;padding:12px 16px;font:14px Inter,system-ui,sans-serif;display:flex;gap:12px;align-items:center;flex-wrap:wrap;justify-content:center"><span>We use cookies for analytics and, once enabled, ads. <a href="/privacy/" style="color:#9fd8cc">Privacy</a></span><button id="c-no" style="border:1px solid #888;background:transparent;color:#fff;border-radius:8px;padding:7px 12px;cursor:pointer">Essential only</button><button id="c-yes" style="border:0;background:#0f766e;color:#fff;border-radius:8px;padding:7px 14px;cursor:pointer;font-weight:600">Accept</button></div>'; document.body.appendChild(d);
    d.querySelector("#c-yes").onclick=function(){ try{localStorage.setItem(KEY,"all");}catch(e){} d.remove(); loadAds(true); };
    d.querySelector("#c-no").onclick=function(){ try{localStorage.setItem(KEY,"essential");}catch(e){} d.remove(); loadAds(false); }; }
  if(c==="all") loadAds(true); else if(c==="essential") loadAds(false); else if(window.WPW_ADSENSE_CLIENT) banner();
})();
