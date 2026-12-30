# Device Sync

Apne dusre phone ka live **camera + screen** apne main phone ya laptop par dekho.
Ek hi APK dono phone me lagta hai. Multiple devices ek saath connect ho sakte hain.
**Same Wi-Fi zaroori nahi** — Tailscale se kahin se bhi (mobile data par bhi) chalega.

Sharing hamesha dikhai deti hai — host phone par notification aur Android ka
camera indicator (green dot) rehta hai. Koi chhupa hua/spy mode nahi hai.

## App PIN

App khulte hi PIN mangta hai. **Default PIN: 0308**
Badalna hai to app ke home screen par **Change PIN** dabao
(old PIN + naya PIN). **Lock** button se app dobara lock ho jata hai.

## Anywhere setup (Tailscale) — ek baar karna hai

1. **Dono phone me Tailscale app** install karo (Play Store se).
2. Dono me **ek hi account** se sign in karo.
3. Dono phone me Tailscale **ON** (VPN connect) rakho.
4. Bas — ab dono phone kahin bhi hon, alag Wi-Fi ya mobile data par,
   Device Sync chalega. Host ka `100.x.x.x` wala address
   **"Anywhere (Tailscale)"** label ke saath dikhta hai, wahi use karo.

## Setup

1. **Dono phone me** Device Sync APK install karo, PIN (0308) se unlock karo.
2. **Host phone** (jiska camera/screen dekhna hai):
   - App kholo → **Share This Phone**
   - **Start Sharing** dabao → camera aur screen ki permission **Allow** karo
   - Screen par host ka **address** (Anywhere/Tailscale wala pehle) aur
     **6-digit PIN** dikhega
   - Chaaho to **Black Screen** dabao — screen kaali/dim ho jayegi, sharing
     chalti rahegi (tap karke wapas)
3. **Viewer phone** (jis par dekhna hai):
   - App kholo → **Watch a Device**
   - Host ka Tailscale (`100.x`) address aur PIN daalo → **Connect**
   - Neeche ke buttons: Camera / Screen / Front / Back / Torch / Rotate / Snapshot
4. **Laptop par:**
   - Laptop par bhi Tailscale lagao, usi account se sign in karo
     (ya laptop aur host phone same Wi-Fi par hon)
   - Browser me kholo: `http://<host-IP>:8787` → PIN daalo → Connect
5. **Multiple viewers:** main phone, laptop, koi aur phone — sab ek saath
   connect ho sakte hain, sabko live stream milega.

## Notes

- Same Wi-Fi par ho to `192.168.x` wala "Same Wi-Fi" address sabse fast hai.
  Bahar se hamesha Tailscale `100.x` address use karo.
- Port forwarding kabhi mat karo — PIN + Tailscale hi safety hai.
- Host phone par sharing band karne ke liye app me **Stop Sharing** ya
  notification me **Stop** dabao.
- Audio nahi hai, sirf camera + screen video hai.

## Web version (no install)

Camera-only sharing bina koi app install kiye, browser se:

**https://mradityatripathi5056-sudo.github.io/gabbar-laptop-agent/device-sync/**

1. **Host phone** (jiska camera dekhna hai): link kholo → **Share Camera** →
   **Start Sharing** → camera **Allow** karo. 6-character code dikhega.
   Page khula rakho, screen on rakho.
2. **Viewer phone/laptop**: wahi link kholo → **Watch** → code daalo →
   **Connect**. Ya host se **Copy Watch Link** lekar seedha wahi link kholo.
3. Multiple viewers ek saath connect ho sakte hain. Host par **Switch Camera**,
   **Torch** (agar phone support kare) aur **Stop Sharing** hai.

Limits: sirf camera (mobile browser me screen share nahi hota), page band
karte hi sharing band, black screen/background mode nahi. Connection dono
networks par depend karta hai — kuch mobile networks par connect fail ho
sakta hai. Screen + background ke liye Device Sync app hi use karo.
