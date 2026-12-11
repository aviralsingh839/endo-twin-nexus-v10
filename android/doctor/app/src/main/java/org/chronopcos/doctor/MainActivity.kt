package org.chronopcos.doctor

import android.annotation.SuppressLint
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import org.chronopcos.doctor.wifi.EndoTwinTcpClient
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

/**
 * ENDO-TWIN NEXUS — Doctor Mobile Clinical Workstation (Stitch Bio-Telemetry Twin Core Edition)
 *
 * Hosts the 100%-offline 4-screen Stitch Doctor Mobile UI (Triage, Roster, Twin AI, Review/FHIR)
 * inside a native Android WebView and bridges it directly to:
 *  - ENDO-TWIN Cloud Sync Server (https://endo-twin-nexus-v10.onrender.com) for remote patients
 *  - Local LAN TCP Wearable Bridge (EndoTwinTcpClient)
 *  - Native Android HL7 FHIR R4 Bundle sharing
 */
class MainActivity : ComponentActivity() {

    private lateinit var webView: WebView
    private val ioExecutor = Executors.newSingleThreadExecutor()
    private lateinit var tcpClient: EndoTwinTcpClient
    @Volatile private var cloudToken: String? = null
    @Volatile private var cloudBaseUrl: String = "https://endo-twin-nexus-v10.onrender.com"

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        tcpClient = EndoTwinTcpClient(this)

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor("#0A0F18"))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            @Suppress("DEPRECATION")
            settings.allowFileAccessFromFileURLs = true
            @Suppress("DEPRECATION")
            settings.allowUniversalAccessFromFileURLs = true
            webViewClient = WebViewClient()
            webChromeClient = WebChromeClient()
            addJavascriptInterface(AndroidDoctorBridge(), "AndroidDoctorBridge")
            loadUrl("file:///android_asset/stitch/triage.html")
        }

        setContentView(webView)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else {
                    finish()
                }
            }
        })
    }

    override fun onDestroy() {
        super.onDestroy()
        tcpClient.disconnect()
        ioExecutor.shutdownNow()
    }

    private fun evalJs(script: String) {
        runOnUiThread {
            webView.evaluateJavascript(script, null)
        }
    }

    private fun httpJson(method: String, fullUrl: String, body: JSONObject? = null, token: String? = null): JSONObject {
        val conn = (URL(fullUrl).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 15000
            readTimeout = 15000
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
            if (!token.isNullOrBlank()) {
                setRequestProperty("Authorization", "Bearer $token")
            }
            if (body != null) {
                doOutput = true
                OutputStreamWriter(outputStream, Charsets.UTF_8).use { it.write(body.toString()) }
            }
        }
        val code = conn.responseCode
        val stream = if (code in 200..299) conn.inputStream else conn.errorStream
        val text = BufferedReader(InputStreamReader(stream, Charsets.UTF_8)).use { it.readText() }
        conn.disconnect()
        val parsed = runCatching { JSONObject(text) }.getOrElse { JSONObject().put("raw", text) }
        parsed.put("_http_status", code)
        return parsed
    }

    inner class AndroidDoctorBridge {

        @JavascriptInterface
        fun cloudLogin(serverUrl: String, username: String, password: String) {
            cloudAuth(serverUrl, username, password, false)
        }

        @JavascriptInterface
        fun cloudAuth(serverUrl: String, username: String, password: String, isRegister: Boolean) {
            ioExecutor.execute {
                try {
                    val base = serverUrl.trim().trimEnd('/').ifBlank { cloudBaseUrl }
                    cloudBaseUrl = base
                    val path = if (isRegister) "/api/auth/register" else "/api/auth/login"
                    val payload = JSONObject()
                        .put("username", username)
                        .put("password", password)
                    if (isRegister) {
                        payload.put("role", "doctor").put("display_name", username)
                    }
                    val res = httpJson("POST", "$base$path", payload)
                    val status = res.optInt("_http_status", 500)
                    if (status in 200..299 && res.has("token")) {
                        cloudToken = res.getString("token")
                        val userObj = res.optJSONObject("user")
                        val displayName = userObj?.optString("display_name")?.ifBlank { username } ?: username
                        val ptsRes = httpJson("GET", "$base/api/doctor/patients", token = cloudToken)
                        val ptsArr = ptsRes.optJSONArray("patients")?.toString() ?: "[]"
                        val count = ptsRes.optJSONArray("patients")?.length() ?: 0
                        val msg = JSONObject.quote("Signed in as $displayName · $count linked patients")
                        val ptsEsc = JSONObject.quote(ptsArr)
                        val nameEsc = JSONObject.quote(displayName)
                        val userEsc = JSONObject.quote(username)
                        evalJs("window.onDoctorCloudResult && window.onDoctorCloudResult(true, $msg, $ptsEsc, $nameEsc, $userEsc);")
                    } else {
                        val err = res.optString("error", "Auth failed (HTTP $status)")
                        evalJs("window.onDoctorCloudResult && window.onDoctorCloudResult(false, ${JSONObject.quote(err)}, '[]', '', '');")
                    }
                } catch (e: Exception) {
                    val msg = JSONObject.quote("Offline / Cloud unreachable: ${e.message ?: "network error"}")
                    evalJs("window.onDoctorCloudResult && window.onDoctorCloudResult(false, $msg, '[]', '', '');")
                }
            }
        }

        @JavascriptInterface
        fun exportFhirJson(patientId: String) {
            val cleanId = patientId.ifBlank { "NX-8821" }
            val fhir = JSONObject()
                .put("resourceType", "Bundle")
                .put("type", "collection")
                .put("id", "endotwin-doctor-$cleanId")
                .put("meta", JSONObject().put("tag", "ENDO-TWIN NEXUS V10.0 Research Prototype"))
                .toString(2)
            runOnUiThread {
                val share = Intent(Intent.ACTION_SEND).apply {
                    type = "application/json"
                    putExtra(Intent.EXTRA_SUBJECT, "ENDO-TWIN HL7 FHIR R4 Bundle — #$cleanId")
                    putExtra(Intent.EXTRA_TEXT, fhir)
                }
                startActivity(Intent.createChooser(share, "Share HL7 FHIR R4 Bundle"))
            }
        }
    }
}
