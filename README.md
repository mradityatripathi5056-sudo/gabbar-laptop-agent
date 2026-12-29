# Gabbar Laptop Agent v3.2 — AI Agent 🐈‍⬛

**v3.2 me speed + AI fix:** phone baar-baar disconnect/lag ka ilaaj
(keep-alive, status cache, JPEG screen `?q=55&w=960`), AI model 404 par
khud dusra model try karke save kar leta hai, `/api/models` se key ke
models list, phone app se pairing token ke saath API key/model save,
aur naye endpoints: clipboard, system stats, apps list/launch, media,
routines (macro), command history.

**v3.1 me dimaag fix:** AI key lagi ho to complex/natural baat pehle AI
planner ko jati hai (local parser sirf exact simple kaam leta hai), planner ko
Iris-style training mili hai — Hinglish/typo samajhta hai ("pla" = play),
poora kaam karta hai aadha nahi. "Open youtube and play Kalyani song" ab
song sach me chalata hai (youtube_play), aur "Kalyani song search karo screen
p" Google par "Kalyani song" hi dhundhta hai, "screen p" nahi. Bina key ke
bhi local parser ye dono sahi karta hai.

Iris/Nova-style **AI brain** + laptop ka pura control — **laptop se bhi, phone
se bhi, kahin se bhi**. Hamesha screen padhta hai, code word sunke button
click / type / Enter karta hai, har badi app ki skill lagi hai, tumhari baatein
yaad rakhta hai, aur bade kaam ko steps me tod kar khud karke screen dekh kar
verify karta hai. Faltu confirmation nahi — sirf important kaam (shutdown,
restart, app band, install, delete) par puchega.

## Laptop me install / update (ek line)

PowerShell kholo (Start menu me `PowerShell` likho) aur ye chalao:

```powershell
irm https://raw.githubusercontent.com/mradityatripathi5056-sudo/gabbar-laptop-agent/main/install.ps1 | iex
```

**System Python lagane ki zaroorat nahi hai** — app apna bundled Python saath
lata hai. Update ke liye wahi line dobara chalao — pairing code, settings,
AI key aur yaadein bache rahenge. ZIP se lagana ho to extract karke
`1_Install_Gabbar.bat` double-click karo.

## 🧠 AI Brain (Iris/Nova jaisa)

- **Bina key ke bhi sab basic kaam chalta hai** — local engine: commands,
  screen reading, code words, click-by-name, 20 app skills, memory.
- **Free Gemini key lagao to poora AI**: khuli Hinglish baat samajhna,
  pichli baatcheet ka context, bade kaam ka multi-step plan (max 8 steps),
  screen dekh kar verify, aur jo button screen reading se na mile use AI
  vision se dhundhna.
- Key lagana: laptop par Gabbar page kholo → **Settings — AI Brain** me key
  daal kar "AI Brain ON karo". Free key
  [aistudio.google.com](https://aistudio.google.com) se banti hai.
- Key **sirf tumhare laptop par** save hoti hai, page par kabhi wapas nahi
  dikhti, repo/ZIP me kabhi nahi jati, aur sirf laptop (localhost) se hi
  lagti/badli ja sakti hai — phone/remote se nahi.
- **Memory:** bolo *"yaad rakho mera naam ..."*, *"kya yaad hai"*,
  *"bhool jao ..."*. Yaadein laptop par `gabbar_memory.json` me rehti hain,
  kahin upload nahi hotin.

## 🌍 Kahin se bhi chalana (localhost par atka nahi)

Sach ye hai: Gabbar tumhare **laptop par** chalta hai, isliye laptop ON aur
internet par hona chahiye. Kahin se bhi chalane ka surakshit tareeka
**Tailscale** (free private network) hai:

1. Gabbar page par **"Kahin Se Bhi Chalao"** card me **Tailscale lagao**
   dabao (important kaam hai, ek baar puchega), ya
   [tailscale.com](https://tailscale.com) se lagao.
2. Laptop aur phone dono par Tailscale me **ek hi account** se sign in karo.
3. Gabbar page par `100.` wala **remote address** aa jayega — ghar ho ya
   bahar, phone par Tailscale ON karke wahi address kholo, pairing code daalo.
4. Hosted web panel / phone app bhi isi remote address + pairing code se
   connect hota hai (CORS ready hai, har request par token check hota hai).

**Port forwarding kabhi mat karna** — laptop seedha internet par khul jayega,
unsafe hai. Tailscale wahi kaam private raaste se karta hai.

Ghar ke andar same Wi-Fi par laptop page me dikhne wala `192.168...` address
bhi chalega.

## API kis ki use hogi?

**Koi API zaroori nahi hai.**

| Kaam | Kaise hota hai | API? |
|---|---|---|
| Hamesha screen reading | Windows UI Automation + Windows OCR | Nahi |
| Code word / voice | Browser speech recognition (Chrome/Edge) | Nahi |
| Button naam se click | Screen elements + OCR | Nahi |
| Har app ki skill | Local shortcuts/playbooks | Nahi |
| Memory, activity log | Laptop par local file | Nahi |
| Phone/remote control | Apna server + pairing code + Tailscale | Nahi |
| Khuli baat, multi-step plan, AI vision | Gemini (optional) | Sirf key lagao tab |

## Code words

"Hamesha suno" ON karke bas bolo: `Gabbar click`, `Gabbar enter`,
`Gabbar, Submit button click karo`, `Gabbar, likho hello bhai`,
`Gabbar save / copy / paste / screenshot / lock / screen padho`.
Apna code word page par bana sakte ho.

## App skills

Chrome/Edge, YouTube, Gmail, WhatsApp, Telegram, VS Code, Word, Excel,
PowerPoint, File Explorer, Spotify, VLC, Zoom/Teams, Discord, TradingView,
MT5, Notepad, Paint, Settings, Instagram — poori list [SKILLS.md](SKILLS.md)
me. Bolo: *"Chrome me naya tab kholo"*, *"Word me bold karo"*.

## Ek sach wali limit

Lock kar sakta hai, screen jaga sakta hai — lekin Windows lock screen ka
PIN/password koi agent bypass nahi kar sakta, ye Windows ki security hai.
PIN khulte hi pura control phone se chalega.

## Suraksha

- Pairing code kisi ko mat do — code wala hi laptop chala sakta hai. Code
  sirf laptop wale page par dikhta hai, remote par nahi.
- Har remote request par pairing token check hota hai.
- AI key sirf localhost se lagti hai aur kabhi wapas nahi bheji jati.
- Delete hamesha Recycle Bin me jata hai, permanent nahi.
- Band karna ho to `3_Stop_Gabbar.bat`, hatana ho to `4_Uninstall_Gabbar.bat`.

Developer: Aditya · Gabbar 🐈‍⬛
