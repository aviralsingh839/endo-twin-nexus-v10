package org.chronopcos.patient.ui.screens

import android.Manifest
import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import kotlinx.coroutines.launch
import org.chronopcos.patient.ble.BleDiscoveredDevice
import org.chronopcos.patient.ble.BlePpgHeartRateEstimator
import org.chronopcos.patient.ble.EndoTwinBleClient
import org.chronopcos.patient.data.database.PatientDatabase
import org.chronopcos.patient.network.CloudSession
import org.chronopcos.patient.network.CloudSyncClient
import org.chronopcos.patient.study.PublicStudyService
import org.chronopcos.patient.ui.theme.EndoTwinSemanticColors
import org.chronopcos.patient.wifi.EndoTwinTcpClient
import java.util.UUID
import kotlin.math.roundToInt

private enum class WearableTab(val label: String) {
    BLE("ESP32-S3 BLE"),
    WIFI("Wi-Fi TCP"),
    STUDY("3-Day Study")
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WearableAndStudyScreen(patientId: String, cloudSession: CloudSession? = null) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val db = remember { PatientDatabase.getInstance(context) }

    var tab by remember { mutableStateOf(WearableTab.BLE) }

    // --- ESP32-S3 BLE State (REAL ACQUISITION ONLY — ZERO SYNTHETIC DATA) ---
    val bleClient = remember { EndoTwinBleClient(context) }
    var bleState by remember { mutableStateOf(bleClient.state) }
    var bleConnectedName by remember { mutableStateOf<String?>(null) }
    var bleDevices by remember { mutableStateOf<List<BleDiscoveredDevice>>(emptyList()) }
    var bleError by remember { mutableStateOf<String?>(null) }
    var bleStatusLog by remember { mutableStateOf("Tap 'Scan ESP32-S3' to find ENDO-TWIN-BLE.") }
    var showAllBle by remember { mutableStateOf(false) }
    var bleHr by remember { mutableStateOf<Int?>(null) }
    var bleRr by remember { mutableStateOf<Int?>(null) }
    var blePpgAc by remember { mutableStateOf<Float?>(null) }
    var blePpgQualityPct by remember { mutableStateOf<Int?>(null) }
    var blePpgRaw by remember { mutableStateOf<Long?>(null) }
    var bleTemp by remember { mutableStateOf<Double?>(null) }
    var bleGsr by remember { mutableStateOf<Int?>(null) }
    var bleFingerPresent by remember { mutableStateOf(false) }
    var blePackets by remember { mutableStateOf(0) }
    var ppgWave by remember { mutableStateOf<List<Float>>(emptyList()) }
    var autoSyncBle by remember { mutableStateOf(true) }
    var lastSyncedAtMs by remember { mutableStateOf(0L) }
    var syncStatusMsg by remember { mutableStateOf<String?>(null) }

    val latestCloudSession by rememberUpdatedState(cloudSession)
    val latestAutoSyncBle by rememberUpdatedState(autoSyncBle)

    // Non-Compose mutable buffers prevent 25-40 Hz recomposition backlog while flushing HR/PPG/Temp instantly
    val waveBuffer = remember { ArrayDeque<Float>(140) }
    val streamMeta = remember {
        object {
            var packets = 0
            var lastUiFlushMs = 0L
            var lastValidTemp: Double? = null
            var lastValidTempAtMs = 0L
            var shownTemp: Double? = null
            var shownHr: Int? = null
            var shownFinger = false
        }
    }

    val blePermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { grants ->
        val allOk = grants.values.all { it }
        if (allOk) {
            bleDevices = emptyList()
            bleError = null
            bleClient.showAllDevices = showAllBle
            bleClient.startScan()
        } else {
            bleError = "Bluetooth permissions are required to scan for ESP32-S3."
        }
    }

    DisposableEffect(bleClient) {
        bleClient.onState = { next ->
            bleState = next
            if (next == EndoTwinBleClient.State.IDLE || next == EndoTwinBleClient.State.ERROR) {
                bleHr = null
                bleRr = null
                blePpgAc = null
                blePpgQualityPct = null
                blePpgRaw = null
                bleTemp = null
                bleGsr = null
                bleFingerPresent = false
                waveBuffer.clear()
                ppgWave = emptyList()
                streamMeta.lastValidTemp = null
                streamMeta.lastValidTempAtMs = 0L
                streamMeta.shownTemp = null
                streamMeta.shownHr = null
                streamMeta.shownFinger = false
            }
        }
        bleClient.onStatusLog = { bleStatusLog = it }
        bleClient.onConnectedName = { bleConnectedName = it }
        bleClient.onError = { bleError = it }
        bleClient.onDeviceFound = { dev ->
            val existing = bleDevices.indexOfFirst { it.address == dev.address }
            if (existing < 0) {
                bleDevices = (bleDevices + dev).sortedByDescending { it.isEndoTwin }
            }
        }
        bleClient.onSample = { s ->
            val now = System.currentTimeMillis()
            streamMeta.packets += 1

            val nextHr = if (s.fingerPresent && s.heartRateBpm > 0) s.heartRateBpm else null
            val nextRr = if (s.fingerPresent && s.rrIntervalMs > 0) s.rrIntervalMs else null
            val nextPpgAc = if (s.fingerPresent) s.ppgAcPeakToPeak else null
            val nextPpgQ = if (s.fingerPresent) (s.ppgQuality * 100f).roundToInt().coerceIn(0, 100) else 0
            val nextPpgRaw = if (s.fingerPresent) s.ir else 0L

            // Update temperature immediately on every valid reading; tolerate brief 1-Wire retry (<4s)
            val nextTemp: Double? = if (!s.skinTempC.isNaN()) {
                streamMeta.lastValidTemp = s.skinTempC
                streamMeta.lastValidTempAtMs = now
                s.skinTempC
            } else if (streamMeta.lastValidTemp != null && (now - streamMeta.lastValidTempAtMs) < 4_000L) {
                streamMeta.lastValidTemp
            } else {
                streamMeta.lastValidTemp = null
                null
            }

            // Plot crisp AC pulse wave when finger is present; flat zero when finger is lifted
            val wavePoint = if (s.fingerPresent) s.ppgFiltered else 0f
            waveBuffer.addLast(wavePoint)
            while (waveBuffer.size > 125) waveBuffer.removeFirst()

            val tempChanged = nextTemp != streamMeta.shownTemp
            val hrChanged = nextHr != streamMeta.shownHr
            val fingerChanged = s.fingerPresent != streamMeta.shownFinger
            val shouldFlush = tempChanged || hrChanged || fingerChanged || (now - streamMeta.lastUiFlushMs >= 60L)

            if (shouldFlush) {
                streamMeta.lastUiFlushMs = now
                streamMeta.shownTemp = nextTemp
                streamMeta.shownHr = nextHr
                streamMeta.shownFinger = s.fingerPresent

                blePackets = streamMeta.packets
                bleHr = nextHr
                bleRr = nextRr
                blePpgAc = nextPpgAc
                blePpgQualityPct = nextPpgQ
                blePpgRaw = nextPpgRaw
                bleTemp = nextTemp
                bleGsr = s.gsr
                bleFingerPresent = s.fingerPresent
                ppgWave = waveBuffer.toList()
            }

            // Auto-sync real BLE vitals to remote Doctor via Cloud Server every 15 seconds
            val activeSession = latestCloudSession
            if (latestAutoSyncBle && activeSession != null && now - lastSyncedAtMs >= 15_000L) {
                lastSyncedAtMs = now
                scope.launch {
                    val fields = mutableMapOf<String, Any>(
                        "transport" to "esp32_s3_ble",
                        "gsr" to s.gsr,
                        "ppg_raw" to s.ir
                    )
                    if (nextHr != null) fields["resting_hr"] = nextHr
                    if (nextRr != null) fields["rr_interval_ms"] = nextRr
                    if (nextTemp != null) fields["bbt_c"] = nextTemp
                    CloudSyncClient.syncEvent(activeSession, "wearable_ble", fields)
                        .onSuccess { syncStatusMsg = "☁️ Auto-synced real BLE vitals to Doctor PC" }
                        .onFailure { err -> syncStatusMsg = "Sync queued (offline): ${err.message}" }
                }
            }
        }
        onDispose { bleClient.disconnect() }
    }

    // --- Wi-Fi TCP State (Supports BOTH $CP3 MAX30102 & $CP2 frames + live PPG HR DSP) ---
    val tcpClient = remember { EndoTwinTcpClient(context) }
    val tcpPpgEstimator = remember { BlePpgHeartRateEstimator(defaultFsHz = 40.0) }
    val tcpWaveBuffer = remember { ArrayDeque<Float>(160) }
    var tcpState by remember { mutableStateOf(tcpClient.state) }
    var tcpHost by remember { mutableStateOf("192.168.4.1") }
    var tcpPort by remember { mutableStateOf("7777") }
    var tcpDevice by remember { mutableStateOf<String?>(null) }
    var tcpPackets by remember { mutableStateOf(0) }
    var tcpLatest by remember { mutableStateOf("Waiting for live CP2/CP3 frame…") }
    var tcpError by remember { mutableStateOf<String?>(null) }
    var tcpHr by remember { mutableStateOf<Int?>(null) }
    var tcpRr by remember { mutableStateOf<Int?>(null) }
    var tcpIr by remember { mutableStateOf<Long?>(null) }
    var tcpPpgQualityPct by remember { mutableStateOf<Int?>(null) }
    var tcpTemp by remember { mutableStateOf<Double?>(null) }
    var tcpGsr by remember { mutableStateOf<Int?>(null) }
    var tcpFingerPresent by remember { mutableStateOf(false) }
    var tcpWave by remember { mutableStateOf<List<Float>>(emptyList()) }
    var tcpLastFlushMs by remember { mutableStateOf(0L) }

    DisposableEffect(tcpClient) {
        tcpClient.onState = { st ->
            tcpState = st
            if (st == EndoTwinTcpClient.State.DISCONNECTED || st == EndoTwinTcpClient.State.ERROR) {
                tcpPpgEstimator.reset()
                tcpWaveBuffer.clear()
                tcpWave = emptyList()
                tcpHr = null
                tcpRr = null
                tcpIr = null
                tcpPpgQualityPct = null
                tcpTemp = null
                tcpGsr = null
                tcpFingerPresent = false
            }
        }
        tcpClient.onDevice = { tcpDevice = it }
        tcpClient.onError = { tcpError = it }
        tcpClient.onSample = { s ->
            val now = System.currentTimeMillis()
            tcpPackets += 1
            val finger = s.ir >= 5000L && ((s.status and 0x01) == 0)
            tcpPpgEstimator.update(s.ir, s.ms, finger, isAcCentered = false)
            val wp = if (finger) tcpPpgEstimator.filteredAc else 0f
            tcpWaveBuffer.addLast(wp)
            while (tcpWaveBuffer.size > 150) tcpWaveBuffer.removeFirst()

            if (now - tcpLastFlushMs >= 60L) {
                tcpLastFlushMs = now
                tcpFingerPresent = finger
                tcpIr = s.ir
                tcpHr = if (finger && tcpPpgEstimator.estimatedHrBpm > 0) tcpPpgEstimator.estimatedHrBpm else null
                tcpRr = if (finger && tcpPpgEstimator.estimatedRrMs > 0) tcpPpgEstimator.estimatedRrMs else null
                tcpPpgQualityPct = if (finger) (tcpPpgEstimator.signalQuality * 100f).roundToInt().coerceIn(0, 100) else 0
                tcpTemp = s.temp0
                tcpGsr = s.gsr
                tcpWave = tcpWaveBuffer.toList()
                tcpLatest = "IR ${s.ir} • Red ${s.red} • GSR ${s.gsr} • Temp ${s.temp0?.let { String.format("%.2f °C", it) } ?: "—"}"
            }
        }
        onDispose { tcpClient.disconnect() }
    }

    // --- 3-Day Public Study State ---
    val prefs = remember { context.getSharedPreferences("endo_public_study", Context.MODE_PRIVATE) }
    var consent by remember { mutableStateOf(prefs.getBoolean("consent", false)) }
    var studyStatus by remember { mutableStateOf(prefs.getString("status", "IDLE") ?: "IDLE") }
    var studyId by remember { mutableStateOf(prefs.getString("study_id", "") ?: "") }
    var dayCounts by remember { mutableStateOf(listOf(0, 0, 0)) }
    var validCounts by remember { mutableStateOf(listOf(0, 0, 0)) }

    LaunchedEffect(tab, studyStatus) {
        if (tab == WearableTab.STUDY) {
            val latest = db.patientDao().getLatestPublicStudy()
            if (latest != null) {
                studyId = latest.studyId
                studyStatus = latest.status
                val dayMs = 24L * 3600L * 1000L
                val totals = mutableListOf<Int>()
                val valids = mutableListOf<Int>()
                for (d in 0..2) {
                    val from = latest.startedAt + d * dayMs
                    val to = from + dayMs
                    totals.add(db.patientDao().countRawPackets(latest.participantId, from, to))
                    valids.add(db.patientDao().countValidPackets(latest.participantId, from, to))
                }
                dayCounts = totals
                validCounts = valids
            }
        }
    }

    val csvExportLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("text/csv")) { uri ->
        if (uri != null) {
            scope.launch {
                val rows = db.patientDao().getRawPackets(patientId)
                val csv = buildString {
                    appendLine("packet_id,patient_id,transport,received_at,crc_valid,payload")
                    rows.forEach { r ->
                        appendLine("${r.packetId},${r.patientId},${r.transport},${r.receivedAt},${r.crcValid},\"${r.payload.replace("\"", "\"\"")}\"")
                    }
                }
                context.contentResolver.openOutputStream(uri)?.use { it.write(csv.toByteArray(Charsets.UTF_8)) }
            }
        }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        item {
            SectionHeader(
                title = "ESP32-S3 Wearable & Telemetry",
                subtitle = "Real acquisition only — zero synthetic or fake data"
            )
        }

        item {
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                WearableTab.entries.forEach { t ->
                    FilterChip(
                        selected = tab == t,
                        onClick = { tab = t },
                        label = { Text(t.label, fontWeight = FontWeight.SemiBold) }
                    )
                }
            }
        }

        when (tab) {
            WearableTab.BLE -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                Text("ESP32-S3 BLE GATT", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                ProvenanceChip(
                                    label = if (bleState == EndoTwinBleClient.State.CONNECTED) "LIVE MEASURED BLE" else "WAITING FOR HARDWARE",
                                    color = if (bleState == EndoTwinBleClient.State.CONNECTED) EndoTwinSemanticColors.live else EndoTwinSemanticColors.unavailable
                                )
                            }

                            bleConnectedName?.let { Text("Connected to: $it ($blePackets real packets)", style = MaterialTheme.typography.bodySmall, color = EndoTwinSemanticColors.live) }
                            Text(bleStatusLog, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            bleError?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) }

                            if (ppgWave.size >= 2) {
                                LiveWaveformCanvas(values = ppgWave, lineColor = EndoTwinSemanticColors.pots)
                            } else {
                                Surface(
                                    shape = RoundedCornerShape(14.dp),
                                    color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f),
                                    modifier = Modifier.fillMaxWidth().height(92.dp)
                                ) {
                                    Box(contentAlignment = Alignment.Center) {
                                        Text(
                                            "No hardware connected yet — pair ESP32-S3 to view real PPG waveform",
                                            style = MaterialTheme.typography.bodySmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant
                                        )
                                    }
                                }
                            }

                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                VitalMiniCard("HR", bleHr?.let { "$it bpm" } ?: "—", Modifier.weight(1f))
                                VitalMiniCard(
                                    "PPG",
                                    when {
                                        !bleFingerPresent -> "No finger"
                                        blePpgAc != null && blePpgAc!! > 0.5f -> "±${blePpgAc!!.roundToInt()}"
                                        blePpgRaw != null && blePpgRaw!! > 0L -> "${blePpgRaw}"
                                        else -> "—"
                                    },
                                    Modifier.weight(1f)
                                )
                                VitalMiniCard(
                                    "PPG Quality",
                                    if (bleFingerPresent && blePpgQualityPct != null) "${blePpgQualityPct}%" else "—",
                                    Modifier.weight(1f)
                                )
                            }

                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                VitalMiniCard("RR", bleRr?.let { "$it ms" } ?: "—", Modifier.weight(1f))
                                VitalMiniCard("Temp", bleTemp?.let { String.format("%.2f °C", it) } ?: "—", Modifier.weight(1f))
                                VitalMiniCard("GSR", bleGsr?.toString() ?: "—", Modifier.weight(1f))
                            }

                            if (bleState == EndoTwinBleClient.State.CONNECTED && blePackets > 0) {
                                val pulseHint = when {
                                    !bleFingerPresent -> "Place finger gently on MAX30102 optical sensor to measure PPG & Heart Rate"
                                    bleHr == null -> "Finger detected (PPG active) — locking pulse waveform (hold steady 2–3s)…"
                                    else -> "Optical pulse locked • HR $bleHr bpm${bleRr?.let { " • RR $it ms" } ?: ""}${blePpgQualityPct?.let { " • Signal $it%" } ?: ""}"
                                }
                                Text(
                                    pulseHint,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = if (bleHr != null) EndoTwinSemanticColors.live else MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }

                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(
                                    onClick = {
                                        val perms = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                                            arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT)
                                        } else {
                                            arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
                                        }
                                        blePermissionLauncher.launch(perms)
                                    },
                                    modifier = Modifier.weight(1f)
                                ) {
                                    Icon(Icons.Outlined.BluetoothSearching, null, modifier = Modifier.size(18.dp))
                                    Spacer(Modifier.width(6.dp))
                                    Text(if (bleState == EndoTwinBleClient.State.SCANNING) "Scanning…" else "Scan ESP32-S3")
                                }
                                OutlinedButton(
                                    onClick = { bleClient.disconnect() },
                                    modifier = Modifier.weight(1f)
                                ) { Text("Disconnect") }
                            }

                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                                Column(Modifier.weight(1f)) {
                                    Text("Show all nearby BLE devices", style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.Medium)
                                    Text("Turn ON if your ESP32-S3 uses a custom Bluetooth name", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                                Switch(checked = showAllBle, onCheckedChange = { showAllBle = it; bleClient.showAllDevices = it })
                            }

                            if (cloudSession != null) {
                                Divider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.4f))
                                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                                    Column(Modifier.weight(1f)) {
                                        Text("Auto-Send Real BLE Vitals to Doctor PC", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Medium)
                                        Text("Uploads measured HR, Temp & GSR every 15s while connected", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    }
                                    Switch(checked = autoSyncBle, onCheckedChange = { autoSyncBle = it })
                                }
                                OutlinedButton(
                                    enabled = blePackets > 0,
                                    onClick = {
                                        scope.launch {
                                            val fields = mutableMapOf<String, Any>("transport" to "esp32_s3_ble", "packets" to blePackets)
                                            bleHr?.let { fields["resting_hr"] = it }
                                            bleRr?.let { fields["rr_interval_ms"] = it }
                                            bleTemp?.let { fields["bbt_c"] = it }
                                            bleGsr?.let { fields["gsr"] = it }
                                            CloudSyncClient.syncEvent(cloudSession, "wearable_ble", fields)
                                                .onSuccess { syncStatusMsg = "☁️ Sent real BLE vitals to Doctor PC!" }
                                                .onFailure { err -> syncStatusMsg = "Cloud upload failed: ${err.message}" }
                                        }
                                    },
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    Icon(Icons.Outlined.CloudUpload, null, modifier = Modifier.size(18.dp))
                                    Spacer(Modifier.width(8.dp))
                                    Text("Send Live BLE Vitals to Doctor Now")
                                }
                                syncStatusMsg?.let {
                                    Text(it, style = MaterialTheme.typography.bodySmall, color = EndoTwinSemanticColors.live)
                                }
                            }
                        }
                    }
                }

                if (bleDevices.isNotEmpty()) {
                    item { Text("Discovered ESP32-S3 Wearables", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
                    items(bleDevices) { dev ->
                        Card(shape = RoundedCornerShape(14.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
                            Row(Modifier.padding(14.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                Column {
                                    Text(dev.name, fontWeight = FontWeight.Bold)
                                    Text("${dev.address} • RSSI ${dev.rssi} dBm", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                                Button(onClick = { bleClient.connect(dev.device) }) { Text("Connect") }
                            }
                        }
                    }
                }
            }

            WearableTab.WIFI -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Text("Wi-Fi TCP Sensor Pod (CP2/CP3)", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                            OutlinedTextField(tcpHost, { tcpHost = it }, label = { Text("ESP32 / ESP8266 Host IP") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                            OutlinedTextField(tcpPort, { tcpPort = it }, label = { Text("TCP Port") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                            Text("${tcpState.name} • ${tcpDevice ?: "Not connected"} ($tcpPackets packets)", fontWeight = FontWeight.SemiBold)
                            Text(tcpLatest, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            tcpError?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) }

                            if (tcpWave.size >= 2) {
                                LiveWaveformCanvas(values = tcpWave, lineColor = EndoTwinSemanticColors.pots)
                            }
                            if (tcpPackets > 0) {
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    VitalMiniCard("HR", tcpHr?.let { "$it bpm" } ?: "—", Modifier.weight(1f))
                                    VitalMiniCard("PPG IR", tcpIr?.toString() ?: "—", Modifier.weight(1f))
                                    VitalMiniCard("PPG Quality", if (tcpFingerPresent && tcpPpgQualityPct != null) "${tcpPpgQualityPct}%" else "—", Modifier.weight(1f))
                                }
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    VitalMiniCard("RR", tcpRr?.let { "$it ms" } ?: "—", Modifier.weight(1f))
                                    VitalMiniCard("Temp", tcpTemp?.let { String.format("%.2f °C", it) } ?: "—", Modifier.weight(1f))
                                    VitalMiniCard("GSR", tcpGsr?.toString() ?: "—", Modifier.weight(1f))
                                }
                            }

                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(onClick = { tcpClient.connect(tcpHost, tcpPort.toIntOrNull() ?: 7777); tcpError = null }, Modifier.weight(1f)) { Text("Connect Wi-Fi") }
                                OutlinedButton(onClick = { tcpClient.disconnect() }, Modifier.weight(1f)) { Text("Disconnect") }
                            }
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                OutlinedButton(onClick = { tcpClient.ping() }, Modifier.weight(1f), enabled = tcpState == EndoTwinTcpClient.State.CONNECTED) { Text("PING") }
                                OutlinedButton(onClick = { tcpClient.whoAmI() }, Modifier.weight(1f), enabled = tcpState == EndoTwinTcpClient.State.CONNECTED) { Text("WHOAMI") }
                            }
                        }
                    }
                }
            }

            WearableTab.STUDY -> {
                item {
                    Card(
                        shape = RoundedCornerShape(20.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
                        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
                    ) {
                        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                Text("3-Day Baseline Study", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                                ProvenanceChip(studyStatus, if (studyStatus == "ACTIVE") EndoTwinSemanticColors.live else EndoTwinSemanticColors.unavailable)
                            }
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Checkbox(checked = consent, onCheckedChange = { consent = it; prefs.edit().putBoolean("consent", it).apply() })
                                Text("I acknowledge this is a local research acquisition study (de-identified).", style = MaterialTheme.typography.bodySmall)
                            }
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(
                                    onClick = {
                                        val sid = "STUDY-${UUID.randomUUID().toString().take(6).uppercase()}"
                                        studyId = sid
                                        studyStatus = "ACTIVE"
                                        prefs.edit().putString("study_id", sid).putString("status", "ACTIVE").apply()
                                        val intent = Intent(context, PublicStudyService::class.java).apply {
                                            putExtra(PublicStudyService.EXTRA_HOST, tcpHost)
                                            putExtra(PublicStudyService.EXTRA_PORT, tcpPort.toIntOrNull() ?: 7777)
                                            putExtra(PublicStudyService.EXTRA_PATIENT_ID, patientId)
                                            putExtra(PublicStudyService.EXTRA_STUDY_ID, sid)
                                        }
                                        ContextCompat.startForegroundService(context, intent)
                                    },
                                    enabled = consent && studyStatus != "ACTIVE",
                                    modifier = Modifier.weight(1f)
                                ) { Text("Start Study") }

                                OutlinedButton(
                                    onClick = {
                                        context.stopService(Intent(context, PublicStudyService::class.java))
                                        studyStatus = "STOPPED"
                                        prefs.edit().putString("status", "STOPPED").apply()
                                    },
                                    enabled = studyStatus == "ACTIVE",
                                    modifier = Modifier.weight(1f)
                                ) { Text("Stop") }
                            }
                            OutlinedButton(
                                onClick = { csvExportLauncher.launch("${if (studyId.isBlank()) "endo_twin_study" else studyId}.csv") },
                                modifier = Modifier.fillMaxWidth()
                            ) { Text("Export Raw Telemetry CSV") }
                        }
                    }
                }
                items(listOf(0, 1, 2)) { day ->
                    val total = dayCounts.getOrElse(day) { 0 }
                    val valid = validCounts.getOrElse(day) { 0 }
                    val q = if (total > 0) valid.toFloat() / total else 0f
                    Card(shape = RoundedCornerShape(14.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.6f))) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text("DAY ${day + 1}", fontWeight = FontWeight.Bold)
                                Text("$valid / $total CRC-valid", style = MaterialTheme.typography.bodySmall)
                            }
                            LinearProgressIndicator(progress = q, modifier = Modifier.fillMaxWidth())
                        }
                    }
                }
            }
        }

        item { HonestDisclaimerCard() }
    }
}

@Composable
private fun VitalMiniCard(label: String, value: String, modifier: Modifier = Modifier) {
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(14.dp),
        color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.7f),
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline)
    ) {
        Column(Modifier.padding(10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(label, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(value, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.ExtraBold)
        }
    }
}
