package com.gabbar.cam

import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStream
import java.net.ServerSocket
import java.net.Socket
import java.net.URLDecoder
import java.util.concurrent.Executors

/**
 * Tiny HTTP server on the host phone. Thread per client, so the main phone,
 * the laptop browser and more devices can all watch at the same time.
 * Every endpoint except the viewer page itself needs the pairing PIN.
 */
class HttpServer(private val port: Int) {

    @Volatile private var running = false
    private var serverSocket: ServerSocket? = null
    private val pool = Executors.newCachedThreadPool { r ->
        Thread(r, "gabbar-cam-client").apply { isDaemon = true }
    }

    fun start() {
        if (running) return
        running = true
        Thread({
            try {
                val ss = ServerSocket(port)
                ss.reuseAddress = true
                serverSocket = ss
                while (running) {
                    val client = try {
                        ss.accept()
                    } catch (e: Exception) {
                        break
                    }
                    pool.execute { handle(client) }
                }
            } catch (e: Exception) {
                // Port busy etc. - sharing UI still shows status; viewer
                // simply cannot connect until the service restarts.
            }
        }, "gabbar-cam-server").apply { isDaemon = true }.start()
    }

    fun stop() {
        running = false
        try { serverSocket?.close() } catch (e: Exception) { }
        serverSocket = null
    }

    private fun handle(client: Socket) {
        try {
            client.tcpNoDelay = true
            client.soTimeout = 15000
            val reader = BufferedReader(InputStreamReader(client.getInputStream()))
            val requestLine = reader.readLine() ?: return
            // Drain headers.
            while (true) {
                val line = reader.readLine() ?: break
                if (line.isEmpty()) break
            }
            val parts = requestLine.split(" ")
            if (parts.size < 2) return
            val target = parts[1]
            val path = target.substringBefore("?")
            val params = parseQuery(target.substringAfter("?", ""))
            val out = client.getOutputStream()

            if (path == "/" || path == "/index.html") {
                sendBytes(out, "200 OK", "text/html; charset=utf-8",
                    WebPage.HTML.toByteArray(Charsets.UTF_8))
                return
            }

            if (params["pin"] != FrameStore.pin || FrameStore.pin.isEmpty()) {
                sendBytes(out, "401 Unauthorized", "application/json",
                    """{"ok":false,"error":"wrong pin"}""".toByteArray())
                return
            }

            when (path) {
                "/stream" -> streamMjpeg(client, out, params["source"] ?: "camera")
                "/control" -> {
                    val action = params["action"] ?: ""
                    FrameStore.controller?.invoke(action)
                    sendBytes(out, "200 OK", "application/json",
                        """{"ok":true}""".toByteArray())
                }
                "/status" -> {
                    val json = "{" +
                        "\"ok\":true," +
                        "\"sharing\":${FrameStore.sharing}," +
                        "\"screen\":${FrameStore.screenAvailable}," +
                        "\"facing\":\"${if (FrameStore.facingFront) "front" else "back"}\"," +
                        "\"torch\":${FrameStore.torchOn}," +
                        "\"viewers\":${FrameStore.viewers.get()}" +
                        "}"
                    sendBytes(out, "200 OK", "application/json", json.toByteArray())
                }
                "/snapshot.jpg" -> {
                    val (jpeg, _) = FrameStore.frameFor(params["source"] ?: "camera")
                    if (jpeg != null) {
                        sendBytes(out, "200 OK", "image/jpeg", jpeg)
                    } else {
                        sendBytes(out, "404 Not Found", "application/json",
                            """{"ok":false,"error":"no frame yet"}""".toByteArray())
                    }
                }
                else -> sendBytes(out, "404 Not Found", "application/json",
                    """{"ok":false,"error":"not found"}""".toByteArray())
            }
        } catch (e: Exception) {
            // Client went away mid-request; nothing to do.
        } finally {
            try { client.close() } catch (e: Exception) { }
        }
    }

    private fun streamMjpeg(client: Socket, out: OutputStream, source: String) {
        client.soTimeout = 0
        val head = "HTTP/1.1 200 OK\r\n" +
            "Content-Type: multipart/x-mixed-replace; boundary=frame\r\n" +
            "Cache-Control: no-cache, no-store\r\n" +
            "Connection: close\r\n\r\n"
        out.write(head.toByteArray())
        out.flush()
        FrameStore.viewers.incrementAndGet()
        var lastTs = 0L
        try {
            while (running && FrameStore.sharing) {
                val (jpeg, ts) = FrameStore.frameFor(source)
                if (jpeg != null && ts != lastTs) {
                    lastTs = ts
                    val partHead = "--frame\r\nContent-Type: image/jpeg\r\n" +
                        "Content-Length: ${jpeg.size}\r\n\r\n"
                    out.write(partHead.toByteArray())
                    out.write(jpeg)
                    out.write("\r\n".toByteArray())
                    out.flush()
                } else {
                    Thread.sleep(30)
                }
            }
        } catch (e: Exception) {
            // Viewer disconnected.
        } finally {
            FrameStore.viewers.decrementAndGet()
        }
    }

    private fun sendBytes(out: OutputStream, status: String, type: String, body: ByteArray) {
        val head = "HTTP/1.1 $status\r\n" +
            "Content-Type: $type\r\n" +
            "Content-Length: ${body.size}\r\n" +
            "Cache-Control: no-cache, no-store\r\n" +
            "Connection: close\r\n\r\n"
        out.write(head.toByteArray())
        out.write(body)
        out.flush()
    }

    private fun parseQuery(query: String): Map<String, String> {
        if (query.isEmpty()) return emptyMap()
        val map = HashMap<String, String>()
        for (pair in query.split("&")) {
            val idx = pair.indexOf('=')
            if (idx > 0) {
                val k = URLDecoder.decode(pair.substring(0, idx), "UTF-8")
                val v = URLDecoder.decode(pair.substring(idx + 1), "UTF-8")
                map[k] = v
            }
        }
        return map
    }
}
