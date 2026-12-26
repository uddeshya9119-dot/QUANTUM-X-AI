p="android/app/src/main/AndroidManifest.xml"
with open(p,encoding="utf-8") as f:
    xml=f.read()
permissions=[
 "android.permission.CALL_PHONE",
 "android.permission.RECORD_AUDIO",
 "android.permission.MODIFY_AUDIO_SETTINGS",
 "android.permission.READ_PHONE_STATE",
]
block="".join('    <uses-permission android:name="'+name+'" />'+chr(10) for name in permissions if 'android:name="'+name+'"' not in xml)
if block:
    xml=xml.replace("<application",block+"<application",1)
with open(p,"w",encoding="utf-8") as f:
    f.write(xml)
print("Manifest patched successfully")
