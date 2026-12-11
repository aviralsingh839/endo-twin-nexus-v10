package org.chronopcos.patient.network

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class ChatMessage(
    val role: String, // "user" or "model"
    val text: String,
    val badge: String = ""
)

data class GeminiChatResult(
    val reply: String,
    val model: String,
    val isLive: Boolean
)

/**
 * Calls the deployed Vercel /api/chat Gemini proxy (zero API keys stored inside the APK).
 * Falls back cleanly to a local offline knowledge assistant if offline or unreachable.
 */
object GeminiChatClient {

    const val DEFAULT_VERCEL_URL = "https://endo-twin-nexus-v10-showcase.vercel.app"

    suspend fun sendMessage(
        baseUrl: String,
        message: String,
        history: List<ChatMessage>
    ): GeminiChatResult = withContext(Dispatchers.IO) {
        val cleanBase = baseUrl.trim().trimEnd('/')
        val endpoint = if (cleanBase.endsWith("/api/chat")) cleanBase else "$cleanBase/api/chat"
        try {
            val payload = JSONObject().apply {
                put("message", message)
                val arr = JSONArray()
                history.takeLast(10).forEach { turn ->
                    arr.put(JSONObject().apply {
                        put("role", if (turn.role == "model") "model" else "user")
                        put("text", turn.text)
                    })
                }
                put("history", arr)
            }

            val conn = (URL(endpoint).openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 10_000
                readTimeout = 20_000
                doOutput = true
                useCaches = false
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
            }

            try {
                conn.outputStream.use { it.write(payload.toString().toByteArray(Charsets.UTF_8)) }
                val code = conn.responseCode
                val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
                if (code in 200..299) {
                    val json = JSONObject(raw)
                    val reply = json.optString("reply", "").trim()
                    val model = json.optString("model", "gemini-3.5-flash-lite")
                    if (reply.isNotEmpty()) {
                        return@withContext GeminiChatResult(reply = reply, model = model, isLive = true)
                    }
                }
            } finally {
                conn.disconnect()
            }
        } catch (_: Exception) {
            // Fall through to offline knowledge response
        }

        GeminiChatResult(
            reply = offlineFallbackReply(message),
            model = "OFFLINE TWIN",
            isLive = false
        )
    }

    private fun offlineFallbackReply(q: String): String {
        val lq = q.lowercase()
        return when {
            "pcos" in lq || "rotterdam" in lq ->
                "PCOS screening in ENDO-TWIN NEXUS follows the Rotterdam 2023 framework (ovulatory dysfunction, hyperandrogenism, and polycystic ovarian morphology/AMH) paired with continuous 28-day HRV and BBT tracking. Note: this is a research screening prototype, not a clinical diagnosis."
            "endo" in lq && "metri" in lq ->
                "Our Endometriosis branch combines cyclic pelvic pain VAS trends, dysmenorrhea, dyspareunia, GI/fatigue patterns, and nocturnal autonomic shifts to surface longitudinal patterns for your OB-GYN."
            "thyroid" in lq || "tsh" in lq ->
                "The Thyroid branch tracks resting heart-rate drift, basal body temperature baseline, TSH/Free T4 entries, and fatigue/temperature sensitivity over time."
            "diabetes" in lq || "insulin" in lq || "glucose" in lq ->
                "The Diabetes / Insulin Resistance branch monitors fasting glucose, HbA1c, waist-to-height ratio, and post-meal autonomic HRV recovery."
            "pots" in lq || "autonomic" in lq || "standing" in lq ->
                "The Autonomic POTS branch checks sustained orthostatic heart-rate rises (delta HR >= 30 bpm on standing), HRV RMSSD, and GSR sympathetic arousal."
            "ble" in lq || "bluetooth" in lq || "esp32" in lq || "wearable" in lq ->
                "Open the Wearable tab, grant Bluetooth permissions, and tap Scan ESP32-S3. The app connects directly to the ENDO-TWIN Nexus BLE GATT telemetry stream or Wi-Fi TCP (192.168.4.1:7777)."
            else ->
                "I'm currently in offline mode (could not reach your Vercel /api/chat server). Check your internet connection or update your Vercel URL using the gear icon above. Meanwhile, you can use all 5 Disease Branches, 28-Day Cycle Tracker, Symptom Logger, and ESP32-S3 Wearable completely offline!"
        }
    }
}
