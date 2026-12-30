package com.gabbar.cam

import android.Manifest
import android.app.Activity
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.WindowManager
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.Inet4Address
import java.net.NetworkInterface
import java.net.URL

/**
 * Device Sync - one app, two modes.
 * "Share This Phone": this phone's camera + screen go live for viewers.
 * "Watch a Device": watch another phone by IP + PIN.
 * Sharing is always visible on the host (notification + camera indicator).
 */
class MainActivity : Activity() {

    private lateinit var prefs: SharedPreferences
    private val uiHandler = Handler(Looper.getMainLooper())
    private var screen = "home"

    // Host screen refs
    private var hostStatus: TextView? = null
    private var hostViewers: TextView? = null
    private var hostStartButton: Button? = null
    private var hostPinText: TextView? = null
    private var savedBrightness = -1f

    // Viewer live refs
    @Volatile private var viewerActive = false
    @Volatile private var viewerSource = "camera"
    private var viewerIp = ""
    private var viewerPin = ""
    private var viewerName = ""
    private var rotationDeg = 0
    private var torchState = false
    @Volatile private var liveConnection: HttpURLConnection? = null
    private var liveImage: ImageView? = null
    private var liveStatus: TextView? = null
    private var lastBitmap: Bitmap? = null
    private var cameraBtn: Button? = null
    private var screenBtn: Button? = null
    private var frontBtn: Button? = null
    private var backBtn: Button? = null
    private var torchBtn: Button? = null

    private val hostPoll = object : Runnable {
        override fun run() {
            if (screen != "host") return
            refreshHostStatus()
            uiHandler.postDelayed(this, 1000)
        }
    }

    companion object {
        private const val REQ_PERMISSIONS = 10
        private const val REQ_PROJECTION = 11
        private val BG = Color.parseColor("#0A0A0C")
        private val SURFACE = Color.parseColor("#14141B")
        private val GOLD = Color.parseColor("#F5C518")
        private val TEXT = Color.parseColor("#F2F2F5")
        private val MUTED = Color.parseColor("#9A9AA8")
        private val BORDER = Color.parseColor("#2A2A35")
        private val GREEN = Color.parseColor("#3DDC84")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = getSharedPreferences("gabbar_cam", Context.MODE_PRIVATE)
        ensurePin()
        showLock()
    }

    override fun onDestroy() {
        viewerActive = false
        try { liveConnection?.disconnect() } catch (e: Exception) { }
        uiHandler.removeCallbacks(hostPoll)
        super.onDestroy()
    }

    @Suppress("DEPRECATION")
    override fun onBackPressed() {
        when (screen) {
            "black" -> exitBlackScreen()
            "live" -> { stopViewer(); showViewerList() }
            "host", "viewer", "changepin" -> showHome()
            else -> super.onBackPressed()
        }
    }

    // ================= PIN =================

    private fun ensurePin(): String {
        var pin = prefs.getString("pin", "") ?: ""
        if (pin.length != 6) {
            pin = (100000..999999).random().toString()
            prefs.edit().putString("pin", pin).apply()
        }
        FrameStore.pin = pin
        return pin
    }

    private fun regeneratePin() {
        val pin = (100000..999999).random().toString()
        prefs.edit().putString("pin", pin).apply()
        FrameStore.pin = pin
        hostPinText?.text = pin
        toast("New PIN: $pin")
    }

    // ================= APP LOCK =================

    private fun pinHash(pin: String): String {
        val digest = java.security.MessageDigest.getInstance("SHA-256")
            .digest(pin.toByteArray(Charsets.UTF_8))
        return digest.joinToString("") { "%02x".format(it) }
    }

    private fun storedLockHash(): String {
        val saved = prefs.getString("lock_pin_hash", "") ?: ""
        // Default PIN is 0308 until the user changes it.
        return if (saved.isNotEmpty()) saved else pinHash("0308")
    }

    private fun showLock() {
        screen = "lock"
        uiHandler.removeCallbacks(hostPoll)
        val root = column()
        root.gravity = Gravity.CENTER_HORIZONTAL
        root.setPadding(dp(24), dp(64), dp(24), dp(24))

        root.addView(label("DEVICE SYNC", 34f, TEXT, true).apply {
            gravity = Gravity.CENTER
        })
        root.addView(label("Camera + Screen Share", 15f, MUTED, false).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(6), 0, dp(48))
        })

        val pinInput = input("Enter PIN", true)
        pinInput.inputType = InputType.TYPE_CLASS_NUMBER or
            InputType.TYPE_NUMBER_VARIATION_PASSWORD
        pinInput.gravity = Gravity.CENTER
        root.addView(pinInput, matchWrap(bottom = 12))

        val error = label("", 14f, Color.parseColor("#FF6B6B"), false).apply {
            gravity = Gravity.CENTER
        }
        root.addView(error, matchWrap(bottom = 12))

        val unlockBtn = bigButton("Unlock", true)
        unlockBtn.setOnClickListener {
            val entered = pinInput.text.toString().trim()
            if (entered.isNotEmpty() && pinHash(entered) == storedLockHash()) {
                showHome()
            } else {
                error.text = "Wrong PIN"
                pinInput.text.clear()
            }
        }
        root.addView(unlockBtn, matchWrap(bottom = 16))
        setContentView(root)
    }

    private fun showChangePin() {
        screen = "changepin"
        val root = column()
        root.setPadding(dp(20), dp(20), dp(20), dp(20))
        root.addView(topBar("Change PIN") { showHome() })

        fun pinField(hint: String): EditText {
            val field = input(hint, true)
            field.inputType = InputType.TYPE_CLASS_NUMBER or
                InputType.TYPE_NUMBER_VARIATION_PASSWORD
            return field
        }
        val oldInput = pinField("Old PIN")
        val newInput = pinField("New PIN (min 4 digits)")
        val confirmInput = pinField("Confirm new PIN")
        root.addView(oldInput, matchWrap(top = 16, bottom = 10))
        root.addView(newInput, matchWrap(bottom = 10))
        root.addView(confirmInput, matchWrap(bottom = 14))

        val saveBtn = bigButton("Save PIN", true)
        saveBtn.setOnClickListener {
            val old = oldInput.text.toString().trim()
            val new = newInput.text.toString().trim()
            val confirm = confirmInput.text.toString().trim()
            when {
                pinHash(old) != storedLockHash() -> toast("Old PIN is wrong")
                new.length < 4 || !new.all { it.isDigit() } ->
                    toast("New PIN must be at least 4 digits")
                new != confirm -> toast("New PINs do not match")
                else -> {
                    prefs.edit().putString("lock_pin_hash", pinHash(new)).apply()
                    toast("PIN changed")
                    showHome()
                }
            }
        }
        root.addView(saveBtn, matchWrap(bottom = 12))
        setContentView(root)
    }

    // ================= HOME =================

    private fun showHome() {
        screen = "home"
        uiHandler.removeCallbacks(hostPoll)
        val root = column()
        root.gravity = Gravity.CENTER_HORIZONTAL
        root.setPadding(dp(24), dp(48), dp(24), dp(24))

        root.addView(label("DEVICE SYNC", 34f, TEXT, true).apply {
            gravity = Gravity.CENTER
        })
        root.addView(label("Camera + Screen Share", 15f, MUTED, false).apply {
            gravity = Gravity.CENTER
            setPadding(0, dp(6), 0, dp(48))
        })

        val shareBtn = bigButton("Share This Phone", true)
        shareBtn.setOnClickListener { showHost() }
        root.addView(shareBtn, matchWrap(bottom = 16))

        val watchBtn = bigButton("Watch a Device", false)
        watchBtn.setOnClickListener { showViewerList() }
        root.addView(watchBtn, matchWrap(bottom = 16))

        val changePinBtn = bigButton("Change PIN", false)
        changePinBtn.setOnClickListener { showChangePin() }
        root.addView(changePinBtn, matchWrap(bottom = 16))

        val lockBtn = bigButton("Lock", false)
        lockBtn.setOnClickListener { showLock() }
        root.addView(lockBtn, matchWrap(bottom = 16))

        if (FrameStore.sharing) {
            root.addView(label("● Sharing is ON", 14f, GREEN, true).apply {
                gravity = Gravity.CENTER
                setPadding(0, dp(12), 0, 0)
            })
        }

        val spacer = View(this)
        root.addView(spacer, LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f))
        root.addView(label("v1.1", 12f, MUTED, false).apply {
            gravity = Gravity.CENTER
        })
        setContentView(root)
    }

    // ================= HOST =================

    private fun showHost() {
        screen = "host"
        val root = column()
        root.setPadding(dp(20), dp(20), dp(20), dp(20))

        root.addView(topBar("Share This Phone") { showHome() })

        val statusCard = card()
        hostStatus = label("Not sharing", 18f, TEXT, true)
        statusCard.addView(hostStatus)
        hostViewers = label("Viewers connected: 0", 14f, MUTED, false)
        hostViewers?.setPadding(0, dp(6), 0, 0)
        statusCard.addView(hostViewers)
        root.addView(statusCard, matchWrap(top = 16, bottom = 12))

        val addrCard = card()
        addrCard.addView(label("ADDRESS", 12f, MUTED, true))
        val addresses = localAddresses()
        if (addresses.isEmpty()) {
            addrCard.addView(label("No network - connect Wi-Fi or Tailscale",
                15f, TEXT, false).apply { setPadding(0, dp(8), 0, 0) })
        } else {
            for ((ip, kind) in addresses) {
                addrCard.addView(label("$ip:${FrameStore.PORT}",
                    17f, TEXT, true).apply { setPadding(0, dp(8), 0, 0) })
                addrCard.addView(label(kind, 13f, MUTED, false))
            }
            if (addresses.none { it.second.contains("Tailscale") }) {
                addrCard.addView(label(
                    "For anywhere access, install Tailscale and sign in",
                    13f, MUTED, false).apply { setPadding(0, dp(10), 0, 0) })
            }
        }
        root.addView(addrCard, matchWrap(bottom = 12))

        val pinCard = card()
        pinCard.addView(label("PIN", 12f, MUTED, true))
        hostPinText = label(ensurePin(), 40f, GOLD, true).apply {
            letterSpacing = 0.25f
            setPadding(0, dp(4), 0, dp(8))
        }
        pinCard.addView(hostPinText)
        val regen = smallButton("New PIN")
        regen.setOnClickListener { regeneratePin() }
        pinCard.addView(regen, wrapWrap())
        root.addView(pinCard, matchWrap(bottom = 20))

        hostStartButton = bigButton("Start Sharing", true)
        hostStartButton?.setOnClickListener {
            if (FrameStore.sharing) stopSharing() else startSharingFlow()
        }
        root.addView(hostStartButton, matchWrap(bottom = 12))

        val blackBtn = bigButton("Black Screen", false)
        blackBtn.setOnClickListener {
            if (FrameStore.sharing) showBlackScreen()
            else toast("Start sharing first")
        }
        root.addView(blackBtn, matchWrap(bottom = 12))

        val scroll = ScrollView(this)
        scroll.setBackgroundColor(BG)
        scroll.addView(root)
        setContentView(scroll)
        refreshHostStatus()
        uiHandler.removeCallbacks(hostPoll)
        uiHandler.post(hostPoll)
    }

    private fun refreshHostStatus() {
        if (FrameStore.sharing) {
            val what = if (FrameStore.screenAvailable) "Camera + Screen live"
                       else "Camera live"
            hostStatus?.text = "● $what"
            hostStatus?.setTextColor(GREEN)
            hostStartButton?.text = "Stop Sharing"
        } else {
            hostStatus?.text = "Not sharing"
            hostStatus?.setTextColor(TEXT)
            hostStartButton?.text = "Start Sharing"
        }
        hostViewers?.text = "Viewers connected: ${FrameStore.viewers.get()}"
    }

    private fun startSharingFlow() {
        val needed = mutableListOf<String>()
        if (checkSelfPermission(Manifest.permission.CAMERA) !=
            PackageManager.PERMISSION_GRANTED) {
            needed.add(Manifest.permission.CAMERA)
        }
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) !=
            PackageManager.PERMISSION_GRANTED) {
            needed.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        if (needed.isNotEmpty()) {
            requestPermissions(needed.toTypedArray(), REQ_PERMISSIONS)
        } else {
            askScreenConsent()
        }
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_PERMISSIONS) {
            if (checkSelfPermission(Manifest.permission.CAMERA) ==
                PackageManager.PERMISSION_GRANTED) {
                askScreenConsent()
            } else {
                toast("Camera permission needed")
            }
        }
    }

    private fun askScreenConsent() {
        val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE)
            as MediaProjectionManager
        @Suppress("DEPRECATION")
        startActivityForResult(manager.createScreenCaptureIntent(), REQ_PROJECTION)
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != REQ_PROJECTION) return
        val serviceIntent = Intent(this, ShareService::class.java)
        if (resultCode == RESULT_OK && data != null) {
            serviceIntent.putExtra(ShareService.EXTRA_RESULT_CODE, resultCode)
            serviceIntent.putExtra(ShareService.EXTRA_RESULT_DATA, data)
        } else {
            toast("Screen not allowed - camera only")
        }
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(serviceIntent)
        else startService(serviceIntent)
        toast("Sharing started")
        uiHandler.postDelayed({ refreshHostStatus() }, 800)
    }

    private fun stopSharing() {
        val stop = Intent(this, ShareService::class.java)
            .setAction(ShareService.ACTION_STOP)
        startService(stop)
        toast("Sharing stopped")
        uiHandler.postDelayed({ refreshHostStatus() }, 800)
    }

    // ================= BLACK SCREEN =================

    private fun showBlackScreen() {
        screen = "black"
        uiHandler.removeCallbacks(hostPoll)
        savedBrightness = window.attributes.screenBrightness
        val attrs = window.attributes
        attrs.screenBrightness = 0.01f
        window.attributes = attrs
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)

        val root = FrameLayout(this)
        root.setBackgroundColor(Color.BLACK)
        val hint = label("Tap to exit", 12f, Color.parseColor("#222222"), false)
        val lp = FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.WRAP_CONTENT,
            FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.CENTER)
        root.addView(hint, lp)
        root.setOnClickListener { exitBlackScreen() }
        setContentView(root)
    }

    private fun exitBlackScreen() {
        val attrs = window.attributes
        attrs.screenBrightness = savedBrightness
        window.attributes = attrs
        window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        showHost()
    }

    // ================= VIEWER LIST =================

    private data class Device(val name: String, val ip: String, val pin: String)

    private fun savedDevices(): MutableList<Device> {
        val raw = prefs.getString("devices", "") ?: ""
        val list = mutableListOf<Device>()
        for (line in raw.lines()) {
            val parts = line.split("|")
            if (parts.size == 3 && parts[1].isNotBlank()) {
                list.add(Device(parts[0], parts[1], parts[2]))
            }
        }
        return list
    }

    private fun saveDevices(list: List<Device>) {
        val raw = list.joinToString("\n") { "${it.name}|${it.ip}|${it.pin}" }
        prefs.edit().putString("devices", raw).apply()
    }

    private fun showViewerList() {
        screen = "viewer"
        uiHandler.removeCallbacks(hostPoll)
        val root = column()
        root.setPadding(dp(20), dp(20), dp(20), dp(20))
        root.addView(topBar("Watch a Device") { showHome() })
        root.addView(label(
            "From anywhere, use the host's Tailscale (100.x) address",
            13f, MUTED, false).apply { setPadding(0, dp(10), 0, 0) })

        val nameInput = input("Name (e.g. My Phone)", false)
        val ipInput = input("Host IP (e.g. 192.168.1.5)", false)
        val pinInput = input("PIN", true)
        root.addView(nameInput, matchWrap(top = 16, bottom = 10))
        root.addView(ipInput, matchWrap(bottom = 10))
        root.addView(pinInput, matchWrap(bottom = 14))

        val connectBtn = bigButton("Connect", true)
        connectBtn.setOnClickListener {
            val ip = ipInput.text.toString().trim()
            val pin = pinInput.text.toString().trim()
            var name = nameInput.text.toString().trim()
                .replace("|", " ").replace("\n", " ")
            if (ip.isEmpty() || pin.isEmpty()) {
                toast("IP and PIN needed")
                return@setOnClickListener
            }
            if (name.isEmpty()) name = ip
            val devices = savedDevices()
            devices.removeAll { it.ip == ip }
            devices.add(0, Device(name, ip, pin))
            saveDevices(devices)
            connectViewer(name, ip, pin)
        }
        root.addView(connectBtn, matchWrap(bottom = 20))

        val devices = savedDevices()
        if (devices.isNotEmpty()) {
            root.addView(label("SAVED DEVICES", 12f, MUTED, true))
            for (device in devices) {
                val row = LinearLayout(this)
                row.orientation = LinearLayout.HORIZONTAL
                row.gravity = Gravity.CENTER_VERTICAL
                row.background = rounded(SURFACE, 14, BORDER)
                row.setPadding(dp(16), dp(12), dp(8), dp(12))

                val texts = column()
                texts.addView(label(device.name, 16f, TEXT, true))
                texts.addView(label(device.ip, 13f, MUTED, false))
                row.addView(texts, LinearLayout.LayoutParams(0,
                    LinearLayout.LayoutParams.WRAP_CONTENT, 1f))

                val delete = smallButton("✕")
                delete.setOnClickListener {
                    val updated = savedDevices()
                    updated.removeAll { it.ip == device.ip && it.name == device.name }
                    saveDevices(updated)
                    showViewerList()
                }
                row.addView(delete, wrapWrap())
                row.setOnClickListener {
                    connectViewer(device.name, device.ip, device.pin)
                }
                root.addView(row, matchWrap(top = 10))
            }
        }

        val scroll = ScrollView(this)
        scroll.setBackgroundColor(BG)
        scroll.addView(root)
        setContentView(scroll)
    }

    // ================= VIEWER LIVE =================

    private fun connectViewer(name: String, ip: String, pin: String) {
        viewerName = name
        viewerIp = ip
        viewerPin = pin
        viewerSource = "camera"
        rotationDeg = 0
        torchState = false
        screen = "live"

        val root = FrameLayout(this)
        root.setBackgroundColor(Color.BLACK)

        liveImage = ImageView(this)
        liveImage?.scaleType = ImageView.ScaleType.FIT_CENTER
        root.addView(liveImage, FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.MATCH_PARENT))

        // Top bar
        val top = LinearLayout(this)
        top.orientation = LinearLayout.HORIZONTAL
        top.gravity = Gravity.CENTER_VERTICAL
        top.setBackgroundColor(Color.argb(160, 10, 10, 12))
        top.setPadding(dp(10), dp(8), dp(10), dp(8))
        val back = smallButton("‹ Back")
        back.setOnClickListener { stopViewer(); showViewerList() }
        top.addView(back, wrapWrap())
        liveStatus = label("Connecting to $name...", 14f, TEXT, false)
        liveStatus?.setPadding(dp(12), 0, 0, 0)
        top.addView(liveStatus, LinearLayout.LayoutParams(0,
            LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        root.addView(top, FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.TOP))

        // Bottom controls
        val bar = LinearLayout(this)
        bar.orientation = LinearLayout.HORIZONTAL
        bar.setBackgroundColor(Color.argb(160, 10, 10, 12))
        bar.setPadding(dp(8), dp(8), dp(8), dp(8))

        cameraBtn = smallButton("Camera")
        screenBtn = smallButton("Screen")
        frontBtn = smallButton("Front")
        backBtn = smallButton("Back")
        torchBtn = smallButton("Torch")
        val rotateBtn = smallButton("Rotate")
        val snapBtn = smallButton("Snapshot")

        cameraBtn?.setOnClickListener { switchSource("camera") }
        screenBtn?.setOnClickListener { switchSource("screen") }
        frontBtn?.setOnClickListener {
            sendControl("front"); highlightFacing(true)
        }
        backBtn?.setOnClickListener {
            sendControl("back"); highlightFacing(false)
        }
        torchBtn?.setOnClickListener {
            torchState = !torchState
            sendControl(if (torchState) "torch_on" else "torch_off")
            styleToggle(torchBtn, torchState)
        }
        rotateBtn.setOnClickListener {
            rotationDeg = (rotationDeg + 90) % 360
            toast("Rotation $rotationDeg°")
        }
        snapBtn.setOnClickListener { saveSnapshot() }

        for (b in listOf(cameraBtn, screenBtn, frontBtn, backBtn,
                         torchBtn, rotateBtn, snapBtn)) {
            if (b != null) bar.addView(b, wrapWrap(right = 8))
        }
        val barScroll = HorizontalScrollView(this)
        barScroll.isHorizontalScrollBarEnabled = false
        barScroll.addView(bar)
        root.addView(barScroll, FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM))

        setContentView(root)
        styleToggle(cameraBtn, true)
        styleToggle(screenBtn, false)
        highlightFacing(false)
        styleToggle(torchBtn, false)

        viewerActive = true
        Thread({ streamLoop() }, "gabbar-cam-viewer").apply { isDaemon = true }.start()
    }

    private fun switchSource(source: String) {
        if (viewerSource == source) return
        viewerSource = source
        styleToggle(cameraBtn, source == "camera")
        styleToggle(screenBtn, source == "screen")
        setLiveStatus("Switching to $source...")
        // Dropping the connection makes the loop reconnect with new source.
        try { liveConnection?.disconnect() } catch (e: Exception) { }
    }

    private fun highlightFacing(front: Boolean) {
        styleToggle(frontBtn, front)
        styleToggle(backBtn, !front)
    }

    private fun styleToggle(button: Button?, on: Boolean) {
        if (button == null) return
        if (on) {
            button.background = rounded(GOLD, 999, GOLD)
            button.setTextColor(BG)
        } else {
            button.background = rounded(SURFACE, 999, BORDER)
            button.setTextColor(TEXT)
        }
    }

    private fun stopViewer() {
        viewerActive = false
        try { liveConnection?.disconnect() } catch (e: Exception) { }
    }

    private fun setLiveStatus(text: String) {
        runOnUiThread { if (screen == "live") liveStatus?.text = text }
    }

    private fun streamLoop() {
        while (viewerActive) {
            var connection: HttpURLConnection? = null
            try {
                val url = URL("http://$viewerIp:${FrameStore.PORT}/stream" +
                    "?pin=$viewerPin&source=$viewerSource")
                connection = url.openConnection() as HttpURLConnection
                connection.connectTimeout = 5000
                connection.readTimeout = 15000
                connection.useCaches = false
                liveConnection = connection
                val code = connection.responseCode
                if (code == 401) {
                    setLiveStatus("Wrong PIN")
                    Thread.sleep(3000)
                    continue
                }
                if (code != 200) {
                    setLiveStatus("Host error $code - retrying...")
                    Thread.sleep(2000)
                    continue
                }
                setLiveStatus("● Live - $viewerName ($viewerSource)")
                readMjpeg(connection)
            } catch (e: Exception) {
                if (viewerActive) {
                    setLiveStatus("Reconnecting...")
                    try { Thread.sleep(2000) } catch (ie: Exception) { }
                }
            } finally {
                try { connection?.disconnect() } catch (e: Exception) { }
            }
        }
    }

    /** Parse JPEG frames out of the multipart stream by SOI/EOI markers. */
    private fun readMjpeg(connection: HttpURLConnection) {
        val input = connection.inputStream
        val chunk = ByteArray(16384)
        var acc = ByteArray(0)
        while (viewerActive) {
            val read = input.read(chunk)
            if (read < 0) break
            if (read == 0) continue
            val merged = ByteArray(acc.size + read)
            System.arraycopy(acc, 0, merged, 0, acc.size)
            System.arraycopy(chunk, 0, merged, acc.size, read)
            acc = merged
            if (acc.size > 4 * 1024 * 1024) acc = ByteArray(0)

            while (true) {
                val soi = indexOfMarker(acc, 0xD8)
                if (soi < 0) {
                    // Keep a possible trailing 0xFF for the next chunk.
                    acc = if (acc.isNotEmpty() &&
                        acc[acc.size - 1] == 0xFF.toByte()) {
                        byteArrayOf(0xFF.toByte())
                    } else ByteArray(0)
                    break
                }
                val eoi = indexOfMarker(acc, 0xD9, soi + 2)
                if (eoi < 0) {
                    if (soi > 0) acc = acc.copyOfRange(soi, acc.size)
                    break
                }
                val frame = acc.copyOfRange(soi, eoi + 2)
                acc = if (eoi + 2 < acc.size) {
                    acc.copyOfRange(eoi + 2, acc.size)
                } else ByteArray(0)
                showFrame(frame)
            }
        }
    }

    private fun indexOfMarker(data: ByteArray, second: Int, from: Int = 0): Int {
        var i = from
        while (i < data.size - 1) {
            if (data[i] == 0xFF.toByte() && data[i + 1] == second.toByte()) {
                return i
            }
            i++
        }
        return -1
    }

    private fun showFrame(jpeg: ByteArray) {
        var bitmap = BitmapFactory.decodeByteArray(jpeg, 0, jpeg.size) ?: return
        if (rotationDeg != 0) {
            val matrix = Matrix()
            matrix.postRotate(rotationDeg.toFloat())
            bitmap = Bitmap.createBitmap(
                bitmap, 0, 0, bitmap.width, bitmap.height, matrix, true)
        }
        lastBitmap = bitmap
        runOnUiThread {
            if (screen == "live") liveImage?.setImageBitmap(bitmap)
        }
    }

    private fun sendControl(action: String) {
        Thread({
            try {
                val url = URL("http://$viewerIp:${FrameStore.PORT}/control" +
                    "?pin=$viewerPin&action=$action")
                val conn = url.openConnection() as HttpURLConnection
                conn.connectTimeout = 4000
                conn.readTimeout = 4000
                conn.responseCode
                conn.disconnect()
            } catch (e: Exception) { }
        }).apply { isDaemon = true }.start()
    }

    private fun saveSnapshot() {
        val bitmap = lastBitmap
        if (bitmap == null) {
            toast("No frame yet")
            return
        }
        Thread({
            var saved = false
            try {
                val name = "DeviceSync_${System.currentTimeMillis()}.jpg"
                if (Build.VERSION.SDK_INT >= 29) {
                    val values = ContentValues().apply {
                        put(MediaStore.Images.Media.DISPLAY_NAME, name)
                        put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
                        put(MediaStore.Images.Media.RELATIVE_PATH,
                            Environment.DIRECTORY_PICTURES + "/DeviceSync")
                    }
                    val uri: Uri? = contentResolver.insert(
                        MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                    if (uri != null) {
                        contentResolver.openOutputStream(uri)?.use { out ->
                            bitmap.compress(Bitmap.CompressFormat.JPEG, 90, out)
                        }
                        saved = true
                    }
                } else {
                    val dir = getExternalFilesDir(Environment.DIRECTORY_PICTURES)
                    if (dir != null) {
                        FileOutputStream(File(dir, name)).use { out ->
                            bitmap.compress(Bitmap.CompressFormat.JPEG, 90, out)
                        }
                        saved = true
                    }
                }
            } catch (e: Exception) { }
            runOnUiThread {
                toast(if (saved) "Snapshot saved to Pictures/DeviceSync"
                      else "Snapshot failed")
            }
        }).apply { isDaemon = true }.start()
    }

    // ================= NETWORK =================

    private fun localAddresses(): List<Pair<String, String>> {
        val result = mutableListOf<Pair<String, String>>()
        try {
            val interfaces = NetworkInterface.getNetworkInterfaces()
            while (interfaces.hasMoreElements()) {
                val iface = interfaces.nextElement()
                if (!iface.isUp || iface.isLoopback) continue
                val addrs = iface.inetAddresses
                while (addrs.hasMoreElements()) {
                    val addr = addrs.nextElement()
                    if (addr is Inet4Address && !addr.isLoopbackAddress) {
                        val ip = addr.hostAddress ?: continue
                        val kind = when {
                            ip.startsWith("100.") -> "Anywhere (Tailscale)"
                            ip.startsWith("192.168.") || ip.startsWith("10.") ||
                                ip.startsWith("172.") -> "Same Wi-Fi"
                            else -> iface.displayName ?: ""
                        }
                        result.add(ip to kind)
                    }
                }
            }
        } catch (e: Exception) { }
        // Tailscale (anywhere) first, then same Wi-Fi.
        return result.sortedBy {
            if (it.second.contains("Tailscale")) 0 else 1
        }
    }

    // ================= UI HELPERS =================

    private fun dp(value: Int): Int =
        (value * resources.displayMetrics.density).toInt()

    private fun column(): LinearLayout {
        val layout = LinearLayout(this)
        layout.orientation = LinearLayout.VERTICAL
        layout.setBackgroundColor(BG)
        return layout
    }

    private fun card(): LinearLayout {
        val layout = LinearLayout(this)
        layout.orientation = LinearLayout.VERTICAL
        layout.background = rounded(SURFACE, 16, BORDER)
        layout.setPadding(dp(16), dp(14), dp(16), dp(14))
        return layout
    }

    private fun label(text: String, size: Float, color: Int, bold: Boolean): TextView {
        val view = TextView(this)
        view.text = text
        view.textSize = size
        view.setTextColor(color)
        if (bold) view.typeface = Typeface.DEFAULT_BOLD
        return view
    }

    private fun rounded(fill: Int, radiusDp: Int, stroke: Int): GradientDrawable {
        val drawable = GradientDrawable()
        drawable.setColor(fill)
        drawable.cornerRadius = dp(radiusDp).toFloat()
        drawable.setStroke(dp(1), stroke)
        return drawable
    }

    private fun bigButton(text: String, filled: Boolean): Button {
        val button = Button(this)
        button.text = text
        button.textSize = 17f
        button.isAllCaps = false
        button.typeface = Typeface.DEFAULT_BOLD
        button.setPadding(dp(16), dp(16), dp(16), dp(16))
        if (filled) {
            button.background = rounded(GOLD, 16, GOLD)
            button.setTextColor(BG)
        } else {
            button.background = rounded(SURFACE, 16, BORDER)
            button.setTextColor(TEXT)
        }
        return button
    }

    private fun smallButton(text: String): Button {
        val button = Button(this)
        button.text = text
        button.textSize = 14f
        button.isAllCaps = false
        button.setPadding(dp(16), dp(8), dp(16), dp(8))
        button.background = rounded(SURFACE, 999, BORDER)
        button.setTextColor(TEXT)
        button.minHeight = 0
        button.minimumHeight = 0
        return button
    }

    private fun input(hint: String, numeric: Boolean): EditText {
        val edit = EditText(this)
        edit.hint = hint
        edit.setHintTextColor(MUTED)
        edit.setTextColor(TEXT)
        edit.textSize = 16f
        edit.isSingleLine = true
        edit.background = rounded(SURFACE, 14, BORDER)
        edit.setPadding(dp(16), dp(14), dp(16), dp(14))
        edit.inputType = if (numeric) InputType.TYPE_CLASS_NUMBER
                         else InputType.TYPE_CLASS_TEXT
        return edit
    }

    private fun topBar(title: String, onBack: () -> Unit): LinearLayout {
        val bar = LinearLayout(this)
        bar.orientation = LinearLayout.HORIZONTAL
        bar.gravity = Gravity.CENTER_VERTICAL
        val back = smallButton("‹ Back")
        back.setOnClickListener { onBack() }
        bar.addView(back, wrapWrap())
        val titleView = label(title, 22f, TEXT, true)
        titleView.setPadding(dp(14), 0, 0, 0)
        bar.addView(titleView)
        return bar
    }

    private fun matchWrap(top: Int = 0, bottom: Int = 0):
        LinearLayout.LayoutParams {
        val params = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT,
            LinearLayout.LayoutParams.WRAP_CONTENT)
        params.topMargin = dp(top)
        params.bottomMargin = dp(bottom)
        return params
    }

    private fun wrapWrap(right: Int = 0): LinearLayout.LayoutParams {
        val params = LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.WRAP_CONTENT,
            LinearLayout.LayoutParams.WRAP_CONTENT)
        params.rightMargin = dp(right)
        return params
    }

    private fun toast(message: String) {
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show()
    }
}
