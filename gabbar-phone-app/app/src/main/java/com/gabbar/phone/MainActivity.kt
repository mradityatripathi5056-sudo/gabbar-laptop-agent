package com.gabbar.phone

import android.Manifest
import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.text.InputType
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.GridLayout
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.HttpURLConnection
import java.net.URL
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.concurrent.thread
import kotlin.math.abs

/**
 * Gabbar phone app v4.2 EXTREME.
 * Clean English UI. Tabs: Agent | Control | Apps | More.
 * Setup and Settings live inside More - no instruction paragraphs on screen.
 * Stable connection handling: slow polling with backoff, Offline only
 * after two missed checks, adaptive screen quality on Control tab only.
 */
class MainActivity : Activity() {

    private val prefs by lazy { getSharedPreferences("gabbar", Context.MODE_PRIVATE) }
    private val handler = Handler(Looper.getMainLooper())

    private var baseUrl = ""
    private var token = ""
    private var online: Boolean? = null
    private var failCount = 0
    private var pollDelayMs = 12000L
    private var mainVisible = false
    private var currentTab = 0
    private var resumed = false
    private var pollInFlight = false
    private var screenInFlight = false
    private var laptopName = "Laptop"
    private var statusLine = ""
    private var pendingIntentAction = ""

    private val panes = arrayOfNulls<View>(4)
    private val tabBtns = arrayOfNulls<Button>(4)
    private var headerStatus: TextView? = null
    private var agentStatus: TextView? = null
    private var controlStatus: TextView? = null
    private var chatBox: LinearLayout? = null
    private var chatScroll: ScrollView? = null
    private var commandInput: EditText? = null
    private var micButton: Button? = null
    private var voiceStatus: TextView? = null
    private var screenView: ImageView? = null
    private var screenErrorBox: LinearLayout? = null
    private var screenErrorText: TextView? = null
    private var screenFrameText: TextView? = null
    private var lastFrameAt = 0L
    private var screenFailCount = 0
    private var screenDelayMs = 2000L
    private var appsGrid: GridLayout? = null
    private var appsStatus: TextView? = null
    private var systemCard: TextView? = null
    private var historyBox: LinearLayout? = null
    private var routinesBox: LinearLayout? = null
    private var alwaysOnView: View? = null
    private var alwaysOnClock: TextView? = null
    private var alwaysOnStatus: TextView? = null
    private var appNames = listOf<String>()

    private var speech: SpeechRecognizer? = null
    private var listening = false

    private val black = Color.parseColor("#070709")
    private val surface = Color.parseColor("#13131B")
    private val surface2 = Color.parseColor("#1C1C28")
    private val stroke = Color.parseColor("#2E2E40")
    private val textColor = Color.parseColor("#F4F4F8")
    private val muted = Color.parseColor("#9A9AB0")
    private val green = Color.parseColor("#2ECC71")
    private val red = Color.parseColor("#E74C3C")
    private var accent = Color.parseColor("#F5C518")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        accent = prefs.getInt(KEY_ACCENT, accent)
        baseUrl = prefs.getString(KEY_URL, "") ?: ""
        token = prefs.getString(KEY_TOKEN, "") ?: ""
        pendingIntentAction = intent?.data?.host ?: ""
        if (baseUrl.isNotBlank() && token.isNotBlank()) showMain() else showSetup()
        applyKeepAwake()
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        setIntent(intent)
        pendingIntentAction = intent?.data?.host ?: ""
        if (mainVisible) handlePendingIntent()
    }

    override fun onResume() {
        super.onResume()
        resumed = true
        applyKeepAwake()
        if (mainVisible) {
            pollStatus(); schedulePoll()
            if (currentTab == 1) scheduleScreen()
            if (prefs.getBoolean(KEY_ALWAYS_LISTEN, false) && !listening) startListening()
        }
    }

    override fun onPause() {
        resumed = false
        handler.removeCallbacks(pollRunnable)
        handler.removeCallbacks(screenRunnable)
        handler.removeCallbacks(clockRunnable)
        super.onPause()
    }

    override fun onDestroy() {
        mainVisible = false
        handler.removeCallbacks(pollRunnable)
        handler.removeCallbacks(screenRunnable)
        handler.removeCallbacks(clockRunnable)
        stopListening()
        super.onDestroy()
    }

    private fun handlePendingIntent() {
        when (pendingIntentAction) {
            "voice" -> { showTab(0); handler.postDelayed({ startListening() }, 400) }
            "control" -> showTab(1)
            "lock" -> sendCommand("lock the laptop", echo = false)
        }
        pendingIntentAction = ""
    }

    // ============================================================ setup
    private fun showSetup() {
        mainVisible = false
        handler.removeCallbacks(pollRunnable)
        handler.removeCallbacks(screenRunnable)
        stopListening()
        val root = ScrollView(this).apply { setBackgroundColor(black) }
        val col = column(Color.TRANSPARENT).apply { setPadding(dp(22), dp(36), dp(22), dp(22)) }
        root.addView(col)
        col.addView(ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(84), dp(84)).apply {
                gravity = Gravity.CENTER_HORIZONTAL
            }
        })
        col.addView(label("Gabbar", 30f, textColor, bold = true, center = true))
        col.addView(spacer(20))
        buildConnectionForm(col) { showMain() }
        setContentView(root)
    }

    /** Connection + API key form, used by first Setup and More > Setup. */
    private fun buildConnectionForm(parent: LinearLayout, onConnected: () -> Unit) {
        val addressInput = input(
            "192.168.1.5  or  100.64.57.72  or  https://...",
            prefs.getString(KEY_ADDRESS, "") ?: "",
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        )
        val codeInput = input(
            "Pairing code", prefs.getString(KEY_TOKEN, "") ?: "",
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS
        )
        parent.addView(sectionLabel("Laptop address"))
        parent.addView(addressInput)
        parent.addView(spacer(10))
        parent.addView(sectionLabel("Pairing code"))
        parent.addView(codeInput)
        val status = label("", 13f, muted).apply { setPadding(0, dp(10), 0, dp(4)) }
        parent.addView(status)
        val connect = accentButton("Test & Connect")
        connect.setOnClickListener {
            val raw = addressInput.text.toString().trim()
            val parsed = parseAddress(raw)
            val code = codeInput.text.toString().trim().uppercase()
            when {
                parsed == null -> status.text = "Address not recognized."
                code.length < 6 -> status.text = "Enter the pairing code from the laptop."
                else -> {
                    status.text = "Connecting..."
                    connect.isEnabled = false
                    testConnection(parsed, code) { ok, msg ->
                        connect.isEnabled = true
                        if (ok) {
                            prefs.edit().putString(KEY_ADDRESS, raw)
                                .putString(KEY_URL, parsed).putString(KEY_TOKEN, code).apply()
                            baseUrl = parsed; token = code; online = null; failCount = 0
                            status.text = "Connected."
                            onConnected()
                        } else status.text = msg
                    }
                }
            }
        }
        parent.addView(connect)
        parent.addView(spacer(18))

        parent.addView(sectionLabel("AI API key"))
        val keyInput = input(
            "Gemini API key", "",
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        )
        parent.addView(keyInput)
        parent.addView(spacer(10))
        parent.addView(sectionLabel("AI model"))
        val modelInput = input(
            "gemini-2.5-flash", normalizeModel(prefs.getString(KEY_MODEL, "gemini-2.5-flash") ?: ""),
            InputType.TYPE_CLASS_TEXT
        )
        parent.addView(modelInput)
        val modelRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        val modelScroll = HorizontalScrollView(this).apply {
            isHorizontalScrollBarEnabled = false
            visibility = View.GONE
            addView(modelRow)
        }
        parent.addView(spacer(8))
        parent.addView(modelScroll)
        val aiStatus = label("", 13f, muted).apply { setPadding(0, dp(8), 0, dp(4)) }
        val loadModels = ghostButton("Load models")
        loadModels.setOnClickListener {
            if (baseUrl.isBlank()) { aiStatus.text = "Connect to the laptop first."; return@setOnClickListener }
            aiStatus.text = "Loading..."
            apiCall("/api/models", null, timeoutMs = 20000) { json, error ->
                val models = extractModels(json)
                if (models.isEmpty()) {
                    aiStatus.text = error ?: "No models returned. Type a model name."
                } else {
                    aiStatus.text = ""
                    modelRow.removeAllViews()
                    models.take(12).forEach { (id, label) ->
                        modelRow.addView(chipButton(label) { modelInput.setText(id) })
                    }
                    modelScroll.visibility = View.VISIBLE
                }
            }
        }
        parent.addView(loadModels)
        parent.addView(spacer(8))
        val saveAi = accentButton("Save AI settings")
        saveAi.setOnClickListener {
            if (baseUrl.isBlank()) { aiStatus.text = "Connect to the laptop first."; return@setOnClickListener }
            val key = keyInput.text.toString().trim()
            val model = normalizeModel(modelInput.text.toString())
            if (key.isEmpty() && model.isEmpty()) { aiStatus.text = "Nothing to save."; return@setOnClickListener }
            aiStatus.text = "Saving..."
            val body = JSONObject()
            if (key.isNotEmpty()) {
                body.put("gemini_api_key", key)
                body.put("api_key", key)
            }
            if (model.isNotEmpty()) {
                body.put("gemini_model", model)
                body.put("model", model)
            }
            apiCall("/api/settings", body, timeoutMs = 20000) { json, error ->
                if (json != null && json.optBoolean("ok", true)) {
                    if (model.isNotEmpty()) prefs.edit().putString(KEY_MODEL, model).apply()
                    keyInput.setText("")
                    aiStatus.text = "Saved. AI is ready."
                    pollStatus()
                } else aiStatus.text = error ?: "Could not save. Update the laptop agent."
            }
        }
        parent.addView(saveAi)
        parent.addView(aiStatus)
    }

    // ============================================================ main shell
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
        titleBox.addView(label("Gabbar", 17f, textColor, bold = true))
        headerStatus = label("Connecting...", 12f, muted)
        titleBox.addView(headerStatus)
        header.addView(titleBox)
        header.addView(smallButton("◐") { showAlwaysOn() })
        root.addView(header)

        panes[0] = buildAgentPane()
        panes[1] = buildControlPane()
        panes[2] = buildAppsPane()
        panes[3] = buildMorePane()
        panes.forEach { root.addView(it, LinearLayout.LayoutParams(-1, 0, 1f)) }

        val tabs = row().apply { setPadding(dp(10), dp(6), dp(10), dp(10)) }
        listOf("Agent", "Control", "Apps", "More").forEachIndexed { i, name ->
            tabBtns[i] = tabButton(name) { showTab(i) }
            tabs.addView(tabBtns[i], LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                if (i < 3) marginEnd = dp(6)
            })
        }
        root.addView(tabs)
        setContentView(root)
        showTab(0)
        pollStatus(); schedulePoll()
        handlePendingIntent()
    }

    private fun showTab(index: Int) {
        currentTab = index
        panes.forEachIndexed { i, pane ->
            pane?.visibility = if (i == index) View.VISIBLE else View.GONE
            styleTab(tabBtns[i], i == index)
        }
        if (index == 1) {
            fetchScreen(); scheduleScreen()
        } else handler.removeCallbacks(screenRunnable)
        if (index == 2 && appNames.isEmpty()) loadApps()
        if (index == 3) { loadSystem(); loadHistory(); loadRoutines() }
    }

    private fun tabButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text; textSize = 14f; isAllCaps = false
        setOnClickListener { onClick() }
    }

    private fun styleTab(button: Button?, selected: Boolean) {
        button ?: return
        button.background = GradientDrawable().apply {
            cornerRadius = dp(14).toFloat()
            setColor(if (selected) accent else surface2)
            setStroke(dp(1), if (selected) accent else stroke)
        }
        button.setTextColor(if (selected) Color.BLACK else textColor)
        button.typeface = Typeface.create(
            Typeface.DEFAULT, if (selected) Typeface.BOLD else Typeface.NORMAL
        )
    }

    // ============================================================ Agent tab
    private fun buildAgentPane(): View {
        val pane = column(Color.TRANSPARENT).apply { setPadding(dp(12), 0, dp(12), dp(8)) }
        agentStatus = label("", 13f, muted).apply {
            background = cardDrawable()
            setPadding(dp(12), dp(8), dp(12), dp(8))
            maxLines = 1
        }
        pane.addView(agentStatus)
        pane.addView(spacer(8))

        val media = row()
        listOf(
            "⏮" to "previous track", "⏯" to "play pause",
            "⏭" to "next track", "🔉" to "volume down", "🔊" to "volume up"
        ).forEachIndexed { i, (icon, command) ->
            media.addView(controlButton(icon) { sendCommand(command, echo = false) },
                weightParams(last = i == 4))
        }
        pane.addView(media)
        pane.addView(spacer(8))

        val chips = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        listOf(
            "Read screen" to "read the screen",
            "Screenshot" to "take a screenshot",
            "Chrome" to "open chrome",
            "YouTube" to "open youtube",
            "Enter" to "press enter",
            "Lock PC" to "lock the laptop"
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
        addBubble("Ready. Tell me what to do on the laptop.", false)

        voiceStatus = label("", 12f, muted).apply { visibility = View.GONE }
        pane.addView(voiceStatus)

        val bottom = row().apply { gravity = Gravity.CENTER_VERTICAL; setPadding(0, dp(6), 0, 0) }
        micButton = Button(this).apply {
            text = "🎤"; textSize = 20f; isAllCaps = false
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL; setColor(accent)
            }
            setTextColor(Color.BLACK)
            layoutParams = LinearLayout.LayoutParams(dp(56), dp(56))
            setOnClickListener { toggleListening() }
        }
        bottom.addView(micButton)
        commandInput = input("Ask Gabbar...", "", InputType.TYPE_CLASS_TEXT).apply {
            layoutParams = LinearLayout.LayoutParams(0, dp(56), 1f).apply {
                marginStart = dp(8); marginEnd = dp(8)
            }
            imeOptions = EditorInfo.IME_ACTION_SEND
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_SEND) { submitTypedCommand(); true } else false
            }
        }
        bottom.addView(commandInput)
        bottom.addView(accentButton("Send").apply {
            layoutParams = LinearLayout.LayoutParams(dp(80), dp(56))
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
                setColor(if (mine) accent else surface2)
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
        handler.post { chatScroll?.fullScroll(View.FOCUS_DOWN) }
        return bubble
    }

    private fun addConfirmBubble(reply: String, pendingId: String) {
        addBubble(reply, false)
        val rowView = row().apply {
            layoutParams = LinearLayout.LayoutParams(-2, -2).apply {
                topMargin = dp(2); bottomMargin = dp(6)
            }
        }
        rowView.addView(accentButton("Yes, do it").apply {
            layoutParams = LinearLayout.LayoutParams(-2, dp(44)).apply { marginEnd = dp(8) }
            setOnClickListener {
                rowView.visibility = View.GONE
                confirmPending(pendingId)
            }
        })
        rowView.addView(ghostButton("Cancel").apply {
            layoutParams = LinearLayout.LayoutParams(-2, dp(44))
            setOnClickListener { rowView.visibility = View.GONE }
        })
        chatBox?.addView(rowView)
        handler.post { chatScroll?.fullScroll(View.FOCUS_DOWN) }
    }

    // ============================================================ Control tab
    private fun buildControlPane(): View {
        val pane = column(Color.TRANSPARENT).apply { setPadding(dp(10), 0, dp(10), dp(8)) }
        controlStatus = label("", 12f, muted).apply { maxLines = 1 }
        pane.addView(controlStatus)
        pane.addView(spacer(4))

        screenView = ImageView(this).apply {
            scaleType = ImageView.ScaleType.FIT_CENTER
            background = GradientDrawable().apply {
                cornerRadius = dp(12).toFloat(); setColor(Color.BLACK); setStroke(dp(1), stroke)
            }
            contentDescription = "Laptop screen"
        }
        attachScreenTouch(screenView!!)
        val screenFrame = FrameLayout(this)
        screenFrame.addView(screenView, FrameLayout.LayoutParams(-1, -1))
        screenFrameText = label("Loading laptop screen...", 12f, muted).apply {
            setPadding(dp(10), dp(6), dp(10), dp(6))
            setBackgroundColor(Color.argb(170, 0, 0, 0))
        }
        screenFrame.addView(screenFrameText, FrameLayout.LayoutParams(-2, -2, Gravity.TOP or Gravity.START))
        screenErrorText = label("", 14f, textColor).apply {
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f)
        }
        val retryBtn = accentButton("Retry").apply {
            layoutParams = LinearLayout.LayoutParams(dp(92), dp(46))
            setOnClickListener { fetchScreen(force = true) }
        }
        screenErrorBox = row().apply {
            gravity = Gravity.CENTER_VERTICAL
            setPadding(dp(12), dp(10), dp(12), dp(10))
            setBackgroundColor(Color.argb(225, 20, 8, 8))
            visibility = View.GONE
            addView(screenErrorText)
            addView(retryBtn)
        }
        screenFrame.addView(
            screenErrorBox,
            FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM)
        )
        pane.addView(screenFrame, LinearLayout.LayoutParams(-1, 0, 3.2f))
        pane.addView(spacer(6))

        val pad = TextView(this).apply {
            text = "Touchpad"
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
        clickRow.addView(controlButton("Scroll ↑") {
            apiAction("scroll", "", JSONObject().put("amount", 480))
        }, weightParams())
        clickRow.addView(controlButton("Scroll ↓") {
            apiAction("scroll", "", JSONObject().put("amount", -480))
        }, weightParams(last = true))
        pane.addView(clickRow)
        pane.addView(spacer(6))

        val typeRow = row().apply { gravity = Gravity.CENTER_VERTICAL }
        val typeInput = input("Type on laptop...", "", InputType.TYPE_CLASS_TEXT).apply {
            layoutParams = LinearLayout.LayoutParams(0, dp(48), 1f).apply { marginEnd = dp(8) }
            imeOptions = EditorInfo.IME_ACTION_SEND
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_SEND) { sendTyped(this); true } else false
            }
        }
        typeRow.addView(typeInput)
        typeRow.addView(accentButton("Type").apply {
            layoutParams = LinearLayout.LayoutParams(dp(80), dp(48))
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
            val speed = prefs.getFloat(KEY_PAD_SPEED, 1.8f)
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
                        accX += dx * speed; accY += dy * speed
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

    private fun screenIntervalMs(): Long =
        prefs.getInt(KEY_SCREEN_MS, 2000).toLong().coerceIn(800L, 5000L)

    private val screenRunnable = object : Runnable {
        override fun run() {
            if (!mainVisible || currentTab != 1 || !resumed) return
            fetchScreen()
            handler.postDelayed(this, maxOf(screenIntervalMs(), screenDelayMs))
        }
    }

    private fun scheduleScreen() {
        handler.removeCallbacks(screenRunnable)
        handler.postDelayed(screenRunnable, 0)
    }

    private fun fetchScreen(force: Boolean = false) {
        if (screenInFlight || baseUrl.isBlank()) return
        screenInFlight = true
        val quality = prefs.getInt(KEY_SCREEN_Q, 60).coerceIn(20, 95)
        val forcePart = if (force) "&force=1" else ""
        thread {
            var bmp: android.graphics.Bitmap? = null
            var error = ""
            // JPEG first (fast), PNG fallback if JPEG capture/decode fails.
            for (path in listOf(
                "/api/screen?q=$quality&w=1100$forcePart",
                "/api/screen?w=1100$forcePart"
            )) {
                try {
                    val conn = URL("$baseUrl$path").openConnection() as HttpURLConnection
                    conn.connectTimeout = 4000; conn.readTimeout = 9000
                    conn.setRequestProperty("X-Gabbar-Token", token)
                    val code = conn.responseCode
                    val bytes = (if (code == 200) conn.inputStream else conn.errorStream)
                        ?.readBytes() ?: ByteArray(0)
                    conn.disconnect()
                    if (code == 200) {
                        bmp = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                        if (bmp != null) break
                        error = "Laptop sent a screen image the phone could not read."
                    } else {
                        error = try {
                            val json = JSONObject(String(bytes, Charsets.UTF_8))
                            json.optString("screen_error").ifBlank {
                                json.optString("reply")
                            }
                        } catch (_: Exception) { "" }
                        if (error.isBlank()) {
                            error = if (code == 401) {
                                "Pairing code is wrong. Check Setup."
                            } else {
                                "Laptop could not capture the screen (HTTP $code). " +
                                    "Keep it awake and unlocked."
                            }
                        }
                        // A clear laptop-side reason (locked/display off) will
                        // not change with PNG, so do not wait for a second try.
                        if (code == 401 || code == 503) break
                    }
                } catch (e: Exception) {
                    error = "Could not reach the laptop screen. Check Tailscale/Wi-Fi " +
                        "and that the laptop is on."
                }
            }
            val result = bmp
            val failReason = error
            runOnUiThread {
                screenInFlight = false
                if (result != null) {
                    screenView?.setImageBitmap(result)
                    lastFrameAt = System.currentTimeMillis()
                    screenFailCount = 0
                    screenDelayMs = screenIntervalMs()
                    screenErrorBox?.visibility = View.GONE
                    val time = SimpleDateFormat("HH:mm:ss", Locale.US)
                        .format(Date(lastFrameAt))
                    screenFrameText?.text = "Live · $time"
                } else {
                    screenFailCount++
                    screenDelayMs = minOf(
                        8000L, screenIntervalMs() * (screenFailCount + 1)
                    )
                    val last = if (lastFrameAt > 0) {
                        val time = SimpleDateFormat("HH:mm:ss", Locale.US)
                            .format(Date(lastFrameAt))
                        screenFrameText?.text = "Last frame · $time"
                        "\nShowing last frame from $time."
                    } else {
                        screenFrameText?.text = "No screen yet"
                        ""
                    }
                    screenErrorText?.text =
                        (failReason.ifBlank { "Laptop screen is not coming." }) + last
                    screenErrorBox?.visibility = View.VISIBLE
                }
            }
        }
    }

    // ============================================================ Apps tab
    private fun buildAppsPane(): View {
        val pane = column(Color.TRANSPARENT).apply { setPadding(dp(12), 0, dp(12), dp(8)) }
        val searchRow = row().apply { gravity = Gravity.CENTER_VERTICAL }
        val search = input("Search apps", "", InputType.TYPE_CLASS_TEXT).apply {
            layoutParams = LinearLayout.LayoutParams(0, dp(48), 1f).apply { marginEnd = dp(8) }
            addTextChangedListener(object : android.text.TextWatcher {
                override fun afterTextChanged(s: android.text.Editable?) {
                    renderApps(s?.toString().orEmpty())
                }
                override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
                override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            })
        }
        searchRow.addView(search)
        searchRow.addView(accentButton("Refresh").apply {
            layoutParams = LinearLayout.LayoutParams(dp(96), dp(48))
            setOnClickListener { loadApps() }
        })
        pane.addView(searchRow)
        appsStatus = label("", 13f, muted).apply { setPadding(0, dp(8), 0, dp(4)) }
        pane.addView(appsStatus)
        appsGrid = GridLayout(this).apply { columnCount = 3 }
        pane.addView(ScrollView(this).apply { addView(appsGrid) },
            LinearLayout.LayoutParams(-1, 0, 1f))
        return pane
    }

    private fun loadApps() {
        appsStatus?.text = "Loading..."
        apiCall("/api/apps", null, timeoutMs = 20000) { json, error ->
            val names = extractStrings(json, listOf("apps", "items", "data"))
            if (names.isEmpty()) {
                appsStatus?.text = error ?: "No apps returned. Update the laptop agent."
            } else {
                appNames = names
                appsStatus?.text = "${names.size} apps"
                renderApps("")
            }
        }
    }

    private fun renderApps(filter: String) {
        val grid = appsGrid ?: return
        grid.removeAllViews()
        appNames.filter { it.contains(filter, ignoreCase = true) }.take(90).forEach { name ->
            val btn = Button(this).apply {
                text = name; textSize = 13f; isAllCaps = false
                setTextColor(textColor)
                background = GradientDrawable().apply {
                    cornerRadius = dp(12).toFloat(); setColor(surface2); setStroke(dp(1), stroke)
                }
                setOnClickListener {
                    Toast.makeText(this@MainActivity, "Opening $name", Toast.LENGTH_SHORT).show()
                    sendCommand("open $name", echo = false)
                }
            }
            grid.addView(btn, GridLayout.LayoutParams().apply {
                width = 0
                height = dp(64)
                columnSpec = GridLayout.spec(GridLayout.UNDEFINED, 1f)
                setMargins(dp(4), dp(4), dp(4), dp(4))
            })
        }
    }

    // ============================================================ More tab
    private fun buildMorePane(): View {
        val scroll = ScrollView(this)
        val col = column(Color.TRANSPARENT).apply { setPadding(dp(14), dp(4), dp(14), dp(16)) }
        scroll.addView(col)

        col.addView(bigSection("Setup"))
        buildConnectionForm(col) { pollStatus() }
        col.addView(spacer(10))
        col.addView(label(
            "Connection: " + connectionTypeShort() + "  ·  " +
                (prefs.getString(KEY_ADDRESS, "") ?: ""),
            13f, muted
        ))
        col.addView(spacer(20))

        col.addView(bigSection("Settings"))
        col.addView(toggleRow("Keep screen awake", KEY_KEEP_AWAKE, false) { applyKeepAwake() })
        col.addView(toggleRow("Always listen (voice)", KEY_ALWAYS_LISTEN, false) { on ->
            if (on) startListening() else stopListening()
        })
        col.addView(toggleRow("Floating shortcut bubble", KEY_BUBBLE, false) { on ->
            if (on) startBubble() else stopService(Intent(this, BubbleService::class.java))
        })
        col.addView(spacer(8))
        col.addView(cycleRow("Screen refresh", listOf("Fast" to 1200, "Balanced" to 2000, "Saver" to 3000),
            KEY_SCREEN_MS, 2000))
        col.addView(cycleRow("Screen quality", listOf("Low" to 40, "Medium" to 60, "High" to 85),
            KEY_SCREEN_Q, 60))
        col.addView(spacer(8))
        col.addView(sectionLabel("Touchpad speed"))
        val speedRow = row()
        listOf("Slow" to 1.2f, "Normal" to 1.8f, "Fast" to 2.6f).forEachIndexed { i, (name, v) ->
            speedRow.addView(controlButton(name) {
                prefs.edit().putFloat(KEY_PAD_SPEED, v).apply()
                Toast.makeText(this, "Touchpad: $name", Toast.LENGTH_SHORT).show()
            }, weightParams(last = i == 2))
        }
        col.addView(speedRow)
        col.addView(spacer(12))
        col.addView(sectionLabel("Accent color"))
        val accentRow = row()
        listOf(
            "Gold" to "#F5C518", "Cyan" to "#22D3EE",
            "Violet" to "#A78BFA", "Green" to "#34D399"
        ).forEachIndexed { i, (name, hex) ->
            accentRow.addView(controlButton(name) {
                accent = Color.parseColor(hex)
                prefs.edit().putInt(KEY_ACCENT, accent).apply()
                showMain(); showTab(3)
            }, weightParams(last = i == 3))
        }
        col.addView(accentRow)
        col.addView(spacer(12))
        col.addView(ghostButton("Always-on display").apply {
            setOnClickListener { showAlwaysOn() }
        })
        col.addView(spacer(20))

        col.addView(bigSection("System"))
        systemCard = label("Loading...", 14f, textColor).apply {
            background = cardDrawable()
            setPadding(dp(14), dp(12), dp(14), dp(12))
        }
        col.addView(systemCard)
        col.addView(spacer(8))
        col.addView(ghostButton("Refresh system").apply {
            setOnClickListener { loadSystem() }
        })
        col.addView(spacer(20))

        col.addView(bigSection("Clipboard"))
        val clipRow = row()
        clipRow.addView(controlButton("Send to laptop") { sendClipboard() }, weightParams())
        clipRow.addView(controlButton("Get from laptop") { getClipboard() }, weightParams(last = true))
        col.addView(clipRow)
        col.addView(spacer(20))

        col.addView(bigSection("Routines"))
        routinesBox = column(Color.TRANSPARENT)
        col.addView(routinesBox)
        col.addView(spacer(8))
        val routineName = input("Routine name", "", InputType.TYPE_CLASS_TEXT)
        col.addView(routineName)
        col.addView(spacer(8))
        val routineCmds = input(
            "Commands, one per line", "",
            InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_MULTI_LINE
        ).apply { minLines = 3; gravity = Gravity.TOP }
        col.addView(routineCmds)
        col.addView(spacer(8))
        col.addView(accentButton("Save routine").apply {
            setOnClickListener {
                val name = routineName.text.toString().trim()
                val cmds = routineCmds.text.toString().trim()
                if (name.isEmpty() || cmds.isEmpty()) {
                    Toast.makeText(this@MainActivity, "Name and commands needed", Toast.LENGTH_SHORT).show()
                } else {
                    saveLocalRoutine(name, cmds)
                    routineName.setText(""); routineCmds.setText("")
                    loadRoutines()
                }
            }
        })
        col.addView(spacer(20))

        col.addView(bigSection("History & Favorites"))
        historyBox = column(Color.TRANSPARENT)
        col.addView(historyBox)
        col.addView(spacer(20))

        col.addView(ghostButton("Disconnect").apply {
            setOnClickListener {
                prefs.edit().remove(KEY_URL).remove(KEY_TOKEN).apply()
                baseUrl = ""; token = ""; online = null
                showSetup()
            }
        })
        return scroll
    }

    private fun bigSection(text: String): TextView =
        label(text, 19f, textColor, bold = true).apply { setPadding(0, dp(6), 0, dp(10)) }

    private fun sectionLabel(text: String): TextView =
        label(text, 13f, accent, bold = true).apply { setPadding(0, 0, 0, dp(6)) }

    private fun toggleRow(
        title: String, key: String, default: Boolean, onChange: (Boolean) -> Unit
    ): View {
        val rowView = row().apply {
            gravity = Gravity.CENTER_VERTICAL
            background = cardDrawable()
            setPadding(dp(14), dp(10), dp(10), dp(10))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(8) }
        }
        rowView.addView(label(title, 15f, textColor).apply {
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f)
        })
        val btn = Button(this).apply {
            isAllCaps = false; textSize = 13f
            layoutParams = LinearLayout.LayoutParams(dp(76), dp(42))
        }
        fun render() {
            val on = prefs.getBoolean(key, default)
            btn.text = if (on) "ON" else "OFF"
            btn.background = GradientDrawable().apply {
                cornerRadius = dp(21).toFloat()
                setColor(if (on) accent else surface2)
                setStroke(dp(1), if (on) accent else stroke)
            }
            btn.setTextColor(if (on) Color.BLACK else muted)
        }
        render()
        btn.setOnClickListener {
            val now = !prefs.getBoolean(key, default)
            prefs.edit().putBoolean(key, now).apply()
            render()
            onChange(now)
        }
        rowView.addView(btn)
        return rowView
    }

    private fun cycleRow(
        title: String, options: List<Pair<String, Int>>, key: String, default: Int
    ): View {
        val wrap = column(Color.TRANSPARENT)
        wrap.addView(sectionLabel(title))
        val rowView = row()
        options.forEachIndexed { i, (name, value) ->
            rowView.addView(controlButton(name) {
                prefs.edit().putInt(key, value).apply()
                Toast.makeText(this, "$title: $name", Toast.LENGTH_SHORT).show()
                if (currentTab == 1) scheduleScreen()
            }, weightParams(last = i == options.size - 1))
        }
        wrap.addView(rowView)
        wrap.addView(spacer(10))
        return wrap
    }

    private fun startBubble() {
        if (!Settings.canDrawOverlays(this)) {
            Toast.makeText(this, "Allow display over other apps, then turn it on again",
                Toast.LENGTH_LONG).show()
            try {
                startActivity(Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName")
                ))
            } catch (_: Exception) {
            }
            prefs.edit().putBoolean(KEY_BUBBLE, false).apply()
            return
        }
        startService(Intent(this, BubbleService::class.java))
        Toast.makeText(this, "Bubble on. Tap it anytime.", Toast.LENGTH_SHORT).show()
    }

    private fun applyKeepAwake() {
        if (prefs.getBoolean(KEY_KEEP_AWAKE, false)) {
            window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        } else {
            window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    // ============================================================ always-on display
    private val clockRunnable = object : Runnable {
        override fun run() {
            alwaysOnClock?.text =
                SimpleDateFormat("HH:mm", Locale.getDefault()).format(Date())
            alwaysOnStatus?.text =
                (if (online == true) "● Online" else "○ Offline") + "  ·  " + statusLine
            handler.postDelayed(this, 10000)
        }
    }

    private fun showAlwaysOn() {
        val root = column(Color.BLACK).apply {
            gravity = Gravity.CENTER
            setPadding(dp(24), dp(24), dp(24), dp(24))
        }
        alwaysOnClock = label("--:--", 72f, textColor, bold = true, center = true)
        alwaysOnStatus = label("", 14f, muted, center = true)
        root.addView(ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(64), dp(64)).apply {
                gravity = Gravity.CENTER_HORIZONTAL
            }
            alpha = 0.85f
        })
        root.addView(alwaysOnClock)
        root.addView(alwaysOnStatus)
        root.setOnClickListener {
            window.attributes = window.attributes.apply { screenBrightness = -1f }
            handler.removeCallbacks(clockRunnable)
            if (mainVisible) showMain() else showSetup()
        }
        alwaysOnView = root
        setContentView(root)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        window.attributes = window.attributes.apply { screenBrightness = 0.08f }
        handler.removeCallbacks(clockRunnable)
        clockRunnable.run()
    }

    // ============================================================ More features
    private fun loadSystem() {
        apiCall("/api/system", null, timeoutMs = 15000) { json, error ->
            if (json == null) {
                systemCard?.text = error ?: "System info unavailable. Update the laptop agent."
                return@apiCall
            }
            val lines = mutableListOf<String>()
            fun add(labelText: String, vararg keys: String) {
                for (k in keys) {
                    val v = json.opt(k)
                    if (v != null && v.toString().isNotBlank() && v !is JSONObject && v !is JSONArray) {
                        lines.add("$labelText: $v")
                        return
                    }
                }
            }
            add("CPU", "cpu", "cpu_percent", "cpu_usage")
            add("RAM", "ram", "ram_percent", "memory", "memory_percent")
            add("Disk", "disk", "disk_percent", "disk_free")
            add("Battery", "battery")
            add("Uptime", "uptime")
            add("Window", "window", "active_window", "screen_window")
            systemCard?.text = if (lines.isEmpty()) statusLine.ifBlank { "No data yet." }
            else lines.joinToString("\n")
        }
    }

    private fun sendClipboard() {
        val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        val text = cm.primaryClip?.getItemAt(0)?.coerceToText(this)?.toString().orEmpty()
        if (text.isEmpty()) {
            Toast.makeText(this, "Phone clipboard is empty", Toast.LENGTH_SHORT).show()
            return
        }
        apiCall("/api/clipboard", JSONObject().put("text", text), timeoutMs = 15000) { json, error ->
            Toast.makeText(
                this,
                if (json != null) "Sent to laptop" else (error ?: "Failed"),
                Toast.LENGTH_SHORT
            ).show()
        }
    }

    private fun getClipboard() {
        apiCall("/api/clipboard", null, timeoutMs = 15000) { json, error ->
            val text = json?.optString("text").orEmpty()
            if (text.isNotEmpty()) {
                val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("Gabbar", text))
                Toast.makeText(this, "Copied from laptop", Toast.LENGTH_SHORT).show()
            } else {
                Toast.makeText(this, error ?: "Laptop clipboard is empty", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun localRoutines(): MutableList<Pair<String, String>> {
        val raw = prefs.getString(KEY_ROUTINES, "[]") ?: "[]"
        val out = mutableListOf<Pair<String, String>>()
        try {
            val arr = JSONArray(raw)
            for (i in 0 until arr.length()) {
                val o = arr.optJSONObject(i) ?: continue
                out.add(o.optString("name") to o.optString("commands"))
            }
        } catch (_: Exception) {
        }
        return out
    }

    private fun saveLocalRoutine(name: String, commands: String) {
        val list = localRoutines()
        list.removeAll { it.first == name }
        list.add(name to commands)
        val arr = JSONArray()
        list.forEach { arr.put(JSONObject().put("name", it.first).put("commands", it.second)) }
        prefs.edit().putString(KEY_ROUTINES, arr.toString()).apply()
    }

    private fun loadRoutines() {
        val box = routinesBox ?: return
        box.removeAllViews()
        localRoutines().forEach { (name, commands) ->
            box.addView(listRow("▶  $name") { runRoutine(commands) })
        }
        apiCall("/api/routines", null, timeoutMs = 15000) { json, _ ->
            val names = extractStrings(json, listOf("routines", "items", "data"))
            names.forEach { name ->
                box.addView(listRow("▶  $name") {
                    apiCall("/api/routines", JSONObject().put("name", name),
                        timeoutMs = 60000) { j, e ->
                        Toast.makeText(this, e ?: j?.optString("reply", "Done") ?: "Done",
                            Toast.LENGTH_SHORT).show()
                    }
                })
            }
            if (box.childCount == 0) {
                box.addView(label("No routines yet.", 13f, muted))
            }
        }
    }

    private fun runRoutine(commands: String) {
        val lines = commands.lines().map { it.trim() }.filter { it.isNotEmpty() }
        if (lines.isEmpty()) return
        Toast.makeText(this, "Running routine...", Toast.LENGTH_SHORT).show()
        fun step(index: Int) {
            if (index >= lines.size) {
                Toast.makeText(this, "Routine done", Toast.LENGTH_SHORT).show()
                return
            }
            apiCall("/api/command", JSONObject().put("text", lines[index]),
                timeoutMs = 90000) { _, _ -> step(index + 1) }
        }
        step(0)
    }

    private fun listRow(text: String, onClick: () -> Unit): View {
        val rowView = row().apply {
            gravity = Gravity.CENTER_VERTICAL
            background = cardDrawable()
            setPadding(dp(14), dp(8), dp(10), dp(8))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(8) }
        }
        rowView.addView(label(text, 14f, textColor).apply {
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f)
            maxLines = 2
        })
        rowView.setOnClickListener { onClick() }
        return rowView
    }

    private fun favorites(): MutableSet<String> =
        (prefs.getStringSet(KEY_FAVORITES, emptySet()) ?: emptySet()).toMutableSet()

    private fun loadHistory() {
        val box = historyBox ?: return
        box.removeAllViews()
        val favs = favorites()
        favs.sorted().forEach { cmd ->
            box.addView(historyRow("★ $cmd", cmd, true))
        }
        val local = (prefs.getString(KEY_HISTORY, "") ?: "")
            .lines().filter { it.isNotBlank() }
        local.take(10).forEach { cmd ->
            if (cmd !in favs) box.addView(historyRow(cmd, cmd, false))
        }
        apiCall("/api/history", null, timeoutMs = 15000) { json, _ ->
            val items = extractStrings(json, listOf("history", "items", "data", "commands"))
            items.take(10).forEach { cmd ->
                if (cmd !in favs && cmd !in local) box.addView(historyRow(cmd, cmd, false))
            }
            if (box.childCount == 0) box.addView(label("No history yet.", 13f, muted))
        }
    }

    private fun historyRow(display: String, command: String, isFav: Boolean): View {
        val rowView = row().apply {
            gravity = Gravity.CENTER_VERTICAL
            background = cardDrawable()
            setPadding(dp(14), dp(6), dp(8), dp(6))
            layoutParams = LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(8) }
        }
        rowView.addView(label(display, 14f, textColor).apply {
            layoutParams = LinearLayout.LayoutParams(0, -2, 1f)
            maxLines = 2
        })
        rowView.addView(smallButton(if (isFav) "★" else "☆") {
            val favs = favorites()
            if (isFav) favs.remove(command) else favs.add(command)
            prefs.edit().putStringSet(KEY_FAVORITES, favs).apply()
            loadHistory()
        })
        rowView.setOnClickListener {
            showTab(0)
            sendCommand(command)
        }
        return rowView
    }

    private fun rememberCommand(text: String) {
        val old = (prefs.getString(KEY_HISTORY, "") ?: "")
            .lines().filter { it.isNotBlank() && it != text }
        val updated = (listOf(text) + old).take(30).joinToString("\n")
        prefs.edit().putString(KEY_HISTORY, updated).apply()
    }

    // ============================================================ API
    private fun apiCall(
        path: String,
        body: JSONObject?,
        timeoutMs: Int = 90000,
        done: (JSONObject?, String?) -> Unit
    ) {
        if (baseUrl.isBlank()) {
            done(null, "Not connected. Open More > Setup.")
            return
        }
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
                val code = conn.responseCode
                val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                val text = if (stream != null)
                    BufferedReader(InputStreamReader(stream, Charsets.UTF_8)).readText() else ""
                json = when {
                    text.isBlank() -> JSONObject().put("ok", code in 200..299)
                    text.trimStart().startsWith("[") -> JSONObject().put("items", JSONArray(text))
                    else -> JSONObject(text)
                }
                if (code == 401) error = "Pairing code rejected. Check More > Setup."
                conn.disconnect()
            } catch (_: Exception) {
                error = "Cannot reach the laptop. Check it is on and connected."
            }
            runOnUiThread { done(json, error) }
        }
    }

    private fun normalizeModel(raw: String): String =
        raw.trim().lowercase().removePrefix("models/")
            .replace(Regex("[^a-z0-9.]+"), "-").trim('-')

    private fun extractModels(json: JSONObject?): List<Pair<String, String>> {
        val arr = json?.optJSONArray("models") ?: return emptyList()
        val out = mutableListOf<Pair<String, String>>()
        for (i in 0 until arr.length()) {
            val item = arr.opt(i)
            when (item) {
                is String -> normalizeModel(item).takeIf { it.isNotBlank() }
                    ?.let { out.add(it to it) }
                is JSONObject -> {
                    val id = normalizeModel(item.optString("id"))
                        .ifBlank { normalizeModel(item.optString("name")) }
                    val label = item.optString("name").ifBlank { id }
                    if (id.isNotBlank()) out.add(id to label)
                }
            }
        }
        return out
    }

    private fun extractStrings(json: JSONObject?, keys: List<String>): List<String> {
        if (json == null) return emptyList()
        for (key in keys) {
            val arr = json.optJSONArray(key) ?: continue
            val out = mutableListOf<String>()
            for (i in 0 until arr.length()) {
                val item = arr.opt(i)
                when (item) {
                    is String -> if (item.isNotBlank()) out.add(item)
                    is JSONObject -> {
                        val name = item.optString("name")
                            .ifBlank { item.optString("label") }
                            .ifBlank { item.optString("title") }
                            .ifBlank { item.optString("command") }
                            .ifBlank { item.optString("text") }
                        if (name.isNotBlank()) out.add(name)
                    }
                }
            }
            if (out.isNotEmpty()) return out
        }
        return emptyList()
    }

    private fun apiAction(action: String, value: String, extra: JSONObject? = null) {
        val body = JSONObject().put("action", action).put("value", value)
        if (extra != null) body.put("extra", extra)
        apiCall("/api/action", body, timeoutMs = 20000) { _, _ -> }
    }

    private fun sendCommand(text: String, echo: Boolean = true) {
        if (echo) {
            addBubble(text, true)
            rememberCommand(text)
        }
        val waiting = if (echo) addBubble("Working...", false) else null
        apiCall("/api/command", JSONObject().put("text", text)) { json, error ->
            waiting?.visibility = View.GONE
            when {
                error != null -> if (echo) addBubble(error, false)
                    else Toast.makeText(this, error, Toast.LENGTH_SHORT).show()
                json == null -> if (echo) addBubble("Something went wrong. Try again.", false)
                json.optBoolean("needs_confirmation") ->
                    addConfirmBubble(
                        json.optString("reply", "Are you sure?"),
                        json.optString("pending_id")
                    )
                echo -> addBubble(json.optString("reply", "Done."), false)
            }
        }
    }

    private fun confirmPending(pendingId: String) {
        val waiting = addBubble("Working...", false)
        apiCall("/api/confirm", JSONObject().put("pending_id", pendingId)) { json, error ->
            waiting.visibility = View.GONE
            addBubble(error ?: json?.optString("reply", "Done.") ?: "Done.", false)
        }
    }

    // ---- connection polling: slow, backoff, Offline only after 2 misses
    private val pollRunnable = object : Runnable {
        override fun run() {
            if (!mainVisible || !resumed) return
            pollStatus()
            handler.postDelayed(this, pollDelayMs)
        }
    }

    private fun schedulePoll() {
        handler.removeCallbacks(pollRunnable)
        handler.postDelayed(pollRunnable, pollDelayMs)
    }

    private fun pollStatus() {
        if (pollInFlight || baseUrl.isBlank()) return
        pollInFlight = true
        apiCall("/api/status", null, timeoutMs = 8000) { json, _ ->
            pollInFlight = false
            if (json != null && json.optBoolean("ok", true)) {
                failCount = 0
                pollDelayMs = 12000L
                setOnline(true)
                updateStatus(json)
            } else {
                failCount++
                pollDelayMs = minOf(30000L, 12000L + failCount * 6000L)
                if (failCount >= 2) setOnline(false)
                // one missed check: keep showing last known state, no flicker
            }
        }
    }

    private fun setOnline(nowOnline: Boolean) {
        val was = online
        if (was == nowOnline) {
            renderHeaderStatus()
            return
        }
        online = nowOnline
        renderHeaderStatus()
        if (was == false && nowOnline) {
            Toast.makeText(this, "Laptop connected", Toast.LENGTH_SHORT).show()
            if (currentTab == 1) fetchScreen()
        }
    }

    private fun renderHeaderStatus() {
        val type = connectionTypeShort()
        headerStatus?.text = when (online) {
            true -> "● Online · $type"
            false -> "○ Offline"
            null -> "Connecting..."
        }
        headerStatus?.setTextColor(
            when (online) {
                true -> green
                false -> red
                null -> muted
            }
        )
    }

    private fun updateStatus(json: JSONObject) {
        laptopName = json.optString("computer", "Laptop")
        val battery = json.optString("battery", "")
            .replace("(battery par)", "on battery")
            .replace("(charging)", "charging")
        val ai = if (json.optBoolean("ai_connected")) "AI on" else "AI off"
        val reader = if (json.optBoolean("screen_reader")) "Reader on" else "Reader off"
        statusLine = listOf(
            laptopName,
            if (battery.isNotBlank()) battery else "",
            ai, reader
        ).filter { it.isNotBlank() }.joinToString("  ·  ")
        agentStatus?.text = statusLine
        val screenError = json.optString("screen_error", "")
        controlStatus?.text = if (screenError.isNotBlank()) {
            "$statusLine  ·  Screen: $screenError"
        } else statusLine
    }

    private fun connectionTypeShort(): String {
        val host = try {
            URL(baseUrl).host ?: ""
        } catch (_: Exception) {
            ""
        }
        return when {
            baseUrl.startsWith("https://") -> "HTTPS"
            isTailscaleHost(host) -> "Tailscale"
            else -> "Wi-Fi"
        }
    }

    private fun testConnection(url: String, code: String, done: (Boolean, String) -> Unit) {
        thread {
            var ok = false
            var msg = "Could not connect. Check the address, code and laptop."
            try {
                val conn = URL("$url/api/status").openConnection() as HttpURLConnection
                conn.connectTimeout = 6000; conn.readTimeout = 6000
                conn.setRequestProperty("X-Gabbar-Token", code)
                when (conn.responseCode) {
                    200 -> ok = true
                    401 -> msg = "Pairing code is wrong."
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
            Toast.makeText(this, "Voice recognition is not available", Toast.LENGTH_SHORT).show()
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
                    voiceStatus?.text = text
                    sendCommand(text)
                }
                restartListeningSoon()
            }

            override fun onError(error: Int) {
                if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                    stopListening()
                    Toast.makeText(this@MainActivity, "Microphone permission needed",
                        Toast.LENGTH_SHORT).show()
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
                voiceStatus?.text = "🎤 Listening..."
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
        if (!prefs.getBoolean(KEY_ALWAYS_LISTEN, false)) {
            // single-shot unless always-listen is on
            handler.postDelayed({ if (listening) stopListening() }, 400)
            return
        }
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
            setColor(if (listening) red else accent)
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

    private fun accentButton(text: String): Button = Button(this).apply {
        this.text = text; textSize = 15f; isAllCaps = false
        typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        setTextColor(Color.BLACK)
        background = GradientDrawable().apply {
            cornerRadius = dp(12).toFloat(); setColor(accent)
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
        if (alwaysOnView != null && alwaysOnView?.parent != null &&
            window.attributes.screenBrightness in 0f..0.2f
        ) {
            window.attributes = window.attributes.apply { screenBrightness = -1f }
            handler.removeCallbacks(clockRunnable)
            if (mainVisible) showMain() else showSetup()
        } else if (mainVisible && currentTab != 0) {
            showTab(0)
        } else super.onBackPressed()
    }

    companion object {
        private const val KEY_ADDRESS = "address"
        private const val KEY_URL = "url"
        private const val KEY_TOKEN = "token"
        private const val KEY_MODEL = "model"
        private const val KEY_ACCENT = "accent"
        private const val KEY_KEEP_AWAKE = "keep_awake"
        private const val KEY_ALWAYS_LISTEN = "always_listen"
        private const val KEY_BUBBLE = "bubble"
        private const val KEY_SCREEN_MS = "screen_ms"
        private const val KEY_SCREEN_Q = "screen_q"
        private const val KEY_PAD_SPEED = "pad_speed"
        private const val KEY_ROUTINES = "routines"
        private const val KEY_HISTORY = "history"
        private const val KEY_FAVORITES = "favorites"
    }
}
