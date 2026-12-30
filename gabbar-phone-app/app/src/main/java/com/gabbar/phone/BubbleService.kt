package com.gabbar.phone

import android.app.Service
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.WindowManager
import android.widget.Button
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread
import kotlin.math.abs

/**
 * Floating Gabbar shortcut bubble.
 * Tap: open app with voice. Long-press: lock the laptop. Drag to move.
 */
class BubbleService : Service() {

    private var windowManager: WindowManager? = null
    private var bubble: Button? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        if (!Settings.canDrawOverlays(this)) {
            stopSelf()
            return
        }
        windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        val density = resources.displayMetrics.density
        val size = (56 * density).toInt()
        val accent = getSharedPreferences("gabbar", Context.MODE_PRIVATE)
            .getInt("accent", Color.parseColor("#F5C518"))

        val view = Button(this).apply {
            text = "G"
            textSize = 22f
            minWidth = 0
            minHeight = 0
            minimumWidth = 0
            minimumHeight = 0
            setPadding(0, 0, 0, 0)
            includeFontPadding = false
            isAllCaps = false
            setTextColor(Color.BLACK)
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(accent)
                setStroke((2 * density).toInt(), Color.BLACK)
            }
            alpha = 0.95f
        }
        bubble = view

        val params = WindowManager.LayoutParams(
            size, size,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = (16 * density).toInt()
            y = (240 * density).toInt()
        }

        var downX = 0f
        var downY = 0f
        var startX = 0
        var startY = 0
        var downAt = 0L
        view.setOnTouchListener { v, event ->
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    downX = event.rawX; downY = event.rawY
                    startX = params.x; startY = params.y
                    downAt = System.currentTimeMillis()
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    params.x = startX + (event.rawX - downX).toInt()
                    params.y = startY + (event.rawY - downY).toInt()
                    try {
                        windowManager?.updateViewLayout(view, params)
                    } catch (_: Exception) {
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    val moved = abs(event.rawX - downX) + abs(event.rawY - downY)
                    val held = System.currentTimeMillis() - downAt
                    if (moved < 24 * density) {
                        if (held >= 600) lockLaptop() else openVoice()
                    }
                    v.performClick()
                    true
                }
                else -> true
            }
        }

        try {
            windowManager?.addView(view, params)
        } catch (_: Exception) {
            stopSelf()
        }
    }

    private fun openVoice() {
        val intent = Intent(this, MainActivity::class.java).apply {
            action = Intent.ACTION_VIEW
            data = Uri.parse("gabbar://voice")
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        }
        startActivity(intent)
    }

    private fun lockLaptop() {
        val prefs = getSharedPreferences("gabbar", Context.MODE_PRIVATE)
        val baseUrl = prefs.getString("url", "") ?: ""
        val token = prefs.getString("token", "") ?: ""
        if (baseUrl.isBlank() || token.isBlank()) return
        thread {
            try {
                val conn = URL("$baseUrl/api/command").openConnection() as HttpURLConnection
                conn.connectTimeout = 5000; conn.readTimeout = 15000
                conn.requestMethod = "POST"
                conn.doOutput = true
                conn.setRequestProperty("X-Gabbar-Token", token)
                conn.setRequestProperty("Content-Type", "application/json")
                conn.outputStream.use {
                    it.write(
                        JSONObject().put("text", "lock the laptop")
                            .toString().toByteArray(Charsets.UTF_8)
                    )
                }
                conn.responseCode
                conn.disconnect()
            } catch (_: Exception) {
            }
        }
    }

    override fun onDestroy() {
        try {
            bubble?.let { windowManager?.removeView(it) }
        } catch (_: Exception) {
        }
        bubble = null
        super.onDestroy()
    }
}
