package com.um.ai;
import android.Manifest;
import android.content.Intent;
import android.net.Uri;
import android.media.AudioManager;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import java.util.ArrayList;
import java.util.Locale;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

@CapacitorPlugin(name="UMCalling", permissions={
 @Permission(alias="callPhone", strings={Manifest.permission.CALL_PHONE}),
 @Permission(alias="recordAudio", strings={Manifest.permission.RECORD_AUDIO})
})
public class CallingPlugin extends Plugin {
 private SpeechRecognizer recognizer;
 private TextToSpeech tts;
 private AudioManager audio;
 private boolean listening=false;
 @Override public void load() {
  audio=(AudioManager)getContext().getSystemService(android.content.Context.AUDIO_SERVICE);
  tts=new TextToSpeech(getContext(), status->{ if(status==TextToSpeech.SUCCESS) { tts.setLanguage(new Locale("hi","IN")); tts.setOnUtteranceProgressListener(new UtteranceProgressListener(){ public void onStart(String id){} public void onDone(String id){notifyListeners("speechDone",new JSObject());} public void onError(String id){notifyListeners("speechDone",new JSObject());} }); } });
 }
 @PluginMethod public void requestCallingPermissions(PluginCall call) {
  if(hasPermission("callPhone") && hasPermission("recordAudio")) { call.resolve(); return; }
  requestPermissionForAliases(new String[]{"callPhone","recordAudio"},call,"permissionResult");
 }
 @PermissionCallback private void permissionResult(PluginCall call) {
  if(hasPermission("callPhone") && hasPermission("recordAudio")) call.resolve();
  else if(!hasPermission("callPhone")) call.reject("Phone permission denied. Android Settings > Apps > UM AI > Permissions > Phone allow karein.");
  else call.reject("Microphone permission denied. Android Settings > Apps > UM AI > Permissions > Microphone allow karein.");
 }
 @PluginMethod public void placeCall(PluginCall call) {
  String number=call.getString("number","");
  String digits=number.replaceAll("[^0-9]","");
  if(digits.length()!=10){call.reject("10 digit mobile number enter karein.");return;}
  if(!hasPermission("callPhone")){requestPermissionForAlias("callPhone",call,"placeCallAfterPermission");return;}
  dial(digits,call);
 }
 @PermissionCallback private void placeCallAfterPermission(PluginCall call) {
  if(!hasPermission("callPhone")){call.reject("Phone permission denied. Android Settings > Apps > UM AI > Permissions > Phone allow karein.");return;}
  dial(call.getString("number","").replaceAll("[^0-9]",""),call);
 }
 private void dial(String digits,PluginCall call) {
  try {
   Intent i=new Intent(Intent.ACTION_CALL, Uri.parse("tel:+91"+digits));
   i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
   getContext().startActivity(i);
   JSObject ret=new JSObject();ret.put("started",true);ret.put("number"," +91"+digits);call.resolve(ret);
  } catch(Exception e){call.reject("SIM call start nahi hui: "+e.getMessage());}
 }
 @PluginMethod public void enableSpeaker(PluginCall call) {
  try { audio.setMode(AudioManager.MODE_IN_COMMUNICATION);audio.setSpeakerphoneOn(true);call.resolve(); }
  catch(Exception e){call.reject(e.getMessage());}
 }
 @PluginMethod public void startListening(PluginCall call) {
  if(!SpeechRecognizer.isRecognitionAvailable(getContext())){call.reject("Speech recognition is not available on this phone.");return;}
  getActivity().runOnUiThread(()->{
   try {
    stopRecognizer();
    recognizer=SpeechRecognizer.createSpeechRecognizer(getContext());
    recognizer.setRecognitionListener(new RecognitionListener(){
     public void onReadyForSpeech(android.os.Bundle p){}
     public void onBeginningOfSpeech(){}
     public void onRmsChanged(float r){}
     public void onBufferReceived(byte[] b){}
     public void onEndOfSpeech(){listening=false;}
     public void onError(int e){listening=false;notifyListeners("listeningError",new JSObject().put("code",e));}
     public void onResults(android.os.Bundle b){emit(b);}
     public void onPartialResults(android.os.Bundle b){}
     public void onEvent(int t,android.os.Bundle b){}
     private void emit(android.os.Bundle b){ArrayList<String> a=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);if(a!=null&&!a.isEmpty())notifyListeners("heard",new JSObject().put("text",a.get(0)));}
    });
    Intent i=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE,"hi-IN");
    i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE,"hi-IN");
    i.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS,false);
    recognizer.startListening(i);listening=true;call.resolve(new JSObject().put("listening",true));
   }catch(Exception e){call.reject(e.getMessage());}
  });
 }
 @PluginMethod public void speak(PluginCall call) {
  String text=call.getString("text","");
  if(tts==null||text.isEmpty()){call.reject("Speech text missing.");return;}
  tts.setLanguage(new Locale("hi","IN"));
  tts.speak(text,TextToSpeech.QUEUE_FLUSH,null,"um-ai-call");
  call.resolve();
 }
 @PluginMethod public void stopListening(PluginCall call){stopRecognizer();call.resolve();}
 private void stopRecognizer(){if(recognizer!=null){try{recognizer.stopListening();recognizer.destroy();}catch(Exception ignored){}recognizer=null;}listening=false;}
 @PluginMethod public void stopSpeaker(PluginCall call){stopRecognizer();if(audio!=null){audio.setSpeakerphoneOn(false);audio.setMode(AudioManager.MODE_NORMAL);}call.resolve();}
 @Override protected void handleOnDestroy(){stopRecognizer();if(tts!=null){tts.stop();tts.shutdown();}super.handleOnDestroy();}
}