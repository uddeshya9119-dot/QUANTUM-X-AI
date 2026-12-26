import re
p="android/app/src/main/AndroidManifest.xml"
with open(p,encoding="utf-8") as f:
    xml=f.read()
permissions=[
 "android.permission.CALL_PHONE",
 "android.permission.RECORD_AUDIO",
 "android.permission.MODIFY_AUDIO_SETTINGS",
 "android.permission.READ_PHONE_STATE",
]
for name in permissions:
    if 'android:name="'+name+'"' not in xml and "android:name='"+name+"'" not in xml:
        xml=re.sub(r"(<application\\b)", '    <uses-permission android:name="'+name+'" />\\n\\1', xml, count=1)
with open(p,"w",encoding="utf-8") as f:
    f.write(xml)
print("Patched Android permissions in manifest")
