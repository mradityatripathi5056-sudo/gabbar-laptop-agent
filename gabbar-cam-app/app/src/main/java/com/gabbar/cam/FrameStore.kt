package com.gabbar.cam

import java.util.concurrent.atomic.AtomicInteger

/**
 * Shared state between the sharing service, the HTTP server and the UI.
 * Only the latest JPEG frame per source is kept; stale frames are dropped
 * so viewers always see the newest picture instead of a growing queue.
 */
object FrameStore {
    const val PORT = 8787

    @Volatile var pin: String = ""
    @Volatile var sharing: Boolean = false
    @Volatile var screenAvailable: Boolean = false
    @Volatile var facingFront: Boolean = false
    @Volatile var torchOn: Boolean = false

    @Volatile var cameraJpeg: ByteArray? = null
    @Volatile var cameraTs: Long = 0L
    @Volatile var screenJpeg: ByteArray? = null
    @Volatile var screenTs: Long = 0L

    /** Number of viewers currently receiving a stream (all devices). */
    val viewers = AtomicInteger(0)

    /** Set by ShareService; actions: front, back, torch_on, torch_off. */
    @Volatile var controller: ((String) -> Unit)? = null

    fun frameFor(source: String): Pair<ByteArray?, Long> =
        if (source == "screen") screenJpeg to screenTs else cameraJpeg to cameraTs

    fun reset() {
        sharing = false
        screenAvailable = false
        torchOn = false
        cameraJpeg = null
        screenJpeg = null
        cameraTs = 0L
        screenTs = 0L
        controller = null
    }
}
