(()=>{"use strict";
const phone=document.getElementById("phone"),status=document.getElementById("status"),mic=document.getElementById("mic"),dial=document.getElementById("dial");
const purpose=document.getElementById("purpose"),prepare=document.getElementById("prepare"),speak=document.getElementById("speak"),scriptBox=document.getElementById("script");
let preparedScript="";
prepare.addEventListener("click",async()=>{
 const goal=purpose.value.trim();if(!goal){status.textContent="पहले कॉल का उद्देश्य लिखें।";return;}
 prepare.disabled=true;status.textContent="UM AI बातचीत तैयार कर रहा है…";scriptBox.style.display="none";
 try{
  const response=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:"UM AI के लिए एक प्राकृतिक, विनम्र और संक्षिप्त हिंदी outbound phone-call script तैयार करें। कॉल का उद्देश्य: "+goal+". शुरुआत में स्पष्ट बताएं कि आप AI assistant हैं। ग्राहक की सहमति लें, दबाव न डालें, गलत वादे न करें। 5-7 छोटे संवाद वाक्य और ग्राहक के सामान्य सवालों के जवाब दें।"})});
  const data=await response.json();if(!response.ok)throw new Error(data.detail?.message||data.detail||"AI उपलब्ध नहीं है");
  preparedScript=data.answer||"स्क्रिप्ट नहीं मिली।";scriptBox.textContent=preparedScript;scriptBox.style.display="block";speak.disabled=false;status.textContent="कॉल की तैयारी तैयार है।";
 }catch(e){status.textContent="तैयारी नहीं हो पाई: "+e.message;}finally{prepare.disabled=false;}
});
speak.addEventListener("click",()=>{if(!preparedScript||!("speechSynthesis" in window)){status.textContent="इस ब्राउज़र में आवाज़ उपलब्ध नहीं है।";return;}speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(preparedScript);u.lang="hi-IN";u.rate=.95;speechSynthesis.speak(u);status.textContent="AI स्क्रिप्ट पढ़ रहा है (कॉल से पहले)।";u.onend=()=>status.textContent="स्क्रिप्ट पूरी हुई।";});
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
function extractNumber(s){let digits=(s.match(/[+]?\d[\d\s().-]{8,}\d/g)||[]).join("");digits=digits.replace(/\D/g,"");if(digits.length>10&&digits.startsWith("91"))digits=digits.slice(-10);return digits;}
if(SR){mic.addEventListener("click",()=>{const r=new SR();r.lang="hi-IN";r.continuous=false;r.interimResults=false;status.textContent="सुन रहा हूँ… मोबाइल नंबर बोलें।";mic.disabled=true;r.onresult=e=>{const said=e.results[0][0].transcript||"";const n=extractNumber(said);if(n.length===10){phone.value=n;status.textContent="नंबर पहचान लिया: "+n+"। अब SIM से कॉल करें दबाएँ।";}else{status.textContent="नंबर साफ़ नहीं समझ आया। कृपया 10 अंकों का नंबर दोबारा बोलें।";}};r.onerror=e=>status.textContent="माइक समस्या: "+e.error;r.onend=()=>mic.disabled=false;try{r.start()}catch(e){mic.disabled=false;status.textContent="माइक शुरू नहीं हुआ।";}});}else{mic.disabled=true;status.textContent="इस ब्राउज़र में speech recognition उपलब्ध नहीं है।";}
dial.addEventListener("click",()=>{const n=phone.value.replace(/\D/g,"");if(n.length!==10){status.textContent="कृपया सही 10 अंकों का भारतीय मोबाइल नंबर डालें।";return;}status.textContent="फोन का SIM dialer खोला जा रहा है…";window.location.href="tel:+91"+n;});
})();