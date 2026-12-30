# Gabbar Cam

Apne dusre phone ka live **camera + screen** apne main phone ya laptop par dekho.
Ek hi APK dono phone me lagta hai. Multiple devices ek saath connect ho sakte hain.

Sharing hamesha dikhai deti hai — host phone par notification aur Android ka
camera indicator (green dot) rehta hai. Koi chhupa hua/spy mode nahi hai.

## Setup

1. **Dono phone me** Gabbar Cam APK install karo.
2. **Host phone** (jiska camera/screen dekhna hai):
   - App kholo → **Share This Phone**
   - **Start Sharing** dabao → camera aur screen ki permission **Allow** karo
   - Screen par host ka **IP address** aur **6-digit PIN** dikhega
   - Chaaho to **Black Screen** dabao — screen kaali/dim ho jayegi, sharing chalti rahegi (tap karke wapas)
3. **Viewer phone** (jis par dekhna hai):
   - App kholo → **Watch a Device**
   - Host ka IP aur PIN daalo → **Connect**
   - Neeche ke buttons: Camera / Screen / Front / Back / Torch / Rotate / Snapshot
4. **Laptop par:**
   - Laptop aur host phone same Wi-Fi par hon (ya dono Tailscale par)
   - Browser me kholo: `http://<host-IP>:8787` → PIN daalo → Connect
5. **Multiple viewers:** main phone, laptop, koi aur phone — sab ek saath
   connect ho sakte hain, sabko live stream milega.

## Notes

- Ghar par same Wi-Fi sabse fast hai. Bahar se dekhna hai to dono devices par
  **Tailscale** lagao aur host ka `100.x.x.x` wala IP use karo.
- Port forwarding kabhi mat karo — PIN + Wi-Fi/Tailscale hi safety hai.
- Host phone par sharing band karne ke liye app me **Stop Sharing** ya
  notification me **Stop** dabao.
- v1 me audio nahi hai, sirf camera + screen video hai.
