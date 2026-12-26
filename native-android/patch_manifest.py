import xml.etree.ElementTree as ET
p="android/app/src/main/AndroidManifest.xml"
tree=ET.parse(p); root=tree.getroot()
android="{http://schemas.android.com/apk/res/android}"
existing={e.get(android+"name") for e in root.findall("uses-permission")}
for name in ["android.permission.CALL_PHONE","android.permission.RECORD_AUDIO","android.permission.MODIFY_AUDIO_SETTINGS","android.permission.READ_PHONE_STATE"]:
 if name not in existing: ET.ElementTree
 if name not in existing:
  e=ET.Element("uses-permission");e.set(android+"name",name);root.insert(0,e)
tree.write(p,encoding="utf-8",xml_declaration=True)
