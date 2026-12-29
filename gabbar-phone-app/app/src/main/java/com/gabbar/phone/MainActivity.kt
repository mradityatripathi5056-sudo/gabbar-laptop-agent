package com.gabbar.phone

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.inputmethod.EditorInfo
import android.webkit.CookieManager
import android.webkit.PermissionRequest
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.EditText
import android.widget.FrameLayout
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

/**
 * Gabbar phone app v2 - AI Agent + phone se laptop control.
 *
 * Native premium dark UI: connection status card, quick command chips,
 * chat/command input, bada voice button (code words), aur Live Control
 * mode me laptop agent ka poora page (WebView: live screen, touchpad,
 * keyboard). Commands seedha laptop ke /api/command ko jaate hain,
 * status /api/status polling se online/offline dikhta hai.
 *
 * Kahin se bhi connect:
 *  - Ghar ka Wi-Fi IP (192.168.x.x)          -> http, port 8765
 *  - Tailscale IP (100.x.x.x)                -> http, port 8765
 *  - Poora HTTPS link (tunnel/hosted panel)  -> https, kahin ka bhi
 * HTTP sirf private/local address par allow hai, public HTTP nahi.
 * Pairing code har request me X-Gabbar-Token header se jaata hai.
 */
class MainActivity : Activity() {

    private val prefs by lazy { getSharedPreferences("gabbar", Context.MODE_PRIVATE) }
    private val handler = Handler(Looper.getMainLooper())

    // Connection state
    private var baseUrl: String = ""
    private var token: String = ""
    private var online: Boolean? = null
    private var mainVisible = false
    private var pollInFlight = false
    private var resumed = false

    // Main screen views
    private var webView: WebView? = null
    private var webLoaded = false
    private var tokenInjectedForUrl: String? = null
    private var pendingWebPermission: PermissionRequest? = null
    private var agentPane: View? = null
    private var controlPane: View? = null
    private var agentTabBtn: Button? = null
    private var controlTabBtn: Button? = null
    private var onlineDot: View? = null
    private var headerStatus: TextView? = null
    private var laptopNameText: TextView? = null
    private var connTypeText: TextView? = null
    private var batteryText: TextView? = null
    private var aiText: TextView? = null
    private var readerText: TextView? = null
    private var windowText: TextView? = null
    private var chatBox: LinearLayout? = null
    private var chatScroll: ScrollView? = null
    private var commandInput: EditText? = null
    private var micButton: Button? = null
    private var voiceStatus: TextView? = null

    // Voice
    private var speech: SpeechRecognizer? = null
    private var listening = false

    // Theme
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
        if (baseUrl.isNotBlank() && token.isNotBlank()) {
            showAgent()
        } else {
            showSetup()
        }
    }

    override fun onResume() {
        super.onResume()
        resumed = true
        if (mainVisible) {
            pollStatus()
            schedulePoll()
        }
    }

    override fun onPause() {
        resumed = false
        handler.removeCallbacks(pollRunnable)
        super.onPause()
    }

    override fun onDestroy() {
        mainVisible = false
        handler.removeCallbacks(pollRunnable)
        stopListening()
        webView?.destroy()
        super.onDestroy()
    }

    // ================================================================ setup
    private fun showSetup() {
        mainVisible = false
        handler.removeCallbacks(pollRunnable)
        stopListening()
        webView?.destroy()
        webView = null
        webLoaded = false

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(black)
            setPadding(dp(22), dp(30), dp(22), dp(22))
        }

        root.addView(ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(92), dp(92)).apply {
                gravity = Gravity.CENTER_HORIZONTAL
            }
        })
        root.addView(label("Gabbar", 32f, textColor, bold = true, center = true))
        root.addView(
            label(
                "AI Agent + laptop ka pura control, phone se — kahin se bhi.",
                15f, gold, bold = true, center = true
            )
        )
        root.addView(spacer(6))
        root.addView(
            label(
                "Laptop par Gabbar page me jo address aur pairing code dikh raha hai, wahi yahan daalo. Ek baar save ho jayega, phir app khulte hi seedha connect hoga.",
                14f, muted, center = true
            )
        )

        val addressInput = input(
            hint = "192.168.1.5  ya  100.101.102.103  ya  https://...",
            value = prefs.getString(KEY_ADDRESS, "") ?: "",
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        )
        val codeInput = input(
            hint = "Pairing code (12 character)",
            value = prefs.getString(KEY_TOKEN, "") ?: "",
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS
        )
        root.addView(spacer(16))
        root.addView(label("Laptop ka address / link", 14f, gold, bold = true))
        root.addView(addressInput)
        root.addView(spacer(12))
        root.addView(label("Pairing code", 14f, gold, bold = true))
        root.addView(codeInput)

        val status = label("", 14f, muted).apply { setPadding(0, dp(12), 0, dp(4)) }
        root.addView(status)

        val connect = goldButton("Connect karo")
        connect.setOnClickListener {
            val rawAddress = addressInput.text.toString().trim()
            val parsed = parseAddress(rawAddress)
            val code = codeInput.text.toString().trim().uppercase()
            when {
                parsed == null -> status.text =
                    "Address samajh nahi aaya. Wi-Fi wala address (192.168...), Tailscale wala (100....) ya poora https:// link daalo. Public http link suraksha ke liye allow nahi hai."
                code.length < 6 -> status.text =
                    "Pairing code daalo — laptop ke Gabbar page par dikhta hai."
                else -> {
                    status.text = "Connect ho raha hai..."
                    connect.isEnabled = false
                    testConnection(parsed, code) { ok, message ->
                        connect.isEnabled = true
                        if (ok) {
                            prefs.edit()
                                .putString(KEY_ADDRESS, rawAddress)
                                .putString(KEY_URL, parsed)
                                .putString(KEY_TOKEN, code)
                                .apply()
                            baseUrl = parsed
                            token = code
                            online = null
                            showAgent()
                        } else {
                            status.text = message
                        }
                    }
                }
            }
        }
        root.addView(spacer(10))
        root.addView(connect)

        root.addView(spacer(18))
        root.addView(infoCard(
            "Kahin se bhi kaise chalega?",
            "🏠 Ghar par: phone aur laptop ek hi Wi-Fi par rakho, 192.168 wala address daalo.\n\n" +
                "🌍 Ghar ke bahar: dono par Tailscale (free) lagao, phir 100. wala address daalo — duniya me kahin se bhi chalega.\n\n" +
                "🔗 HTTPS link: laptop ke liye koi secure tunnel/hosted link bana hai to poora https:// link yahan daal do.\n\n" +
                "Port forwarding kabhi mat karna — laptop seedha internet par khul jayega, ye surakshit nahi hai."
        ))

        setContentView(ScrollView(this).apply {
            setBackgroundColor(black)
            addView(root)
        })
    }

    // ================================================================ settings
    private fun showSettings() {
        mainVisible = false
        handler.removeCallbacks(pollRunnable)
        stopListening()

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(black)
            setPadding(dp(22), dp(24), dp(22), dp(22))
        }
        root.addView(label("⚙ Settings", 24f, textColor, bold = true))
        root.addView(label("Address ya pairing code badlo, ya disconnect karo.", 14f, muted))
        root.addView(spacer(14))

        val addressInput = input(
            hint = "192.168.1.5 / 100.x.x.x / https://...",
            value = prefs.getString(KEY_ADDRESS, "") ?: baseUrl,
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
        )
        val codeInput = input(
            hint = "Pairing code",
            value = token,
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS
        )
        root.addView(label("Laptop ka address / link", 14f, gold, bold = true))
        root.addView(addressInput)
        root.addView(spacer(12))
        root.addView(label("Pairing code", 14f, gold, bold = true))
        root.addView(codeInput)

        val status = label("", 14f, muted).apply { setPadding(0, dp(12), 0, dp(4)) }
        root.addView(status)

        val save = goldButton("Save karke connect karo")
        save.setOnClickListener {
            val rawAddress = addressInput.text.toString().trim()
            val parsed = parseAddress(rawAddress)
            val code = codeInput.text.toString().trim().uppercase()
            when {
                parsed == null -> status.text =
                    "Address samajh nahi aaya. 192.168..., 100.... (Tailscale) ya https:// link daalo."
                code.length < 6 -> status.text = "Pairing code daalo."
                else -> {
                    status.text = "Connect ho raha hai..."
                    save.isEnabled = false
                    testConnection(parsed, code) { ok, message ->
                        save.isEnabled = true
                        if (ok) {
                            prefs.edit()
                                .putString(KEY_ADDRESS, rawAddress)
                                .putString(KEY_URL, parsed)
                                .putString(KEY_TOKEN, code)
                                .apply()
                            baseUrl = parsed
                            token = code
                            online = null
                            webView?.destroy()
                            webView = null
                            webLoaded = false
                            showAgent()
                        } else {
                            status.text = message
                        }
                    }
                }
            }
        }
        root.addView(spacer(10))
        root.addView(save)
        root.addView(spacer(10))
        root.addView(ghostButton("← Wapas Gabbar par") { showAgent() })
        root.addView(spacer(22))
        root.addView(ghostButton("Disconnect karo (address + code bhool jao)", danger = true) {
            prefs.edit().clear().apply()
            baseUrl = ""
            token = ""
            online = null
            showSetup()
        })
        root.addView(spacer(14))
        root.addView(label("Gabbar AI Agent · Developer: Aditya", 12f, muted, center = true))

        setContentView(ScrollView(this).apply {
            setBackgroundColor(black)
            addView(root)
        })
    }

    // ================================================================ main
    private fun showAgent() {
        mainVisible = true
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(black)
        }

        // Header: logo, naam, online dot + status, settings
        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setBackgroundColor(surface)
            setPadding(dp(12), dp(8), dp(8), dp(8))
        }
        header.addView(ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(40), dp(40))
        })
        val titleBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
            setPadding(dp(10), 0, 0, 0)
        }
        titleBox.addView(label("Gabbar AI Agent", 18f, textColor, bold = true))
        val statusRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        onlineDot = View(this).apply {
            layoutParams = LinearLayout.LayoutParams(dp(10), dp(10))
            background = circleDrawable(muted)
        }
        statusRow.addView(onlineDot)
        headerStatus = label("  Connect ho raha hai...", 13f, muted)
        statusRow.addView(headerStatus)
        titleBox.addView(statusRow)
        header.addView(titleBox)
        header.addView(smallButton("⚙") { showSettings() })
        root.addView(header)

        // Mode tabs: AI Agent / Live Control
        val tabs = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(dp(12), dp(10), dp(12), dp(4))
        }
        agentTabBtn = tabButton("🤖 AI Agent") { showPane(agent = true) }
        controlTabBtn = tabButton("🖥 Live Control") { showPane(agent = false) }
        tabs.addView(agentTabBtn)
        tabs.addView(controlTabBtn)
        root.addView(tabs)

        val content = FrameLayout(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
            )
        }
        agentPane = buildAgentPane()
        controlPane = buildControlPane()
        content.addView(agentPane)
        content.addView(controlPane)
        root.addView(content)
        setContentView(root)

        showPane(agent = true)
        addBubble(
            "Namaste bhai! Main Gabbar hoon — laptop ka AI agent. Neeche likho ya 🎤 dabakar bolo, jaise: \"Chrome kholo\", \"screen padho\", \"Gabbar enter\". Live screen dekhna ho to upar Live Control dabao.",
            mine = false
        )
        pollStatus()
        schedulePoll()
    }

    private fun showPane(agent: Boolean) {
        agentPane?.visibility = if (agent) View.VISIBLE else View.GONE
        controlPane?.visibility = if (agent) View.GONE else View.VISIBLE
        styleTab(agentTabBtn, agent)
        styleTab(controlTabBtn, !agent)
        if (!agent) ensureWebLoaded()
    }

    private fun tabButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text
        textSize = 15f
        setTypeface(typeface, Typeface.BOLD)
        layoutParams = LinearLayout.LayoutParams(0, dp(46), 1f).apply {
            leftMargin = dp(4)
            rightMargin = dp(4)
        }
        setOnClickListener { onClick() }
    }

    private fun styleTab(button: Button?, selected: Boolean) {
        button ?: return
        button.setTextColor(if (selected) Color.BLACK else muted)
        button.background = GradientDrawable().apply {
            setColor(if (selected) gold else surface2)
            cornerRadius = dp(14).toFloat()
            if (!selected) setStroke(dp(1), stroke)
        }
    }

    // ------------------------------------------------------------ agent pane
    private fun buildAgentPane(): View {
        val pane = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(6), dp(12), dp(10))
        }

        // Connection status card
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = cardDrawable()
            setPadding(dp(16), dp(12), dp(16), dp(12))
        }
        laptopNameText = label("💻 Laptop", 17f, textColor, bold = true)
        card.addView(laptopNameText)
        connTypeText = label(connectionTypeLabel(), 13f, gold)
        card.addView(connTypeText)
        val row1 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        batteryText = statLabel("🔋 Battery: —")
        aiText = statLabel("🧠 AI: —")
        row1.addView(batteryText)
        row1.addView(aiText)
        card.addView(row1)
        val row2 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        readerText = statLabel("👀 Screen reader: —")
        windowText = statLabel("🪟 —")
        row2.addView(readerText)
        row2.addView(windowText)
        card.addView(row2)
        pane.addView(card)

        // Quick command chips
        val chips = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setPadding(0, dp(10), 0, dp(2))
        }
        val quick = listOf(
            "👀 Screen padho" to "screen padho",
            "📸 Screenshot" to "screenshot lo",
            "🌐 Chrome kholo" to "Chrome kholo",
            "▶️ YouTube" to "YouTube kholo",
            "🔊 Volume +" to "volume badhao",
            "🔉 Volume −" to "volume kam karo",
            "⏎ Enter" to "Gabbar enter",
            "🔒 Lock" to "laptop lock karo"
        )
        for ((title, command) in quick) {
            chips.addView(chipButton(title) { sendCommand(command) })
        }
        pane.addView(HorizontalScrollView(this).apply {
            isHorizontalScrollBarEnabled = false
            addView(chips)
        })

        // Chat
        chatBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(2), dp(8), dp(2), dp(8))
        }
        chatScroll = ScrollView(this).apply {
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
            )
            addView(chatBox)
        }
        pane.addView(chatScroll)

        voiceStatus = label("", 13f, gold, center = true)
        pane.addView(voiceStatus)

        // Input bar: bada mic, command input, bhejo
        val inputBar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(4), 0, 0)
        }
        micButton = Button(this).apply {
            text = "🎤"
            textSize = 22f
            setTextColor(Color.BLACK)
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(gold)
            }
            layoutParams = LinearLayout.LayoutParams(dp(58), dp(58))
            setOnClickListener { toggleListening() }
        }
        inputBar.addView(micButton)
        commandInput = input(
            hint = "Gabbar ko bolo... jaise: Chrome me YouTube kholo",
            value = "",
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
        ).apply {
            layoutParams = LinearLayout.LayoutParams(0, dp(54), 1f).apply {
                leftMargin = dp(10)
                rightMargin = dp(10)
            }
            imeOptions = EditorInfo.IME_ACTION_SEND
            setOnEditorActionListener { _, actionId, _ ->
                if (actionId == EditorInfo.IME_ACTION_SEND) {
                    submitTypedCommand()
                    true
                } else {
                    false
                }
            }
        }
        inputBar.addView(commandInput)
        inputBar.addView(Button(this).apply {
            text = "Bhejo"
            textSize = 15f
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(Color.BLACK)
            background = GradientDrawable().apply {
                setColor(gold)
                cornerRadius = dp(14).toFloat()
            }
            layoutParams = LinearLayout.LayoutParams(dp(76), dp(54))
            setOnClickListener { submitTypedCommand() }
        })
        pane.addView(inputBar)
        return pane
    }

    private fun statLabel(text: String): TextView = label(text, 13f, muted).apply {
        layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
    }

    private fun chipButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text
        textSize = 14f
        setTextColor(textColor)
        background = GradientDrawable().apply {
            setColor(surface2)
            cornerRadius = dp(20).toFloat()
            setStroke(dp(1), stroke)
        }
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, dp(42)
        ).apply { rightMargin = dp(8) }
        setPadding(dp(16), 0, dp(16), 0)
        setOnClickListener { onClick() }
    }

    private fun submitTypedCommand() {
        val text = commandInput?.text?.toString()?.trim().orEmpty()
        if (text.isBlank()) return
        commandInput?.setText("")
        sendCommand(text)
    }

    // ------------------------------------------------------------ chat
    private fun addBubble(text: String, mine: Boolean): TextView {
        val bubble = TextView(this).apply {
            this.text = text
            textSize = 15f
            setTextColor(if (mine) Color.BLACK else textColor)
            if (mine) setTypeface(typeface, Typeface.BOLD)
            background = GradientDrawable().apply {
                setColor(if (mine) gold else surface2)
                cornerRadius = dp(16).toFloat()
                if (!mine) setStroke(dp(1), stroke)
            }
            setPadding(dp(14), dp(10), dp(14), dp(10))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                gravity = if (mine) Gravity.END else Gravity.START
                topMargin = dp(5)
                bottomMargin = dp(5)
                if (mine) leftMargin = dp(48) else rightMargin = dp(48)
            }
        }
        chatBox?.addView(bubble)
        scrollChatToBottom()
        return bubble
    }

    private fun scrollChatToBottom() {
        chatScroll?.post {
            chatScroll?.fullScroll(View.FOCUS_DOWN)
        }
    }

    private fun addConfirmBubble(reply: String, pendingId: String) {
        addBubble(reply, mine = false)
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                topMargin = dp(2)
                bottomMargin = dp(8)
            }
        }
        val yes = chipButton("✅ Haan, pakka karo") {
            row.visibility = View.GONE
            confirmPending(pendingId)
        }
        val no = chipButton("Rehne do") {
            row.visibility = View.GONE
            addBubble("Theek hai bhai, nahi kiya.", mine = false)
        }
        row.addView(yes)
        row.addView(no)
        chatBox?.addView(row)
        scrollChatToBottom()
    }

    // ------------------------------------------------------------ control pane
    private fun buildControlPane(): View {
        val pane = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(6), dp(8), dp(8))
        }
        val bar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        bar.addView(label("🖥 Live screen — tap = click, touchpad, keyboard sab andar hai", 13f, muted).apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        bar.addView(smallButton("↻ Reload") {
            ensureWebLoaded(force = true)
        })
        pane.addView(bar)

        val web = webView ?: createWebView()
        (web.parent as? ViewGroup)?.removeView(web)
        web.layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
        )
        pane.addView(web)
        return pane
    }

    private fun createWebView(): WebView {
        val web = WebView(this).apply {
            setBackgroundColor(black)
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mediaPlaybackRequiresUserGesture = false
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.loadWithOverviewMode = true
            settings.useWideViewPort = true
            settings.builtInZoomControls = true
            settings.displayZoomControls = false
            CookieManager.getInstance().setAcceptCookie(true)
            CookieManager.getInstance().setAcceptThirdPartyCookies(this, false)

            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(
                    view: WebView, request: WebResourceRequest
                ): Boolean {
                    val uri = request.url
                    // Sirf apne laptop wala host app ke andar, baaki browser me.
                    return if (isOwnHost(uri)) {
                        false
                    } else {
                        try {
                            startActivity(Intent(Intent.ACTION_VIEW, uri))
                        } catch (_: Exception) {
                        }
                        true
                    }
                }

                override fun onPageFinished(view: WebView, pageUrl: String) {
                    injectToken(view, pageUrl)
                }

                override fun onReceivedError(
                    view: WebView, request: WebResourceRequest, error: WebResourceError
                ) {
                    if (request.isForMainFrame) {
                        webLoaded = false
                        Toast.makeText(
                            this@MainActivity,
                            "Laptop se connect nahi hua. Laptop chalu hai? Settings me address check karo.",
                            Toast.LENGTH_LONG
                        ).show()
                    }
                }
            }

            webChromeClient = object : WebChromeClient() {
                override fun onPermissionRequest(request: PermissionRequest) {
                    if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) ==
                        PackageManager.PERMISSION_GRANTED
                    ) {
                        request.grant(request.resources)
                    } else {
                        pendingWebPermission = request
                        requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), REQ_MIC)
                    }
                }
            }
        }
        webView = web
        return web
    }

    private fun ensureWebLoaded(force: Boolean = false) {
        val web = webView ?: return
        if (baseUrl.isBlank()) return
        if (force || !webLoaded) {
            webLoaded = true
            tokenInjectedForUrl = null
            web.loadUrl("$baseUrl/")
        }
    }

    /** Pairing code page ke localStorage me daal do, taaki dobara na maange. */
    private fun injectToken(view: WebView, pageUrl: String) {
        if (tokenInjectedForUrl == pageUrl) return
        val js = """
            (function(){
              var t = localStorage.getItem('gabbarToken') || '';
              if (t !== ${JSONObject.quote(token)}) {
                localStorage.setItem('gabbarToken', ${JSONObject.quote(token)});
                return 'set';
              }
              return 'ok';
            })();
        """.trimIndent()
        view.evaluateJavascript(js) { result ->
            tokenInjectedForUrl = pageUrl
            if (result != null && result.contains("set")) {
                view.reload()
            }
        }
    }

    private fun isOwnHost(uri: Uri): Boolean {
        val base = Uri.parse(baseUrl)
        val host = uri.host ?: return false
        return host.equals(base.host, ignoreCase = true)
    }

    // ================================================================ API
    /** Laptop agent ko JSON call. Callback hamesha UI thread par. */
    private fun apiCall(
        method: String,
        path: String,
        body: JSONObject?,
        timeoutMs: Int = 20000,
        done: (Int, JSONObject?) -> Unit
    ) {
        val url = baseUrl + path
        val code = token
        thread {
            var status = -1
            var json: JSONObject? = null
            try {
                val conn = URL(url).openConnection() as HttpURLConnection
                conn.requestMethod = method
                conn.connectTimeout = timeoutMs
                conn.readTimeout = timeoutMs
                conn.setRequestProperty("X-Gabbar-Token", code)
                conn.setRequestProperty("Accept", "application/json")
                if (body != null) {
                    conn.doOutput = true
                    conn.setRequestProperty("Content-Type", "application/json")
                    conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                }
                status = conn.responseCode
                val stream = if (status in 200..299) conn.inputStream else conn.errorStream
                if (stream != null) {
                    val text = BufferedReader(InputStreamReader(stream, Charsets.UTF_8))
                        .use { it.readText() }
                    if (text.isNotBlank()) {
                        json = try {
                            JSONObject(text)
                        } catch (_: Exception) {
                            null
                        }
                    }
                }
                conn.disconnect()
            } catch (_: Exception) {
                status = -1
                json = null
            }
            val finalStatus = status
            val finalJson = json
            runOnUiThread { done(finalStatus, finalJson) }
        }
    }

    private fun sendCommand(text: String) {
        val command = text.trim()
        if (command.isBlank()) return
        addBubble(command, mine = true)
        val thinking = addBubble("Gabbar kar raha hai...", mine = false)
        apiCall("POST", "/api/command", JSONObject().put("text", command)) { status, json ->
            when {
                status == 200 && json != null -> {
                    val reply = json.optString("reply", "Ho gaya bhai.")
                    if (json.optBoolean("needs_confirmation", false)) {
                        thinking.text = "⚠ Ek baar pakka kar lo:"
                        addConfirmBubble(reply, json.optString("pending_id", ""))
                    } else {
                        thinking.text = reply
                    }
                }
                status == 401 -> thinking.text =
                    "Pairing code galat lag raha hai. ⚙ Settings me code check karo."
                else -> {
                    thinking.text =
                        "Laptop se jawab nahi aaya bhai. Laptop chalu hai? Upar status dekho — offline hai to Wi-Fi/Tailscale check karo, main khud dobara connect karne ki koshish karta rahunga."
                    setOnline(false)
                }
            }
            scrollChatToBottom()
            pollStatus()
            refreshWebScreen()
        }
    }

    private fun confirmPending(pendingId: String) {
        if (pendingId.isBlank()) {
            addBubble("Ye confirmation purana ho gaya, command dobara bolo.", mine = false)
            return
        }
        val thinking = addBubble("Kar raha hoon...", mine = false)
        apiCall("POST", "/api/confirm", JSONObject().put("pending_id", pendingId)) { status, json ->
            thinking.text = if (status == 200 && json != null) {
                json.optString("reply", "Ho gaya bhai.")
            } else {
                "Laptop se jawab nahi aaya, dobara try karo."
            }
            scrollChatToBottom()
            pollStatus()
            refreshWebScreen()
        }
    }

    private fun refreshWebScreen() {
        val web = webView ?: return
        if (!webLoaded) return
        web.evaluateJavascript(
            "if (typeof refreshScreen === 'function') { refreshScreen(); }",
            null
        )
    }

    // ------------------------------------------------------------ status polling
    private val pollRunnable = object : Runnable {
        override fun run() {
            pollStatus()
            schedulePoll()
        }
    }

    private fun schedulePoll() {
        handler.removeCallbacks(pollRunnable)
        if (mainVisible && resumed) {
            handler.postDelayed(pollRunnable, 5000)
        }
    }

    private fun pollStatus() {
        if (!mainVisible || baseUrl.isBlank() || pollInFlight) return
        pollInFlight = true
        apiCall("GET", "/api/status", null, timeoutMs = 5000) { status, json ->
            pollInFlight = false
            if (!mainVisible) return@apiCall
            if (status == 200 && json != null) {
                setOnline(true)
                updateStatusCard(json)
            } else if (status == 401) {
                setOnline(false)
                headerStatus?.text = "  Pairing code galat hai — ⚙ Settings check karo"
            } else {
                setOnline(false)
            }
        }
    }

    private fun setOnline(nowOnline: Boolean) {
        val was = online
        online = nowOnline
        onlineDot?.background = circleDrawable(if (nowOnline) green else red)
        headerStatus?.text = if (nowOnline) {
            "  Online hai — " + connectionTypeShort()
        } else {
            "  Offline — dobara connect kar raha hoon..."
        }
        headerStatus?.setTextColor(if (nowOnline) green else red)
        if (was == false && nowOnline) {
            Toast.makeText(this, "Gabbar phir online ho gaya bhai ✅", Toast.LENGTH_SHORT).show()
            if (webLoaded) ensureWebLoaded(force = true)
        }
    }

    private fun updateStatusCard(json: JSONObject) {
        val computer = json.optString("computer", "Laptop")
        val version = json.optString("version", "")
        laptopNameText?.text = "💻 $computer" + if (version.isNotBlank()) "  ·  Gabbar v$version" else ""
        connTypeText?.text = connectionTypeLabel() + "  ·  " + baseUrl
        val battery = json.optString("battery", "")
        batteryText?.text = "🔋 Battery: " + if (battery.isNotBlank()) battery else "—"
        aiText?.text = "🧠 AI: " + if (json.optBoolean("ai_connected", false)) "Connected ✅" else "Local mode"
        readerText?.text = "👀 Screen reader: " +
            if (json.optBoolean("screen_reader", true)) "ON" else "Band"
        val window = json.optString("screen_window", "")
        windowText?.text = "🪟 " + if (window.isNotBlank()) window.take(28) else "—"
    }

    private fun connectionTypeLabel(): String {
        val uri = Uri.parse(baseUrl)
        val host = uri.host ?: return "Laptop se connect"
        return when {
            uri.scheme.equals("https", ignoreCase = true) ->
                "🔗 HTTPS link — kahin se bhi chalega"
            isTailscaleHost(host) ->
                "🌍 Tailscale — ghar ke bahar se bhi chalega"
            else -> "🏠 Ghar ka Wi-Fi"
        }
    }

    private fun connectionTypeShort(): String {
        val uri = Uri.parse(baseUrl)
        val host = uri.host ?: return ""
        return when {
            uri.scheme.equals("https", ignoreCase = true) -> "HTTPS"
            isTailscaleHost(host) -> "Tailscale"
            else -> "Wi-Fi"
        }
    }

    private fun testConnection(url: String, code: String, done: (Boolean, String) -> Unit) {
        thread {
            var ok = false
            var message = "Laptop se connect nahi hua."
            try {
                val conn = URL("$url/api/status").openConnection() as HttpURLConnection
                conn.connectTimeout = 7000
                conn.readTimeout = 7000
                conn.setRequestProperty("X-Gabbar-Token", code)
                when (conn.responseCode) {
                    200 -> ok = true
                    401 -> message =
                        "Pairing code galat hai. Laptop ke Gabbar page par dikhne wala code daalo."
                    else -> message =
                        "Laptop ne jawab diya lekin kuch gadbad hai (code ${conn.responseCode})."
                }
                conn.disconnect()
            } catch (_: Exception) {
                message = "Laptop nahi mila. Check karo: laptop chalu hai, Gabbar chal raha hai, " +
                    "address sahi hai. Ghar par ho to dono ek Wi-Fi par rakho; bahar ho to dono par Tailscale ON rakho."
            }
            runOnUiThread { done(ok, message) }
        }
    }

    // ================================================================ voice
    private fun toggleListening() {
        if (listening) {
            stopListening()
            voiceStatus?.text = ""
            return
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) !=
            PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), REQ_MIC_LISTEN)
            return
        }
        startListening()
    }

    private fun startListening() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Toast.makeText(
                this,
                "Is phone par voice recognition nahi hai, likh kar command do.",
                Toast.LENGTH_LONG
            ).show()
            return
        }
        listening = true
        updateMicButton()
        voiceStatus?.text = "🔴 Sun raha hoon... bolo: \"Gabbar click\", \"Chrome kholo\", \"screen padho\" (band karne ko 🎤 phir dabao)"

        speech?.destroy()
        speech = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onResults(results: Bundle?) {
                    val heard = results
                        ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                        ?.firstOrNull()?.trim().orEmpty()
                    if (heard.isNotBlank()) {
                        voiceStatus?.text = "🎤 Suna: \"$heard\""
                        sendCommand(heard)
                    }
                    restartListeningSoon()
                }

                override fun onError(error: Int) {
                    if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                        stopListening()
                        voiceStatus?.text = "Mic ki permission bina voice nahi chalega."
                    } else {
                        // Chup rehne par timeout aata hai - hamesha sunte raho
                        restartListeningSoon()
                    }
                }

                override fun onReadyForSpeech(params: Bundle?) {}
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onPartialResults(partialResults: Bundle?) {
                    val partial = partialResults
                        ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                        ?.firstOrNull()?.trim().orEmpty()
                    if (partial.isNotBlank() && listening) {
                        voiceStatus?.text = "🎤 \"$partial...\""
                    }
                }
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
        }
        listenOnce()
    }

    private fun listenOnce() {
        if (!listening) return
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "hi-IN")
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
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
        handler.postDelayed({ if (listening) listenOnce() }, 600)
    }

    private fun stopListening() {
        listening = false
        updateMicButton()
        try {
            speech?.stopListening()
        } catch (_: Exception) {
        }
        speech?.destroy()
        speech = null
    }

    private fun updateMicButton() {
        val mic = micButton ?: return
        mic.text = if (listening) "🔴" else "🎤"
        mic.background = GradientDrawable().apply {
            shape = GradientDrawable.OVAL
            setColor(if (listening) red else gold)
        }
    }

    override fun onRequestPermissionsResult(
        requestCode: Int, permissions: Array<out String>, grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        val granted = grantResults.isNotEmpty() &&
            grantResults[0] == PackageManager.PERMISSION_GRANTED
        when (requestCode) {
            REQ_MIC -> {
                val request = pendingWebPermission
                if (request != null) {
                    if (granted) request.grant(request.resources) else request.deny()
                }
                pendingWebPermission = null
            }
            REQ_MIC_LISTEN -> {
                if (granted) startListening()
                else Toast.makeText(this, "Mic ki permission bina voice nahi chalega.", Toast.LENGTH_LONG).show()
            }
        }
    }

    // ================================================================ address
    /**
     * Teen tarah ke address accept hote hain:
     *  "192.168.1.5" / "100.101.102.103" / "192.168.1.5:8765"  -> http://host:8765
     *  "https://kuch-bhi.example.com" (tunnel/hosted link)     -> waisa ka waisa
     *  "mera-laptop.trycloudflare.com" (bina scheme wala naam) -> https://naam
     * Public http:// link reject hota hai (bina encryption ke control nahi).
     */
    private fun parseAddress(raw: String): String? {
        var value = raw.trim().trimEnd('/')
        if (value.isBlank()) return null
        val lower = value.lowercase()
        val hasScheme = lower.startsWith("http://") || lower.startsWith("https://")
        if (!hasScheme) {
            val hostPart = value.substringBefore('/').substringBefore(':')
            value = if (isPrivateHost(hostPart)) "http://$value" else "https://$value"
        }
        return try {
            val uri = Uri.parse(value)
            val scheme = uri.scheme?.lowercase() ?: return null
            val host = uri.host ?: return null
            if (uri.userInfo != null) return null
            val path = (uri.path ?: "").trimEnd('/')
            when (scheme) {
                "https" -> {
                    val portPart = if (uri.port > 0) ":${uri.port}" else ""
                    "https://$host$portPart$path"
                }
                "http" -> {
                    if (!isPrivateHost(host)) return null
                    val port = if (uri.port > 0) uri.port else 8765
                    "http://$host:$port$path"
                }
                else -> null
            }
        } catch (_: Exception) {
            null
        }
    }

    /** Ghar ke network / Tailscale wale address. */
    private fun isPrivateHost(host: String): Boolean {
        val h = host.lowercase()
        if (h == "localhost" || h.endsWith(".local")) return true
        val parts = h.split(".")
        if (parts.size != 4) return false
        val nums = parts.map { it.toIntOrNull() ?: return false }
        if (nums.any { it !in 0..255 }) return false
        return when (nums[0]) {
            10, 127 -> true
            192 -> nums[1] == 168
            172 -> nums[1] in 16..31
            100 -> nums[1] in 64..127 // Tailscale
            else -> false
        }
    }

    private fun isTailscaleHost(host: String): Boolean {
        val parts = host.split(".")
        if (parts.size != 4) return false
        val first = parts[0].toIntOrNull() ?: return false
        val second = parts[1].toIntOrNull() ?: return false
        return first == 100 && second in 64..127
    }

    // ================================================================ UI helpers
    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()

    private fun spacer(heightDp: Int): View = View(this).apply {
        layoutParams = LinearLayout.LayoutParams(1, dp(heightDp))
    }

    private fun circleDrawable(color: Int): GradientDrawable = GradientDrawable().apply {
        shape = GradientDrawable.OVAL
        setColor(color)
    }

    private fun cardDrawable(): GradientDrawable = GradientDrawable().apply {
        setColor(surface)
        cornerRadius = dp(18).toFloat()
        setStroke(dp(1), stroke)
    }

    private fun label(
        text: String, sizeSp: Float, color: Int,
        bold: Boolean = false, center: Boolean = false
    ): TextView = TextView(this).apply {
        this.text = text
        textSize = sizeSp
        setTextColor(color)
        if (bold) setTypeface(typeface, Typeface.BOLD)
        if (center) gravity = Gravity.CENTER_HORIZONTAL
        setPadding(0, dp(3), 0, dp(3))
    }

    private fun input(hint: String, value: String, inputType: Int): EditText =
        EditText(this).apply {
            this.hint = hint
            setText(value)
            this.inputType = inputType
            setTextColor(textColor)
            setHintTextColor(muted)
            textSize = 16f
            background = GradientDrawable().apply {
                setColor(surface)
                cornerRadius = dp(14).toFloat()
                setStroke(dp(1), stroke)
            }
            setPadding(dp(14), dp(13), dp(14), dp(13))
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { topMargin = dp(6) }
        }

    private fun goldButton(text: String): Button = Button(this).apply {
        this.text = text
        textSize = 16f
        setTypeface(typeface, Typeface.BOLD)
        setTextColor(Color.BLACK)
        background = GradientDrawable().apply {
            setColor(gold)
            cornerRadius = dp(14).toFloat()
        }
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(54)
        )
    }

    private fun ghostButton(
        text: String,
        danger: Boolean = false,
        onClick: () -> Unit
    ): Button = Button(this).apply {
        this.text = text
        textSize = 15f
        setTextColor(if (danger) red else textColor)
        background = GradientDrawable().apply {
            setColor(surface2)
            cornerRadius = dp(14).toFloat()
            setStroke(dp(1), if (danger) red else stroke)
        }
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(50)
        )
        setOnClickListener { onClick() }
    }

    private fun smallButton(text: String, onClick: () -> Unit): Button = Button(this).apply {
        this.text = text
        textSize = 15f
        setTextColor(textColor)
        background = GradientDrawable().apply {
            setColor(surface2)
            cornerRadius = dp(10).toFloat()
            setStroke(dp(1), stroke)
        }
        layoutParams = LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, dp(42)
        ).apply { leftMargin = dp(6) }
        setPadding(dp(12), 0, dp(12), 0)
        setOnClickListener { onClick() }
    }

    private fun infoCard(title: String, body: String): View =
        LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = cardDrawable()
            setPadding(dp(16), dp(12), dp(16), dp(12))
            addView(label(title, 15f, gold, bold = true))
            addView(label(body, 13f, muted))
        }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        val web = webView
        if (mainVisible && controlPane?.visibility == View.VISIBLE &&
            web != null && web.canGoBack()
        ) {
            web.goBack()
        } else if (mainVisible && controlPane?.visibility == View.VISIBLE) {
            showPane(agent = true)
        } else {
            @Suppress("DEPRECATION")
            super.onBackPressed()
        }
    }

    companion object {
        private const val KEY_ADDRESS = "address"
        private const val KEY_URL = "url"
        private const val KEY_TOKEN = "token"
        private const val REQ_MIC = 101
        private const val REQ_MIC_LISTEN = 102
    }
}
