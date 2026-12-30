package com.gabbar.cam

import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.ImageFormat
import android.graphics.PixelFormat
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CaptureRequest
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.PowerManager
import android.view.Surface
import java.io.ByteArrayOutputStream

/**
 * Foreground service that shares this phone's camera + screen.
 * Sharing is always visible: persistent notification with a Stop action,
 * plus Android's own camera indicator. The host grants camera permission
 * and MediaProjection consent before this service starts.
 */
class ShareService : Service() {

    companion object {
        const val ACTION_STOP = "com.gabbar.cam.STOP"
        const val EXTRA_RESULT_CODE = "result_code"
        const val EXTRA_RESULT_DATA = "result_data"
        private const val NOTIF_ID = 1
        private const val CHANNEL_ID = "gabbar_cam"
    }

    private var httpServer: HttpServer? = null
    private var wakeLock: PowerManager.WakeLock? = null

    private var cameraThread: HandlerThread? = null
    private var cameraHandler: Handler? = null
    private var cameraDevice: CameraDevice? = null
    private var captureSession: CameraCaptureSession? = null
    private var cameraReader: ImageReader? = null
    private var sensorOrientation = 90
    private var flashAvailable = false
    private var lastCameraFrameAt = 0L

    private var screenThread: HandlerThread? = null
    private var screenHandler: Handler? = null
    private var mediaProjection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var screenReader: ImageReader? = null
    private var lastScreenFrameAt = 0L

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (FrameStore.sharing) return START_NOT_STICKY

        val prefs = getSharedPreferences("gabbar_cam", Context.MODE_PRIVATE)
        FrameStore.pin = prefs.getString("pin", "") ?: ""

        @Suppress("DEPRECATION")
        val resultData: Intent? = intent?.getParcelableExtra(EXTRA_RESULT_DATA)
        val resultCode = intent?.getIntExtra(EXTRA_RESULT_CODE, 0) ?: 0
        val withScreen = resultData != null

        // Foreground first (Android 14: mediaProjection type must be active
        // before getMediaProjection), notification always visible.
        val notification = buildNotification(withScreen)
        if (Build.VERSION.SDK_INT >= 29) {
            var type = ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA
            if (withScreen) {
                type = type or ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
            }
            startForeground(NOTIF_ID, notification, type)
        } else {
            startForeground(NOTIF_ID, notification)
        }

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "DeviceSync::sharing")
        wakeLock?.acquire()

        FrameStore.sharing = true
        FrameStore.facingFront = false
        FrameStore.torchOn = false
        FrameStore.controller = { action -> handleControl(action) }

        httpServer = HttpServer(FrameStore.PORT).also { it.start() }

        cameraThread = HandlerThread("gabbar-cam-camera").also { it.start() }
        cameraHandler = Handler(cameraThread!!.looper)
        cameraHandler?.post { openCamera(front = false) }

        if (withScreen) {
            screenThread = HandlerThread("gabbar-cam-screen").also { it.start() }
            screenHandler = Handler(screenThread!!.looper)
            startScreenCapture(resultCode, resultData!!)
        }

        return START_NOT_STICKY
    }

    override fun onDestroy() {
        FrameStore.reset()
        try { httpServer?.stop() } catch (e: Exception) { }
        httpServer = null
        cameraHandler?.post { closeCamera() }
        try { virtualDisplay?.release() } catch (e: Exception) { }
        try { screenReader?.close() } catch (e: Exception) { }
        try { mediaProjection?.stop() } catch (e: Exception) { }
        virtualDisplay = null
        screenReader = null
        mediaProjection = null
        try { wakeLock?.release() } catch (e: Exception) { }
        wakeLock = null
        cameraThread?.quitSafely()
        screenThread?.quitSafely()
        super.onDestroy()
    }

    // ---------- control from viewers ----------

    private fun handleControl(action: String) {
        cameraHandler?.post {
            when (action) {
                "front" -> if (!FrameStore.facingFront) {
                    FrameStore.facingFront = true
                    FrameStore.torchOn = false
                    openCamera(front = true)
                }
                "back" -> if (FrameStore.facingFront) {
                    FrameStore.facingFront = false
                    openCamera(front = false)
                }
                "torch_on" -> {
                    FrameStore.torchOn = true
                    updateRepeatingRequest()
                }
                "torch_off" -> {
                    FrameStore.torchOn = false
                    updateRepeatingRequest()
                }
            }
        }
    }

    // ---------- camera (Camera2, JPEG frames) ----------

    @SuppressLint("MissingPermission")
    private fun openCamera(front: Boolean) {
        closeCamera()
        try {
            val manager = getSystemService(Context.CAMERA_SERVICE) as CameraManager
            val wanted = if (front) CameraCharacteristics.LENS_FACING_FRONT
                         else CameraCharacteristics.LENS_FACING_BACK
            var cameraId: String? = null
            var characteristics: CameraCharacteristics? = null
            for (id in manager.cameraIdList) {
                val chars = manager.getCameraCharacteristics(id)
                if (chars.get(CameraCharacteristics.LENS_FACING) == wanted) {
                    cameraId = id
                    characteristics = chars
                    break
                }
            }
            if (cameraId == null) {
                // Fall back to the first camera the phone has.
                cameraId = manager.cameraIdList.firstOrNull() ?: return
                characteristics = manager.getCameraCharacteristics(cameraId)
            }
            sensorOrientation =
                characteristics?.get(CameraCharacteristics.SENSOR_ORIENTATION) ?: 90
            flashAvailable =
                characteristics?.get(CameraCharacteristics.FLASH_INFO_AVAILABLE) ?: false

            val sizes = characteristics
                ?.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP)
                ?.getOutputSizes(ImageFormat.JPEG)
            val size = sizes?.minByOrNull {
                kotlin.math.abs(it.width - 1280) + kotlin.math.abs(it.height - 720)
            }
            val width = size?.width ?: 1280
            val height = size?.height ?: 720

            val reader = ImageReader.newInstance(width, height, ImageFormat.JPEG, 2)
            cameraReader = reader
            reader.setOnImageAvailableListener({ r ->
                val image = try { r.acquireLatestImage() } catch (e: Exception) { null }
                if (image != null) {
                    try {
                        val now = System.currentTimeMillis()
                        if (now - lastCameraFrameAt >= 66) { // ~15 fps max
                            lastCameraFrameAt = now
                            val buffer = image.planes[0].buffer
                            val bytes = ByteArray(buffer.remaining())
                            buffer.get(bytes)
                            FrameStore.cameraJpeg = bytes
                            FrameStore.cameraTs = now
                        }
                    } catch (e: Exception) {
                    } finally {
                        image.close()
                    }
                }
            }, cameraHandler)

            manager.openCamera(cameraId, object : CameraDevice.StateCallback() {
                override fun onOpened(camera: CameraDevice) {
                    cameraDevice = camera
                    createSession()
                }
                override fun onDisconnected(camera: CameraDevice) {
                    camera.close()
                    if (cameraDevice === camera) cameraDevice = null
                }
                override fun onError(camera: CameraDevice, error: Int) {
                    camera.close()
                    if (cameraDevice === camera) cameraDevice = null
                }
            }, cameraHandler)
        } catch (e: Exception) {
            // Camera busy/unavailable; screen sharing can still work.
        }
    }

    @Suppress("DEPRECATION")
    private fun createSession() {
        val device = cameraDevice ?: return
        val reader = cameraReader ?: return
        try {
            device.createCaptureSession(
                listOf(reader.surface),
                object : CameraCaptureSession.StateCallback() {
                    override fun onConfigured(session: CameraCaptureSession) {
                        captureSession = session
                        updateRepeatingRequest()
                    }
                    override fun onConfigureFailed(session: CameraCaptureSession) { }
                },
                cameraHandler
            )
        } catch (e: Exception) { }
    }

    private fun updateRepeatingRequest() {
        val device = cameraDevice ?: return
        val session = captureSession ?: return
        val reader = cameraReader ?: return
        try {
            val builder = device.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW)
            builder.addTarget(reader.surface)
            builder.set(CaptureRequest.CONTROL_MODE, CaptureRequest.CONTROL_MODE_AUTO)
            builder.set(CaptureRequest.JPEG_QUALITY, 60.toByte())
            builder.set(CaptureRequest.JPEG_ORIENTATION, jpegOrientation())
            val torch = FrameStore.torchOn && !FrameStore.facingFront && flashAvailable
            builder.set(
                CaptureRequest.FLASH_MODE,
                if (torch) CaptureRequest.FLASH_MODE_TORCH
                else CaptureRequest.FLASH_MODE_OFF
            )
            session.setRepeatingRequest(builder.build(), null, cameraHandler)
        } catch (e: Exception) { }
    }

    private fun jpegOrientation(): Int {
        val displayManager =
            getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        val rotation = displayManager.getDisplay(android.view.Display.DEFAULT_DISPLAY)
            ?.rotation ?: Surface.ROTATION_0
        val deviceDegrees = when (rotation) {
            Surface.ROTATION_90 -> 90
            Surface.ROTATION_180 -> 180
            Surface.ROTATION_270 -> 270
            else -> 0
        }
        return if (FrameStore.facingFront) {
            (sensorOrientation + deviceDegrees) % 360
        } else {
            (sensorOrientation - deviceDegrees + 360) % 360
        }
    }

    private fun closeCamera() {
        try { captureSession?.close() } catch (e: Exception) { }
        try { cameraDevice?.close() } catch (e: Exception) { }
        try { cameraReader?.close() } catch (e: Exception) { }
        captureSession = null
        cameraDevice = null
        cameraReader = null
    }

    // ---------- screen (MediaProjection) ----------

    private fun startScreenCapture(resultCode: Int, resultData: Intent) {
        try {
            val manager = getSystemService(Context.MEDIA_PROJECTION_SERVICE)
                as MediaProjectionManager
            val projection = manager.getMediaProjection(resultCode, resultData)
                ?: return
            mediaProjection = projection
            // Android 14: callback must be registered before createVirtualDisplay.
            projection.registerCallback(object : MediaProjection.Callback() {
                override fun onStop() {
                    FrameStore.screenAvailable = false
                    try { virtualDisplay?.release() } catch (e: Exception) { }
                    virtualDisplay = null
                }
            }, screenHandler)

            val metrics = resources.displayMetrics
            val fullWidth = metrics.widthPixels
            val fullHeight = metrics.heightPixels
            val scale = if (fullWidth > 720) 720f / fullWidth else 1f
            val width = (fullWidth * scale).toInt().coerceAtLeast(2)
            val height = (fullHeight * scale).toInt().coerceAtLeast(2)

            val reader = ImageReader.newInstance(
                width, height, PixelFormat.RGBA_8888, 2
            )
            screenReader = reader
            reader.setOnImageAvailableListener({ r ->
                val image = try { r.acquireLatestImage() } catch (e: Exception) { null }
                if (image != null) {
                    try {
                        val now = System.currentTimeMillis()
                        if (now - lastScreenFrameAt >= 100) { // ~10 fps max
                            lastScreenFrameAt = now
                            val jpeg = imageToJpeg(image, width, height)
                            if (jpeg != null) {
                                FrameStore.screenJpeg = jpeg
                                FrameStore.screenTs = now
                            }
                        }
                    } catch (e: Exception) {
                    } finally {
                        image.close()
                    }
                }
            }, screenHandler)

            virtualDisplay = projection.createVirtualDisplay(
                "DeviceSyncScreen",
                width, height, metrics.densityDpi,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
                reader.surface, null, screenHandler
            )
            FrameStore.screenAvailable = true
        } catch (e: Exception) {
            FrameStore.screenAvailable = false
        }
    }

    private fun imageToJpeg(
        image: android.media.Image,
        width: Int,
        height: Int
    ): ByteArray? {
        val plane = image.planes[0]
        val pixelStride = plane.pixelStride
        val rowStride = plane.rowStride
        val rowPadding = rowStride - pixelStride * width
        val paddedWidth = width + rowPadding / pixelStride
        val buffer = plane.buffer
        val padded = Bitmap.createBitmap(paddedWidth, height, Bitmap.Config.ARGB_8888)
        padded.copyPixelsFromBuffer(buffer)
        val bitmap = if (paddedWidth == width) padded
                     else Bitmap.createBitmap(padded, 0, 0, width, height)
        val out = ByteArrayOutputStream()
        bitmap.compress(Bitmap.CompressFormat.JPEG, 60, out)
        if (bitmap !== padded) bitmap.recycle()
        padded.recycle()
        return out.toByteArray()
    }

    // ---------- notification ----------

    private fun buildNotification(withScreen: Boolean): Notification {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= 26) {
            val channel = NotificationChannel(
                CHANNEL_ID, "Device Sync sharing",
                NotificationManager.IMPORTANCE_LOW
            )
            nm.createNotificationChannel(channel)
        }
        val openIntent = PendingIntent.getActivity(
            this, 0,
            Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val stopIntent = PendingIntent.getService(
            this, 1,
            Intent(this, ShareService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val text = if (withScreen) "Camera + screen are live for your viewers"
                   else "Camera is live for your viewers"
        return Notification.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setContentTitle("Device Sync is sharing camera/screen")
            .setContentText(text)
            .setContentIntent(openIntent)
            .setOngoing(true)
            .addAction(
                Notification.Action.Builder(
                    android.R.drawable.ic_media_pause, "Stop", stopIntent
                ).build()
            )
            .build()
    }
}
