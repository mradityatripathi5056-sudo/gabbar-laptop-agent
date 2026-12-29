# Gabbar Phone App v3 🐈‍⬛

**AI Agent + laptop ka pura control, phone se — kahin se bhi.**
Browser kholne ki jhanjhat khatm. App kholo, seedha Gabbar.

App ke do mode hain:

- **🤖 AI Agent** — ek line ka status (laptop, battery, AI), quick chips,
  badi chat, neeche mic + likhne ki jagah. Bolo ya likho, Gabbar karega.
- **🖥 Live Control** — sab ek hi screen par, scroll nahi: upar live
  laptop screen (tap = click, der tak dabao = right click), uske just
  neeche touchpad (ungli ghumao = mouse, tap = click, do ungli = scroll),
  click/scroll buttons, aur neeche chipki keyboard bar (likho + Enter,
  Backspace, Esc, Tab, Copy, Paste).

## Phone me install kaise karein

1. GitHub par is repo ke **Releases** me jao, **Gabbar Phone App** wale
   release se `Gabbar-Phone.apk` download karo.
   (Ya **Actions** tab me latest "Build Gabbar Phone APK" run khol kar
   **Gabbar-Phone-APK** artifact download karo.)
2. Download hui APK file par tap karo.
3. Phone "unknown app install" ki permission maange to **Allow** kar do —
   ye apni khud ki app hai, Play Store par nahi hai isliye maangta hai.

## Pehli baar connect kaise karein

1. Laptop par Gabbar chalao, uske page par **address aur pairing code**
   dikhega.
2. Phone app kholo, wahi address aur pairing code daalo,
   **Connect karo** dabao.
3. Bas. Address aur code save ho jayega — agli baar app khulte hi
   seedha Gabbar connect hoga. Laptop band ho to app "Offline" dikhayega
   aur har 5 second me khud dobara connect karne ki koshish karega;
   laptop chalu hote hi apne aap online ho jayega.
4. Address ya code badle to upar **⚙ Settings** se badal sakte ho.
   Wahi se **Disconnect** bhi hota hai (address + code bhool jata hai).

## Kahin se bhi chalana hai (ghar ke bahar se)

Teen tarike hain, jo easy lage wo use karo:

### 1. 🏠 Ghar ka Wi-Fi (sabse easy)
Phone aur laptop ek hi Wi-Fi par rakho, address me `192.168.` wala
number daalo (jaise `192.168.1.5`). Sirf ghar par chalega.

### 2. 🌍 Tailscale (ghar ke bahar ke liye best, free)
1. Laptop aur phone dono par **Tailscale** app lagao, dono me ek hi
   account se login karo, dono par Tailscale **ON** rakho.
2. Tailscale app me laptop ka `100.` se shuru hone wala address dikhega
   (jaise `100.101.102.103`).
3. Gabbar app ke ⚙ Settings me wahi `100.` wala address daal do.
4. Ab duniya me kahin se bhi — dusre sheher se, mobile data se —
   laptop tumhare haath me hai. Connection private aur encrypted rehta hai.

### 3. 🔗 HTTPS link
Laptop ke liye koi secure tunnel/hosted link bana hai (jaise
`https://kuch.trycloudflare.com`) to poora `https://` link address me
daal do, app use bhi accept karta hai.

> ⚠ **Port forwarding kabhi mat karna.** Usse laptop seedha poore
> internet par khul jata hai aur koi bhi ghus sakta hai. Tailscale ya
> HTTPS tunnel hi surakshit tarika hai. Isi liye app public `http://`
> link accept nahi karta — bahar ke liye sirf `https://` chalega.

## Voice se chalao 🎤

Neeche bada **🎤** button dabao — phone hamesha sunta rahega (laal ho
jayega). Bolo:

- "Gabbar click" / "Gabbar enter" / "Gabbar save" (code words)
- "Chrome kholo" / "screen padho" / "Submit button click karo"
- Koi bhi kaam, jaise "YouTube par purane gaane chalao"

Suni hui baat chat me dikhegi aur Gabbar ka jawab bhi wahi aayega.
Band karne ke liye 🎤 phir dabao. Pehli baar mic ki permission
**Allow** karni hogi.

## Dhyaan do

- Bade/important kaam (shutdown, restart, install, delete) par Gabbar
  chat me pehle poochhega — **✅ Haan, pakka karo** dabane par hi karega.
- Laptop ka lock-screen PIN/password app nahi khol sakta — ye Windows
  ki suraksha hai. Laptop unlock hone ke baad pura control milta hai.
- Pairing code kisi ko mat do — jiske paas code + address hai, wo
  laptop chala sakta hai.

## Developer note

- Kotlin, single Activity, koi heavy dependency nahi — sirf Android
  framework. Min Android 8 (API 26), target API 35. Version 3.0.
- Laptop agent ke endpoints: `GET /api/status`, `POST /api/command`,
  `POST /api/confirm`, page `/` (Live Control WebView), header
  `X-Gabbar-Token`, port 8765 (Wi-Fi/Tailscale par).
- APK GitHub Actions se banta hai. Repo me ye project `gabbar-phone-app/`
  folder me rehta hai aur workflow repo root par
  `.github/workflows/build-apk.yml` — push par debug APK build karke
  artifact + `gabbar-phone-latest` release me `Gabbar-Phone.apk`
  daal deta hai.
- Ye debug APK hai (apne phone ke liye theek hai). Play Store par
  daalna ho to signed release build lagega.

Developer: Aditya · Gabbar 🐈‍⬛
