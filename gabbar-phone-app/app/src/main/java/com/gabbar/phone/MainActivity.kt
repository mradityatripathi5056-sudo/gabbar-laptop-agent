package com.gabbar.phone

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.text.InputType
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread
import kotlin.math.abs

/**
 * Gabbar phone app v3 - ek screen, sab saath.
 *
 * AI Agent tab: patli status line, chips, chat, mic + input.
 * Live Control tab (poora native, WebView nahi, scroll nahi):
 *   upar live laptop screen (tap = click, long-press = right click),
 *   uske just neeche touchpad (drag = mouse, tap = click,
 *   do ungli = scroll), click/scroll buttons, aur neeche chipki
 *   keyboard bar (type + Enter/Backspace/Esc/Tab).
 *
 * Connect: Wi-Fi IP / Tailscale 100.x IP (http, port 8765) ya
 * poora HTTPS link. Pairing code X-Gabbar-Token header se jaata hai.
 */
class MainActivity : Activity() {

    private val prefs by lazy { getSharedPreferences("gabbar", Context.MODE_PRIVATE) }
    private val handler = Handler(Looper.getMainLooper())

    private var baseUrl = ""
    private var token = ""
    private var online: Boolean? = null
    private var mainVisible = false
    private var controlVisible = false
    private var resumed = false
    private var pollInFlight = false
    private var screenInFlight = false
    private var laptopName = "Laptop"
    private var statusLine = ""

    private var agentPane: View? = null
    private var controlPane: View? = null
    private var agentTabBtn: Button? = null
    private var controlTabBtn: Button? = null
    private var headerStatus: TextView? = null
    private var agentStatus: TextView? = null
    private var controlStatus: TextView? = null
    private var chatBox: LinearLayout? = null
    private var chatScroll: ScrollView? = null
    private var commandInput: EditText? = null
    private var micButton: Button? = null
    private var voiceStatus: TextView? = null
    private var screenView: ImageView? = null

    private var speech: SpeechRecognizer? = null
    private var listening = false

    private val black = Color.parseColor("#070709")
    private val surface = Color.parseColor("#13131B")
    private val surface2 = Color.parseColor("#1C1C28")
    private val stroke = Color.parseColor("#2E2E40")
    private val gold = Color.parseColor("#F5C518")
    private val textColor = Color.parseColor("#F4F4F8")
    private val muted = Color.parseColor("#9A9AB0")
    private val green = Color.parseColor("#2ECC71")
    private val red = Color.parseColor("#E74C3C")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        baseUrl = prefs.getString(KEY_URL, "") ?: ""
        token = prefs.getString(KEY_TOKEN, "") ?: ""
        if (baseUrl.isNotBlank() && token.isNotBlank()) showMain() else showSetup()
    }

    override fun onResume() {
        super.onResume()
        resumed = true
        if (mainVisible) {
            pollStatus(); schedulePoll()
            if (controlVisible) scheduleScreen()
        }
    }

    override fun onPause() {
        resumed = false
        handler.removeCallbacks(pollRunnable)
        handler.removeCallbacks(screenRunnable)
        super.onPause()
    }

    override fun onDestroy() {
        mainVisible = false
        handler.removeCallbacks(pollRunnable)
        handler.removeCallbacks(screenRunnable)
        stopListening()
        super.onDestroy()
    }

    // ============================================================ setup
    private fun showSetup() {
        mainVisible = false
        controlVisible = false
        handler.removeCallbacks(pollRunnable)
        handler.removeCallbacks(screenRunnable)
        stopListening()

        val root = column(black).apply { setPadding(dp(22), dp(36), dp(22), dp(22)) }
        root.addView(ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(84), dp(84)).apply {
                gravity = Gravity.CENTER_HORIZONTAL
            }
        })
        root.addView(label("Gabbar", 30f, textColor, bold = true, center = true))
        root.addView(label("Laptop ka address aur pairing code daalo", 14f, muted, center = true))
        root.addView(spacer(18))

        val addressInput = input(
            "192.168.1.5  ya  100.64.57.72  ya  https://...",
            prefs.getString(KEY_ADDRESS, "") ?: "",
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        )
        val codeInput = input(
            "Pairing code",
            prefs.getString(KEY_TOKEN, "") ?: "",
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS
        )
        root.addView(label("Address", 13f, gold, bold = true))
        root.addView(addressInput)
        root.addView(spacer(10))
        root.addView(label("Pairing code", 13f, gold, bold = true))
        root.addView(codeInput)
        val status = label("", 13f, muted).apply { setPadding(0, dp(10), 0, dp(4)) }
        root.addView(status)

        val connect = goldButton("Connect karo")
        connect.setOnClickListener {
            val raw = addressInput.text.toString().trim()
            val parsed = parseAddress(raw)
            val code = codeInput.text.toString().trim().uppercase()
            when {
                parsed == null -> status.text =
                    "Address samajh nahi aaya. 192.168... / 100.... / https:// link daalo."
                code.length < 6 -> status.text = "Pairing code daalo, laptop page par dikhta hai."
                else -> {
                    status.text = "Connect ho raha hai..."
                    connect.isEnabled = false
                    testConnection(parsed, code) { ok, msg ->
                        connect.isEnabled = true
                        if (ok) {
                            prefs.edit().putString(KEY_ADDRESS, raw)
                                .putString(KEY_URL, parsed).putString(KEY_TOKEN, code).apply()
                            baseUrl = parsed; token = code; online = null
                            showMain()
                        } else status.text = msg
                    }
                }
            }
        }
        root.addView(connect)
        setContentView(root)
    }

    private fun showSettings() {
        val root = column(black).apply { setPadding(dp(22), dp(30), dp(22), dp(22)) }
        root.addView(label("Settings", 24f, textColor, bold = true))
        root.addView(label("Address: " + (prefs.getString(KEY_ADDRESS, "") ?: ""), 14f, muted))
        root.addView(spacer(16))
        root.addView(goldButton("Address / code badlo").apply {
            setOnClickListener { showSetup() }
        })
        root.addView(spacer(10))
        root.addView(ghostButton("Disconnect (sab bhool jao)").apply {
            setOnClickListener {
                prefs.edit().clear().apply()
                baseUrl = ""; token = ""; online = null
                showSetup()
            }
        })
        root.addView(spacer(10))
        root.addView(ghostButton("Wapas").apply { setOnClickListener { showMain() } })
        setContentView(root)
    }

    // ============================================================ main
    private fun showMain() {
        mainVisible = true
        val root = column(black)

        val header = row().apply {
            setPadding(dp(12), dp(8), dp(12), dp(4))
            gravity = Gravity.CENTER_VERTICAL
        }
        header.addView(ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(36), dp(36))
        })
        val titleBox = column(Color.TRANSPARENT).apply {
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f)
            setPadding(dp(10), 0, 0, 0)
        }
        titleBox.addView(label("Gabbar AI Agent", 17f, textColor, bold = true))
        headerStatus = label("Connect ho raha hai...", 12f, muted)
        titleBox.addView(headerStatus)
        header.addView(titleBox)
        header.addView(smallButton("⚙") { showSettings() })
        root.addView(header)

        val tabs = row().apply { setPadding(dp(12), dp(4), dp(12), dp(8)) }
        agentTabBtn = tabButton("🤖 AI Agent") { showPane(true) }
        controlTabBtn = tabButton("🖥 Live Control") { showPane(false) }
        tabs.addView(agentTabBtn, LinearLayout.LayoutParams(0, dp(46), 1f).apply {
            marginEnd = dp(8)
        })
        tabs.addView(controlTabBtn, LinearLayout.LayoutParams(0, dp(46), 1f))
        root.addView(tabs)

        agentPane = buildAgentPane()
        controlPane = buildControlPane()
        root.addView(agentPane, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(controlPane, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        showPane(true)
        pollStatus(); schedulePoll()
    }

    private fun showPane(agent: Boolean) {
        controlVisible = !agent
        agentPane?.visibility = if (agent) View.VISIBLE else View.GONE
        controlPane?.visibility = if (agent) View.GONE else View.VISIBLE
        styleTab(agentTabBtn, agent)
        styleTab(controlTabBtn, !agent)
        if (controlVisible) {
            fetchScreen(); scheduleScreen()
        } else handler.removeCallbacks(screenRunnable)
    }

    private fun tabButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text; textSize = 15f; isAllCaps = false
        setOnClickListener { onClick() }
    }

    private fun styleTab(button: Button?, selected: Boolean) {
        button ?: return
        button.background = GradientDrawable().apply {
            cornerRadius = dp(14).toFloat()
            setColor(if (selected) gold else surface2)
            setStroke(dp(1), if (selected) gold else stroke)
        }
        button.setTextColor(if (selected) Color.BLACK else textColor)
        button.typeface = Typeface.create(Typeface.DEFAULT, if (selected) Typeface.BOLD else Typeface.NORMAL)
    }

    // ============================================================ AI tab
    private fun buildAgentPane(): View {
        val pane = column(Color.TRANSPARENT).apply { setPadding(dp(12), 0, dp(12), dp(10)) }

        agentStatus = label("", 13f, muted).apply {
            background = cardDrawable()
            setPadding(dp(12), dp(8), dp(12), dp(8))
            maxLines = 1
        }
        pane.addView(agentStatus)
        pane.addView(spacer(8))

        val chips = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        listOf(
            "👀 Screen padho" to "screen padho",
            "📸 Screenshot" to "screenshot lo",
            "🌐 Chrome" to "chrome kholo",
            "▶️ YouTube" to "youtube kholo",
            "🔊 Volume +" to "volume badhao",
            "🔉 Volume −" to "volume kam karo",
            "⏎ Enter" to "Gabbar enter",
            "🔒 Lock" to "laptop lock karo"
        ).forEach { (labelText, command) ->
            chips.addView(chipButton(labelText) { sendCommand(command) })
        }
        pane.addView(HorizontalScrollView(this).apply {
            isHorizontalScrollBarEnabled = false
            addView(chips)
        })
        pane.addView(spacer(8))

        chatBox = column(Color.TRANSPARENT)
        chatScroll = ScrollView(this).apply {
            isFillViewport = true
            addView(chatBox)
        }
        pane.addView(chatScroll, LinearLayout.LayoutParams(-1, 0, 1f))
        addBubble("Bolo bhai, kya karna hai laptop par?", false)

        voiceStatus = label("", 12f, muted).apply { visibility = View.GONE }
        pane.addView(voiceStatus)

        val bottom = row().apply { gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(6), 0, 0) }
        micButton = Button(this).apply {
            text = "🎤"; textSize = 20f; isAllCaps = false
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL; setColor(gold)
            }
            setTextColor(Color.BLACK)
            layoutParams = LinearLayout.LayoutParams(dp(56), dp(56))
            setOnClickListener { toggleListening() }
        }
        bottom.addView(micButton)
        commandInput = input("Gabbar ko bolo...", "", InputType.TYPE_CLASS_TEXT).apply {
            layoutParams = LinearLayout.LayoutParams(0, dp(56), 1f).apply {
                marginStart = dp(8); marginEnd = dp(8)
            }
            imeOptions = EditorInfo.IME_ACTION_SEND
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_SEND) { submitTypedCommand(); true } else false
            }
        }
        bottom.addView(commandInput)
        bottom.addView(goldButton("Bhejo").apply {
            layoutParams = LinearLayout.LayoutParams(dp(84), dp(56))
            setOnClickListener { submitTypedCommand() }
        })
        pane.addView(bottom)
        return pane
    }

    private fun chipButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text; textSize = 13f; isAllCaps = false
        setTextColor(textColor)
        background = GradientDrawable().apply {
            cornerRadius = dp(20).toFloat(); setColor(surface2); setStroke(dp(1), stroke)
        }
        layoutParams = LinearLayout.LayoutParams(-2, dp(40)).apply { marginEnd = dp(8) }
        setPadding(dp(14), 0, dp(14), 0)
        setOnClickListener { onClick() }
    }

    private fun submitTypedCommand() {
        val text = commandInput?.text?.toString()?.trim().orEmpty()
        if (text.isEmpty()) return
        commandInput?.setText("")
        sendCommand(text)
    }

    private fun addBubble(text: String, mine: Boolean): TextView {
        val bubble = label(text, 15f, if (mine) Color.BLACK else textColor).apply {
            background = GradientDrawable().apply {
                cornerRadius = dp(16).toFloat()
                setColor(if (mine) gold else surface2)
                if (!mine) setStroke(dp(1), stroke)
            }
            setPadding(dp(14), dp(10), dp(14), dp(10))
            layoutParams = LinearLayout.LayoutParams(-2, -2).apply {
                gravity = if (mine) Gravity.END else Gravity.START
                topMargin = dp(4); bottomMargin = dp(4)
                if (mine) marginStart = dp(48) else marginEnd = dp(48)
            }
        }
        chatBox?.addView(bubble)
        scrollChatToBottom()
        return bubble
    }

    private fun scrollChatToBottom() {
        handler.post { chatScroll?.fullScroll(View.FOCUS_DOWN) }
    }

    private fun addConfirmBubble(reply: String, pendingId: String) {
        addBubble(reply, false)
        val rowView = row().apply {
            layoutParams = LinearLayout.LayoutParams(-2, -2).apply {
                topMargin = dp(2); bottomMargin = dp(6)
            }
        }
        rowView.addView(goldButton("✅ Haan, karo").apply {
            layoutParams = LinearLayout.LayoutParams(-2, dp(44)).apply { marginEnd = dp(8) }
            setOnClickListener {
                rowView.visibility = View.GONE
                confirmPending(pendingId)
            }
        })
        rowView.addView(ghostButton("Rehne do").apply {
            layoutParams = LinearLayout.LayoutParams(-2, dp(44))
            setOnClickListener { rowView.visibility = View.GONE }
        })
        chatBox?.addView(rowView)
        scrollChatToBottom()
    }

    // ============================================================ Live Control
    private fun buildControlPane(): View {
        val pane = column(Color.TRANSPARENT).apply { setPadding(dp(10), 0, dp(10), dp(8)) }

        controlStatus = label("", 12f, muted).apply { maxLines = 1 }
        pane.addView(controlStatus)
        pane.addView(spacer(4))

        // Live screen: tap = click, long-press = right click
        screenView = ImageView(this).apply {
            scaleType = ImageView.ScaleType.FIT_CENTER
            setBackgroundColor(Color.BLACK)
            background = GradientDrawable().apply {
                cornerRadius = dp(12).toFloat(); setColor(Color.BLACK); setStroke(dp(1), stroke)
            }
            contentDescription = "Laptop ki live screen"
        }
        attachScreenTouch(screenView!!)
        pane.addView(screenView, LinearLayout.LayoutParams(-1, 0, 3.2f))
        pane.addView(spacer(6))

        // Touchpad: drag = mouse, tap = click, do ungli = scroll
        val pad = TextView(this).apply {
            text = "🖱 Touchpad — ungli ghumao, tap = click, do ungli = scroll"
            textSize = 13f; setTextColor(muted); gravity = Gravity.CENTER
            background = GradientDrawable().apply {
                cornerRadius = dp(12).toFloat(); setColor(surface); setStroke(dp(1), stroke)
            }
        }
        attachPadTouch(pad)
        pane.addView(pad, LinearLayout.LayoutParams(-1, 0, 1.6f))
        pane.addView(spacer(6))

        val clickRow = row()
        clickRow.addView(controlButton("Left click") { apiAction("click", "left") }, weightParams())
        clickRow.addView(controlButton("Right click") { apiAction("click", "right") }, weightParams())
        clickRow.addView(controlButton("⬆ Scroll") { apiAction("scroll", "", JSONObject().put("amount", 480)) }, weightParams())
        clickRow.addView(controlButton("⬇ Scroll") { apiAction("scroll", "", JSONObject().put("amount", -480)) }, weightParams(last = true))
        pane.addView(clickRow)
        pane.addView(spacer(6))

        // Keyboard bar: type + bhejo
        val typeRow = row().apply { gravity = Gravity.CENTER_VERTICAL }
        val typeInput = input("Laptop par likho...", "", InputType.TYPE_CLASS_TEXT).apply {
            layoutParams = LinearLayout.LayoutParams(0, dp(48), 1f).apply { marginEnd = dp(8) }
            imeOptions = EditorInfo.IME_ACTION_SEND
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_SEND) {
                    sendTyped(this); true
                } else false
            }
        }
        typeRow.addView(typeInput)
        typeRow.addView(goldButton("Likho").apply {
            layoutParams = LinearLayout.LayoutParams(dp(84), dp(48))
            setOnClickListener { sendTyped(typeInput) }
        })
        pane.addView(typeRow)
        pane.addView(spacer(6))

        val keyRow = row()
        listOf(
            "Enter" to "enter", "⌫" to "backspace", "Esc" to "esc",
            "Tab" to "tab", "Copy" to "ctrl+c", "Paste" to "ctrl+v"
        ).forEachIndexed { i, (labelText, key) ->
            keyRow.addView(
                controlButton(labelText) { apiAction("press_key", key) },
                weightParams(last = i == 5)
            )
        }
        pane.addView(keyRow)
        return pane
    }

    private fun sendTyped(input: EditText) {
        val text = input.text.toString()
        if (text.isEmpty()) return
        input.setText("")
        apiAction("type_text", text)
    }

    private fun weightParams(last: Boolean = false): LinearLayout.LayoutParams =
        LinearLayout.LayoutParams(0, dp(44), 1f).apply { if (!last) marginEnd = dp(6) }

    private fun controlButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text; textSize = 13f; isAllCaps = false
        setTextColor(textColor)
        background = GradientDrawable().apply {
            cornerRadius = dp(10).toFloat(); setColor(surface2); setStroke(dp(1), stroke)
        }
        setOnClickListener { onClick() }
    }

    private fun attachScreenTouch(view: ImageView) {
        var downAt = 0L
        var downX = 0f
        var downY = 0f
        view.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downAt = System.currentTimeMillis(); downX = event.x; downY = event.y
                    true
                }
                MotionEvent.ACTION_UP -> {
                    val held = System.currentTimeMillis() - downAt
                    if (abs(event.x - downX) < dp(24) && abs(event.y - downY) < dp(24)) {
                        val pct = imagePct(view, event.x, event.y)
                        if (pct != null) {
                            val extra = JSONObject()
                                .put("x_pct", pct.first).put("y_pct", pct.second)
                            if (held >= 500) extra.put("button", "right")
                            apiAction("click_at", "", extra)
                            handler.postDelayed({ fetchScreen() }, 450)
                        }
                    }
                    v.performClick()
                    true
                }
                else -> true
            }
        }
    }

    /** FIT_CENTER letterbox hata kar asli image par percent nikalo. */
    private fun imagePct(view: ImageView, x: Float, y: Float): Pair<Double, Double>? {
        val d = view.drawable ?: return null
        val iw = d.intrinsicWidth.toFloat()
        val ih = d.intrinsicHeight.toFloat()
        if (iw <= 0 || ih <= 0 || view.width == 0 || view.height == 0) return null
        val scale = minOf(view.width / iw, view.height / ih)
        val dw = iw * scale
        val dh = ih * scale
        val left = (view.width - dw) / 2f
        val top = (view.height - dh) / 2f
        val px = ((x - left) / dw * 100).toDouble()
        val py = ((y - top) / dh * 100).toDouble()
        if (px < 0 || px > 100 || py < 0 || py > 100) return null
        return px to py
    }

    private fun attachPadTouch(pad: View) {
        var lastX = 0f
        var lastY = 0f
        var downAt = 0L
        var moved = 0f
        var accX = 0f
        var accY = 0f
        var lastSent = 0L
        var scrollAcc = 0f
        pad.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    lastX = event.x; lastY = event.y
                    downAt = System.currentTimeMillis(); moved = 0f
                    accX = 0f; accY = 0f; scrollAcc = 0f
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    if (event.pointerCount >= 2) {
                        val dy = event.getY(0) - lastY
                        scrollAcc += dy
                        if (abs(scrollAcc) > dp(28)) {
                            val amount = if (scrollAcc > 0) 360 else -360
                            apiAction("scroll", "", JSONObject().put("amount", amount))
                            scrollAcc = 0f
                        }
                        lastX = event.getX(0); lastY = event.getY(0)
                    } else {
                        val dx = event.x - lastX
                        val dy = event.y - lastY
                        moved += abs(dx) + abs(dy)
                        accX += dx * 1.8f; accY += dy * 1.8f
                        lastX = event.x; lastY = event.y
                        val now = System.currentTimeMillis()
                        if (now - lastSent >= 60 && (abs(accX) >= 2 || abs(accY) >= 2)) {
                            apiAction(
                                "mouse_move", "",
                                JSONObject().put("dx", accX.toDouble()).put("dy", accY.toDouble())
                            )
                            accX = 0f; accY = 0f; lastSent = now
                        }
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    if (abs(accX) >= 2 || abs(accY) >= 2) {
                        apiAction(
                            "mouse_move", "",
                            JSONObject().put("dx", accX.toDouble()).put("dy", accY.toDouble())
                        )
                    }
                    val quick = System.currentTimeMillis() - downAt < 300
                    if (quick && moved < dp(14)) {
                        apiAction("click", "left")
                        handler.postDelayed({ fetchScreen() }, 450)
                    }
                    v.performClick()
                    true
                }
                else -> true
            }
        }
    }

    private val screenRunnable = object : Runnable {
        override fun run() {
            if (!mainVisible || !controlVisible || !resumed) return
            fetchScreen()
            handler.postDelayed(this, 1500)
        }
    }

    private fun scheduleScreen() {
        handler.removeCallbacks(screenRunnable)
        handler.postDelayed(screenRunnable, 1500)
    }

    private fun fetchScreen() {
        if (screenInFlight || baseUrl.isBlank()) return
        screenInFlight = true
        thread {
            var bmp: android.graphics.Bitmap? = null
            try {
                val conn = URL("$baseUrl/api/screen").openConnection() as HttpURLConnection
                conn.connectTimeout = 4000; conn.readTimeout = 6000
                conn.setRequestProperty("X-Gabbar-Token", token)
                if (conn.responseCode == 200) {
                    bmp = BitmapFactory.decodeStream(conn.inputStream)
                }
                conn.disconnect()
            } catch (_: Exception) {
            }
            val result = bmp
            runOnUiThread {
                screenInFlight = false
                if (result != null) screenView?.setImageBitmap(result)
            }
        }
    }

    // ============================================================ API
    private fun apiCall(
        path: String,
        body: JSONObject?,
        timeoutMs: Int = 90000,
        done: (JSONObject?, String?) -> Unit
    ) {
        thread {
            var json: JSONObject? = null
            var error: String? = null
            try {
                val conn = URL(baseUrl + path).openConnection() as HttpURLConnection
                conn.connectTimeout = 5000; conn.readTimeout = timeoutMs
                conn.setRequestProperty("X-Gabbar-Token", token)
                if (body != null) {
                    conn.requestMethod = "POST"
                    conn.doOutput = true
                    conn.setRequestProperty("Content-Type", "application/json")
                    conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                }
                val stream = if (conn.responseCode in 200..299) conn.inputStream else conn.errorStream
                val text = BufferedReader(InputStreamReader(stream, Charsets.UTF_8)).readText()
                json = JSONObject(text)
                conn.disconnect()
            } catch (e: Exception) {
                error = "Laptop se connect nahi ho raha. Laptop ON hai? Tailscale/Wi-Fi check karo."
            }
            runOnUiThread { done(json, error) }
        }
    }

    private fun apiAction(action: String, value: String, extra: JSONObject? = null) {
        val body = JSONObject().put("action", action).put("value", value)
        if (extra != null) body.put("extra", extra)
        apiCall("/api/action", body, timeoutMs = 20000) { _, _ -> }
    }

    private fun sendCommand(text: String) {
        addBubble(text, true)
        val waiting = addBubble("Gabbar kar raha hai...", false)
        apiCall("/api/command", JSONObject().put("text", text)) { json, error ->
            waiting.visibility = View.GONE
            when {
                error != null -> addBubble(error, false)
                json == null -> addBubble("Kuch gadbad ho gayi, dobara bolo.", false)
                json.optBoolean("needs_confirmation") ->
                    addConfirmBubble(
                        json.optString("reply", "Pakka karun?"),
                        json.optString("pending_id")
                    )
                else -> addBubble(json.optString("reply", "Ho gaya."), false)
            }
            pollStatus()
        }
    }

    private fun confirmPending(pendingId: String) {
        val waiting = addBubble("Kar raha hoon...", false)
        apiCall("/api/confirm", JSONObject().put("pending_id", pendingId)) { json, error ->
            waiting.visibility = View.GONE
            addBubble(error ?: json?.optString("reply", "Ho gaya.") ?: "Ho gaya.", false)
        }
    }

    private val pollRunnable = object : Runnable {
        override fun run() {
            if (!mainVisible || !resumed) return
            pollStatus()
            handler.postDelayed(this, 5000)
        }
    }

    private fun schedulePoll() {
        handler.removeCallbacks(pollRunnable)
        handler.postDelayed(pollRunnable, 5000)
    }

    private fun pollStatus() {
        if (pollInFlight || baseUrl.isBlank()) return
        pollInFlight = true
        apiCall("/api/status", null, timeoutMs = 6000) { json, _ ->
            pollInFlight = false
            if (json != null && json.optBoolean("ok", true)) {
                setOnline(true)
                updateStatus(json)
            } else setOnline(false)
        }
    }

    private fun setOnline(nowOnline: Boolean) {
        val was = online
        online = nowOnline
        val type = connectionTypeShort()
        headerStatus?.text = if (nowOnline) "🟢 Online — $type" else "🔴 Offline — dobara connect kar raha hoon"
        headerStatus?.setTextColor(if (nowOnline) green else red)
        if (was == false && nowOnline) {
            Toast.makeText(this, "Laptop connect ho gaya", Toast.LENGTH_SHORT).show()
            if (controlVisible) fetchScreen()
        }
    }

    private fun updateStatus(json: JSONObject) {
        laptopName = json.optString("computer", "Laptop")
        val battery = json.optString("battery", "")
        val ai = if (json.optBoolean("ai_connected")) "AI ✅" else "AI band"
        val reader = if (json.optBoolean("screen_reader")) "Screen 👀" else "Screen band"
        statusLine = listOf(
            "💻 $laptopName",
            if (battery.isNotBlank()) "🔋 $battery" else "",
            ai, reader
        ).filter { it.isNotBlank() }.joinToString("  ·  ")
        agentStatus?.text = statusLine
        controlStatus?.text = statusLine
    }

    private fun connectionTypeShort(): String {
        val host = try {
            URL(baseUrl).host ?: ""
        } catch (_: Exception) {
            ""
        }
        return when {
            baseUrl.startsWith("https://") -> "HTTPS link"
            isTailscaleHost(host) -> "Tailscale"
            else -> "Wi-Fi"
        }
    }

    private fun testConnection(url: String, code: String, done: (Boolean, String) -> Unit) {
        thread {
            var ok = false
            var msg = "Connect nahi hua. Address aur pairing code check karo, laptop par Gabbar chalu hai?"
            try {
                val conn = URL("$url/api/status").openConnection() as HttpURLConnection
                conn.connectTimeout = 6000; conn.readTimeout = 6000
                conn.setRequestProperty("X-Gabbar-Token", code)
                when (conn.responseCode) {
                    200 -> ok = true
                    401 -> msg = "Pairing code galat hai. Laptop page wala code daalo."
                }
                conn.disconnect()
            } catch (_: Exception) {
            }
            runOnUiThread { done(ok, msg) }
        }
    }

    // ============================================================ voice
    private fun toggleListening() {
        if (listening) stopListening() else startListening()
    }

    private fun startListening() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 7)
            return
        }
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Toast.makeText(this, "Is phone me voice recognition nahi hai", Toast.LENGTH_SHORT).show()
            return
        }
        listening = true
        updateMicButton()
        listenOnce()
    }

    private fun listenOnce() {
        if (!listening) return
        speech?.destroy()
        speech = SpeechRecognizer.createSpeechRecognizer(this)
        speech?.setRecognitionListener(object : RecognitionListener {
            override fun onResults(results: Bundle?) {
                val text = results
                    ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    ?.firstOrNull()?.trim().orEmpty()
                if (text.isNotEmpty()) {
                    voiceStatus?.text = "Suna: $text"
                    sendCommand(text)
                }
                restartListeningSoon()
            }

            override fun onError(error: Int) {
                if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                    stopListening()
                    Toast.makeText(this@MainActivity, "Mic ki permission do", Toast.LENGTH_SHORT).show()
                } else restartListeningSoon()
            }

            override fun onPartialResults(partialResults: Bundle?) {
                val text = partialResults
                    ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    ?.firstOrNull().orEmpty()
                if (text.isNotEmpty()) {
                    voiceStatus?.visibility = View.VISIBLE
                    voiceStatus?.text = "🎤 $text"
                }
            }

            override fun onReadyForSpeech(params: Bundle?) {
                voiceStatus?.visibility = View.VISIBLE
                voiceStatus?.text = "🎤 Sun raha hoon... bolo"
            }

            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
        }
        try {
            speech?.startListening(intent)
        } catch (_: Exception) {
            restartListeningSoon()
        }
    }

    private fun restartListeningSoon() {
        if (!listening) return
        handler.postDelayed({ if (listening) listenOnce() }, 700)
    }

    private fun stopListening() {
        listening = false
        try {
            speech?.stopListening()
            speech?.destroy()
        } catch (_: Exception) {
        }
        speech = null
        voiceStatus?.visibility = View.GONE
        updateMicButton()
    }

    private fun updateMicButton() {
        micButton?.text = if (listening) "⏹" else "🎤"
        micButton?.background = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(if (listening) red else gold)
        }
    }

    override fun onRequestPermissionsResult(
        requestCode: Int, permissions: Array<out String>, grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 7 && grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) {
            startListening()
        }
    }

    // ============================================================ address
    private fun parseAddress(raw: String): String? {
        val text = raw.trim().trimEnd('/')
        if (text.isEmpty()) return null
        if (text.startsWith("https://", ignoreCase = true)) return text
        if (text.startsWith("http://", ignoreCase = true)) {
            val host = try {
                URL(text).host ?: return null
            } catch (_: Exception) {
                return null
            }
            return if (isPrivateHost(host)) text else null
        }
        // Bina scheme: IP hai to http + port, hostname hai to https
        val hostPart = text.substringBefore('/').substringBefore(':')
        val isIp = hostPart.matches(Regex("""\d{1,3}(\.\d{1,3}){3}"""))
        return when {
            isIp && isPrivateHost(hostPart) ->
                if (text.contains(':')) "http://$text" else "http://$text:8765"
            isIp -> null
            hostPart.contains('.') -> "https://$text"
            else -> null
        }
    }

    private fun isPrivateHost(host: String): Boolean {
        if (host == "localhost" || host.endsWith(".local")) return true
        val parts = host.split('.').mapNotNull { it.toIntOrNull() }
        if (parts.size != 4) return false
        return when (parts[0]) {
            192 -> parts[1] == 168
            10 -> true
            172 -> parts[1] in 16..31
            100 -> true
            127 -> true
            else -> false
        }
    }

    private fun isTailscaleHost(host: String): Boolean = host.startsWith("100.")

    // ============================================================ helpers
    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun column(bg: Int): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        if (bg != Color.TRANSPARENT) setBackgroundColor(bg)
    }

    private fun row(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
    }

    private fun spacer(heightDp: Int): View = View(this).apply {
        layoutParams = LinearLayout.LayoutParams(-1, dp(heightDp))
    }

    private fun cardDrawable(): GradientDrawable = GradientDrawable().apply {
        cornerRadius = dp(12).toFloat(); setColor(surface); setStroke(dp(1), stroke)
    }

    private fun label(
        text: String, size: Float, color: Int,
        bold: Boolean = false, center: Boolean = false
    ): TextView = TextView(this).apply {
        this.text = text; textSize = size; setTextColor(color)
        if (bold) typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        if (center) gravity = Gravity.CENTER_HORIZONTAL
    }

    private fun input(hint: String, value: String, inputType: Int): EditText =
        EditText(this).apply {
            this.hint = hint
            setText(value)
            this.inputType = inputType
            setTextColor(textColor)
            setHintTextColor(muted)
            textSize = 15f
            background = GradientDrawable().apply {
                cornerRadius = dp(12).toFloat(); setColor(surface); setStroke(dp(1), stroke)
            }
            setPadding(dp(14), dp(10), dp(14), dp(10))
            layoutParams = LinearLayout.LayoutParams(-1, -2)
        }

    private fun goldButton(text: String): Button = Button(this).apply {
        this.text = text; textSize = 15f; isAllCaps = false
        typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        setTextColor(Color.BLACK)
        background = GradientDrawable().apply {
            cornerRadius = dp(12).toFloat(); setColor(gold)
        }
        layoutParams = LinearLayout.LayoutParams(-1, dp(52))
    }

    private fun ghostButton(text: String): Button = Button(this).apply {
        this.text = text; textSize = 15f; isAllCaps = false
        setTextColor(textColor)
        background = GradientDrawable().apply {
            cornerRadius = dp(12).toFloat(); setColor(surface2); setStroke(dp(1), stroke)
        }
        layoutParams = LinearLayout.LayoutParams(-1, dp(52))
    }

    private fun smallButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text; textSize = 17f; isAllCaps = false
        setTextColor(textColor)
        background = GradientDrawable().apply {
            cornerRadius = dp(12).toFloat(); setColor(surface2); setStroke(dp(1), stroke)
        }
        layoutParams = LinearLayout.LayoutParams(dp(48), dp(48))
        setOnClickListener { onClick() }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (mainVisible && controlVisible) showPane(true) else super.onBackPressed()
    }

    companion object {
        private const val KEY_ADDRESS = "address"
        private const val KEY_URL = "url"
        private const val KEY_TOKEN = "token"
    }
}
