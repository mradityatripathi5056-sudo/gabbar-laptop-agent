# Gabbar AI Agent — Hosted Control Panel

Ye ek single-file web panel hai (`index.html`) jo GitHub Pages par host ho sakta hai.
Panel khud kuch nahi chalata — **asli Gabbar agent tumhare Windows laptop par chalta hai**
(port `8765`, pairing-code token auth). Ye panel browser se usi agent se baat karke
laptop ko control karta hai: AI chat, live screen (tap = click), quick actions,
voice command, status cards, skills aur code words.

Koi external CDN / library nahi hai — sab kuch ek hi `index.html` me inline hai.

## GitHub Pages par host karne ke steps

1. Is folder ki `index.html` apni GitHub repository me daalo
   (repository ke root me, ya `docs/` folder me — dono chalega).
2. Repository kholo → **Settings** → left side me **Pages**.
3. **Build and deployment → Source** me **Deploy from a branch** chuno.
4. **Branch** me `main` aur folder me `/ (root)` chuno
   (agar file `docs/` me rakhi hai to `/docs` chuno). **Save** dabao.
5. Ek-do minute me panel is address par live ho jayega:
   `https://<github-username>.github.io/<repo-name>/`
6. Phone me ye link kholo, chaaho to browser menu se **Add to Home screen** kar lo —
   app jaisa icon ban jayega.

> Panel public page hai, lekin isme koi secret nahi hai. Jo bhi page kholega use
> laptop ka address **aur** pairing code dono chahiye honge, aur laptop tak network
> pahunch bhi — bina inke panel kuch nahi kar sakta.

## Panel ko laptop se connect karna

Panel khulte hi do cheezein maangta hai, dono isi browser me save ho jati hain:

1. **Agent ka address** — inme se koi ek:
   - **Tailscale IP** (kahin se bhi, sabse safe): `100.101.102.103`
     (port na likho to `8765` apne aap lag jata hai)
   - **Tailscale HTTPS link** (HTTPS panel ke liye best):
     `https://laptop-naam.tailnet.ts.net`
   - **Ghar ke Wi-Fi ka IP** (sirf same Wi-Fi par): `192.168.1.5`
2. **Pairing code** — laptop par Gabbar ka page (`http://127.0.0.1:8765`) kholne par dikhta hai.

Phir **Connect karo** dabao. Status cards, live screen aur chat chalu ho jayenge.

## Kahin se bhi chalane ka safe rasta — Tailscale

1. Laptop aur phone dono par **Tailscale** install karo aur ek hi account se login karo.
2. Tailscale app me laptop ka `100.` se shuru hone wala private IP dekho.
3. Panel me wahi IP + pairing code daalo. Bas — duniya me kahin se bhi laptop chalega,
   aur sirf tumhare apne devices hi laptop tak pahunch sakenge.

### HTTPS panel + HTTP laptop = browser rok sakta hai (mixed content)

GitHub Pages HTTPS par hota hai. Agar panel me laptop ka plain HTTP address
(`http://100.…:8765` ya `http://192.168.…:8765`) daala, to browser is connection ko
**mixed content** keh kar block kar sakta hai. Iska sahi hal:

- Laptop par ek baar ye command chalao:
  ```
  tailscale serve --bg 8765
  ```
- Tailscale tumhe `https://laptop-naam.tailnet.ts.net` jaisa HTTPS link dega.
- Panel me **wahi HTTPS link** address ki jagah daalo — phir koi block nahi hoga,
  aur connection Tailscale ke private network ke andar hi rahega.

(Panel khud bhi ye warning dikhata hai jab HTTPS page par HTTP address daala jaye.)

## Security — ye baatein pakki rakho

- **Pairing code kisi ko mat do.** Address + code jiske paas hoga, wo laptop chala sakta hai.
  Code sirf tumhare browser ke local storage me save hota hai, kahin upload nahi hota.
- **Router me port forwarding kabhi mat karo.** Usse poora internet tumhare laptop ke
  agent tak pahunch sakta hai. Bahar se access ke liye sirf Tailscale use karo.
- Laptop band / sleep / agent band ho to panel connect nahi hoga — agent laptop par
  chalna zaroori hai. Windows lock screen ka PIN/password panel se bypass nahi hota;
  unlock laptop par hi karna hoga, uske baad pura control panel se chalega.
- Panel bhoolna ho to panel ke **Connection settings → Saved connection hatao** dabao,
  address aur code browser se saaf ho jayenge.

## Panel kya-kya karta hai

- **Connect screen** — address + pairing code, browser me save, agli baar auto-connect.
- **Status cards** — laptop ka naam, time, battery, connection online/offline (har 15s refresh).
- **AI chat** — Hindi/English command likho ya bolo; agent ka jawab, aur important kaam par
  "Haan, kar do" confirmation button.
- **Live screen** — laptop ki screen, tap karne par wahi click; auto-refresh option.
- **Screen reading jaankari** — active window, screen par dikhne wali cheezein, code words.
- **Quick actions** — screen padho, screenshot, Chrome/YouTube/WhatsApp, volume, play/pause,
  enter, lock.
- **Voice** — mic button (browser speech recognition, Hindi); Chrome/Edge me chalta hai.
- **Skills list** — agent kin apps me kya-kya kar sakta hai.

## Agent API (panel inhi endpoints ko use karta hai)

| Endpoint | Kaam |
|---|---|
| `GET /api/status` | Laptop naam, time, battery |
| `POST /api/command` `{text}` | Hindi/English command chalao |
| `POST /api/action` `{action, value, extra}` | Direct action (jaise screen par click) |
| `POST /api/confirm` `{pending_id}` | Important kaam ki confirmation |
| `GET /api/screen` | Live screen PNG (token query bhi chalta hai) |
| `GET /api/screen-state` | Screen reading ki haalat, code words |
| `GET /api/skills` | App skills ki list |

Har request me pairing code `X-Gabbar-Token` header me jata hai.
Hosted panel dusre origin se aata hai, isliye agent (v3) me CORS enabled hona chahiye.
