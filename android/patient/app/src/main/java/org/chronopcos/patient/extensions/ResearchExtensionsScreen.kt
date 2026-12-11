package org.chronopcos.patient.extensions

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/** Mirror of Python ENDO_EXT. Set false → app behaves exactly as before (no entry, no route). */
object ExtFlag { const val ENDO_EXT = true }

const val RESEARCH_ROUTE = "research_extensions"

/** Kotlin port of extensions/core QualityGate. Abstain never maps to "normal". */
object QualityGate {
    fun flags(accelMag: FloatArray, ppg: FloatArray): List<String> {
        val out = mutableListOf<String>()
        if (accelMag.size > 1) {
            val m = accelMag.average()
            val sd = kotlin.math.sqrt(accelMag.sumOf { (it - m) * (it - m) } / accelMag.size)
            if (sd > 0.05) out += "motion"
        }
        if (ppg.isNotEmpty()) {
            val s = ppg.sorted()
            val p = { q: Double -> s[((s.size - 1) * q).toInt()] }
            if (p(0.95) - p(0.05) < 50f) out += "poor_contact"
        }
        return out
    }
    fun forcesAbstain(flags: List<String>) = flags.any { it == "motion" || it == "poor_contact" }
}

private val BANNED = listOf("diagnosis", "core temperature", "dose recommendation", "you are normal", "you have ")
fun safe(text: String): String {
    require(BANNED.none { text.lowercase().contains(it) }) { "unsafe wording" }
    return text
}

/** Rolling window of live BLE samples (last ~10 s at 25 Hz). Fed by EndoTwinBleClient when ENDO_EXT. */
object ExtBuffer {
    private const val N = 250
    private val ppg = ArrayDeque<Float>()
    private val acc = ArrayDeque<Float>()
    private val _status = kotlinx.coroutines.flow.MutableStateFlow<List<String>>(listOf("no_signal"))
    val status: kotlinx.coroutines.flow.StateFlow<List<String>> = _status

    @Synchronized fun push(s: org.chronopcos.patient.ble.EndoTwinBleSample) {
        if (!s.fingerPresent || s.ir <= 0L) { ppg.clear(); acc.clear(); _status.value = listOf("poor_contact"); return }
        ppg.addLast(s.ir.toFloat())
        acc.addLast(kotlin.math.sqrt(s.ax * s.ax + s.ay * s.ay + s.az * s.az).toFloat())
        while (ppg.size > N) { ppg.removeFirst(); acc.removeFirst() }
        _status.value = if (ppg.size < N / 2) listOf("warming_up")
            else QualityGate.flags(acc.toFloatArray(), ppg.toFloatArray())
    }
}

const val ABSTAIN = "Insufficient data — no result shown. Keep wearing the device or ask your clinician."

private val MODULES = listOf(
    "NextTest VOI" to "Ranks which lab test would most reduce uncertainty.",
    "TherapyTwin" to "Tracks how your signals change after a clinician-started therapy.",
    "ThermoGrad" to "Skin-temperature gradient trends across the cycle (not a body-temperature reading).",
)

@Composable
fun ResearchExtensionsScreen() {
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Research Extensions", style = MaterialTheme.typography.headlineSmall)
        Text(safe("Experimental, research only — not a medical result."),
            style = MaterialTheme.typography.bodySmall)
        val flags by ExtBuffer.status.collectAsState()
        val ok = flags.isEmpty()
        ElevatedCard(Modifier.fillMaxWidth()) {
            Column(Modifier.padding(14.dp)) {
                Text("Signal quality (live)", style = MaterialTheme.typography.titleMedium)
                Text(safe(if (ok) "Signal usable — collecting data. Results need more days of wear."
                          else "Not usable: ${flags.joinToString()}. Connect the wearable on the Wearable tab and stay still."),
                    style = MaterialTheme.typography.bodySmall)
            }
        }
        MODULES.forEach { (name, desc) ->
            ElevatedCard(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(name, style = MaterialTheme.typography.titleMedium)
                    Text(safe(desc), style = MaterialTheme.typography.bodySmall)
                    Text(safe(ABSTAIN), style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.tertiary)
                }
            }
        }
    }
}
