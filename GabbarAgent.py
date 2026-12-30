import base64
Ex=Exception
import csv;import ctypes;import io;import json;import os;import platform;import re;import secrets;import shutil;import socket;import string;import subprocess;import sys;import tempfile;import threading;import time;import urllib.error;import urllib.parse;import urllib.request;import webbrowser;
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
bi="Gabbar Laptop Agent"
br="3.4.1"
cg=time.time()
aq=Path(__file__).resolve().parent
ad=aq/"config.json"
az=aq/"gabbar_memory.json"
am=aq/"gabbar_routines.json"
LOG_PATH=aq/"gabbar.log"
g=os.name=="nt"
ci={}
at=threading.Lock()
bj=[]
ai=threading.Lock()
bw=[]
ar=threading.Lock()
def nm(m):return re.sub(r"[^a-z0-9.]+","-",str(m or"").strip().lower().removeprefix("models/")).strip("-")
def B(kind,text):
 entry={"time":time.strftime("%I:%M:%S %p"),"kind":kind,"text":str(text)[:300]}
 with ai:
  bj.append(entry);del bj[:-80]
 return entry
aa=[]
U=threading.Lock()
def ak(role,text):
 with U:
  aa.append({"role":role,"text":str(text)[:600]});del aa[:-16]
def av():
 with U:
  turns=list(aa)
 return"\n".join(("User: "if t["role"]=="user"else"Gabbar: ")+t["text"]for t in turns)
ba=threading.Lock()
def D():
 try:
  da=json.loads(az.read_text(encoding="utf-8"));return[str(x)for x in da]if isinstance(da,list)else[]
 except Ex:
  return[]
def af(items):
 try:
  az.write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
 except Ex:
  pass
def bf(text):
 text=text.strip(" .")
 if not text:
  return False,"Kya yaad rakhun bhai? Bolo: yaad rakho, mera naam ..."
 with ba:
  items=D()
  if text.lower()not in[i.lower()for i in items]:
   items.append(text);af(items[-100:])
 B("memory","Yaad rakha: "+text);return True,f"Yaad rakh liya bhai 🧠: {text}"
def bl():
 items=D()
 if not items:
  return True,"Abhi kuch khaas yaad nahi hai bhai. Bolo 'yaad rakho ...' to main save kar lunga."
 return True,"Mujhe ye yaad hai 🧠:\n"+"\n".join(f"• {i}"for i in items)
def X(text):
 text=text.strip(" .").lower()
 with ba:
  items=D()
  if text in("sab","sab kuch","all",""):
   af([]);return True,"Sab yaadein mita di bhai. Nayi shuruaat."
  kept=[i for i in items if text not in i.lower()]
  if len(kept)==len(items):
   return False,f"'{text}' wali yaad mili hi nahi."
  af(kept)
 B("memory","Bhool gaya: "+text);return True,f"Bhool gaya bhai: {text}"
try:
 if sys.stdout is None or sys.stderr is None:
  _log=open(LOG_PATH,"a",encoding="utf-8",buffering=1);sys.stdout=_log;sys.stderr=_log
except Ex:
 pass
def ca():
 cfg={"port":8765,"token":"","gemini_api_key":"","gemini_model":"gemini-2.5-flash","screen_reader":True,"screen_read_seconds":4,"wake_word":"gabbar","code_words":{}}
 if ad.exists():
  try:
   cfg.update(json.loads(ad.read_text(encoding="utf-8")))
  except Ex:
   pass
 cfg["gemini_model"]=nm(cfg.get("gemini_model"))or"gemini-2.5-flash"
 if not cfg.get("token"):
  alphabet=string.ascii_uppercase+string.digits;cfg["token"]="".join(secrets.choice(alphabet)for _ in range(12));N(cfg)
 return cfg
def N(cfg):
 ad.write_text(json.dumps(cfg,indent=2),encoding="utf-8")
cq=ca()
PORT=int(cq.get("port",8765))
TOKEN=str(cq.get("token",""))
au={"shutdown","restart","sleep","hibernate","close_app","kill_process","delete_path","install_app","run_command","empty_recycle_bin","install_tailscale",}
ac=re.compile(r"(format\s+[a-z]:|remove-item.*-recurse|rm\s+-rf|del\s+/[sq]|rd\s+/s|"r"reg\s+delete|bcdedit|diskpart|shutdown|restart-computer|stop-computer|"r"clear-recyclebin|net\s+user|takeown|icacls.*grant)",re.I,)
APPS={"chrome":"chrome","google chrome":"chrome","edge":"msedge","microsoft edge":"msedge","firefox":"firefox","notepad":"notepad","calculator":"calc","calc":"calc","paint":"mspaint","explorer":"explorer","file explorer":"explorer","files":"explorer","settings":"ms-settings:","control panel":"control","cmd":"cmd","command prompt":"cmd","powershell":"powershell","terminal":"wt","windows terminal":"wt","task manager":"taskmgr","word":"winword","excel":"excel","powerpoint":"powerpnt","vs code":"code","vscode":"code","visual studio code":"code","spotify":"spotify","whatsapp":"whatsapp:","telegram":"telegram","vlc":"vlc","camera":"microsoft.windows.camera:","photos":"ms-photos:","store":"ms-windows-store:","microsoft store":"ms-windows-store:","snipping tool":"snippingtool","wordpad":"write","clock":"ms-clock:","calendar":"outlookcal:","mail":"outlookmail:","teams":"msteams","zoom":"zoom","discord":"discord","obs":"obs64",}
bm={"chrome":"chrome.exe","edge":"msedge.exe","firefox":"firefox.exe","notepad":"notepad.exe","word":"WINWORD.EXE","excel":"EXCEL.EXE","powerpoint":"POWERPNT.EXE","vs code":"Code.exe","vscode":"Code.exe","spotify":"Spotify.exe","vlc":"vlc.exe","discord":"Discord.exe","telegram":"Telegram.exe","whatsapp":"WhatsApp.exe","zoom":"Zoom.exe","teams":"ms-teams.exe","obs":"obs64.exe",}
by={"desktop":Path.home()/"Desktop","downloads":Path.home()/"Downloads","download":Path.home()/"Downloads","documents":Path.home()/"Documents","document":Path.home()/"Documents","pictures":Path.home()/"Pictures","photos folder":Path.home()/"Pictures","music":Path.home()/"Music","videos":Path.home()/"Videos","home":Path.home(),"c drive":Path("C:/"),"d drive":Path("D:/"),"e drive":Path("E:/"),}
VK={"enter":0x0D,"tab":0x09,"esc":0x1B,"escape":0x1B,"space":0x20,"backspace":0x08,"delete":0x2E,"home":0x24,"end":0x23,"pageup":0x21,"pagedown":0x22,"up":0x26,"down":0x28,"left":0x25,"right":0x27,"ctrl":0x11,"control":0x11,"alt":0x12,"shift":0x10,"win":0x5B,"windows":0x5B,"f1":0x70,"f2":0x71,"f3":0x72,"f4":0x73,"f5":0x74,"f6":0x75,"f7":0x76,"f8":0x77,"f9":0x78,"f10":0x79,"f11":0x7A,"f12":0x7B,"volumeup":0xAF,"volumedown":0xAE,"volumemute":0xAD,"playpause":0xB3,"nexttrack":0xB0,"prevtrack":0xB1,"stopmedia":0xB2,"`":0xC0,"/":0xBF,"=":0xBB,"-":0xBD,"+":0xBB,".":0xBE,",":0xBC,}
def ps(cp,timeout=30):
 if not g:
  return False,"Ye action sirf Windows laptop par chalega."
 try:
  r=subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-Command",cp],capture_output=True,text=True,timeout=timeout,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),);out=(r.stdout or"").strip();err=(r.stderr or"").strip();return r.returncode==0,out or err
 except subprocess.TimeoutExpired:
  return False,"Command time par khatm nahi hua (timeout)."
 except Ex as e:
  return False,str(e)
def l(text):
 return"'"+str(text).replace("'","''")+"'"
def R(code):
 if not g:
  return False
 ctypes.windll.user32 .keybd_event(code,0,0,0);time.sleep(0.03);ctypes.windll.user32 .keybd_event(code,0,2,0);return True
def ay(keys):
 if not g:
  return False,"Sirf Windows par chalega."
 codes=[]
 for k in keys:
  k=k.strip().lower()
  if k in VK:
   codes.append(VK[k])
  elif len(k)==1:
   codes.append(ord(k.upper()))
  else:
   return False,f"Key samajh nahi aayi: {k}"
 u32=ctypes.windll.user32
 for c in codes:
  u32 .keybd_event(c,0,0,0);time.sleep(0.03)
 for c in reversed(codes):
  u32 .keybd_event(c,0,2,0)
 return True,"Key dab gayi: "+"+".join(keys)
def z(button="left",double=False):
 if not g:
  return False,"Sirf Windows par chalega."
 u32=ctypes.windll.user32;down,up=(0x0002,0x0004)if button=="left"else(0x0008,0x0010)
 for _ in range(2 if double else 1):
  u32 .mouse_event(down,0,0,0,0);time.sleep(0.04);u32 .mouse_event(up,0,0,0,0);time.sleep(0.08)
 return True,"Click ho gaya."
def A(dx=0,dy=0,x=None,y=None):
 if not g:
  return False,"Sirf Windows par chalega."
 u32=ctypes.windll.user32
 if x is not None and y is not None:
  u32 .SetCursorPos(int(x),int(y))
 else:
  class POINT(ctypes.Structure):
   _fields_=[("x",ctypes.c_long),("y",ctypes.c_long)]
  pt=POINT();u32 .GetCursorPos(ctypes.byref(pt));u32 .SetCursorPos(pt.x+int(dx),pt.y+int(dy))
 return True,"Mouse move ho gaya."
def ae():
 if g:
  u32=ctypes.windll.user32;return u32 .GetSystemMetrics(0),u32 .GetSystemMetrics(1)
 return 1920,1080
L={"at":0,"key":None,"data":None,"err":"","fmt":"","eat":0}
ce=threading.Lock()
def G(quality=None,width=None,force=False):
 if not g:
  L["err"]="Live screen needs the Windows laptop.";return None,L["err"]
 key=(quality,width)
 with ce:
  now=time.time()
  if not force and L["data"]and L["key"]==key and now-L["at"]<1.2:
   return L["data"],"Screenshot ready hai."
  if not force and L["err"]and now-L["eat"]<3:
   return None,L["err"]
  tries=[(quality,0),(None,0),(60,1)]if quality else[(None,0),(None,1),(60,1)];errs=[]
  for q,primary in tries:
   ext="jpg"if q else"png";path=Path(tempfile.gettempdir())/f"gabbar_screen.{ext}"
   try:path.unlink()
   except Ex:pass
   bounds="[System.Windows.Forms.Screen]::PrimaryScreen.Bounds"if primary else"[System.Windows.Forms.SystemInformation]::VirtualScreen"
   cp=("$ErrorActionPreference='Stop';try{if(Get-Process LogonUI -ErrorAction SilentlyContinue){throw 'LOCKED'};Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"+f"$b={bounds};if($b.Width-lt 10 -or $b.Height-lt 10){{throw 'DISPLAY_OFF'}};"+"$bmp=[System.Drawing.Bitmap]::new($b.Width,$b.Height);$g=[System.Drawing.Graphics]::FromImage($bmp);$g.CopyFromScreen($b.Left,$b.Top,0,0,$bmp.Size);$g.Dispose();$mx=0;for($x=0;$x-lt $bmp.Width;$x+=[Math]::Max(1,[int]($bmp.Width/24))){for($y=0;$y-lt $bmp.Height;$y+=[Math]::Max(1,[int]($bmp.Height/16))){$px=$bmp.GetPixel($x,$y);$v=[Math]::Max($px.R,[Math]::Max($px.G,$px.B));if($v-gt $mx){$mx=$v}}}if($mx-le 5){throw 'DISPLAY_OFF'};")
   if width and width>0:
    cp+=(f"$w={int(width)};if($bmp.Width-gt $w){{$h=[int]($bmp.Height*$w/$bmp.Width);$small=[System.Drawing.Bitmap]::new($w,$h);$g2=[System.Drawing.Graphics]::FromImage($small);$g2.InterpolationMode='HighQualityBicubic';$g2.DrawImage($bmp,0,0,$w,$h);$g2.Dispose();$bmp.Dispose();$bmp=$small}};")
   if q:
    qq=max(30,min(95,int(q)));cp+=("$enc=[System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders()|Where-Object{$_.MimeType-eq'image/jpeg'};$ep=[System.Drawing.Imaging.EncoderParameters]::new(1);"+f"$ep.Param[0]=[System.Drawing.Imaging.EncoderParameter]::new([System.Drawing.Imaging.Encoder]::Quality,[long]{qq});"+f"$bmp.Save({l(str(path))},$enc,$ep);")
   else:
    cp+=f"$bmp.Save({l(str(path))},[System.Drawing.Imaging.ImageFormat]::Png);"
   cp+="$bmp.Dispose()}catch{$_.Exception.Message;exit 1}";ok,msg=ps(cp,timeout=20)
   if ok and path.exists():
    da=path.read_bytes()
    if len(da)>2000 and da[:2]==(b"\xff\xd8"if q else b"\x89P"):
     L.update({"at":time.time(),"key":key,"data":da,"err":"","fmt":ext});return da,"Screenshot ready hai."
    msg="Empty screen image."
   errs.append(msg or"Screen capture failed.")
  raw="; ".join(errs)
  if"LOCKED"in raw:err="Laptop is locked. Unlock it, then tap Retry."
  elif"DISPLAY_OFF"in raw:err="Display looks off or locked. Wake and unlock it, then Retry."
  else:err="Capture failed. Keep laptop awake and unlocked, then Retry. ("+raw[:140]+")"
  L.update({"err":err,"eat":time.time()});return None,err
def bq():
 ips=[]
 try:
  for info in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
   ip=info[4][0]
   if ip not in ips and not ip.startswith("127."):
    ips.append(ip)
 except Ex:
  pass
 ips.sort(key=lambda ip:(0 if ip.startswith("100.")else 1,ip));return ips
Z={"at":0,"data":None}
def aw():
 now=time.time()
 if Z["data"]is not None and now-Z["at"]<30:
  return Z["data"]
 ips=[ip for ip in bq()if ip.startswith("100.")];exe=shutil.which("tailscale")
 if not exe and g:
  for cand in(r"C:\Program Files\Tailscale\tailscale.exe",r"C:\Program Files (x86)\Tailscale\tailscale.exe"):
   if Path(cand).exists():
    exe=cand;break
 da={"installed":bool(exe or ips),"running":bool(ips),"ip":ips[0]if ips else"","dns":"","state":""}
 if exe:
  try:
   r=subprocess.run([exe,"status","--json"],capture_output=True,text=True,timeout=8,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0));info=json.loads(r.stdout or"{}");da["state"]=info.get("BackendState","");self_info=info.get("Self")or{};ts_ips=self_info.get("TailscaleIPs")or[]
   if ts_ips:
    da["ip"]=ts_ips[0]
   da["dns"]=(self_info.get("DNSName")or"").rstrip(".");da["running"]=da["state"]=="Running"and bool(da["ip"])
  except Ex:
   pass
 da["url"]=f"http://{da['ip']}:{PORT}"if da["ip"]else""
 if da["running"]:
  da["guidance"]=f"Remote is on. Open {da['url']} on the phone with Tailscale on."
 elif da["installed"]:
  da["guidance"]="Tailscale is installed but not connected. Sign in on laptop and phone with the same account."
 else:
  da["guidance"]="Install Tailscale, sign in with the same account on laptop and phone. Never use port forwarding."
 Z.update({"at":now,"data":da});return da
F={"at":0,"data":None}
O={"at":0,"text":""}
def aj():
 if time.time()-O["at"]<60:
  return O["text"]
 text=""
 if g:
  ok,out=ps("$b=Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1; ""if($b){ \"$($b.EstimatedChargeRemaining)|$($b.BatteryStatus)\" } else { 'NA' }",timeout=10,)
  if ok and"|"in out:
   pct,st=out.split("|",1);text=f"{pct}% ({'charging'if st.strip()=='2'else'on battery'})"
 O.update({"at":time.time(),"text":text});return text
def W(include_token=False):
 if F["data"]is not None and time.time()-F["at"]<10:
  da=dict(F["data"]);da["time"]=time.strftime("%d %b %Y, %I:%M %p");da["ai_connected"]=bool(cq.get("gemini_api_key"));da["ai_model"]=nm(cq.get("gemini_model"))or"gemini-2.5-flash";da["screen_window"]=o.get("window","");da["screen_error"]=L["err"];da["screen_ok"]=not L["err"]
  if include_token:
   da["pairing_token"]=TOKEN
  return da
 total,used,free=shutil.disk_usage(str(Path.home()));da={"app":bi,"version":br,"computer":socket.gethostname(),"os":f"{platform.system()} {platform.release()}","time":time.strftime("%d %b %Y, %I:%M %p"),"disk_free_gb":round(free/1e9,1),"disk_total_gb":round(total/1e9,1),"screen":ae(),"ai_connected":bool(cq.get("gemini_api_key")),"screen_reader":bool(cq.get("screen_reader",True)),"screen_window":o.get("window",""),"screen_updated":o.get("updated_at",""),"screen_elements":len(o.get("elements",[])),"screen_error":L["err"],"screen_ok":not L["err"],"phone_urls":[f"http://{ip}:{PORT}"for ip in bq()],"remote":aw(),"ai_model":nm(cq.get("gemini_model"))or"gemini-2.5-flash","memory_count":len(D()),"wake_word":cq.get("wake_word","gabbar"),};batt=aj()
 if batt:
  da["battery"]=batt
 F.update({"at":time.time(),"data":dict(da)})
 if include_token:
  da["pairing_token"]=TOKEN
 return da
def bt(query,limit=20):
 query_l=query.lower();roots=[Path.home()/d for d in("Desktop","Documents","Downloads","Pictures","Videos","Music")];found=[];deadline=time.time()+12
 for root in roots:
  if not root.exists():
   continue
  for dirpath,dirnames,filenames in os.walk(root):
   dirnames[:]=[d for d in dirnames if not d.startswith(".")][:60]
   for name in filenames+dirnames:
    if query_l in name.lower():
     found.append(str(Path(dirpath)/name))
     if len(found)>=limit:
      return found
   if time.time()>deadline:
    return found
 return found
def bk():
 if not g:
  return[]
 ok,out=ps("Get-Process | Sort-Object CPU -Descending | Select-Object -First 25 Name,Id,CPU | ConvertTo-Csv -NoTypeInformation",timeout=15)
 if not ok:
  return[]
 rows=list(csv.DictReader(io.StringIO(out)));return[f"{r.get('Name','')} (PID {r.get('Id','')})"for r in rows]
o={"enabled":True,"updated_at":"","window":"","elements":[],"ocr_text":"","ocr_words":[],"error":"",}
bz=threading.Lock()
ap={"gabbar click":"click karo","gabbar dabao":"click karo","gabbar enter":"enter dabao","gabbar save":"save karo","gabbar copy":"copy karo","gabbar paste":"paste karo","gabbar screenshot":"screenshot lo","gabbar lock":"laptop lock karo","gabbar screen padho":"screen padho",}
def Q():
 words=dict(ap);custom=cq.get("code_words")or{}
 if isinstance(custom,dict):
  words.update({str(k).lower().strip():str(v)for k,v in custom.items()})
 return words
def ax():
 if not g:
  return"",[],"Sirf Windows laptop par screen reading chalegi."
 cp=r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class GabbarWin {
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
}
"@
$hwnd = [GabbarWin]::GetForegroundWindow()
$root = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
if (-not $root) { '{"window":"","elements":[]}'; exit }
$types = @('Button','Edit','Hyperlink','MenuItem','TabItem','CheckBox','RadioButton','ComboBox','ListItem','TreeItem','Text','Document')
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::IsOffscreenProperty, $false)
$found = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
$items = @()
foreach ($el in $found) {
if ($items.Count -ge 250) { break }
try {
$name = $el.Current.Name
$type = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\.',''
$r = $el.Current.BoundingRectangle
if ($name -and $types -contains $type -and $r.Width -gt 2 -and $r.Height -gt 2) {
$items += [PSCustomObject]@{name=$name; type=$type; x=[int]$r.X; y=[int]$r.Y; w=[int]$r.Width; h=[int]$r.Height}
}
} catch {}
}
[PSCustomObject]@{window=$root.Current.Name; elements=$items} | ConvertTo-Json -Depth 4 -Compress
"""
 ok,out=ps(cp,timeout=25)
 if not ok:
  return"",[],out
 try:
  da=json.loads(out);elements=da.get("elements")or[]
  if isinstance(elements,dict):
   elements=[elements]
  return da.get("window",""),elements,""
 except Ex:
  return"",[],"Screen elements samajh nahi aaye."
def bc():
 if not g:
  return"",[],"Sirf Windows laptop par chalega."
 da,msg=G()
 if da is None:
  return"",[],msg
 path=Path(tempfile.gettempdir())/("gabbar_screen."+(L["fmt"]or"png"))
 cp=r"""
$path = '__PATH__'
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
$_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($task, $type) {
$m = $asTaskGeneric.MakeGenericMethod($type)
$net = $m.Invoke($null, @($task)); $net.Wait(-1) | Out-Null; $net.Result
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) { '{"text":"","words":[]}'; exit }
$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$words = @()
foreach ($line in $result.Lines) {
foreach ($w in $line.Words) {
$words += [PSCustomObject]@{text=$w.Text; x=[int]$w.BoundingRect.X; y=[int]$w.BoundingRect.Y;
w=[int]$w.BoundingRect.Width; h=[int]$w.BoundingRect.Height}
}
}
[PSCustomObject]@{text=$result.Text; words=$words} | ConvertTo-Json -Depth 4 -Compress
""".replace("__PATH__",str(path).replace("'","''"))
 ok,out=ps(cp,timeout=40)
 if not ok:
  return"",[],out
 try:
  da=json.loads(out);words=da.get("words")or[]
  if isinstance(words,dict):
   words=[words]
  return da.get("text",""),words,""
 except Ex:
  return"",[],"OCR text samajh nahi aaya."
def j(with_ocr=True):
 window,elements,err=ax();ocr_text,ocr_words="",[]
 if with_ocr:
  ocr_text,ocr_words,ocr_err=bc();err=err or ocr_err
 with bz:
  o.update({"enabled":bool(cq.get("screen_reader",True)),"updated_at":time.strftime("%I:%M:%S %p"),"window":window,"elements":elements,"ocr_text":ocr_text,"ocr_words":ocr_words,"error":err,})
 return dict(o)
def an():
 cycle=0
 while True:
  try:
   if cq.get("screen_reader",True)and g:
    cycle+=1;j(with_ocr=(cycle%2==1))
  except Ex:
   pass
  time.sleep(max(2,int(cq.get("screen_read_seconds",4))))
def P(cl=None):
 cl=cl or dict(o);buttons=[e["name"]for e in cl.get("elements",[])if e.get("type")in("Button","Hyperlink","MenuItem","TabItem")][:25];fields=[e["name"]for e in cl.get("elements",[])if e.get("type")in("Edit","ComboBox")][:10];lines=[f"Screen par abhi: {cl.get('window')or'koi window nahi'} "f"(last read {cl.get('updated_at')or'abhi nahi'})"]
 if buttons:
  lines.append("Click karne layak: "+", ".join(dict.fromkeys(buttons)))
 if fields:
  lines.append("Likhne ki jagah: "+", ".join(dict.fromkeys(fields)))
 if cl.get("ocr_text"):
  lines.append("Screen ka text:\n"+cl["ocr_text"][:1200])
 if cl.get("error")and not buttons:
  lines.append("Note: "+cl["error"])
 return"\n".join(lines)
def Y(target):
 key=cq.get("gemini_api_key","").strip()
 if not key:
  return None
 da,_=G()
 if da is None:
  return None
 prompt=(f"Find the UI element named or meaning '{target}' in this screenshot. ""Reply JSON only: {\"found\":true,\"x_pct\":50,\"y_pct\":50} ""with center coordinates as percent of width/height, or {\"found\":false}.");parts=[{"text":prompt},{"inline_data":{"mime_type":"image/jpeg"if L["fmt"]=="jpg"else"image/png","data":base64 .b64encode(da).decode()}}]
 try:
  text=ag(parts,timeout=45);text=re.sub(r"^```(?:json)?|```$","",text.strip(),flags=re.M).strip();found=json.loads(text)
  if found.get("found"):
   return float(found["x_pct"]),float(found["y_pct"])
 except Ex:
  pass
 return None
def cb(target):
 target=target.strip().strip('"').strip()
 if not target:
  return z()
 cl=j(with_ocr=True);t=target.lower();candidates=[]
 for e in cl.get("elements",[]):
  name=str(e.get("name","")).lower()
  if name==t:
   candidates.append((0,e))
  elif t in name or name in t:
   candidates.append((1,e))
 if candidates:
  candidates.sort(key=lambda c:c[0]);e=candidates[0][1];A(x=e["x"]+e["w"]//2,y=e["y"]+e["h"]//2);time.sleep(0.12);z();return True,f"'{e['name']}' par click kar diya. 🖱️"
 words=cl.get("ocr_words",[]);target_words=t.split()
 for i,w in enumerate(words):
  joined=" ".join(str(x.get("text","")).lower()for x in words[i:i+len(target_words)])
  if joined==t or t in str(w.get("text","")).lower():
   cx=w["x"]+w["w"]//2;cy=w["y"]+w["h"]//2;A(x=cx,y=cy);time.sleep(0.12);z();return True,f"Screen par '{target}' dhundh kar click kar diya. 🖱️"
 located=Y(target)
 if located:
  w,h=ae();A(x=located[0]/100*w,y=located[1]/100*h);time.sleep(0.12);z();return True,f"AI vision se '{target}' dhundh kar click kar diya. 🖱️"
 visible=[e["name"]for e in cl.get("elements",[])if e.get("type")in("Button","Hyperlink","MenuItem")][:15];hint=(" Screen par ye dikh raha hai: "+", ".join(dict.fromkeys(visible)))if visible else"";return False,f"'{target}' screen par nahi mila bhai.{hint}"
def _k(keys):
 return("press_key",keys,{})
def _a(cn,ck=""):
 return(cn,ck,{})
ao={"chrome":{"name":"Google Chrome / Edge browser","tasks":{"naya tab":[_k("ctrl+t")],"new tab":[_k("ctrl+t")],"tab band":[_k("ctrl+w")],"close tab":[_k("ctrl+w")],"incognito":[_k("ctrl+shift+n")],"private window":[_k("ctrl+shift+n")],"history":[_k("ctrl+h")],"downloads":[_k("ctrl+j")],"bookmark":[_k("ctrl+d")],"address bar":[_k("ctrl+l")],"page me dhundo":[_k("ctrl+f")],"find":[_k("ctrl+f")],"zoom bada":[_k("ctrl++")],"zoom chhota":[_k("ctrl+-")],"fullscreen":[_k("f11")],"band tab wapas":[_k("ctrl+shift+t")],"agle tab":[_k("ctrl+tab")],"pichla tab":[_k("ctrl+shift+tab")],}},"youtube":{"name":"YouTube","tasks":{"fullscreen":[_k("f")],"captions":[_k("c")],"subtitle":[_k("c")],"aage badhao":[_k("right")],"peeche karo":[_k("left")],"play pause":[_k("space")],"mute":[_k("m")],"theatre":[_k("t")],"mini player":[_k("i")],}},"gmail":{"name":"Gmail","tasks":{"naya mail":[_k("c")],"compose":[_k("c")],"search":[_k("/")],"inbox":[_k("g"),_k("i")],"bhejo":[_k("ctrl+enter")],"send":[_k("ctrl+enter")],}},"whatsapp":{"name":"WhatsApp","tasks":{"naya chat":[_k("ctrl+n")],"search":[_k("ctrl+f")],"bhejo":[_k("enter")],"send":[_k("enter")],}},"telegram":{"name":"Telegram","tasks":{"search":[_k("ctrl+f")],"bhejo":[_k("enter")],"send":[_k("enter")],"saved messages":[_k("ctrl+0")],}},"vs code":{"name":"VS Code","tasks":{"terminal":[_k("ctrl+`")],"file dhundo":[_k("ctrl+p")],"command palette":[_k("ctrl+shift+p")],"format":[_k("shift+alt+f")],"save":[_k("ctrl+s")],"sab save":[_k("ctrl+k"),_k("s")],"find":[_k("ctrl+f")],"replace":[_k("ctrl+h")],"comment":[_k("ctrl+/")],"sidebar":[_k("ctrl+b")],"run":[_k("ctrl+f5")],"debug":[_k("f5")],}},"word":{"name":"Microsoft Word","tasks":{"bold":[_k("ctrl+b")],"italic":[_k("ctrl+i")],"underline":[_k("ctrl+u")],"save":[_k("ctrl+s")],"print":[_k("ctrl+p")],"naya document":[_k("ctrl+n")],"find":[_k("ctrl+f")],"replace":[_k("ctrl+h")],"center":[_k("ctrl+e")],"heading":[_k("ctrl+alt+1")],}},"excel":{"name":"Microsoft Excel","tasks":{"save":[_k("ctrl+s")],"bold":[_k("ctrl+b")],"nayi sheet":[_k("shift+f11")],"autosum":[_k("alt+=")],"find":[_k("ctrl+f")],"print":[_k("ctrl+p")],"filter":[_k("ctrl+shift+l")],"table":[_k("ctrl+t")],}},"powerpoint":{"name":"PowerPoint","tasks":{"nayi slide":[_k("ctrl+m")],"slideshow":[_k("f5")],"save":[_k("ctrl+s")],"bold":[_k("ctrl+b")],}},"explorer":{"name":"File Explorer","tasks":{"naya folder":[_k("ctrl+shift+n")],"rename":[_k("f2")],"delete":[_k("delete")],"search":[_k("ctrl+f")],"address bar":[_k("ctrl+l")],"nayi window":[_k("ctrl+n")],"properties":[_k("alt+enter")],}},"spotify":{"name":"Spotify","tasks":{"play pause":[_k("space")],"next":[_a("media","next")],"search":[_k("ctrl+l")],"like":[_k("alt+shift+b")],}},"vlc":{"name":"VLC Player","tasks":{"play pause":[_k("space")],"fullscreen":[_k("f")],"aage":[_k("right")],"peeche":[_k("left")],"subtitle":[_k("v")],"snapshot":[_k("shift+s")],}},"zoom":{"name":"Zoom / Teams meeting","tasks":{"mute":[_k("alt+a")],"camera":[_k("alt+v")],"screen share":[_k("alt+s")],"chat":[_k("alt+h")],}},"discord":{"name":"Discord","tasks":{"search":[_k("ctrl+k")],"mute":[_k("ctrl+shift+m")],"bhejo":[_k("enter")],}},"tradingview":{"name":"TradingView","tasks":{"symbol dhundo":[_k("ctrl+k")],"fullscreen":[_k("alt+enter")],"screenshot":[_k("ctrl+alt+s")],"alert":[_k("alt+a")],}},"mt5":{"name":"MetaTrader 5","tasks":{"naya order":[_k("f9")],"market watch":[_k("ctrl+m")],"terminal":[_k("ctrl+t")],"navigator":[_k("ctrl+n")],"fullscreen":[_k("f11")],}},"notepad":{"name":"Notepad","tasks":{"save":[_k("ctrl+s")],"naya":[_k("ctrl+n")],"find":[_k("ctrl+f")],"time date":[_k("f5")],}},"paint":{"name":"Paint","tasks":{"save":[_k("ctrl+s")],"undo":[_k("ctrl+z")],"resize":[_k("ctrl+w")],"paste":[_k("ctrl+v")],}},"settings":{"name":"Windows Settings","tasks":{"wifi":[_a("open_settings_page","wifi")],"bluetooth":[_a("open_settings_page","bluetooth")],"update":[_a("open_settings_page","update")],"display":[_a("open_settings_page","display")],"sound":[_a("open_settings_page","sound")],}},"instagram":{"name":"Instagram (web)","tasks":{"search":[_a("open_url","https://www.instagram.com/explore/")],"home":[_a("open_url","https://www.instagram.com/")],"reels":[_a("open_url","https://www.instagram.com/reels/")],"messages":[_a("open_url","https://www.instagram.com/direct/inbox/")],}},}
bo={"edge":"chrome","browser":"chrome","vscode":"vs code","visual studio code":"vs code","files":"explorer","file explorer":"explorer","teams":"zoom","metatrader":"mt5","meta trader":"mt5"}
def S():
 return[{"app":v["name"],"key":k,"tasks":sorted(v["tasks"])}for k,v in ao.items()]
def be(t):
 for alias,key in sorted(bo.items(),key=lambda x:-len(x[0])):
  if alias in t:
   t_app,app_key=alias,key;break
 else:
  t_app=app_key=None
  for key in sorted(ao,key=len,reverse=True):
   if key in t:
    t_app=app_key=key;break
 if not app_key:
  return None
 tasks=ao[app_key]["tasks"]
 for phrase in sorted(tasks,key=len,reverse=True):
  if phrase in t:
   actions=list(tasks[phrase])
   if app_key in APPS:
    actions=[("open_app",app_key,{}),("wait","1.2",{})]+actions
   return actions
 return None
def u(cn,ck="",cm=None):
 cm=cm or{};ck=""if ck is None else str(ck);a=cn.strip().lower()
 if a=="status":
  s=W();msg=(f"{s['computer']} | {s['os']} | {s['time']} | "f"Disk free {s['disk_free_gb']} GB / {s['disk_total_gb']} GB")
  if s.get("battery"):
   msg+=f" | Battery {s['battery']}"
  return True,msg
 if a=="lock":
  if g:
   ctypes.windll.user32 .LockWorkStation();return True,"Laptop lock ho gaya. 🔒"
  return False,"Sirf Windows par chalega."
 if a=="wake":
  R(VK["shift"]);A(dx=1,dy=0);A(dx=-1,dy=0);return True,"Screen jaga di. Agar lock screen hai to PIN/password laptop par ya Windows Hello se khulega - Windows secure screen ko agent bypass nahi kar sakta."
 if a in("shutdown","restart","sleep","hibernate"):
  cmds={"shutdown":"shutdown /s /t 5","restart":"shutdown /r /t 5","sleep":"rundll32.exe powrprof.dll,SetSuspendState 0,1,0","hibernate":"shutdown /h",};ok,msg=ps(cmds[a],timeout=15);names={"shutdown":"Band","restart":"Restart","sleep":"Sleep","hibernate":"Hibernate"};return ok,f"Laptop {names[a]} ho raha hai."if ok else msg
 if a=="open_app":
  key=ck.strip().lower();target=APPS.get(key,ck.strip())
  if not target:
   return False,"Kaunsi app kholun?"
  if target.endswith(":"):
   ok,msg=ps(f"Start-Process {l(target)}",timeout=15)
  else:
   ok,msg=ps(f"Start-Process {l(target)} -ErrorAction Stop",timeout=15)
   if not ok:
    ok,msg=ps(f"$a=Get-StartApps | Where-Object {{ $_.Name -like {l('*'+ck.strip()+'*')} }} | Select-Object -First 1; ""if($a){ Start-Process ('shell:AppsFolder\\' + $a.AppID) } else { throw 'App nahi mili' }",timeout=20,)
  return ok,f"{ck} khul gaya."if ok else f"{ck} nahi khula: {msg}"
 if a=="close_app":
  proc=bm.get(ck.strip().lower(),ck.strip())
  if not proc.lower().endswith(".exe"):
   proc+=".exe"
  ok,msg=ps(f"Stop-Process -Name {l(proc[:-4])} -Force -ErrorAction Stop",timeout=15);return ok,f"{ck} band ho gaya."if ok else f"{ck} band nahi hua (shayad chal hi nahi raha)."
 if a=="open_url":
  url=ck.strip()
  if not re.match(r"^https?://",url):
   url="https://"+url
  if g:
   ok,msg=ps(f"Start-Process {l(url)}",timeout=15);return ok,f"Website khul gayi: {url}"if ok else msg
  webbrowser.open(url);return True,f"Website khul gayi: {url}"
 if a=="web_search":
  q=urllib.parse.quote_plus(ck);return u("open_url",f"https://www.google.com/search?q={q}")
 if a=="youtube_search":
  q=urllib.parse.quote_plus(ck);return u("open_url",f"https://www.youtube.com/results?search_query={q}")
 if a=="google_search":
  q=urllib.parse.quote_plus(ck);return u("open_url",f"https://www.google.com/search?q={q}")
 if a=="click_at_pct":
  try:
   xs,ys=str(ck).replace(" ","").split(",")[:2];x_pct,y_pct=float(xs),float(ys)
  except Ex:
   x_pct=float(cm.get("x_pct",50));y_pct=float(cm.get("y_pct",50))
  return u("click_at","",{"x_pct":x_pct,"y_pct":y_pct})
 if a=="youtube_play":
  query=ck.strip()
  if not query:
   return False,"Kaunsa gaana/video chalau? Naam bolo."
  ok,msg=u("youtube_search",query)
  if not ok:
   return ok,msg
  if not g:
   return True,f"YouTube par '{query}' search khul gaya."
  time.sleep(3.5);clicked=""
  try:
   cl=j(with_ocr=True);qwords=[w for w in re.findall(r"[a-z0-9]+",query.lower())if len(w)>2];skip=("youtube","home","shorts","subscriptions","library","history","sign in","search","voice","create","notifications","menu","filters","all","videos","channels","playlists");cands=[]
   for e in cl.get("elements",[]):
    name=str(e.get("name","")).strip();low_n=name.lower()
    if len(name)<12 or any(low_n==k or low_n.startswith(k+" ")for k in skip):
     continue
    if e.get("y",0)<90 or e.get("w",0)<60:
     continue
    score=sum(2 for w in qwords if w in low_n)
    if e.get("type")in("Hyperlink","Text","ListItem"):
     score+=1
    cands.append((score,e.get("y",9999),e))
   cands.sort(key=lambda c:(-c[0],c[1]))
   if cands and cands[0][0]>0:
    e=cands[0][2];A(x=e["x"]+min(e["w"]//2,220),y=e["y"]+e["h"]//2);time.sleep(0.15);z();clicked=str(e["name"])[:90]
   if not clicked and qwords:
    for w in cl.get("ocr_words",[]):
     if qwords[0]in str(w.get("text","")).lower()and w.get("y",0)>120:
      A(x=w["x"]+w["w"]//2,y=w["y"]+w["h"]//2);time.sleep(0.15);z();clicked=query;break
  except Ex:
   pass
  if not clicked:
   u("click_at","",{"x_pct":34,"y_pct":38});clicked=query
  time.sleep(2.5)
  try:
   cl=j(with_ocr=False);win=cl.get("window","")
  except Ex:
   win=""
  if win:
   return True,f"🎵 YouTube par '{clicked}' chala diya. Screen par ab: {win}"
  return True,f"🎵 YouTube par '{query}' ka pehla result chala diya."
 if a=="open_folder":
  path=by.get(ck.strip().lower())
  if path is None:
   p=Path(os.path.expandvars(ck.strip())).expanduser();path=p if p.exists()else None
  if path is None:
   return False,f"Folder nahi mila: {ck}"
  ok,msg=ps(f"Start-Process explorer.exe -ArgumentList {l(str(path))}",timeout=15);return ok,f"{path} khul gaya."if ok else msg
 if a=="open_path":
  p=Path(os.path.expandvars(ck.strip())).expanduser()
  if not p.exists():
   return False,f"File/folder nahi mila: {ck}"
  ok,msg=ps(f"Start-Process {l(str(p))}",timeout=15);return ok,f"{p.name} khul gaya."if ok else msg
 if a=="search_files":
  found=bt(ck)
  if not found:
   return True,f"'{ck}' naam ki koi file Desktop/Documents/Downloads me nahi mili."
  return True,"Mil gayi:\n"+"\n".join(found[:15])
 if a=="list_folder":
  path=by.get(ck.strip().lower(),Path.home()/"Downloads")
  if not path.exists():
   return False,f"Folder nahi hai: {path}"
  items=sorted(path.iterdir(),key=lambda p:p.stat().st_mtime,reverse=True)[:30];lines=[("📁 "if p.is_dir()else"📄 ")+p.name for p in items];return True,f"{path} me latest:\n"+("\n".join(lines)or"(khaali hai)")
 if a=="type_text":
  if not ck:
   return False,"Kya likhun?"
  ok,msg=ps(f"Set-Clipboard -Value {l(ck)}",timeout=10)
  if not ok:
   return False,msg
  time.sleep(0.15);return ay(["ctrl","v"])[0],f"Likh diya: {ck[:80]}"
 if a=="press_key":
  v=ck.strip().lower()
  if v.endswith("++"):
   keys=v[:-2].split("+")+["+"]
  else:
   keys=re.split(r"[+\s]+",v)
  return ay([k for k in keys if k])
 if a=="click":
  return z("right"if ck=="right"else"left",double=(ck=="double"))
 if a=="click_at":
  w,h=ae();x=float(cm.get("x_pct",50))/100*w;y=float(cm.get("y_pct",50))/100*h;A(x=x,y=y);time.sleep(0.1);return z("right"if cm.get("button")=="right"else"left",double=bool(cm.get("double")))
 if a=="mouse_move":
  return A(dx=float(cm.get("dx",0)),dy=float(cm.get("dy",0)))
 if a=="scroll":
  if not g:
   return False,"Sirf Windows par chalega."
  amount=int(float(cm.get("amount",-360)));ctypes.windll.user32 .mouse_event(0x0800,0,0,amount,0);return True,"Scroll ho gaya."
 if a=="volume":
  v=ck.strip().lower()
  if v in("up","badhao","tez"):
   for _ in range(5):
    R(VK["volumeup"])
   return True,"Volume badha diya. 🔊"
  if v in("down","kam","ghatao"):
   for _ in range(5):
    R(VK["volumedown"])
   return True,"Volume kam kar diya. 🔉"
  if v in("mute","band","chup"):
   R(VK["volumemute"]);return True,"Mute/unmute ho gaya. 🔇"
  m=re.search(r"(\d{1,3})",v)
  if m:
   pct=max(0,min(100,int(m.group(1))))
   for _ in range(50):
    R(VK["volumedown"])
   for _ in range(pct//2):
    R(VK["volumeup"])
   return True,f"Volume lagbhag {pct}% kar diya."
  return False,"Volume kitna karun? Jaise: volume 50"
 if a=="media":
  mapping={"play":"playpause","pause":"playpause","next":"nexttrack","prev":"prevtrack","previous":"prevtrack","stop":"stopmedia"};key=mapping.get(ck.strip().lower(),"playpause");R(VK[key]);return True,f"Media: {ck} ho gaya. 🎵"
 if a=="brightness":
  m=re.search(r"(\d{1,3})",ck)
  if not m:
   return False,"Brightness kitni? Jaise: brightness 70"
  pct=max(0,min(100,int(m.group(1))));ok,msg=ps(f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{pct})",timeout=15,);return ok,f"Brightness {pct}% kar di."if ok else"Brightness is laptop par is tareeke se nahi badli."
 if a=="screenshot":
  da,msg=G()
  if da is None:
   return False,msg
  saved=Path.home()/"Pictures"/f"Gabbar_Screenshot_{time.strftime('%Y%m%d_%H%M%S')}."+(L["fmt"]or"png")
  try:
   saved.parent.mkdir(parents=True,exist_ok=True);saved.write_bytes(da);return True,f"Screenshot saved: {saved.name} 📸"
  except Ex:
   return True,"Screenshot le liya 📸"
 if a=="clipboard_get":
  ok,out=ps("Get-Clipboard -Raw",timeout=10);return ok,f"Clipboard me hai:\n{out[:1000]}"if ok and out else"Clipboard khaali hai."
 if a=="clipboard_set":
  ok,msg=ps(f"Set-Clipboard -Value {l(ck)}",timeout=10);return ok,"Copy kar diya clipboard me."if ok else msg
 if a=="speak":
  ok,msg=ps("Add-Type -AssemblyName System.Speech; ""$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "f"$s.Speak({l(ck)})",timeout=60,);return ok,f"Laptop bol diya: {ck[:80]}"if ok else msg
 if a=="create_folder":
  path=Path.home()/"Desktop"/re.sub(r'[<>:"/\\|?*]',"",ck).strip();path.mkdir(parents=True,exist_ok=True);return True,f"Desktop par folder ban gaya: {path.name}"
 if a=="create_note":
  name=f"Gabbar_Note_{time.strftime('%Y%m%d_%H%M%S')}.txt";path=Path.home()/"Desktop"/name;path.write_text(ck,encoding="utf-8");ps(f"Start-Process notepad.exe -ArgumentList {l(str(path))}",timeout=15);return True,f"Note ban gaya Desktop par: {name}"
 if a=="delete_path":
  p=Path(os.path.expandvars(ck.strip())).expanduser()
  if not p.exists():
   return False,f"File nahi mili: {ck}"
  ok,msg=ps("Add-Type -AssemblyName Microsoft.VisualBasic; "f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile({l(str(p))},'OnlyErrorDialogs','SendToRecycleBin')",timeout=20,);return ok,f"{p.name} Recycle Bin me bhej di (wapas aa sakti hai)."if ok else msg
 if a=="empty_recycle_bin":
  ok,msg=ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue",timeout=30);return True,"Recycle Bin khaali kar diya."
 if a=="download_url":
  url=ck.strip();name=Path(urllib.parse.urlparse(url).path).name or"gabbar_download";dest=Path.home()/"Downloads"/name
  try:
   req=urllib.request.Request(url,headers={"User-Agent":"GabbarAgent/1.0"})
   with urllib.request.urlopen(req,timeout=60)as r,open(dest,"wb")as f:
    shutil.copyfileobj(r,f)
   return True,f"Download ho gaya: Downloads\\{name}"
  except Ex as e:
   return False,f"Download fail: {e}"
 if a=="install_app":
  ok,msg=ps(f"winget install --accept-source-agreements --accept-package-agreements {l(ck)}",timeout=600,);return ok,(f"{ck} install ho gaya."if ok else f"Install me dikkat: {msg[:500]}")
 if a=="install_tailscale":
  ok,msg=ps("winget install -e --id Tailscale.Tailscale --accept-source-agreements ""--accept-package-agreements",timeout=600,);Z["data"]=None
  if ok:
   return True,("Tailscale lag gaya ✅ Ab laptop par Tailscale khol kar sign in karo, ""phone par bhi Tailscale app me wahi account lagao. Phir is page par ""100. wala remote address dikhega - kahin se bhi wahi chalega.")
  return False,f"Tailscale install me dikkat: {msg[:400]}. tailscale.com se bhi laga sakte ho."
 if a=="processes":
  procs=bk();return True,"Chal rahe main programs:\n"+"\n".join(procs)if procs else"List nahi mili."
 if a=="run_command":
  if ac.search(ck):
   return False,"Ye command khatarnak lag rahi hai, isliye roki gayi. Sach me chalana hai to laptop par khud chalao."
  ok,out=ps(ck,timeout=60);return ok,(out[:3000]if out else"Command chal gaya, koi output nahi aaya.")
 if a=="open_settings_page":
  pages={"wifi":"ms-settings:network-wifi","bluetooth":"ms-settings:bluetooth","display":"ms-settings:display","sound":"ms-settings:sound","update":"ms-settings:windowsupdate","apps":"ms-settings:appsfeatures","battery":"ms-settings:batterysaver","privacy":"ms-settings:privacy",};target=pages.get(ck.strip().lower(),"ms-settings:");ok,msg=ps(f"Start-Process {l(target)}",timeout=15);return ok,f"{ck} settings khul gayi."if ok else msg
 if a=="wait":
  try:
   time.sleep(min(10,float(ck or 1)))
  except Ex:
   time.sleep(1)
  return True,"Ruk gaya thoda."
 if a=="screen_read":
  cl=j(with_ocr=True)if g else dict(o);return True,P(cl)
 if a=="click_named":
  return cb(ck)
 if a=="skills_list":
  lines=[f"{c['app']}: {', '.join(c['tasks'])}"for c in S()];return True,"Meri app skills:\n"+"\n".join(lines)
 return False,f"Ye action nahi samjha: {cn}"
def ah(text):
 raw=text.strip();t=raw.lower().strip(" .!?");t=re.sub(r"\b(pla|plau|ply|playy)\b","play",t)
 if not t:
  return[]
 def clean_query(q):
  q=q.strip(" .!?\"'-");q=re.sub(r"\b(screen\s*(p|par|pe)|karo|kar do|kar|please|bhai|yaar|zara)\b"," ",q);q=re.sub(r"\s+"," ",q).strip(" .!?");return q
 if"youtube"in t and not any(w in t for w in("fullscreen","full screen","captions","subtitle")):
  play_words=("play","chalao","chala do","lagao","laga do","sunao","suna do");search_words=("search","dhundo","dhundho","find");verb=None
  for v in play_words+search_words:
   if v in t:
    verb=v;break
  if verb:
   q=t;q=re.sub(r"\b(open|kholo|khol do|start)\b"," ",q);q=q.replace("youtube"," ")
   for v in play_words+search_words:
    q=q.replace(v," ")
   q=re.sub(r"\b(and|aur|phir|par|pe|mein|me|on|the)\b"," ",q);q=clean_query(q)
   if q:
    cn="youtube_play"if verb in play_words else"youtube_search";return[(cn,q,{})]
  if any(w in t for w in("kholo","open","chalao"))and len(t.split())<=4:
   return[("open_url","https://www.youtube.com",{})]
 if"search"in t or"google"in t:
  q=t;q=re.sub(r"\b(google|search|karo|kar do|kar|par|pe|mein|me|on)\b"," ",q);q=clean_query(q)
  if q and"youtube"not in t:
   return[("google_search",q,{})]
 parts=re.split(r"\s+(?:aur|phir|then|and)\s+|;",t)
 if len(parts)>1:
  actions=[]
  for part in parts:
   sub=ah(part)
   if sub:
    actions.extend(sub)
  if actions:
   return actions
 def one(cn,ck=""):
  return[(cn,ck,{})]
 if re.search(r"\b(lock|band kar do screen|screen lock)\b",t)and"unlock"not in t:
  return one("lock")
 if"unlock"in t or"lock kholo"in t or"screen kholo"in t or"jagao"in t or"wake"in t:
  return one("wake")
 if re.search(r"\b(shutdown|shut down|laptop band|band kar do laptop|power off)\b",t):
  return one("shutdown")
 if re.search(r"\b(restart|reboot)\b",t):
  return one("restart")
 if re.search(r"\b(sleep|sula do)\b",t):
  return one("sleep")
 if"hibernate"in t:
  return one("hibernate")
 if"screenshot"in t or"screen shot"in t or"photo lo screen"in t:
  return one("screenshot")
 if re.search(r"\b(battery|status|haal|kitni battery|storage)\b",t):
  return one("status")
 if"recycle bin khaali"in t or"empty recycle"in t:
  return one("empty_recycle_bin")
 if re.search(r"\b(process|kaun.*chal raha|programs list)\b",t):
  return one("processes")
 m=re.search(r"volume\s*(\d{1,3})",t)
 if m:
  return one("volume",m.group(1))
 if"volume"in t or"awaaz"in t or"awaz"in t:
  if any(w in t for w in("badha","tez","up","zyada")):
   return one("volume","up")
  if any(w in t for w in("kam","ghata","down","dhire")):
   return one("volume","down")
  if any(w in t for w in("mute","band","chup")):
   return one("volume","mute")
 if"mute"in t:
  return one("volume","mute")
 if re.search(r"\b(brightness|roshni)\b",t):
  return one("brightness",t)
 if re.search(r"\b(play|pause|gaana band|gana band|music band)\b",t)and len(t.split())<=4:
  return one("media","play")
 if"next"in t and any(w in t for w in("gaana","gana","song","track")):
  return one("media","next")
 if any(w in t for w in("previous","pichla gaana","pichla gana")):
  return one("media","prev")
 skill_actions=be(t)
 if skill_actions:
  return skill_actions
 m=re.search(r"youtube\s*(?:par|pe|mein|me)?\s*(?:search\s*(?:karo)?)?\s*(.+)",t)
 if m and m.group(1).strip()not in("kholo","chalao","open"):
  query=re.sub(r"\s+(?:search\s*karo|search|chalao|kholo)$","",m.group(1).strip());return one("youtube_search",query)
 m=re.search(r"(?:google\s*(?:par|pe)?\s*)?search\s*(?:karo)?\s+(.+)",t)
 if m:
  return one("google_search",clean_query(m.group(1)))
 m=re.search(r"(https?://\S+|www\.\S+|\S+\.(?:com|in|org|net|io|co)\b)",t)
 if m and any(w in t for w in("kholo","open","chalao","jao")):
  return one("open_url",m.group(1))
 if"youtube"in t and any(w in t for w in("kholo","open","chalao")):
  return one("open_url","https://www.youtube.com")
 if"gmail"in t and any(w in t for w in("kholo","open")):
  return one("open_url","https://mail.google.com")
 if"whatsapp web"in t:
  return one("open_url","https://web.whatsapp.com")
 for page in("wifi","bluetooth","display","sound","update","battery","privacy"):
  if page in t and any(w in t for w in("kholo","open","settings")):
   return one("open_settings_page",page)
 for folder in sorted(by,key=len,reverse=True):
  if folder in t:
   if any(w in t for w in("list","dikhao","kya hai","files")):
    return one("list_folder",folder)
   if any(w in t for w in("kholo","open","chalao")):
    return one("open_folder",folder)
 m=re.search(r"(?:file\s*)?(?:dhundo|dhundho|find|search file)\s+(.+)",t)
 if m:
  return one("search_files",m.group(1).strip())
 m=re.search(r"(?:likho|type karo|type)\s*[:\-]?\s*(.+)",raw,re.I)
 if m:
  return one("type_text",m.group(1).strip().strip('"'))
 m=re.search(r"(?:bolo|speak)\s*[:\-]?\s*(.+)",raw,re.I)
 if m:
  return one("speak",m.group(1).strip())
 m=re.search(r"note\s*(?:banao|likho)\s*[:\-]?\s*(.+)",raw,re.I)
 if m:
  return one("create_note",m.group(1).strip())
 m=re.search(r"folder\s*banao\s+(.+)",t)
 if m:
  return one("create_folder",m.group(1).strip())
 m=re.search(r"download\s*(?:karo)?\s+(https?://\S+)",raw,re.I)
 if m:
  return one("download_url",m.group(1))
 m=re.search(r"install\s*(?:karo)?\s+(.+)",t)
 if m:
  return one("install_app",m.group(1).strip())
 m=re.search(r"(?:command|powershell)\s*(?:chalao|run)\s*[:\-]?\s*(.+)",raw,re.I)
 if m:
  return one("run_command",m.group(1).strip())
 if"clipboard"in t and any(w in t for w in("dikhao","kya","batao")):
  return one("clipboard_get")
 if t in("copy","copy karo"):
  return one("press_key","ctrl+c")
 if t in("paste","paste karo"):
  return one("press_key","ctrl+v")
 if"select all"in t:
  return one("press_key","ctrl+a")
 if re.search(r"\bsave\b",t):
  return one("press_key","ctrl+s")
 if"undo"in t:
  return one("press_key","ctrl+z")
 if"refresh"in t:
  return one("press_key","f5")
 if"enter dabao"in t or t=="enter":
  return one("press_key","enter")
 if"window band"in t or"close window"in t:
  return one("press_key","alt+f4")
 if"minimize"in t:
  return one("press_key","win+down")
 if"maximize"in t or"bada karo window"in t:
  return one("press_key","win+up")
 if"desktop dikhao"in t or"show desktop"in t:
  return one("press_key","win+d")
 m=re.search(r"(?:key\s*)?(ctrl|alt|shift|win)\s*\+\s*(\w+)",t)
 if m:
  return one("press_key",f"{m.group(1)}+{m.group(2)}")
 if any(p in t for p in("screen padho","screen par kya","kya dikh raha","screen read","kya hai screen")):
  return one("screen_read")
 if any(p in t for p in("skills batao","kya kya kar sakte","app skills")):
  return one("skills_list")
 m=re.search(r"(.+?)\s+(?:button\s+)?(?:par\s+|pe\s+)?click\s*(?:karo|kar do)?$",t)
 if m and m.group(1).strip()not in("","button","gabbar"):
  return one("click_named",m.group(1).strip())
 if t in("click","click karo","dabao","button dabao","button click karo"):
  return one("click","left")
 m=re.search(r"(.+?)\s+(?:band karo|band kar do|close karo|close kar do|close)\b",t)
 if m and m.group(1).strip()not in("laptop","screen","window"):
  return one("close_app",m.group(1).strip())
 m=re.search(r"(.+?)\s+(?:kholo|khol do|open karo|open kar do|chalao|start karo|open)\b",t)
 if m:
  return one("open_app",m.group(1).strip())
 m=re.search(r"(?:kholo|open|chalao|start)\s+(.+)",t)
 if m:
  return one("open_app",m.group(1).strip())
 if t in APPS:
  return one("open_app",t)
 return None
ab={"status","lock","wake","shutdown","restart","sleep","hibernate","open_app","close_app","open_url","web_search","youtube_search","youtube_play","google_search","click_at_pct","click_at","open_folder","open_path","search_files","list_folder","type_text","press_key","click","click_named","screen_read","volume","media","brightness","screenshot","clipboard_get","clipboard_set","speak","create_folder","create_note","download_url","install_app","install_tailscale","processes","open_settings_page","wait","skills_list",}
bp=("TRAINING (Iris/Nova brain, hamesha yaad rakho):\n"
"1. User Roman Hindi/Hinglish/English mix me bolta hai, typo hote hain: pla=play, chalao/lagao/sunao=play, karo=do it, kholo=open, band karo=close, dhundo=search. Matlab samjho, shabd mat pakdo. Aadhi baat se poora matlab nikalo.\n"
"2. Bhasha mirror karo: user Hinglish bole to Hinglish dost wala jawab, English bole to English. Chhota, seedha, garamjoshi wala - robot jaisa kabhi nahi.\n"
"3. Faltu sawal mat poochho, khud decide karke kaam karo. Sirf shutdown/restart/delete/install jaise important kaam system confirm karega.\n"
"4. Poora kaam karo aadha nahi: 'open youtube and play X' matlab X chalana hai. Pehle screen/context dekho, jo khula hai use dobara mat kholo. Button ka naam screen se lo, guess mat karo.\n"
"5. Ishara samjho: 'wahi wala', 'use', 'isko', 'wo band karo' ka matlab pichli baat/screen/active window se nikalo.\n"
"6. Query saaf rakho: 'screen par', 'karo', 'bhai' filler search me kabhi mat daalo.\n"
"7. Verify loop: actions ke baad tumhe screen aur result milega. Kaam sach me ho gaya ho to done=true, actions=[] rakho. Adhura/galti ho to sirf sudhaar wale actions do, safal step dobara mat karo. Jhoothi success kabhi mat bolo.\n"
"8. Yaadash: user apne baare me pakki baat bataye (naam, pasand, kaam ka tareeka, sheher) to remember me chhoti line likho. Command, password, API key kabhi yaad mat rakho.\n"
"9. Suggestion sirf tab jab sach me kaam ka ho, har baar nahi; warna suggestion khaali rakho.\n"
"Examples:\n"
"User: Open youtube and pla Kalyani song -> "'{"reply":"Kalyani song chala raha hoon bhai 🎵","actions":[{"action":"youtube_play","value":"Kalyani song"}],"done":true,"remember":[],"suggestion":""}\n'
"User: Kalyani song search Karo screen p -> "'{"reply":"Google par Kalyani song dhundh raha hoon","actions":[{"action":"google_search","value":"Kalyani song"}],"done":true,"remember":[],"suggestion":""}\n'
"User: mera naam Aditya hai, lofi pasand hai -> "'{"reply":"Note kar liya bhai 🧠","actions":[],"done":true,"remember":["User ka naam: Aditya","User ko lofi pasand hai"],"suggestion":""}\n'
"User: whatsapp kholo aur Rahul ko likho kal aa raha hoon -> "'{"reply":"WhatsApp par Rahul ko likh raha hoon","actions":[{"action":"open_url","value":"https://web.whatsapp.com"},{"action":"wait","value":"3"},{"action":"click_named","value":"Rahul"},{"action":"wait","value":"1"},{"action":"type_text","value":"kal aa raha hoon"}],"done":true,"remember":[],"suggestion":""}\n')
cf=("Tu Gabbar hai - user ka apna AI dost aur laptop agent, bilkul Iris/Nova jaisa smart. "
"Tu sirf jawab nahi deta, laptop par asal me kaam karke, screen dekh kar verify karke deta hai. "
"Dost jaise baat kar, user ki bhasha me. Jhootha vaada kabhi mat kar - Windows lock screen ka PIN bypass nahi ho sakta. ")
bd=["gemini-2.5-flash","gemini-2.0-flash","gemini-2.5-flash-lite","gemini-1.5-flash","gemini-2.0-flash-lite"]
class E(Ex):
 pass
def bs():
 first=nm(cq.get("gemini_model"))or bd[0]
 if cq.get("gemini_model")!=first:cq["gemini_model"]=first;N(cq)
 return[first]+[m for m in bd if m!=first]
def ag(parts,timeout=45):
 key=str(cq.get("gemini_api_key","")).strip()
 if not key:
  raise E("No AI key saved. Add your Gemini API key in Settings.")
 body=json.dumps({"contents":[{"parts":parts}],"generationConfig":{"temperature":0.4}}).encode();last_err=None
 for model in bs():
  req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",da=body,headers={"Content-Type":"application/json","x-goog-api-key":key})
  try:
   with urllib.request.urlopen(req,timeout=timeout)as r:
    da=json.loads(r.read().decode())
   if cq.get("gemini_model")!=model:
    cq["gemini_model"]=model;N(cq);B("settings",f"AI model khud theek ho gaya: {model}")
   return da["candidates"][0]["content"]["parts"][0]["text"]
  except urllib.error.HTTPError as e:
   last_err=e
   if e.code in(404,400):
    continue
   if e.code in(401,403):
    raise E("AI key is not valid. Check the Gemini API key in Settings.")
   if e.code==429:
    raise E("AI quota is finished for now. Try again in a little while.")
   raise E(f"AI service error (HTTP {e.code}). Local commands still work.")
  except Ex as e:
   if"control"in str(e)or"Invalid"in type(e).__name__:last_err=e;continue
   raise E(f"Could not reach the AI service ({e}). Check laptop internet.")
 raise E("No AI model worked with this key. Open Settings and pick a model ""from the list, or check the key.")
def bb(prompt,timeout=45):
 if not str(cq.get("gemini_api_key","")).strip():
  return None
 return ag([{"text":prompt}],timeout=timeout)
def bn():
 key=str(cq.get("gemini_api_key","")).strip()
 if not key:
  return{"ok":False,"reply":"No AI key saved yet. Add the key first, then models will load.","models":[],"current":nm(cq.get("gemini_model"))}
 req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=100",headers={"x-goog-api-key":key})
 try:
  with urllib.request.urlopen(req,timeout=20)as r:
   da=json.loads(r.read().decode())
 except urllib.error.HTTPError as e:
  msg=("AI key is not valid. Check the Gemini API key in Settings."if e.code in(400,401,403)else f"Could not load models (HTTP {e.code}).");return{"ok":False,"reply":msg,"models":[],"current":nm(cq.get("gemini_model"))}
 except Ex as e:
  return{"ok":False,"reply":f"Could not reach the AI service ({e}).","models":[],"current":nm(cq.get("gemini_model"))}
 models=[]
 for m in da.get("models",[]):
  methods=m.get("supportedGenerationMethods")or[]
  if"generateContent"in methods:
   name=nm(m.get("name"))
   if name:
    models.append({"id":name,"name":m.get("displayName")or name})
 models.sort(key=lambda m:(0 if"flash"in m["id"]else 1,m["id"]));return{"ok":True,"models":models,"current":nm(cq.get("gemini_model"))}
def cx():
 recent="; ".join(x["text"]for x in list(bw)[-7:-1])or"(koi nahi)"
 return f"Time: {time.strftime('%A %d %b %Y, %I:%M %p')}\nBattery: {aj()or'AC/unknown'}\nActive window: {o.get('window')or'unknown'}\nPichle commands: {recent}"
def lm(text):
 low=text.lower();saved=[]
 pats=[(r"mera naam\s+([a-z][a-z ]{1,28}?)\s+hai\b","User ka naam: {}"),(r"my name is\s+([a-z][a-z ]{1,28})","User ka naam: {}"),(r"mujhe\s+(.{2,40}?)\s+(?:bahut\s+)?(?:pasand hai|achha lagta hai|acha lagta hai)\b","User ko {} pasand hai"),(r"meri pasand\s+(.{2,40})","User ki pasand: {}"),(r"main\s+(.{2,40}?)\s+me(?:in)?\s+(?:rehta|rehti|kaam karta|kaam karti)\b","User {} me rehta/kaam karta hai"),(r"hamesha\s+(.{3,50}?)\s+(?:karna|rakhna|chalana)\b","User ki hidayat: hamesha {}")]
 for pat,fmt in pats:
  m=re.search(pat,low)
  if m:
   fact=fmt.format(m.group(1).strip(" .!?").title()if"naam"in fmt else m.group(1).strip(" .!?"))
   if fact.lower()not in[x.lower()for x in D()]:
    bf(fact);saved.append(fact)
 return saved
def lc(low):
 eng=bool(re.search(r"\b(hello|hi|hey|thanks|thank you|how are you|who are you|good morning|good night|bye)\b",low))and not re.search(r"\b(bhai|kaise|kya|shukriya|namaste)\b",low)
 name=""
 for x in D():
  if x.lower().startswith("user ka naam:"):name=x.split(":",1)[1].strip()
 who=f" {name}"if name else" bhai"
 hr=int(time.strftime("%H"))
 if re.search(r"\b(shukriya|thanks|thank you|dhanyavad)\b",low):return"Anytime! Aur kuch karna hai to bas bol do. 😊"if eng else f"Are{who}, isme shukriya kaisa! Aur kuch ho to bas bol do. 😊"
 if re.search(r"tum kaun|kaun ho|who are you|tera naam|tumhara naam",low):return"I am Gabbar, your AI dost on this laptop. I can open apps, play songs, read the screen and do multi-step work for you."if eng else f"Main Gabbar hoon{who} - tumhara apna AI dost is laptop par. App kholna, gaana chalana, screen padhna, bade kaam steps me karna - bas bol do, ho jayega. 🧠"
 if re.search(r"kaise ho|kaisa hai|kya haal|how are you",low):return"All good and ready. Tell me what to do on the laptop."if eng else f"Ekdam badhiya{who}! Laptop ready hai, main ready hoon. Bolo kya karna hai?"
 if re.search(r"kya kar rahe|kya kar raha|what are you doing",low):
  win=o.get("window")or""
  return f"Bas tumhara intezaar kar raha tha{who}."+(f" Screen par abhi '{win}' khula hai."if win else"")+" Kuch karna hai to bolo."
 if re.search(r"good morning|suprabhat",low):return f"Good morning{who}! ☀️ Din ki shuruaat karein - kuch kholun, chalun?"
 if re.search(r"good night|shubh ratri|so jao|bye|alvida",low):return f"Good night{who}! 🌙 Main yahin hoon, jab bolo hazir."
 if re.search(r"^(hi|hello|hey|namaste|salam|hii+|yo)\b",low):
  greet="Good morning"if hr<12 else("Good afternoon"if hr<17 else"Good evening")
  return f"{greet}! Ready when you are - what should I do on the laptop?"if eng else f"Bol{who}! 👋 Main hazir hoon, laptop par kya karna hai?"
 return None
def bx(text,feedback="",rnd=1):
 if not str(cq.get("gemini_api_key","")).strip():
  return None
 skills="; ".join(f"{c['app']}: {', '.join(c['tasks'][:8])}"for c in S());memories=D()
 verify=(f"\nVERIFY ROUND {rnd}: Pichle actions ka result aur abhi ki screen neeche hai. Asli goal: {text}\nResult:\n{feedback}\nAgar goal sach me poora ho gaya hai to done=true, actions=[] aur chhota final jawab do. Agar adhura hai ya galti hui hai to done=false aur sirf sudhaar wale actions do (safal step dobara nahi).\n"if feedback else"")
 prompt=(cf+"\n"+bp+"\n"+"User ki baat ko JSON me badlo, sirf JSON, koi markdown nahi. Format: "
 '{"reply":"dost wala jawab","actions":[{"action":"...","value":"..."}],"done":true,"remember":[],"suggestion":""}\n'
 "Max 8 actions, sabse kam steps. Sirf baat/sawaal ho to actions=[] aur dost jaise jawab.\n"
 "Allowed actions: "+", ".join(sorted(ab))+"\n"
 "Action notes: open_app=app naam, click_named=screen par dikhne wala button naam, screen_read, type_text, press_key=ctrl+t/enter/alt+f4, volume=up/down/mute/0-100, media=play/next/prev, open_settings_page=wifi/bluetooth/display/sound/update, wait=seconds, youtube_play=gaana/video chalana (chalane ke liye hamesha yahi), youtube_search=sirf results, google_search, open_url=poora URL, click_at_pct='x,y' percent.\n"
 f"App skills: {skills}\nUser profile / yaadein: {'; '.join(memories)if memories else'(abhi kuch nahi)'}\nContext:\n{cx()}\nScreen:\n{P()}\nPichli baatcheet:\n{av()or'(nayi baat)'}\n{verify}User: {text}")
 try:
  out=bb(prompt);out=re.sub(r"^```(?:json)?|```$","",out.strip(),flags=re.M).strip();plan=json.loads(out);actions=[]
  for a in(plan.get("actions")or[])[:8]:
   name=str(a.get("action","")).strip().lower()
   if name in ab:
    val=str(a.get("value",""));cm={}
    if name in("click_at_pct","click_at"):
     m=re.match(r"\s*(\d+(?:\.\d+)?)\s*[, ]\s*(\d+(?:\.\d+)?)",val)
     if m:cm={"x_pct":float(m.group(1)),"y_pct":float(m.group(2))}
    actions.append((name,val,cm))
  meta={"done":bool(plan.get("done",True)),"remember":[str(x)[:160]for x in(plan.get("remember")or[])][:4],"suggestion":str(plan.get("suggestion")or"")[:200]}
  for fact in meta["remember"]:
   if fact and not re.search(r"password|api.?key|pin|otp",fact,re.I)and fact.lower()not in[x.lower()for x in D()]:bf(fact)
  return str(plan.get("reply","")),actions,meta
 except E as e:
  return f"{e} Basic commands still work.",[],{"done":True,"remember":[],"suggestion":"","error":True}
 except Ex:
  return"AI could not answer right now. Basic commands still work.",[],{"done":True,"remember":[],"suggestion":"","error":True}
def C(actions,confirmed=False):
 important=[a for a,_,_ in actions if a in au]
 if important and not confirmed:
  pid=secrets.token_hex(6)
  with at:
   ci[pid]=actions
  names={"shutdown":"laptop band","restart":"laptop restart","sleep":"laptop sleep","hibernate":"hibernate","close_app":"app band (unsaved kaam ja sakta hai)","delete_path":"file delete","install_app":"naya software install","install_tailscale":"Tailscale install (kahin se bhi chalane ke liye)","run_command":"system command","empty_recycle_bin":"Recycle Bin khaali"};what=", ".join(names.get(a,a)for a in important);return{"ok":False,"needs_confirmation":True,"pending_id":pid,"reply":f"Ye important kaam hai: {what}. Pakka karun?"}
 replies,steps,all_ok=[],[],True
 for cn,ck,cm in actions:
  ok,msg=u(cn,ck,cm);all_ok=all_ok and ok;replies.append(msg);steps.append({"action":cn,"value":str(ck)[:80],"ok":ok,"msg":msg[:200]});B("action",f"{cn} {ck}".strip()+(" ✅"if ok else" ❌"))
 return{"ok":all_ok,"reply":"\n".join(replies)or"Ho gaya.","steps":steps}
ch=re.compile(r"^(hi|hello|hey|namaste|salam|kaise ho|kaisa hai|kya haal|kya kar rahe|"r"tum kaun|kaun ho|shukriya|thanks|thank you|good morning|good night|"r"kya soch|batao to|samjhao|kyun|kaise hota|kya hota)\b",re.I)
def H(text):
 spoken=" "+re.sub(r"[^a-z0-9 ]"," ",text.lower()).strip()+" ";spoken=re.sub(r"\s+"," ",spoken)
 for phrase,command in sorted(Q().items(),key=lambda kv:-len(kv[0])):
  if f" {phrase} "in spoken or spoken.strip()==phrase:
   rest=spoken.replace(phrase," ",1).strip();return H(rest)if len(rest)>2 else H(command)
 wake=str(cq.get("wake_word","gabbar")).lower()
 if spoken.strip().startswith(wake+" "):
  text=spoken.strip()[len(wake):].strip()
 raw=text.strip();low=raw.lower().strip(" .!?");ak("user",raw);B("command",raw)
 with ar:
  bw.append({"time":time.strftime("%I:%M %p"),"text":raw[:200]});del bw[:-50]
 def done(co):
  ak("gabbar",co.get("reply",""));return co
 m=re.match(r"(?:yaad rakho|yaad rakhna|remember|note kar lo)\s*[:\-]?\s*(.+)",raw,re.I)
 if m:
  ok,msg=bf(m.group(1));return done({"ok":ok,"reply":msg,"steps":[{"action":"memory_add","ok":ok,"msg":msg}]})
 if re.search(r"(kya yaad hai|meri yaadein|memory batao|kya kya yaad)",low):
  ok,msg=bl();return done({"ok":ok,"reply":msg})
 m=re.match(r"(?:bhool jao|bhool ja|forget)\s*[:\-]?\s*(.*)",raw,re.I)
 if m:
  ok,msg=X(m.group(1)or"sab");return done({"ok":ok,"reply":msg})
 def run_ai_plan():
  all_steps=[];replies=[];feedback="";suggestion=""
  for rnd in range(1,4):
   plan=bx(raw,feedback,rnd)
   if plan is None:
    return None
   reply,ai_actions,meta=plan
   if meta.get("suggestion"):suggestion=meta["suggestion"]
   if not ai_actions:
    if meta.get("error")and all_steps:
     break
    if meta.get("error")and rnd==1:
     return None
    final=reply or"Ho gaya bhai."
    if replies and rnd>1:
     final="\n".join(replies)+"\n👁️ Verify karke pakka kar liya: "+final
    if suggestion:
     final+="\n💡 "+suggestion
    return done({"ok":True,"reply":final,"ai":True,"steps":all_steps,"rounds":rnd})
   co=C(ai_actions)
   for st in co.get("steps",[]):
    st["round"]=rnd
   all_steps.extend(co.get("steps",[]))
   if co.get("needs_confirmation"):
    if reply:
     co["reply"]=reply+"\n"+co["reply"]
    co["steps"]=all_steps;co["ai"]=True;return done(co)
   if reply and rnd==1:
    replies.append(reply)
   replies.append(co["reply"])
   if rnd==3:
    break
   try:
    time.sleep(0.6);screen=P(j(with_ocr=False))if g and cq.get("screen_reader",True)else P()
   except Ex:
    screen=P()
   feedback="\n".join(f"- {st['action']} {st.get('value','')}: {'OK'if st['ok']else'FAIL'} {st.get('msg','')}"for st in co.get("steps",[]))+"\nAbhi ki screen:\n"+screen
  final="\n".join(replies)or"Ho gaya bhai."
  if suggestion:
   final+="\n💡 "+suggestion
  return done({"ok":all(st["ok"]for st in all_steps),"reply":final,"ai":True,"steps":all_steps,"rounds":3})
 has_ai=bool(str(cq.get("gemini_api_key","")).strip())
 saved=lm(raw)
 if saved and not ah(raw):
  return done({"ok":True,"reply":"Note kar liya bhai 🧠 "+"; ".join(saved)+". Aage se yaad rakhunga."})
 if ch.search(low):
  if has_ai:
   ai_result=run_ai_plan()
   if ai_result is not None:
    return ai_result
  reply=lc(low)
  if reply:
   return done({"ok":True,"reply":reply})
 def is_complex(s):
  if ch.search(s):
   return True
  if re.search(r"\b(and|aur|phir|then)\b",s)and len(s.split())>=4:
   return True
  if re.search(r"\b(search|play|pla|chalao|lagao|sunao|dhundo|bhejo|message)\b",s) \
                and len(s.split())>=3:
   return True
  if re.search(r"\b(kya|kaise|kyun|kab|kaun|kahan|kitna|batao|samjhao)\b",s):
   return True
  if re.search(r"\b(wahi|use|isko|usko|ye wala|wo wala)\b",s)and len(s.split())>=3:
   return True
  return len(s.split())>7
 if has_ai and is_complex(low):
  ai_result=run_ai_plan()
  if ai_result is not None:
   return ai_result
 actions=ah(raw)
 if actions:
  return done(C(actions))
 ai_result=run_ai_plan()
 if ai_result is not None:
  return ai_result
 reply=lc(low)
 if reply:
  return done({"ok":True,"reply":reply})
 return done({"ok":False,"reply":("Ye wala local engine se samajh nahi aaya bhai. Aise bolo:\n""• Chrome kholo / YouTube par lofi search karo\n""• Volume badhao / volume 50 / mute karo\n""• Screenshot lo / laptop lock karo / battery batao\n""• Downloads kholo / file dhundo report\n""• Yaad rakho mera naam ... / kya yaad hai\n""🧠 Poora AI brain chahiye to Settings me apni free Gemini API key lagao - ""phir main khuli baat bhi samjhunga, bade kaam ko steps me tod kar khud karunga, ""aur screen dekh kar verify bhi karunga. Key sirf is laptop par rehti hai.")})
LOGO_SVG=r"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="110" fill="#0a0a0c"/><path d="M130 190 L105 70 L225 140 Z" fill="#16161c"/><path d="M382 190 L407 70 L287 140 Z" fill="#16161c"/><circle cx="256" cy="275" r="150" fill="#16161c"/><circle cx="200" cy="255" r="17" fill="#f5c518"/><circle cx="312" cy="255" r="17" fill="#f5c518"/><path d="M330 320 a95 95 0 1 1 -18 -62" fill="none" stroke="#ffffff" stroke-width="34" stroke-linecap="round"/><path d="M256 320 h82" stroke="#ffffff" stroke-width="34" stroke-linecap="round"/></svg>"""
UI_HTML=r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Gabbar</title><link rel="icon" href="/icon.svg"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#07070b"><style>*{box-sizing:border-box}:root{--bg:#07070b;--card:#101018;--card2:#15151f;--line:#23232f;--txt:#f4f4f8;--mut:#9b9bb0;--gold:#f5c518;--green:#2ecc71;--red:#e74c3c;--blue:#4da3ff}body{margin:0;font-family:system-ui,sans-serif;background:var(--bg);color:var(--txt);min-height:100vh}#app{display:flex;min-height:100vh}aside{width:218px;flex:0 0 218px;border-right:1px solid var(--line);background:#0a0a10;padding:20px 14px;display:flex;flex-direction:column;gap:6px;position:sticky;top:0;height:100vh}.O{display:flex;align-items:center;gap:12px;padding:2px 8px 18px}.o{position:relative;width:48px;height:48px;flex:0 0 48px}.o img{width:48px;height:48px;border-radius:50%;border:2px solid var(--gold)}.o:before{content:"";position:absolute;inset:-6px;border-radius:50%;border:1px solid rgba(245,197,24,.55);animation:pulse 2.6s infinite}@keyframes pulse{0%{transform:scale(.86);opacity:.9}100%{transform:scale(1.22);opacity:0}}.O b{font-size:17px}.O b span{color:var(--gold)}.O small{color:var(--mut);display:block;font-size:12px}.n{display:flex;align-items:center;gap:11px;width:100%;text-align:left;background:none;border:1px solid transparent;color:var(--mut);border-radius:12px;padding:12px;font-size:15px;cursor:pointer}.n:hover{color:#fff;background:#171722}.n.A{background:#1d1a08;color:var(--gold);border-color:rgba(245,197,24,.35);font-weight:700}.F{margin-top:auto;display:flex;flex-direction:column;gap:8px}#Bk{display:flex;align-items:center;gap:8px;color:var(--mut);font-size:13px;padding:0 8px}.d{width:10px;height:10px;border-radius:50%;background:var(--green)}main{flex:1;min-width:0;padding:20px;margin:0 auto;width:100%}#Bi{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 16px;font-size:14px;color:var(--mut);margin-bottom:16px}#Bi b{color:var(--txt)}.on{color:var(--green)}.off{color:var(--red)}.y{color:var(--gold)}section.p{display:none}section.p.A{display:block}.g{display:grid;grid-template-columns:1fr;gap:14px}@media(min-width:980px){.g{grid-template-columns:1.5fr .8fr}}.c{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:18px;margin-bottom:14px}.c h2{font-size:15px;margin:0 0 14px;color:var(--gold)}#Bl{display:flex;flex-direction:column;gap:9px;height:52vh;overflow:auto;margin-bottom:12px;padding-right:2px}.M{padding:11px 14px;border-radius:16px;max-width:90%;white-space:pre-wrap;line-height:1.5;font-size:15px}.me{align-self:flex-end;background:var(--gold);color:#000;border-bottom-right-radius:5px}.b{align-self:flex-start;background:#1e1e2b;border:1px solid var(--line);border-bottom-left-radius:5px}.t{margin-top:9px;border-top:1px dashed #3a3a4d;padding-top:8px;font-size:13px;color:var(--mut)}.t div{margin:3px 0}.t .ok{color:var(--green)}.t .bad{color:var(--red)}#bar{display:flex;gap:8px}input,textarea,select{background:#0c0c13;border:1px solid #343446;color:#fff;border-radius:12px;padding:12px;font-size:15px;width:100%}#cmd{flex:1;border-radius:14px;padding:14px;font-size:16px;min-width:0}input:focus,textarea:focus{outline:2px solid rgba(245,197,24,.5)}button{background:#1e1e2b;color:#fff;border:1px solid #343446;border-radius:12px;padding:11px 14px;font-size:14px;cursor:pointer}button:hover{border-color:var(--gold)}button:active{background:var(--gold);color:#000}button.G{background:var(--gold);color:#000;font-weight:800;border-color:var(--gold)}button.D{border-color:#5a2b2b}.r{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.H{display:flex;flex-wrap:wrap;gap:7px}.h{background:#0c0c13;border:1px solid var(--line);border-radius:999px;padding:8px 12px;font-size:13px;cursor:pointer;color:var(--txt)}.h:hover{border-color:var(--gold);color:var(--gold)}#Bf{width:100%;border-radius:12px;background:#000;min-height:200px;cursor:pointer;border:1px solid var(--line)}#pad{height:150px;background:#0c0c13;border:1px dashed #3a3a4d;border-radius:14px;display:flex;align-items:center;justify-content:center;color:var(--mut);touch-action:none;user-select:none;margin-top:12px}.a{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:10px;margin-top:12px}.B{padding:18px 10px;text-align:center;font-size:14px;word-break:break-word}.B span{display:block;font-size:24px;margin-bottom:7px}.f{display:flex;flex-direction:column;gap:7px;max-height:320px;overflow:auto;font-size:14px}.f div{background:#0c0c13;border:1px solid var(--line);border-radius:10px;padding:9px 11px}.f time{color:var(--mut);font-size:12px;margin-right:7px}.kv{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid var(--line);font-size:14px}.kv span{color:var(--mut)}.kv b{text-align:right;word-break:break-word}label.L{display:block;color:var(--mut);font-size:13px;margin:14px 0 6px}.m{display:flex;justify-content:space-between;gap:8px;align-items:center}.m button{padding:5px 9px;font-size:12px}.R{display:flex;justify-content:space-between;align-items:center;gap:10px;background:#0c0c13;border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:9px}.R small{color:var(--mut);display:block;margin-top:3px}a{color:var(--blue)}#Ad{position:fixed;inset:0;z-index:99;display:none;flex-direction:column;align-items:center;justify-content:center;gap:14px;background:#050508;cursor:pointer;text-align:center;padding:24px}#Ad.show{display:flex}.S{position:relative;width:170px;height:170px}.S img{width:170px;height:170px;border-radius:50%;border:3px solid var(--gold);display:block}.S:before,.S:after{content:"";position:absolute;inset:-16px;border-radius:50%;border:1px solid rgba(245,197,24,.6);animation:pulse 3.2s infinite}.S:after{inset:-34px;animation-delay:1.6s;border-color:rgba(245,197,24,.3)}#Ag{font-size:76px;font-weight:800;letter-spacing:2px;line-height:1}#Aw{color:var(--mut);font-size:19px}#Ae{color:var(--gold);font-size:15px}#Ac{color:var(--green);font-size:15px;display:none}#An{color:#55556a;font-size:13px;margin-top:10px}@media(max-width:820px){#app{flex-direction:column}aside{width:100%;flex:none;height:auto;position:sticky;top:0;z-index:9;flex-direction:row;flex-wrap:wrap;align-items:center;padding:10px}.O{padding:0 6px}.O small{display:none}.n{width:auto;padding:9px 11px;font-size:14px}.F{margin:0 0 0 auto;flex-direction:row;align-items:center}main{padding:14px}#Ag{font-size:54px}.S,.S img{width:130px;height:130px}}</style></head><body><div id="app"><aside><div class="O"><div class="o"><img src="/icon.svg" alt="G"></div><div><b>Gabbar <span>AI</span></b><small>Agent v3.4.1</small></div></div><button class="n A" data-page="agent">🧠 Agent</button><button class="n" data-page="control">🖥️ Control</button><button class="n" data-page="apps">📱 Apps</button><button class="n" data-page="routines">⚡ Routines</button><button class="n" data-page="setup">🔧 Setup</button><button class="n" data-page="settings">⚙️ Settings</button><div class="F"><div id="Bk"><span class="d" id="dot"></span><span id="A6">Connecting…</span></div><button onclick="bd(event)">🌙 Jarvis Mode</button></div></aside><main><div id="Bi"><span>💻 <b id="Ah">-</b></span><span>🔋 <b id="Ao">-</b></span><span>🧠 AI <b id="Bm">-</b></span><span>👁️ Reader <b id="A3">-</b></span><span>🌍 Remote <b id="A1">-</b></span><span>💾 <b id="Bg">-</b></span><span style="margin-left:auto" id="Bd"></span></div><section class="p A" id="page-agent"><div class="c" id="At" style="display:none"><h2>🔐 Pair Device</h2><input id="A8" placeholder="Pairing code"><div class="r"><button class="G" onclick="ai()">Connect</button></div></div><div class="g"><div class="c"><h2>🧠 Ask Gabbar</h2><div id="Bl"></div><div id="bar"><button onclick="mic()" id="Ba" title="Voice">🎤</button><input id="cmd" placeholder="Ask Gabbar…"><button class="G" onclick="send()">Send</button></div><div class="r"><button onclick="ah()" id="Av">🎤 Listen</button><button onclick="cmdText('screen padho')">👁️ Read Screen</button><button onclick="cmdText('kya yaad hai')">🧠 Memory</button></div></div><div><div class="c"><h2>⚡ Quick Actions</h2><div class="H"><button class="h" onclick="cmdText('chrome kholo')">Chrome</button><button class="h" onclick="cmdText('youtube kholo')">YouTube</button><button class="h" onclick="cmdText('whatsapp web kholo')">WhatsApp</button><button class="h" onclick="cmdText('downloads kholo')">Downloads</button><button class="h" onclick="cmdText('file explorer kholo')">Files</button><button class="h" onclick="cmdText('notepad kholo')">Notepad</button><button class="h" onclick="act('screenshot')">Screenshot</button><button class="h" onclick="act('lock')">🔒 Lock</button></div><div class="r"><button onclick="media('prev')">⏮</button><button onclick="media('play')">⏯ Play/Pause</button><button onclick="media('next')">⏭</button><button onclick="act('volume','down')">Volume −</button><button onclick="act('volume','up')">Volume +</button><button onclick="act('volume','mute')">Mute</button></div></div><div class="c"><h2>📊 System</h2><div id="As"></div></div><div class="c"><h2>🕘 Recent Commands</h2><div class="f" id="Am"></div></div></div></div></section><section class="p" id="page-control"><div class="c"><h2>🖥️ Live Screen</h2><img id="Bf" alt="Screen"><div class="r"><button onclick="ae()">Refresh</button><button onclick="af()" id="A7">▶ Live</button><button onclick="act('screenshot')">Screenshot</button><button onclick="act('lock')">🔒 Lock</button><button onclick="act('wake')">Wake</button></div><div id="pad">Touchpad</div><div class="r"><button onclick="act('click','left')">Left Click</button><button onclick="act('click','double')">Double Click</button><button onclick="act('click','right')">Right Click</button><button onclick="ac(-480)">Scroll Up</button><button onclick="ac(480)">Scroll Down</button></div><input id="Bc" placeholder="Type…" style="margin-top:12px"><div class="r"><button class="G" onclick="ad()">Type</button><button onclick="act('press_key','enter')">Enter</button><button onclick="act('press_key','backspace')">⌫</button><button onclick="act('press_key','esc')">Esc</button><button onclick="act('press_key','tab')">Tab</button><button onclick="act('press_key','ctrl+c')">Copy</button><button onclick="act('press_key','ctrl+v')">Paste</button></div></div><div class="c"><h2>⏻ Power</h2><div class="r" style="margin-top:0"><button onclick="cmdText('sleep karo')">Sleep</button><button class="D" onclick="cmdText('restart karo')">Restart</button><button class="D" onclick="cmdText('laptop band karo')">Shut Down</button></div></div></section><section class="p" id="page-apps"><div class="c"><h2>📱 Apps</h2><input id="Aq" placeholder="Search…" oninput="an()"><div class="a" id="A0"></div></div></section><section class="p" id="page-routines"><div class="g"><div class="c"><h2>⚡ Routines</h2><div id="Ab"></div><label class="L">New routine name</label><input id="Af" placeholder="Routine name"><label class="L">Commands (one per line)</label><textarea id="Aa" rows="4" placeholder="open chrome&#10;volume 40"></textarea><div class="r"><button class="G" onclick="aq()">Save Routine</button></div></div><div><div class="c"><h2>📋 Clipboard Sync</h2><textarea id="A5" rows="4" placeholder="Clipboard…"></textarea><div class="r"><button class="G" onclick="au()">Send to Laptop</button><button onclick="av()">Get from Laptop</button></div></div><div class="c"><h2>🧠 Memory</h2><div class="f" id="Al"></div><input id="Bj" placeholder="Remember…" style="margin-top:10px"><div class="r"><button class="G" onclick="a1()">Remember</button></div></div></div></div></section><section class="p" id="page-setup"><div class="g"><div class="c"><h2>🧠 AI Brain</h2><div id="Be"></div><label class="L">Gemini API key</label><input type="password" id="Bh" placeholder="Paste API key"><div class="r"><button class="G" onclick="a5()">Save Key</button><button onclick="a6()">Remove Key</button><a href="https://aistudio.google.com" target="_blank" rel="noopener"><button type="button">Get Free Key</button></a></div><label class="L">AI model</label><div class="r" style="margin-top:0"><select id="Ax" style="flex:1;width:auto"></select><button onclick="a7()">Load Models</button><button class="G" onclick="a8()">Use Model</button></div></div><div class="c"><h2>🌍 Remote Access</h2><div id="Au"></div><div class="r"><button class="G" onclick="act('install_tailscale')">Install Tailscale</button><button onclick="aj()">Refresh</button></div><label class="L">Phone pairing</label><div id="A9"></div></div></div></section><section class="p" id="page-settings"><div class="g"><div class="c"><h2>⚙️ Settings</h2><label class="L">🌙 Jarvis sleep screen</label><div class="r" style="margin-top:0"><select id="Ay" onchange="ba(this.value)" style="flex:1;width:auto"><option value="1">After 1 minute idle</option><option value="2">After 2 minutes idle</option><option value="5">After 5 minutes idle</option><option value="10">After 10 minutes idle</option><option value="0">Off</option></select><button onclick="bd(event)">Show Now</button></div><label class="L">Screen reader</label><div class="r" style="margin-top:0"><button id="Ar" onclick="a3()">Toggle Reader</button><span id="Ak" style="color:var(--mut);font-size:13px;align-self:center"></span></div><label class="L">Voice</label><div class="r" style="margin-top:0"><button onclick="ah()" id="Aj">🎤 Listen</button></div><label class="L">Wake word</label><div class="r" style="margin-top:0"><input id="Bb" placeholder="gabbar" style="flex:1;width:auto"><button class="G" onclick="a9()">Save</button></div></div><div><div class="c"><h2>🗣️ Code Words</h2><div class="H" id="A4"></div><input id="A2" placeholder="Code word" style="margin-top:12px"><input id="Ap" placeholder="Action" style="margin-top:8px"><div class="r"><button class="G" onclick="a4()">Add Code Word</button></div></div><div class="c"><h2>🎯 App Skills</h2><div id="Ai"></div></div><div class="c"><h2>📜 Activity</h2><div class="f" id="Az"></div></div></div></div></section></main></div><div id="Ad"><div class="S"><img src="/icon.svg" alt="G"></div><div id="Ag">--:--</div><div id="Aw"></div><div id="Ae">Gabbar AI Agent</div><div id="Ac">🎤 Gabbar is listening…</div><div id="An">Tap to wake</div></div><script>let bt=localStorage.getItem('gabbarToken')||'';let bs=false,bq=null,bk=null,bl=true,bm=false,bn=null;let bo=null,bp=[];const bu=document.getElementById('Bl');const $=id=>document.getElementById(id);function esc(t){const d=document.createElement('div');d.textContent=String(t==null?'':t);return d.innerHTML;}document.querySelectorAll('.n').forEach(b=>b.onclick=()=>{document.querySelectorAll('.n').forEach(x=>x.classList.remove('A'));document.querySelectorAll('.p').forEach(x=>x.classList.remove('A'));b.classList.add('A');$('page-'+b.dataset.page).classList.add('A');if(b.dataset.page==='apps')al();if(b.dataset.page==='routines'){ap();a0();}if(b.dataset.page==='control')ae();});function aa(text,who){const d=document.createElement('div');d.className='M '+who;d.textContent=text;bu.appendChild(d);bu.scrollTop=bu.scrollHeight;return d;}async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Gabbar-Token':bt},body:body?JSON.stringify(body):undefined});if(r.status===401){$('At').style.display='block';throw new Error('Pairing code needed');}return r.json();}function ab(res){if(res.needs_confirmation){bk=res.pending_id;const d=aa(res.reply,'gabbar');const b=document.createElement('button');b.textContent='Yes, do it';b.className='G';b.style.marginTop='8px';b.onclick=async()=>{b.remove();c.remove();ab(await api('/api/confirm',{pending_id:bk}));};const c=document.createElement('button');c.textContent='Cancel';c.style.margin='8px 0 0 8px';c.onclick=()=>{b.remove();c.remove();aa('Cancelled.','gabbar');};d.appendChild(document.createElement('br'));d.appendChild(b);d.appendChild(c);return;}const d=aa(res.reply||'Done.','gabbar');if(res.steps&&res.steps.length>1){const sd=document.createElement('div');sd.className='t';sd.innerHTML='<b>Steps:</b>'+res.steps.map((st,i)=>'<div><span class="'+(st.ok?'ok':'bad')+'">'+(st.ok?'✓':'✗')+'</span> '+(i+1)+'. '+(st.round?'R'+st.round+' ':'')+esc(st.action)+(st.value?' — '+esc(st.value):'')+'</div>').join('');d.appendChild(sd);bu.scrollTop=bu.scrollHeight;}az();aw();}async function cmdText(t){const low=t.toLowerCase();if(low.includes('jarvis mode')||low.includes('sleep screen')||low.includes('sleep mode dikhao')){aa(t,'me');aa('Jarvis mode on 🌙','gabbar');bd();return;}aa(t,'me');try{ab(await api('/api/command',{text:t}));}catch(e){aa(e.message,'gabbar');}ae();a0();}async function send(){const i=$('cmd');const t=i.value.trim();if(!t)return;i.value='';cmdText(t);}$('cmd').addEventListener('keydown',e=>{if(e.key==='Enter')send();});async function act(action,value){try{ab(await api('/api/action',{action:action,value:value||''}));}catch(e){aa(e.message,'gabbar');}setTimeout(aj,1200);}async function media(v){try{ab(await api('/api/media',{value:v}));}catch(e){aa(e.message,'gabbar');}}async function ac(amount){try{await api('/api/action',{action:'scroll',extra:{amount:amount}});}catch(e){}}async function ad(){const i=$('Bc');if(!i.value)return;await act('type_text',i.value);i.value='';}function ae(){$('Bf').src='/api/screen?q=60&w=1100&t='+Date.now()+'&token='+encodeURIComponent(bt);}function af(){bs=!bs;$('A7').textContent=bs?'⏸ Live':'▶ Live';if(bs){ae();bq=setInterval(ae,2000);}else clearInterval(bq);}$('Bf').addEventListener('click',async e=>{const r=e.target.getBoundingClientRect();const x=(e.clientX-r.left)/r.width*100,y=(e.clientY-r.top)/r.height*100;try{await api('/api/action',{action:'click_at',extra:{x_pct:x,y_pct:y}});}catch(err){}setTimeout(ae,500);});let bv=null,bw=null,bx=false;const pad=$('pad');pad.addEventListener('pointerdown',e=>{bv=e.clientX;bw=e.clientY;bx=false;pad.setPointerCapture(e.pointerId);});pad.addEventListener('pointermove',async e=>{if(bv===null)return;const dx=(e.clientX-bv)*2.2,dy=(e.clientY-bw)*2.2;if(Math.abs(dx)+Math.abs(dy)>3)bx=true;bv=e.clientX;bw=e.clientY;try{await api('/api/action',{action:'mouse_move',extra:{dx:dx,dy:dy}});}catch(err){}});pad.addEventListener('pointerup',async()=>{if(!bx)await act('click','left');bv=null;});function mic(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){aa('Voice not supported here.','gabbar');return;}const r=new SR();r.lang='hi-IN';r.onresult=e=>{$('cmd').value=e.results[0][0].transcript;send();};r.start();$('Ba').textContent='🔴';r.onend=()=>$('Ba').textContent='🎤';}function ag(){$('Av').textContent=bm?'🔴 Listening…':'🎤 Listen';$('Aj').textContent=bm?'🔴 Listening…':'🎤 Listen';bb();}function ah(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){aa('Voice needs Chrome or Edge.','gabbar');return;}if(bm){bm=false;if(bn)bn.stop();ag();return;}bm=true;ag();aa('Listening…','gabbar');const start=()=>{if(!bm)return;bn=new SR();bn.lang='hi-IN';bn.continuous=true;bn.interimResults=false;bn.onresult=e=>{for(let i=e.resultIndex;i<e.results.length;i++){if(e.results[i].isFinal){const t=e.results[i][0].transcript.trim();if(t)cmdText(t);}}};bn.onend=()=>{if(bm)setTimeout(start,400);};bn.onerror=()=>{};try{bn.start();}catch(err){}};start();}function ai(){bt=$('A8').value.trim().toUpperCase();localStorage.setItem('gabbarToken',bt);$('At').style.display='none';aj();bj();}function kv(k,v){return'<div class="kv"><span>'+esc(k)+'</span><b>'+v+'</b></div>';}async function aj(){try{const s=await api('/api/status');bo=s;bb();$('dot').style.background='var(--green)';$('A6').textContent='Online';$('Ah').textContent=s.computer;$('Ao').textContent=s.battery||'AC power';$('Bm').innerHTML=s.ai_connected?'<span class="on">On</span>':'<span class="y">Local</span>';$('A3').innerHTML=s.screen_reader?'<span class="on">On</span>':'<span class="off">Off</span>';const rm=s.remote||{};$('A1').innerHTML=rm.running?'<span class="on">On</span>':(rm.installed?'<span class="y">Sign in</span>':'<span class="off">Off</span>');$('Bg').textContent=s.disk_free_gb+' GB free';$('Bd').textContent=s.time||'';$('Bb').value=s.wake_word||'gabbar';$('Be').innerHTML=kv('AI Brain',s.ai_connected?'<span class="on">On</span>':'<span class="y">Local engine</span>')
+kv('Model',esc(s.ai_model||'-'))+kv('Memory',(s.memory_count||0)+' items');$('Au').innerHTML=kv('Tailscale',rm.running?'<span class="on">Connected</span>':(rm.installed?'Installed — sign in pending':'Not installed'))
+(rm.url?kv('Remote address',esc(rm.url)):'');$('A9').innerHTML=kv('Wi-Fi address',esc((s.phone_urls||[]).join('  ·  ')||'Not found'))
+(s.pairing_token?kv('Pairing code',esc(s.pairing_token)):'');ae();ak();}catch(e){$('dot').style.background='var(--red)';$('A6').textContent='Offline';}}async function ak(){try{const d=await api('/api/system');$('As').innerHTML=
kv('CPU',d.cpu_percent==null?'-':Math.round(d.cpu_percent)+'%')
+kv('RAM',(d.ram_used_gb==null?'-':d.ram_used_gb+' / '+d.ram_total_gb+' GB'))
+kv('Disk',d.disk_free_gb+' GB free')
+kv('Battery',esc(d.battery||'AC power'))
+kv('Uptime',Math.floor((d.uptime_min||0)/60)+'h '+((d.uptime_min||0)%60)+'m');}catch(e){}}async function al(){try{const d=await api('/api/apps');bp=(d.apps||[]).map(a=>typeof a==='string'?a:(a.name||a.label||'')).filter(Boolean);an();}catch(e){$('A0').innerHTML='<div>Apps could not load.</div>';}}function an(){const q=($('Aq').value||'').toLowerCase();const list=bp.filter(a=>a.toLowerCase().includes(q)).slice(0,120);$('A0').innerHTML=list.length
?list.map(a=>'<button class="B" onclick="ao(this)" data-app="'+esc(a)+'"><span>📱</span>'+esc(a)+'</button>').join('')
:'<div>No apps found.</div>';}async function ao(btn){try{ab(await api('/api/apps',{app:btn.dataset.app}));}catch(e){aa(e.message,'gabbar');}}async function ap(){try{const d=await api('/api/routines');const r=d.routines||{};const names=Object.keys(r);$('Ab').innerHTML=names.length?names.map(n=>
'<div class="R"><div><b>'+esc(n)+'</b><small>'+esc((r[n]||[]).join(' → '))+'</small></div>'
+'<div class="r" style="margin:0"><button class="G" onclick="ar(this)" data-n="'+esc(n)+'">Run</button>'
+'<button onclick="as(this)" data-n="'+esc(n)+'">Delete</button></div></div>').join('')
:'<div class="R">No routines yet.</div>';}catch(e){}}async function aq(){const n=$('Af').value.trim();const cmds=$('Aa').value.split('\n').map(x=>x.trim()).filter(Boolean);if(!n||!cmds.length){aa('Add a routine name and at least one command.','gabbar');return;}try{ab(await api('/api/routines',{action:'save',name:n,commands:cmds}));$('Af').value='';$('Aa').value='';ap();}catch(e){aa(e.message,'gabbar');}}async function ar(btn){try{ab(await api('/api/routines',{action:'run',name:btn.dataset.n}));}catch(e){aa(e.message,'gabbar');}}async function as(btn){try{await api('/api/routines',{action:'delete',name:btn.dataset.n});ap();}catch(e){}}async function au(){try{ab(await api('/api/clipboard',{text:$('A5').value}));}catch(e){aa(e.message,'gabbar');}}async function av(){try{const d=await api('/api/clipboard');$('A5').value=d.text||'';}catch(e){aa(e.message,'gabbar');}}async function aw(){try{const d=await api('/api/history');$('Am').innerHTML=(d.history&&d.history.length)
?d.history.slice(0,12).map(h=>'<div>'+esc(typeof h==='string'?h:(h.text||h.command||''))+'</div>').join('')
:'<div>No commands yet.</div>';}catch(e){}}async function ax(){try{const st=await api('/api/screen-state');bl=st.enabled;$('Ar').textContent=bl?'Turn Reader Off':'Turn Reader On';$('Ak').textContent=(st.window||'')+' · '+(st.elements?st.elements.length:0)+' elements';const cw=st.code_words||{};$('A4').innerHTML=Object.keys(cw).map(k=>'<span class="h" title="'+esc(cw[k])+'">'+esc(k)+'</span>').join('');}catch(e){}}async function ay(){try{const d=await api('/api/skills');$('Ai').innerHTML=d.skills.map(x=>'<div class="kv"><span>'+esc(x.app)+'</span><b style="font-weight:400">'+esc(x.tasks.join(', '))+'</b></div>').join('');}catch(e){}}async function az(){try{const d=await api('/api/activity');$('Az').innerHTML=(d.activity&&d.activity.length)
?d.activity.map(a=>'<div><time>'+esc(a.time)+'</time>'+esc(a.text)+'</div>').join('')
:'<div>Nothing yet.</div>';}catch(e){}}async function a0(){try{const d=await api('/api/memory');$('Al').innerHTML=(d.memory&&d.memory.length)
?d.memory.map(m=>'<div class="m"><span>🧠 '+esc(m)+'</span><button onclick="a2(this)" data-m="'+esc(m)+'">Forget</button></div>').join('')
:'<div>Nothing saved yet.</div>';}catch(e){}}async function a1(){const i=$('Bj');if(!i.value.trim())return;try{ab(await api('/api/memory',{action:'add',text:i.value.trim()}));i.value='';a0();aj();}catch(e){aa(e.message,'gabbar');}}async function a2(btn){try{ab(await api('/api/memory',{action:'delete',text:btn.dataset.m}));a0();aj();}catch(e){}}async function a3(){try{ab(await api('/api/screen-reader',{enabled:!bl}));ax();aj();}catch(e){}}async function a4(){const ph=$('A2').value.trim(),cm=$('Ap').value.trim();if(!ph||!cm)return;try{ab(await api('/api/codewords',{phrase:ph,command:cm}));$('A2').value='';$('Ap').value='';ax();}catch(e){aa(e.message,'gabbar');}}async function a5(){const k=$('Bh').value.trim();if(!k){aa('Paste the API key first.','gabbar');return;}try{const r=await api('/api/settings',{gemini_api_key:k});$('Bh').value='';ab(r);aj();a7();}catch(e){aa(e.message,'gabbar');}}async function a6(){try{ab(await api('/api/settings',{gemini_api_key:''}));aj();}catch(e){aa(e.message,'gabbar');}}async function a7(){try{const d=await api('/api/models');const list=d.models||d.available||[];$('Ax').innerHTML=list.length
?list.map(m=>typeof m==='string'?'<option value="'+esc(m)+'">'+esc(m)+'</option>':'<option value="'+esc(m.id||m.name)+'">'+esc(m.name||m.id)+'</option>').join('')
:'<option>'+esc((bo&&bo.ai_model)||'gemini-2.0-flash')+'</option>';if(bo&&bo.ai_model)$('Ax').value=bo.ai_model;}catch(e){}}async function a8(){try{ab(await api('/api/settings',{gemini_model:$('Ax').value}));aj();}catch(e){aa(e.message,'gabbar');}}async function a9(){try{ab(await api('/api/settings',{wake_word:$('Bb').value.trim()}));aj();}catch(e){aa(e.message,'gabbar');}}let sleepMins=parseInt(localStorage.getItem('gabbarSleepMins')||'2',10);let idleTimer=null,sleeping=false,sleepShownAt=0,wakeLock=null;function ba(v){sleepMins=parseInt(v,10)||0;localStorage.setItem('gabbarSleepMins',String(sleepMins));bf();}function bb(){const s=bo;$('Ae').textContent=s
?('🔋 '+(s.battery||'AC power')+'  ·  🧠 AI '+(s.ai_connected?'On':'Local')+'  ·  👁️ Reader '+(s.screen_reader?'On':'Off'))
:'Gabbar AI Agent';$('Ac').style.display=bm?'block':'none';}function bc(){const n=new Date();$('Ag').textContent=n.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});$('Aw').textContent=n.toLocaleDateString([],{weekday:'long',day:'numeric',month:'long',year:'numeric'});}function bd(e){if(e)e.stopPropagation();sleeping=true;sleepShownAt=Date.now();bc();bb();$('Ad').classList.add('show');bi();}function be(){if(!sleeping)return;sleeping=false;$('Ad').classList.remove('show');bf();}function bf(){clearTimeout(idleTimer);if(sleepMins>0&&!sleeping)idleTimer=setTimeout(bd,sleepMins*60000);}function bh(){if(sleeping){if(Date.now()-sleepShownAt>600)be();return;}bf();}['mousemove','mousedown','keydown','touchstart','wheel'].forEach(ev=>
document.addEventListener(ev,bh,{passive:true}));async function bi(){try{if('wakeLock'in navigator&&!wakeLock){wakeLock=await navigator.wakeLock.request('screen');wakeLock.addEventListener('release',()=>{wakeLock=null;});}}catch(err){}}document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')bi();});$('Ay').value=String([0,1,2,5,10].includes(sleepMins)?sleepMins:2);setInterval(bc,10000);bc();bf();bi();function bj(){ax();ay();az();a0();aw();a7();}setInterval(ax,8000);setInterval(az,10000);setInterval(aj,30000);aa('Hi, I am Gabbar 🧠 Ask me anything.','gabbar');aj();bj();</script></body></html>"""
MANIFEST=json.dumps({"name":bi,"short_name":"Gabbar","start_url":"/","display":"standalone","background_color":"#0a0a0c","theme_color":"#0a0a0c","icons":[{"src":"/icon.svg","sizes":"512x512","type":"image/svg+xml"}],})
K={"at":0,"data":None}
T={"at":0,"data":None}
def bu():
 if K["data"]is not None and time.time()-K["at"]<10:
  return dict(K["data"])
 total,used,free=shutil.disk_usage(str(Path.home()));da={"computer":socket.gethostname(),"os":f"{platform.system()} {platform.release()}","disk_free_gb":round(free/1e9,1),"disk_total_gb":round(total/1e9,1),"battery":aj(),"uptime_min":int((time.time()-cg)/60),"cpu_percent":None,"ram_used_gb":None,"ram_total_gb":None}
 if g:
  ok,out=ps("$cpu=(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average; ""$os=Get-CimInstance Win32_OperatingSystem; ""\"$cpu|$([math]::Round(($os.TotalVisibleMemorySize-$os.FreePhysicalMemory)/1MB,1))|""$([math]::Round($os.TotalVisibleMemorySize/1MB,1))\"",timeout=15)
  if ok and out.count("|")==2:
   cpu,ram_used,ram_total=out.split("|")
   try:
    da["cpu_percent"]=int(float(cpu));da["ram_used_gb"]=float(ram_used);da["ram_total_gb"]=float(ram_total)
   except ValueError:
    pass
 else:
  try:
   da["cpu_percent"]=min(100,int(os.getloadavg()[0]*25));mem={}
   for line in Path("/proc/meminfo").read_text().splitlines():
    k,_,v=line.partition(":");mem[k]=int(v.split()[0])/1e6
   da["ram_total_gb"]=round(mem.get("MemTotal",0),1);da["ram_used_gb"]=round(mem.get("MemTotal",0)-mem.get("MemAvailable",0),1)
  except Ex:
   pass
 K.update({"at":time.time(),"data":dict(da)});return da
def bg():
 if T["data"]is not None and time.time()-T["at"]<300:
  return list(T["data"])
 names={name.title()for name in APPS}
 if g:
  roots=[Path(os.environ.get("ProgramData",""))/"Microsoft/Windows/Start Menu/Programs",Path.home()/"AppData/Roaming/Microsoft/Windows/Start Menu/Programs"]
  for root in roots:
   try:
    for lnk in root.rglob("*.lnk"):
     n=lnk.stem.strip()
     if n and not n.lower().startswith(("uninstall","readme")):
      names.add(n)
   except Ex:
    pass
 apps=sorted(names,key=str.lower)[:300];T.update({"at":time.time(),"data":list(apps)});return apps
def V():
 try:
  da=json.loads(am.read_text(encoding="utf-8"));return da if isinstance(da,dict)else{}
 except Ex:
  return{}
def al(da):
 am.write_text(json.dumps(da,indent=2,ensure_ascii=False),encoding="utf-8")
def cc(name):
 routines=V();commands=routines.get(name)or[]
 if not commands:
  return{"ok":False,"reply":f"Routine '{name}' nahi mili."}
 replies,steps=[],[]
 for cmd in commands[:20]:
  co=H(str(cmd));replies.append(co.get("reply",""));steps.extend(co.get("steps")or[])
  if co.get("needs_confirmation"):
   return{"ok":False,"needs_confirmation":True,"pending_id":co.get("pending_id"),"reply":"\n".join(replies),"steps":steps}
 return{"ok":True,"reply":f"Routine '{name}' ho gayi.\n"+"\n".join(replies),"steps":steps}
class Handler(BaseHTTPRequestHandler):
 protocol_version="HTTP/1.1";timeout=60
 def log_message(se,fmt,*args):
  pass
 def cd(se):
  return se.client_address[0]in("127.0.0.1","::1")
 def bh(se,query=None):
  if se.cd():
   return True
  token=se.headers.get("X-Gabbar-Token","")
  if not token and query:
   token=(query.get("token")or[""])[0]
  return secrets.compare_digest(token.strip().upper(),TOKEN.upper())
 def J(se,da,content_type,status=200):
  if isinstance(da,str):
   da=da.encode()
  se.send_response(status);se.send_header("Content-Type",content_type);se.send_header("Content-Length",str(len(da)));se.send_header("Cache-Control","no-store");se.send_header("Access-Control-Allow-Origin","*");se.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS");se.send_header("Access-Control-Allow-Headers","Content-Type, X-Gabbar-Token");se.send_header("Access-Control-Max-Age","86400");se.end_headers();se.wfile.write(da)
 def b(se,obj,status=200):
  se.J(json.dumps(obj,ensure_ascii=False),"application/json; charset=utf-8",status)
 def cj(se):
  length=int(se.headers.get("Content-Length",0)or 0)
  if length<=0:
   return{}
  try:
   return json.loads(se.rfile.read(length).decode("utf-8"))
  except Ex:
   return{}
 def do_OPTIONS(se):
  se.J(b"","text/plain",204)
 def do_GET(se):
  parsed=urllib.parse.urlparse(se.path);query=urllib.parse.parse_qs(parsed.query);path=parsed.path
  if path in("/","/index.html"):
   return se.J(UI_HTML,"text/html; charset=utf-8")
  if path=="/icon.svg":
   return se.J(LOGO_SVG,"image/svg+xml")
  if path=="/manifest.json":
   return se.J(MANIFEST,"application/manifest+json")
  if not se.bh(query):
   return se.b({"ok":False,"reply":"Pairing code galat hai."},401)
  if path=="/api/status":
   return se.b(W(include_token=se.cd()))
  if path=="/api/screen-state":
   cl=dict(o);cl["summary"]=P(cl);cl["code_words"]=Q();return se.b(cl)
  if path=="/api/skills":
   return se.b({"skills":S()})
  if path=="/api/activity":
   with ai:
    items=list(reversed(bj[-40:]))
   return se.b({"activity":items})
  if path=="/api/memory":
   return se.b({"memory":D()})
  if path=="/api/models":
   return se.b(bn())
  if path=="/api/system":
   return se.b(bu())
  if path=="/api/apps":
   return se.b({"apps":bg()})
  if path=="/api/clipboard":
   ok,out=ps("Get-Clipboard -Raw",timeout=10)if g else(True,"");return se.b({"ok":ok,"text":out[:5000]if ok else""})
  if path=="/api/routines":
   return se.b({"routines":V()})
  if path=="/api/history":
   with ar:
    items=list(reversed(bw[-50:]))
   return se.b({"history":items})
  if path=="/api/screen":
   try:
    q=int(query.get("q",[0])[0])or None;w=int(query.get("w",[0])[0])or None
   except ValueError:
    q=w=None
   da,msg=G(quality=q,width=w,force=query.get("force",["0"])[0]=="1")
   if da is None:
    return se.b({"ok":False,"error":"screen_unavailable","reply":msg,"screen_error":msg},503)
   return se.J(da,"image/jpeg"if L["fmt"]=="jpg"else"image/png")
  return se.b({"ok":False,"reply":"Nahi mila."},404)
 def do_POST(se):
  parsed=urllib.parse.urlparse(se.path)
  if not se.bh():
   return se.b({"ok":False,"reply":"Pairing code galat hai."},401)
  body=se.cj()
  if parsed.path=="/api/command":
   return se.b(H(str(body.get("text",""))))
  if parsed.path=="/api/action":
   cn=str(body.get("action",""));return se.b(C([(cn,body.get("value",""),body.get("extra")or{})]))
  if parsed.path=="/api/codewords":
   phrase=str(body.get("phrase","")).lower().strip();command=str(body.get("command","")).strip()
   if not phrase or not command:
    return se.b({"ok":False,"reply":"Code word aur uska kaam dono likho."})
   custom=cq.get("code_words")or{}
   if command.lower()in("delete","hatao"):
    custom.pop(phrase,None);reply=f"Code word '{phrase}' hata diya."
   else:
    custom[phrase]=command;reply=f"Code word ban gaya: '{phrase}' bologe to Gabbar karega - {command}"
   cq["code_words"]=custom;N(cq);return se.b({"ok":True,"reply":reply,"code_words":Q()})
  if parsed.path=="/api/screen-reader":
   cq["screen_reader"]=bool(body.get("enabled",True));N(cq);return se.b({"ok":True,"reply":"Screen reader is "+("on."if cq["screen_reader"]else"off.")})
  if parsed.path=="/api/settings":
   changed=[]
   if"gemini_api_key"in body:
    cq["gemini_api_key"]=str(body.get("gemini_api_key")or"").strip();changed.append("AI brain "+("on"if cq["gemini_api_key"]else"off"));B("settings","Gemini key "+("saved"if cq["gemini_api_key"]else"removed"))
   if body.get("gemini_model")or body.get("model"):
    cq["gemini_model"]=nm(body.get("gemini_model")or body.get("model"));changed.append("AI model: "+cq["gemini_model"])
   if body.get("wake_word"):
    cq["wake_word"]=str(body["wake_word"]).strip().lower();changed.append("Wake word: "+cq["wake_word"])
   if"screen_reader"in body:
    cq["screen_reader"]=bool(body["screen_reader"]);changed.append("Screen reader "+("on"if cq["screen_reader"]else"off"))
   N(cq);F["data"]=None;return se.b({"ok":True,"ai_connected":bool(cq.get("gemini_api_key")),"ai_model":nm(cq.get("gemini_model")),"reply":"Settings saved. "+" · ".join(changed)})
  if parsed.path=="/api/memory":
   act=str(body.get("action","add"));text=str(body.get("text",""))
   if act=="delete":
    ok,msg=X(text)
   elif act=="clear":
    ok,msg=X("sab")
   else:
    ok,msg=bf(text)
   return se.b({"ok":ok,"reply":msg,"memory":D()})
  if parsed.path=="/api/clipboard":
   text=str(body.get("text",""))
   if g:
    ok,msg=ps(f"Set-Clipboard -Value {l(text)}",timeout=10)
   else:
    ok,msg=True,""
   return se.b({"ok":ok,"reply":"Clipboard updated."if ok else msg})
  if parsed.path=="/api/apps":
   app=str(body.get("app","")).strip()
   if not app:
    return se.b({"ok":False,"reply":"App name is empty."})
   return se.b(C([("open_app",app,{})]))
  if parsed.path=="/api/media":
   return se.b(C([("media",str(body.get("value","play")),{})]))
  if parsed.path=="/api/routines":
   act=str(body.get("action","save"));name=str(body.get("name","")).strip();routines=V()
   if act=="run":
    return se.b(cc(name))
   if not name:
    return se.b({"ok":False,"reply":"Routine name is empty."})
   if act=="delete":
    routines.pop(name,None);al(routines);return se.b({"ok":True,"reply":f"Routine '{name}' deleted.","routines":routines})
   commands=[str(c).strip()for c in(body.get("commands")or[])if str(c).strip()]
   if not commands:
    return se.b({"ok":False,"reply":"Add at least one command."})
   routines[name]=commands[:20];al(routines);return se.b({"ok":True,"reply":f"Routine '{name}' saved.","routines":routines})
  if parsed.path=="/api/confirm":
   pid=str(body.get("pending_id",""))
   with at:
    actions=ci.pop(pid,None)
   if not actions:
    return se.b({"ok":False,"reply":"Ye confirmation purana ho gaya, dobara bolo."})
   return se.b(C(actions,confirmed=True))
  return se.b({"ok":False,"reply":"Nahi mila."},404)
class bv(ThreadingHTTPServer):
 daemon_threads=True;request_queue_size=64;allow_reuse_address=True
def main():
 server=bv(("0.0.0.0",PORT),Handler);print(f"{bi} v{br} chal raha hai");print(f"Laptop par:  http://127.0.0.1:{PORT}");st=W()
 for url in st["phone_urls"]:
  print(f"Phone par:   {url}   (pairing code: {TOKEN})")
 print("AI brain:    "+("ON (Gemini key lagi hai)"if st["ai_connected"]else"local engine (Settings me Gemini key lagao to poora AI)"));print("Remote:      "+(st["remote"]["url"]+" (kahin se bhi chalega)"if st["remote"]["running"]else"Tailscale lagao to kahin se bhi chalega"));B("system",f"Gabbar v{br} chalu hua");threading.Thread(target=an,daemon=True).start()
 if"--open"in sys.argv and g:
  threading.Timer(1.0,lambda:webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
 try:
  server.serve_forever()
 except KeyboardInterrupt:
  print("Band ho gaya.")
if __name__=="__main__":
 main()
