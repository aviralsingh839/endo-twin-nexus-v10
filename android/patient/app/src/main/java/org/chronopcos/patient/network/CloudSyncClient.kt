package org.chronopcos.patient.network

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

data class CloudSession(
    val serverUrl: String,
    val token: String,
    val username: String,
    val displayName: String,
    val patientId: String,
    val baselineSummary: String
)

data class CloudBranchResult(
    val riskScore: Float,
    val uncertaintyBand: String,
    val usedSelfLearnedBaseline: Boolean,
    val zScoresSummary: String,
    val topDrivers: List<Pair<String, Float>>
)

/**
 * Connects Android Patient App to the live ENDO-TWIN Cloud Sync & Compute Server
 * (https://endo-twin-nexus-v10.onrender.com).
 * Syncs PC self-learned baselines and runs server-side 5-branch calculations remotely.
 */
object CloudSyncClient {

    const val DEFAULT_CLOUD_URL = "https://endo-twin-nexus-v10.onrender.com"
    private const val PREFS_NAME = "endo_cloud_session"

    fun loadSession(context: Context): CloudSession? {
        val p = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val token = p.getString("token", null) ?: return null
        val username = p.getString("username", null) ?: return null
        return CloudSession(
            serverUrl = p.getString("server_url", DEFAULT_CLOUD_URL) ?: DEFAULT_CLOUD_URL,
            token = token,
            username = username,
            displayName = p.getString("display_name", username) ?: username,
            patientId = p.getString("patient_id", "PT-LOCAL-01") ?: "PT-LOCAL-01",
            baselineSummary = p.getString("baseline_summary", "No PC baseline synced yet") ?: ""
        )
    }

    fun saveSession(context: Context, session: CloudSession) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .putString("server_url", session.serverUrl)
            .putString("token", session.token)
            .putString("username", session.username)
            .putString("display_name", session.displayName)
            .putString("patient_id", session.patientId)
            .putString("baseline_summary", session.baselineSummary)
            .apply()
    }

    fun clearSession(context: Context) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit().clear().apply()
    }

    private fun summarizeBaseline(baselineObj: JSONObject?): String {
        val metrics = baselineObj?.optJSONObject("metrics") ?: return "No PC self-learned baseline yet"
        val keys = metrics.keys()
        val parts = mutableListOf<String>()
        while (keys.hasNext()) {
            val k = keys.next()
            val m = metrics.optJSONObject(k)
            if (m != null && m.has("mean")) {
                parts.add("$k=${m.optDouble("mean")}")
            }
        }
        return if (parts.isEmpty()) "Baseline synced" else parts.take(4).joinToString(" • ")
    }

    suspend fun login(
        context: Context,
        serverUrl: String,
        username: String,
        password: String
    ): Result<CloudSession> = withContext(Dispatchers.IO) {
        runCatching {
            val cleanUrl = serverUrl.trim().trimEnd('/').ifBlank { DEFAULT_CLOUD_URL }
            val body = JSONObject().apply {
                put("username", username.trim())
                put("password", password)
            }
            val resp = requestJson("POST", "$cleanUrl/api/auth/login", body.toString(), token = null)
            val user = resp.getJSONObject("user")
            val session = CloudSession(
                serverUrl = cleanUrl,
                token = resp.getString("token"),
                username = user.getString("username"),
                displayName = user.optString("display_name", user.getString("username")),
                patientId = user.optString("patient_id", "PT-LOCAL-01"),
                baselineSummary = summarizeBaseline(resp.optJSONObject("baseline"))
            )
            saveSession(context, session)
            session
        }
    }

    suspend fun register(
        context: Context,
        serverUrl: String,
        username: String,
        password: String,
        displayName: String,
        doctorUsername: String
    ): Result<CloudSession> = withContext(Dispatchers.IO) {
        runCatching {
            val cleanUrl = serverUrl.trim().trimEnd('/').ifBlank { DEFAULT_CLOUD_URL }
            val body = JSONObject().apply {
                put("username", username.trim())
                put("password", password)
                put("role", "patient")
                put("display_name", displayName.trim().ifBlank { username.trim() })
                if (doctorUsername.isNotBlank()) put("doctor_username", doctorUsername.trim())
            }
            val resp = requestJson("POST", "$cleanUrl/api/auth/register", body.toString(), token = null)
            val user = resp.getJSONObject("user")
            val session = CloudSession(
                serverUrl = cleanUrl,
                token = resp.getString("token"),
                username = user.getString("username"),
                displayName = user.optString("display_name", user.getString("username")),
                patientId = user.optString("patient_id", "PT-LOCAL-01"),
                baselineSummary = "Account active — ready to sync PC baseline"
            )
            saveSession(context, session)
            session
        }
    }

    suspend fun computeBranchOnServer(
        session: CloudSession,
        branchId: String,
        inputs: Map<String, Any>
    ): Result<CloudBranchResult> = withContext(Dispatchers.IO) {
        runCatching {
            val inputJson = JSONObject()
            inputs.forEach { (k, v) -> inputJson.put(k, v) }
            val payload = JSONObject().apply {
                put("branch_id", branchId)
                put("inputs", inputJson)
            }
            val resp = requestJson("POST", "${session.serverUrl}/api/compute/branch", payload.toString(), token = session.token)
            val driversArr = resp.optJSONArray("top_drivers") ?: JSONArray()
            val drivers = mutableListOf<Pair<String, Float>>()
            for (i in 0 until driversArr.length()) {
                val obj = driversArr.getJSONObject(i)
                drivers.add(obj.optString("label") to obj.optDouble("weight", 0.1).toFloat())
            }
            val zObj = resp.optJSONObject("personal_z_scores")
            val zParts = mutableListOf<String>()
            if (zObj != null) {
                val ks = zObj.keys()
                while (ks.hasNext()) {
                    val k = ks.next()
                    zParts.add("$k: z=${String.format("%+.1f", zObj.optDouble(k))}")
                }
            }
            CloudBranchResult(
                riskScore = resp.optDouble("risk_score", 0.0).toFloat(),
                uncertaintyBand = resp.optString("uncertainty_band", "Server computed"),
                usedSelfLearnedBaseline = resp.optBoolean("used_self_learned_baseline", false),
                zScoresSummary = if (zParts.isEmpty()) "Standard priors" else zParts.joinToString(" • "),
                topDrivers = drivers
            )
        }
    }

    suspend fun syncEvent(
        session: CloudSession,
        eventType: String,
        fields: Map<String, Any>
    ): Result<Int> = withContext(Dispatchers.IO) {
        runCatching {
            val ev = JSONObject().apply {
                put("event_type", eventType)
                fields.forEach { (k, v) -> put(k, v) }
            }
            val payload = JSONObject().apply {
                put("source_device", "android_mobile")
                put("events", JSONArray().put(ev))
            }
            val resp = requestJson("POST", "${session.serverUrl}/api/twin/sync", payload.toString(), token = session.token)
            resp.optInt("stored_events", 0)
        }
    }

    private fun requestJson(method: String, urlStr: String, body: String?, token: String?): JSONObject {
        val conn = (URL(urlStr).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 20_000
            readTimeout = 35_000 // allows Render free-tier cold start wakeup
            useCaches = false
            setRequestProperty("Content-Type", "application/json; charset=utf-8")
            if (!token.isNullOrBlank()) {
                setRequestProperty("Authorization", "Bearer $token")
            }
            if (body != null) doOutput = true
        }
        try {
            if (body != null) {
                conn.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
            }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val raw = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code !in 200..299) {
                val errMsg = try {
                    JSONObject(raw).optString("error", "HTTP $code")
                } catch (_: Exception) {
                    "HTTP $code"
                }
                error(errMsg)
            }
            return JSONObject(raw)
        } finally {
            conn.disconnect()
        }
    }
}
