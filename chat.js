(() => {
 "use strict";
 function initChat(){
  const form=document.getElementById("chatForm");
  const input=document.getElementById("message");
  const messages=document.getElementById("messages");
  const status=document.getElementById("status");
  if(!form||!input||!messages||form.dataset.chatReady==="1") return;
  form.dataset.chatReady="1";
  const API_BASE=(window.UMAI_API_BASE||"https://quantum-x-ai.onrender.com").replace(/\/$/,"");
  let sending=false;
  const HISTORY_KEY="umai_conversation_v1";
  let history=[];
  try{
   const saved=JSON.parse(localStorage.getItem(HISTORY_KEY)||"[]");
   if(Array.isArray(saved)) history=saved.filter(x=>x&&["user","assistant"].includes(x.role)&&typeof x.content==="string").slice(-12);
  }catch(_){history=[]}
  function saveHistory(){
   try{localStorage.setItem(HISTORY_KEY,JSON.stringify(history.slice(-12)))}catch(_){}
  }
  history.forEach(item=>addBubble(item.content,item.role==="user"?"user":"ai"));
  function addBubble(text,kind){
   const welcome=messages.querySelector(".welcome");
   if(welcome) welcome.remove();
   const el=document.createElement("div");
   el.className="msg "+kind;
   el.textContent=text;
   el.style.display="block";
   el.style.visibility="visible";
   el.style.opacity="1";
   messages.appendChild(el);
   messages.scrollTop=messages.scrollHeight;
   return el;
  }
  // Voice-first Android app and website launcher. Browsers cannot enumerate all installed apps,
  // so provide reliable shortcuts for common apps and web destinations.
  const appShortcuts={
   "chrome":{pkg:"com.android.chrome",url:"https://www.google.com/"},
   "google chrome":{pkg:"com.android.chrome",url:"https://www.google.com/"},
   "gmail":{pkg:"com.google.android.gm",url:"https://mail.google.com/"},
   "whatsapp":{pkg:"com.whatsapp",url:"https://web.whatsapp.com/"},
   "youtube":{pkg:"com.google.android.youtube",url:"https://www.youtube.com/"},
   "maps":{pkg:"com.google.android.apps.maps",url:"https://maps.google.com/"},
   "google maps":{pkg:"com.google.android.apps.maps",url:"https://maps.google.com/"},
   "instagram":{pkg:"com.instagram.android",url:"https://www.instagram.com/"},
   "facebook":{pkg:"com.facebook.katana",url:"https://www.facebook.com/"},
   "telegram":{pkg:"org.telegram.messenger",url:"https://web.telegram.org/"},
   "play store":{pkg:"com.android.vending",url:"https://play.google.com/store"},
   "google play store":{pkg:"com.android.vending",url:"https://play.google.com/store"},
   "settings":{pkg:"com.android.settings",url:""}
  };
  function normalizeCommand(value){
   return value.toLowerCase().replace(/[।!?.,]/g," ").replace(/\s+/g," ").trim()
    .replace(/^(?:hey )?(?:umai|um ai)[, ]*/i,"");
  }
  function launchShortcut(question){
   const q=normalizeCommand(question);
   const openMatch=q.match(/^(?:(?:please\s+)?(?:open|launch|start)|(?:kholo|khol do|chalu karo|open karo|खोलो|खोल दो|चालू करो)|(?:mujhe\s+)?(?:dikhao|kholo|खोलो))\s+(.+?)(?:\s+(?:app|application|website|site))?$|^(.+?)\s+(?:kholo|khol do|chalu karo|खोलो|खोल दो|चालू करो)$/i);
   if(!openMatch) return false;
   const target=(openMatch[1]||openMatch[2]||"").trim().replace(/^(?:the|mera|meri) /,"");
   const aliases={"कैमरा":"camera","कैलकुलेटर":"calculator","सेटिंग":"settings","सेटिंग्स":"settings","व्हाट्सएप":"whatsapp","व्हाट्सऐप":"whatsapp","यूट्यूब":"youtube","जीमेल":"gmail","क्रोम":"chrome"};
   const resolvedTarget=aliases[target]||target;
   const key=Object.keys(appShortcuts).find(name=>resolvedTarget===name||resolvedTarget===name+" app"||resolvedTarget.startsWith(name+" "));
   if(key){
    const item=appShortcuts[key];
    const native=window.Capacitor?.Plugins?.AppLauncher;
    if(native){
     native.openApp({packageName:item.pkg}).then(()=>{addBubble("📱 "+key+" खोल दिया।","ai");if(typeof window.speak==="function")window.speak(key+" खोल दिया।");}).catch(err=>{addBubble("ऐप नहीं खुला: "+(err.message||"ऐप उपलब्ध नहीं है"),"ai");status.textContent="ऐप खोलने में समस्या";});
    }else{
     const fallback=item.url||"";
     const intent=fallback?"intent://"+fallback.replace(/^https?:\/\//,"")+"#Intent;scheme=https;package="+item.pkg+";S.browser_fallback_url="+encodeURIComponent(fallback)+";end":"intent://#Intent;action=android.intent.action.MAIN;category=android.intent.category.LAUNCHER;package="+item.pkg+";end";
     const a=document.createElement("a");a.href=intent;a.rel="noopener";a.style.display="none";document.body.appendChild(a);a.click();a.remove();
    }
    addBubble("📱 "+key+" खोलने की कोशिश कर रहा हूँ…","ai");
    if(typeof window.speak==="function") window.speak(key+" खोल रहा हूँ।");
    status.textContent="App launch request भेजी गई";
    return true;
   }
   const native=window.Capacitor?.Plugins?.AppLauncher;
   if(native && !target.includes(".") && !/^(?:google|amazon|flipkart|wikipedia|facebook|instagram|linkedin|chatgpt|openai)$/.test(target)){
    native.getInstalledApps().then(result=>{
     const apps=result.apps||[];
     const clean=s=>String(s||"").toLowerCase().replace(/[^a-z0-9\u0900-\u097f]/g,"");
     const wanted=clean(resolvedTarget.replace(/\s+(?:app|application)$/,""));
     const found=apps.find(app=>clean(app.name)===wanted)||apps.find(app=>clean(app.name).startsWith(wanted)||wanted.startsWith(clean(app.name)));
     if(found){native.openApp({packageName:found.packageName}).then(()=>{addBubble("📱 "+found.name+" खोल दिया।","ai");if(typeof window.speak==="function")window.speak(found.name+" खोल दिया।");}).catch(err=>addBubble("ऐप नहीं खुला: "+(err.message||""),"ai"));}
     else{addBubble("आपके फोन में '"+target+"' नाम का लॉन्च करने योग्य ऐप नहीं मिला।","ai");if(typeof window.speak==="function")window.speak("यह ऐप नहीं मिला।");}
    }).catch(()=>addBubble("फोन के ऐप्स की सूची नहीं मिल सकी।","ai"));
    status.textContent="फोन में ऐप खोज रहा हूँ…";
    return true;
   }
   let site=resolvedTarget.replace(/\s+website$/,"").replace(/\s+site$/,"");
   if(/^(?:google|google search)$/.test(site))site="www.google.com";
   if(/^(?:youtube website)$/.test(site))site="www.youtube.com";
   if(!site.includes(".") && !/^(?:amazon|flipkart|wikipedia|facebook|instagram|linkedin|chatgpt|openai)$/.test(site))return false;
   const known={amazon:"www.amazon.in",flipkart:"www.flipkart.com",wikipedia:"www.wikipedia.org",facebook:"www.facebook.com",instagram:"www.instagram.com",linkedin:"www.linkedin.com",chatgpt:"chatgpt.com",openai:"openai.com"};
   const url="https://"+(known[site]||site.replace(/^https?:\/\//,""));
   window.location.assign(url);
   addBubble("🌐 "+site+" वेबसाइट खोल रहा हूँ…","ai");
   status.textContent="Website खोल रहा हूँ";
   return true;
  }
  async function submitMessage(event){
   if(event) event.preventDefault();
   if(sending) return;
   const question=(input.value||"").trim();
   const taskMode=/^task\s*:/i.test(question);
   const requestText=taskMode?question.replace(/^task\s*:\s*/i,"").trim():question;
   if(!requestText){status.textContent="माइक दबाकर बोलें।";input.focus();return;}
   if(launchShortcut(requestText)){input.value="";return;}
   sending=true;
   addBubble(question,"user");
   input.value="";
   status.textContent="UMAI सोच रहा है...";
   const pending=addBubble("✨ UMAI जवाब तैयार कर रहा है...","ai");
   try{
    const response=await fetch(API_BASE+(taskMode?"/agent-task":"/chat"),{
     method:"POST",
     headers:{"Content-Type":"application/json","Accept":"application/json"},
     body:JSON.stringify(taskMode?{goal:requestText}:{message:requestText,history:history.slice(-12)})
    });
    const raw=await response.text();
    let data;
    try{data=JSON.parse(raw);}catch(_){throw new Error("Server ने पढ़ने योग्य जवाब नहीं दिया (HTTP "+response.status+").");}
    if(!response.ok){
     const detail=data.detail;
     if(detail&&typeof detail==="object"){
      const errors=Array.isArray(detail.errors)?detail.errors.join("; "):"";
      throw new Error((detail.message||"AI सेवा उपलब्ध नहीं")+(errors?" — "+errors:""));
     }
     throw new Error(String(detail||"HTTP "+response.status));
    }
    pending.remove();
    if(taskMode){
     const lines=(data.steps||[]).map(step=>"【"+String(step.role||"Agent")+"】 "+String(step.status||"") +"\n"+String(step.output||step.error||"")).join("\n\n");
     const answer=(data.answer||"Agent Task पूरा नहीं हुआ।")+(lines?"\n\n"+lines:"");
     addBubble(answer,"ai");
     if(typeof window.speak==="function") window.speak(answer);
     history.push({role:"user",content:question},{role:"assistant",content:answer});
     history=history.slice(-12);
     saveHistory();
    }else if(data.type==="image"&&data.image_base64){
     const caption=addBubble(data.answer||"आपकी इमेज तैयार है।","ai");
     const img=document.createElement("img");
     img.src="data:"+(data.mime_type||"image/png")+";base64,"+data.image_base64;
     img.alt="UMAI generated image";
     caption.appendChild(img);
     if(typeof window.speak==="function") window.speak(data.answer||"आपकी इमेज तैयार है।");
    }else{
     const answer=data.answer||"AI से खाली जवाब मिला।";
     addBubble(answer,"ai");
     if(typeof window.speak==="function") window.speak(answer);
     history.push({role:"user",content:question},{role:"assistant",content:answer});
     history=history.slice(-12);
     saveHistory();
     // Use the page's existing voice engine when voice output is enabled.
     if(typeof window.speak==="function") window.speak(answer);
    }
    status.textContent="● UMAI Online · "+(data.provider||"AI");
   }catch(error){
    pending.textContent="समस्या: "+(error.message||"मैसेज भेजा नहीं जा सका");
    status.textContent="मैसेज भेजने में समस्या";
   }finally{
    sending=false;
    messages.scrollTop=messages.scrollHeight;
    input.focus();
   }
  }
  form.addEventListener("submit",submitMessage);
  input.addEventListener("keydown",event=>{
   if(event.key==="Enter"&&!event.shiftKey){
    event.preventDefault();
    if(form.requestSubmit) form.requestSubmit();
    else submitMessage(event);
   }
  });
 }
 if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",initChat,{once:true});
 else initChat();
})();
