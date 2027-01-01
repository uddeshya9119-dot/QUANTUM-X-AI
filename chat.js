(() => {
 "use strict";
 function initChat(){
  const form=document.getElementById("chatForm");
  const input=document.getElementById("message");
  const send=document.getElementById("send");
  const messages=document.getElementById("messages");
  const status=document.getElementById("status");
  if(!form||!input||!send||!messages||form.dataset.chatReady==="1") return;
  form.dataset.chatReady="1";
  const API_BASE=(window.UMAI_API_BASE||"https://quantum-x-ai.onrender.com").replace(/\/$/,"");
  let sending=false;
  const toolsBar=document.querySelector(".tools");
  if(toolsBar&&!document.getElementById("agentTaskToggle")){
   const agentButton=document.createElement("button");
   agentButton.type="button";
   agentButton.id="agentTaskToggle";
   agentButton.className="tool";
   agentButton.textContent="🤖 Agent Task";
   agentButton.title="चार AI agents से task plan, prepare और review करवाएँ";
   agentButton.addEventListener("click",()=>{
    if(!/^task\\s*:/i.test(input.value.trim())) input.value="task: "+input.value;
    input.placeholder="Agent Task का goal लिखें...";
    input.focus();
    status.textContent="Agent Task mode: Planner → Researcher → Executor → Reviewer";
   });
   toolsBar.appendChild(agentButton);
  }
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
  async function submitMessage(event){
   if(event) event.preventDefault();
   if(sending) return;
   const question=(input.value||"").trim();
   const taskMode=/^task\\s*:/i.test(question);
   const requestText=taskMode?question.replace(/^task\\s*:\\s*/i,"").trim():question;
   if(!requestText){status.textContent="पहले अपना मैसेज लिखें।";input.focus();return;}
   sending=true;
   addBubble(question,"user");
   input.value="";
   send.disabled=true;
   send.textContent="Wait...";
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
     const lines=(data.steps||[]).map(step=>"【"+String(step.role||"Agent")+"】 "+String(step.status||"") +"\\n"+String(step.output||step.error||"")).join("\\n\\n");
     const answer=(data.answer||"Agent Task पूरा नहीं हुआ।")+(lines?"\\n\\n"+lines:"");
     addBubble(answer,"ai");
     history.push({role:"user",content:question},{role:"assistant",content:answer});
     history=history.slice(-12);
     saveHistory();
    }else if(data.type==="image"&&data.image_base64){
     const caption=addBubble(data.answer||"आपकी इमेज तैयार है।","ai");
     const img=document.createElement("img");
     img.src="data:"+(data.mime_type||"image/png")+";base64,"+data.image_base64;
     img.alt="UMAI generated image";
     caption.appendChild(img);
    }else{
     const answer=data.answer||"AI से खाली जवाब मिला।";
     addBubble(answer,"ai");
     history.push({role:"user",content:question},{role:"assistant",content:answer});
     history=history.slice(-12);
     saveHistory();
    }
    status.textContent="● UMAI Online · "+(data.provider||"AI");
   }catch(error){
    pending.textContent="समस्या: "+(error.message||"मैसेज भेजा नहीं जा सका");
    status.textContent="मैसेज भेजने में समस्या";
   }finally{
    sending=false;
    send.disabled=false;
    send.textContent="Send ➤";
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
  send.addEventListener("click",event=>{
   if(event.detail===0) submitMessage(event);
  });
 }
 if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",initChat,{once:true});
 else initChat();
})();
