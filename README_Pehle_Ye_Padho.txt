============================================================
  GABBAR LAPTOP AGENT v3 - AI AGENT
  Iris/Nova jaisa AI brain + laptop ka pura control,
  laptop se bhi, phone se bhi, kahin se bhi
============================================================

LAGANA (sirf ek baar, 2 minute)
--------------------------------
1. Is ZIP ko laptop par extract karo (right-click > Extract All).
2. "1_Install_Gabbar.bat" par double-click karo.
   - System Python ki zaroorat nahi, app apna bundled Python lata hai.
   - Firewall wala "Yes" aaye to Yes dabana (phone se connect ke liye).
3. Browser me Gabbar khul jayega. Desktop par shortcut bhi ban jayega,
   aur laptop on hote hi Gabbar apne aap chalu ho jayega.

PHONE SE CHALANA
----------------
1. Phone aur laptop ek hi Wi-Fi par rakho.
2. Laptop wale Gabbar page me neeche "Phone se chalana hai?" hisse me
   address (jaise http://192.168.1.5:8765) aur pairing code dikhega.
3. Phone ke browser me wo address kholo, pairing code daalo.
   Ek baar hi daalna hai, phone yaad rakh lega.
4. Phone browser ke menu se "Add to Home Screen" kar lo -
   Gabbar app ki tarah home screen par aa jayega, kaale logo ke saath.

GHAR KE BAHAR SE CHALANA (kahin se bhi)
---------------------------------------
Sach ye hai: Gabbar laptop par hi chalta hai, isliye laptop ON
aur internet par hona chahiye. Kahin se bhi chalane ke liye:
1. Gabbar page par "Kahin Se Bhi Chalao" card me "Tailscale
   lagao" dabao (ek baar confirm puchega), ya tailscale.com se
   free lagao.
2. Laptop + phone dono par Tailscale me EK HI account se
   sign in karo.
3. Gabbar page par 100. wala remote address aa jayega. Bahar
   ho to phone par Tailscale ON karke wahi address kholo,
   pairing code daalo. Hosted panel / phone app bhi isi
   address + code se connect hota hai.
Router me port forwarding KABHI mat karna - wo unsafe hai,
Tailscale wahi kaam private surakshit raaste se karta hai.

KYA-KYA KAR SAKTA HAI
---------------------
Bol kar ya likh kar (Hindi/English dono):
  "Chrome kholo" / "VS Code kholo" / "koi bhi app kholo"
  "YouTube par lofi search karo" / "google search karo ..."
  "Volume badhao" / "volume 50" / "mute karo" / "next gaana"
  "Brightness 70"
  "Screenshot lo" (Pictures me save + phone par live screen)
  "Laptop lock karo" / "screen jagao"
  "Battery batao" / "status"
  "Downloads kholo" / "downloads me kya hai"
  "File dhundo report"
  "Likho: jo text laptop par likhna hai"
  "Note banao: ..." / "folder banao Photos"
  "Clipboard me kya hai" / "copy karo" / "paste karo"
  "Bolo: laptop ye bolega"
  "WiFi settings kholo" / "bluetooth kholo" / "update kholo"
  "Chrome band karo" (important hai, pehle puchega)
  "Install karo VLC" (puchega, phir winget se install)
  "Download karo https://..." (Downloads me save)
  "Laptop band karo" / "restart karo" / "sleep karo" (puchega)
  Kai kaam ek saath: "Chrome kholo aur volume badhao"

Phone par haath se bhi:
  - Live laptop screen dekho, screen par tap = wahi click
  - Touchpad se mouse chalao, left/right/double click, scroll
  - Keyboard se laptop par likho
  - Mic button se bol kar command do (Chrome browser me)

CONFIRMATION RULE
-----------------
Faltu confirmation nahi puchega. Sirf important kaam par puchega:
shutdown, restart, sleep, app band karna, software install,
Recycle Bin khaali, system command. Delete hamesha Recycle Bin
me jata hai, permanent nahi - wapas aa sakta hai.

EK SACH WALI LIMIT - UNLOCK
---------------------------
Lock kar sakta hai, screen jaga sakta hai. Lekin Windows ki lock
screen ka PIN/password agent bypass nahi kar sakta - ye Windows
ki security hai, koi bhi sahi agent ye nahi kar sakta. Laptop
lock ho to PIN laptop par ya Windows Hello (fingerprint/face)
se khulega. Uske baad pura control phone se chalega.
Tip: Settings > Accounts > Sign-in options me "Require sign-in"
ko apne hisaab se rakho, aur laptop ko sleep ki jagah sirf
screen-off par rakho to phone se turant kaam hoga.

AI BRAIN - IRIS/NOVA JAISA (v3)
------------------------------
Bina key ke bhi local engine se sab basic kaam, screen
reading, code words, app skills aur memory chalte hain.
Free Gemini key lagao to poora AI brain ON:
- Khuli Hinglish baat samajhna, pichli baatcheet yaad rakhna
- Bade kaam ko steps me tod kar khud karna (max 8 steps),
  phir screen dekh kar verify karke batana kya hua
- Jo button screen reading se na mile, AI vision se dhundhna
Key lagana (sirf laptop se, suraksha ke liye):
1. aistudio.google.com par free API key banao.
2. Laptop par Gabbar page kholo, neeche "Settings - AI Brain"
   me key daal kar "AI Brain ON karo" dabao. Bas, restart bhi
   nahi chahiye.
Key sirf tumhare laptop par save hoti hai, page par kabhi
wapas nahi dikhti, ZIP/repo me kabhi nahi jati, phone/remote
se lag bhi nahi sakti.
MEMORY: bolo "yaad rakho mera naam ...", "kya yaad hai",
"bhool jao ...". Yaadein laptop par hi rehti hain.
ACTIVITY LOG: page par dikhta hai Gabbar ne kab kya kiya.

SURAKSHA
--------
- Pairing code kisi ko mat do. Code wala hi laptop chala sakta hai.
- Code badalna ho to config.json me "token" khaali karke restart karo,
  naya code ban jayega.
- Gabbar band karna ho to 3_Stop_Gabbar.bat, hatana ho to
  4_Uninstall_Gabbar.bat chalao.

DIKKAT AAYE TO
--------------
- Phone par page na khule: dono ek Wi-Fi par hain? Laptop par
  Gabbar chal raha hai (desktop shortcut se kholo)? Firewall me
  Yes dabaya tha? Install file ek baar phir chalao.
- App na khule: app ka sahi naam bolo, ya pehle "install karo ..."
  se lagao.
- Kuch aur atke to Gabbar ko (mujhe) screenshot bhej do, wahi se
  theek kar dunga.

V2 - HAMESHA SCREEN READING + CODE WORD + APP SKILLS
----------------------------------------------------
- Gabbar background me har kuch second me screen padhta hai
  (Windows UI Automation + Windows OCR, koi API nahi).
- "Screen padho" bolo - kya dikh raha hai, kaun se button hain,
  sab bata dega. "Submit button click karo" bolo - naam wala
  button dhundh kar khud click kar dega.
- Page par "Hamesha suno" ON karo, phir bas bolo:
  "Gabbar click", "Gabbar enter", "Gabbar, likho hello",
  "Gabbar, Login button click karo". Apna code word bhi
  page par bana sakte ho.
- 20 apps ki skill lagi hai (Chrome, YouTube, Gmail, WhatsApp,
  VS Code, Word, Excel, MT5, TradingView...). SKILLS.md dekho.
- GitHub se install/update: PowerShell me ek line -
  irm https://raw.githubusercontent.com/mradityatripathi5056-sudo/gabbar-laptop-agent/main/install.ps1 | iex

LAPTOP APP UPDATE - PYTHON KI TENSION KHATM
-------------------------------------------
Ab Gabbar proper laptop app hai. System Python ho ya na ho,
koi farak nahi: installer apna bundled Python GabbarAgent
folder ke andar rakhta hai. Windows Store wala nakli python
shortcut ab dikkat nahi dega.
- Desktop + Start Menu me kaale Gabbar logo wala shortcut
- Laptop on hote hi Gabbar apne aap chalu
- Installer check karke batata hai ki Gabbar sach me chalu
  hua ya nahi; na chale to saaf error aur log ka rasta dega
Install: PowerShell me ek line, ya ZIP se 1_Install_Gabbar.bat
