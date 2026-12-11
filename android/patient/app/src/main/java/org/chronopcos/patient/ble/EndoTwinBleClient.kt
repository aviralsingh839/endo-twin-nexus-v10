package org.chronopcos.patient.ble

import android.annotation.SuppressLint
import android.bluetooth.*
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.ArrayDeque
import java.util.UUID
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Real ESP32-S3 BLE GATT Client for ENDO-TWIN NEXUS Wearable.
 * Supports:
 *  - High-priority low-latency BLE connection interval (CONNECTION_PRIORITY_HIGH)
 *  - MTU negotiation with automatic retry (requestMtu(128)) for 29-byte NexusPacket
 *  - Verified CCCD notification subscription (onDescriptorWrite with automatic retry)
 *  - Both 29-byte NexusPacket (4x AC-centered full-res PPG + legacy raw IR) and 21-byte packet
 *  - Standard Bluetooth SIG Heart Rate Service (0x180D / 0x2A37) fallback
 *  - 4th-order Butterworth + Pearson autocorrelation + harmonic-verified optical PPG engine
 *    (strictly measured from real optical waveform; ZERO synthetic/fake BPM when finger is off)
 */
data class EndoTwinBleSample(
    val ir: Long = 0L,
    val red: Long = 0L,
    val gsr: Int = 0,
    val ax: Double = 0.0,
    val ay: Double = 0.0,
    val az: Double = 0.0,
    val gx: Double = 0.0,
    val gy: Double = 0.0,
    val gz: Double = 0.0,
    val heartRateBpm: Int = 0,
    val rrIntervalMs: Int = 0,
    val skinTempC: Double = Double.NaN,
    val statusFlags: Int = 0,
    val timestampMs: Long = 0L,
    val roomTempC: Double = Double.NaN,
    val fingerPresent: Boolean = false,
    val ppgFiltered: Float = 0f,
    val ppgQuality: Float = 0f,
    val ppgAcPeakToPeak: Float = 0f,
    val isAcCentered: Boolean = false,
    val hrLocked: Boolean = false
)

data class BleDiscoveredDevice(
    val name: String,
    val address: String,
    val rssi: Int,
    val isEndoTwin: Boolean,
    val device: BluetoothDevice
)

private class BiquadSection {
    private var b0 = 1.0
    private var b1 = 0.0
    private var b2 = 0.0
    private var a1 = 0.0
    private var a2 = 0.0
    private var x1 = 0.0
    private var x2 = 0.0
    private var y1 = 0.0
    private var y2 = 0.0

    fun configureHighPass(fs: Double, fc: Double, q: Double) {
        val w0 = 2.0 * PI * fc / fs
        val cw = cos(w0)
        val sw = sin(w0)
        val alpha = sw / (2.0 * q)
        val a0 = 1.0 + alpha
        b0 = ((1.0 + cw) * 0.5) / a0
        b1 = -(1.0 + cw) / a0
        b2 = ((1.0 + cw) * 0.5) / a0
        a1 = (-2.0 * cw) / a0
        a2 = (1.0 - alpha) / a0
    }

    fun configureLowPass(fs: Double, fc: Double, q: Double) {
        val w0 = 2.0 * PI * fc / fs
        val cw = cos(w0)
        val sw = sin(w0)
        val alpha = sw / (2.0 * q)
        val a0 = 1.0 + alpha
        b0 = ((1.0 - cw) * 0.5) / a0
        b1 = (1.0 - cw) / a0
        b2 = ((1.0 - cw) * 0.5) / a0
        a1 = (-2.0 * cw) / a0
        a2 = (1.0 - alpha) / a0
    }

    fun reset() {
        x1 = 0.0
        x2 = 0.0
        y1 = 0.0
        y2 = 0.0
    }

    fun step(x: Double): Double {
        val y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2 = x1
        x1 = x
        y2 = y1
        y1 = y
        return y
    }
}

/**
 * High-accuracy real-time optical PPG engine reusable for BOTH BLE and Wi-Fi TCP streams.
 * Uses 4th-order Butterworth HPF (0.72 Hz) + 2nd-order LPF (3.80 Hz) + 5.0 s Pearson
 * autocorrelation with T/2 & T/3 subharmonic protection + 2nd-harmonic periodicity noise gate +
 * parabolic-interpolated autocorrelation-assisted refractory systolic peak detection.
 * Reports 0 immediately when no finger or no valid periodic cardiac pulse is present.
 */
class BlePpgHeartRateEstimator(private val defaultFsHz: Double = 25.0) {
    private data class TimedSample(val tsMs: Long, val value: Double)

    private val hp1 = BiquadSection()
    private val hp2 = BiquadSection()
    private val lp = BiquadSection()
    private var configuredFs = 0.0

    private var fingerOn = false
    private var irDc = 0.0
    private var prevIr = 0.0
    private var lastTsMs = 0L
    private var settleUntilMs = 0L
    private var lastEvalMs = 0L
    private var lastValidMs = 0L

    private val dtRing = ArrayDeque<Double>()
    private val window = ArrayDeque<TimedSample>()
    private val hrHistory = ArrayDeque<Double>()
    private var validStreak = 0

    var estimatedHrBpm: Int = 0
        private set
    var estimatedRrMs: Int = 0
        private set
    var filteredAc: Float = 0f
        private set
    var signalQuality: Float = 0f
        private set
    var acPeakToPeak: Float = 0f
        private set

    init {
        configureFilters(defaultFsHz)
    }

    private fun configureFilters(fs: Double) {
        val safeFs = fs.coerceIn(10.0, 100.0)
        if (abs(safeFs - configuredFs) < 1.5) return
        configuredFs = safeFs
        hp1.configureHighPass(safeFs, 0.72, 0.5411961)
        hp2.configureHighPass(safeFs, 0.72, 1.3065630)
        val lpCut = min(3.80, safeFs * 0.42)
        lp.configureLowPass(safeFs, lpCut, 0.70710678)
    }

    fun reset() {
        fingerOn = false
        irDc = 0.0
        prevIr = 0.0
        lastTsMs = 0L
        settleUntilMs = 0L
        lastEvalMs = 0L
        lastValidMs = 0L
        hp1.reset()
        hp2.reset()
        lp.reset()
        dtRing.clear()
        window.clear()
        hrHistory.clear()
        validStreak = 0
        estimatedHrBpm = 0
        estimatedRrMs = 0
        filteredAc = 0f
        signalQuality = 0f
        acPeakToPeak = 0f
    }

    fun update(
        ppgRaw: Long,
        packetTsMs: Long,
        fingerFlag: Boolean,
        isAcCentered: Boolean = false
    ) {
        val finger = if (isAcCentered) {
            fingerFlag && ppgRaw > 0L
        } else {
            fingerFlag || ppgRaw >= 500L
        }
        if (!finger || ppgRaw <= 0L) {
            reset()
            return
        }

        val nowMs = if (packetTsMs > 0L) packetTsMs else SystemClock.elapsedRealtime()
        val sampleF = ppgRaw.toDouble()

        if (!fingerOn) {
            reset()
            fingerOn = true
            irDc = sampleF
            prevIr = sampleF
            lastTsMs = nowMs
            lastEvalMs = nowMs
            settleUntilMs = if (isAcCentered) nowMs + 120L else nowMs + 320L
            return
        }

        val rawDtMs = nowMs - lastTsMs
        if (rawDtMs <= 0L) {
            return
        }
        lastTsMs = nowMs

        if (rawDtMs in 8L..250L) {
            dtRing.addLast(rawDtMs / 1000.0)
            while (dtRing.size > 30) dtRing.removeFirst()
            if (dtRing.size >= 8) {
                val sortedDt = dtRing.sorted()
                val medDt = sortedDt[sortedDt.size / 2]
                if (medDt > 0.005) {
                    configureFilters(1.0 / medDt)
                }
            }
        }

        val sig: Double
        if (isAcCentered) {
            // Firmware already stripped DC, inverted systole positive-up, and scaled by 4x around 32768
            val ac = (sampleF - 32768.0) / 4.0
            if (nowMs < settleUntilMs) {
                filteredAc = ac.toFloat()
                return
            }
            // Light pass-through (already bandpassed at 50 Hz on ESP32-S3)
            sig = ac
        } else {
            val step = abs(sampleF - prevIr)
            prevIr = sampleF
            // Guard against sudden finger shifts or legacy bit-shift cliff jumps
            if (step > max(irDc * 0.06, 800.0)) {
                irDc = sampleF
                hp1.reset()
                hp2.reset()
                lp.reset()
                window.clear()
                settleUntilMs = nowMs + 280L
                filteredAc = 0f
                return
            }
            if (nowMs < settleUntilMs) {
                irDc = 0.65 * irDc + 0.35 * sampleF
                filteredAc = 0f
                return
            }
            irDc = 0.985 * irDc + 0.015 * sampleF
            val ac = -(sampleF - irDc)
            sig = lp.step(hp2.step(hp1.step(ac)))
        }

        filteredAc = sig.toFloat()
        window.addLast(TimedSample(nowMs, sig))
        while (window.isNotEmpty() && nowMs - window.first().tsMs > 5200L) {
            window.removeFirst()
        }

        if (nowMs - lastEvalMs >= 200L) {
            lastEvalMs = nowMs
            evaluateWindow(nowMs)
        }
    }

    private fun pearsonLag(x: DoubleArray, n: Int, lag: Int): Double {
        val m = n - lag
        if (m <= 8) return 0.0
        var meanA = 0.0
        var meanB = 0.0
        for (i in 0 until m) {
            meanA += x[i]
            meanB += x[i + lag]
        }
        meanA /= m
        meanB /= m
        var num = 0.0
        var denA = 0.0
        var denB = 0.0
        for (i in 0 until m) {
            val da = x[i] - meanA
            val db = x[i + lag] - meanB
            num += da * db
            denA += da * da
            denB += db * db
        }
        val den = sqrt(denA * denB)
        return if (den > 1e-9) num / den else 0.0
    }

    private fun evaluateWindow(nowMs: Long) {
        if (window.size < 25) return
        val spanMs = window.last().tsMs - window.first().tsMs
        if (spanMs < 2200L) return

        // Uniformly resample onto configuredFs grid so BLE jitter never skews lags or HR
        val fs = configuredFs.coerceIn(15.0, 60.0)
        val startMs = window.first().tsMs
        val nUniform = ((spanMs / 1000.0) * fs).roundToInt().coerceIn(30, 300)
        val rawList = window.toList()
        val x = DoubleArray(nUniform)
        var j = 0
        for (k in 0 until nUniform) {
            val targetMs = startMs + (k.toDouble() / (nUniform - 1)) * spanMs
            while (j < rawList.size - 2 && rawList[j + 1].tsMs < targetMs) {
                j++
            }
            val a = rawList[j]
            val b = rawList[min(j + 1, rawList.size - 1)]
            val denom = (b.tsMs - a.tsMs).toDouble()
            val frac = if (denom > 0.0) ((targetMs - a.tsMs) / denom).coerceIn(0.0, 1.0) else 0.0
            x[k] = a.value + frac * (b.value - a.value)
        }

        val n = x.size
        var mean = 0.0
        for (v in x) mean += v
        mean /= n
        var xmin = Double.POSITIVE_INFINITY
        var xmax = Double.NEGATIVE_INFINITY
        var energy = 0.0
        for (i in 0 until n) {
            val v = x[i] - mean
            x[i] = v
            if (v < xmin) xmin = v
            if (v > xmax) xmax = v
            energy += v * v
        }

        val p2p = xmax - xmin
        acPeakToPeak = p2p.toFloat()
        if (p2p < 3.0 || energy < 1e-4) {
            signalQuality = 0f
            validStreak = 0
            if (lastValidMs > 0L && nowMs - lastValidMs > 4000L) {
                estimatedHrBpm = 0
                estimatedRrMs = 0
                hrHistory.clear()
            }
            return
        }

        val lo = max(2, (fs * 60.0 / 195.0).toInt())
        val hi = min(n - 6, (fs * 60.0 / 42.0).toInt())
        if (hi <= lo + 2) return

        val r = DoubleArray(hi + 2)
        for (lag in (lo - 1)..(hi + 1)) {
            if (lag >= 1) r[lag] = pearsonLag(x, n, lag)
        }

        val peaks = ArrayList<Int>()
        for (lag in lo..hi) {
            if (r[lag] >= r[lag - 1] && r[lag] > r[lag + 1] && r[lag] >= 0.35) {
                peaks.add(lag)
            }
        }

        fun interpLag(l: Int): Pair<Double, Double> {
            val a = r[l - 1]
            val b = r[l]
            val c = r[l + 1]
            val d = a - 2.0 * b + c
            val delta = if (abs(d) > 1e-9) (0.5 * (a - c) / d).coerceIn(-1.0, 1.0) else 0.0
            return (l + delta) to b
        }

        var autoHr = 0.0
        var autoConf = 0.0
        var bestLagF = 0.0
        var harmonicOk = false

        if (peaks.isNotEmpty()) {
            val bestLag = peaks.maxBy { r[it] }
            val (lag0, conf0) = interpLag(bestLag)
            bestLagF = lag0
            autoConf = conf0

            // Subharmonic guard (T/2 and T/3)
            for (div in 2..3) {
                val sub = bestLagF / div
                if (sub < lo) continue
                val tol = max(2.0, 0.16 * sub)
                val subCand = peaks.filter { abs(it - sub) <= tol }.maxByOrNull { r[it] } ?: continue
                val (subLag, subConf) = interpLag(subCand)
                val candHr = 60.0 * fs / bestLagF
                val req = if (candHr < 55.0) 0.45 else 0.65
                if (subConf >= max(0.35, req * autoConf)) {
                    bestLagF = subLag
                    autoConf = subConf
                }
            }
            autoHr = 60.0 * fs / bestLagF

            val lag2 = (2.0 * bestLagF).roundToInt()
            harmonicOk = if (lag2 < n - 10) {
                var r2Max = -1.0
                for (l2 in max(lo, lag2 - 3)..min(n - 8, lag2 + 3)) {
                    val v = pearsonLag(x, n, l2)
                    if (v > r2Max) r2Max = v
                }
                r2Max >= 0.42
            } else {
                autoConf >= 0.66
            }
        }

        // Parabolic-interpolated autocorrelation-assisted refractory peak detector
        val sd = sqrt(energy / n)
        val thresh = 0.35 * sd
        val minDist = if (autoConf >= 0.40 && bestLagF > 0.0) {
            max(fs * 0.28, 0.60 * bestLagF).roundToInt()
        } else {
            (fs * 0.32).roundToInt()
        }

        val pIdx = ArrayList<Int>()
        for (i in 1 until n - 1) {
            if (x[i] > thresh && x[i] >= x[i - 1] && x[i] > x[i + 1]) {
                if (pIdx.isEmpty() || (i - pIdx.last()) >= minDist) {
                    pIdx.add(i)
                } else if (x[i] > x[pIdx.last()]) {
                    pIdx[pIdx.size - 1] = i
                }
            }
        }

        var peakHr = 0.0
        var ibiCv = 1.0
        if (pIdx.size >= 3) {
            val pSub = DoubleArray(pIdx.size) { k ->
                val i = pIdx[k]
                val a = x[i - 1]
                val b = x[i]
                val c = x[i + 1]
                val d = a - 2.0 * b + c
                val delta = if (abs(d) > 1e-9) (0.5 * (a - c) / d).coerceIn(-0.5, 0.5) else 0.0
                i + delta
            }
            val ibis = ArrayList<Double>()
            for (k in 1 until pSub.size) {
                val dtMs = (pSub[k] - pSub[k - 1]) * (1000.0 / fs)
                if (dtMs in 290.0..1500.0) ibis.add(dtMs)
            }
            if (ibis.size >= 2) {
                val med = medianDouble(ibis)
                val clean = ibis.filter { abs(it - med) <= 0.20 * med }
                if (clean.size >= 2) {
                    val medClean = medianDouble(clean)
                    val meanClean = clean.average()
                    val variance = clean.sumOf { (it - meanClean) * (it - meanClean) } / clean.size
                    ibiCv = sqrt(variance) / max(meanClean, 1.0)
                    peakHr = 60000.0 / medClean
                }
            }
        }

        signalQuality = (if (harmonicOk) autoConf else autoConf * 0.45).coerceIn(0.0, 1.0).toFloat()

        var candHr = 0.0
        if (autoConf >= 0.50 && harmonicOk && autoHr > 0.0) {
            if (peakHr > 0.0 && abs(peakHr - autoHr) <= 0.12 * autoHr && ibiCv <= 0.18) {
                candHr = 0.60 * peakHr + 0.40 * autoHr
            } else if (autoConf >= 0.70) {
                candHr = autoHr
            }
        }

        if (candHr in 40.0..195.0) {
            validStreak++
            lastValidMs = nowMs
            hrHistory.addLast(candHr)
            while (hrHistory.size > 5) hrHistory.removeFirst()
            if (validStreak >= 3 || estimatedHrBpm > 0) {
                val medHr = medianDouble(hrHistory.toList())
                val smoothHr = if (estimatedHrBpm == 0) medHr else (0.60 * estimatedHrBpm + 0.40 * medHr)
                estimatedHrBpm = smoothHr.roundToInt().coerceIn(40, 195)
                estimatedRrMs = (60000.0 / estimatedHrBpm).roundToInt()
            }
        } else {
            validStreak = 0
            if (lastValidMs > 0L && nowMs - lastValidMs > 4000L) {
                estimatedHrBpm = 0
                estimatedRrMs = 0
                hrHistory.clear()
            }
        }
    }

    private fun medianDouble(values: List<Double>): Double {
        val s = values.sorted()
        return s[s.size / 2]
    }
}

class EndoTwinBleClient(private val context: Context) {

    enum class State { IDLE, SCANNING, CONNECTING, CONNECTED, ERROR }

    companion object {
        val SERVICE_NEXUS_UUID: UUID = UUID.fromString("4e455855-532d-454e-444f-5457494e0000")
        val CHAR_TELEMETRY_UUID: UUID = UUID.fromString("4e455855-532d-454e-444f-5457494e0001")
        val CHAR_COMMAND_UUID: UUID = UUID.fromString("4e455855-532d-454e-444f-5457494e0002")
        val SERVICE_HR_UUID: UUID = UUID.fromString("0000180d-0000-1000-8000-00805f9b34fb")
        val CHAR_HR_MEAS_UUID: UUID = UUID.fromString("00002a37-0000-1000-8000-00805f9b34fb")
        val CCCD_UUID: UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
        const val NEXUS_V9_PACKET_SIZE = 29 // endo_twin_wearable_ble.ino packed struct
        const val NEXUS_LEGACY_PACKET_SIZE = 21

        const val FLAG_FINGER_PRESENT = 0x0008
        const val FLAG_PPG_AC_CENTER = 0x0010
        const val FLAG_PPG_HR_LOCKED = 0x0020
    }

    var state: State = State.IDLE
        private set

    var showAllDevices: Boolean = false

    var onState: ((State) -> Unit)? = null
    var onStatusLog: ((String) -> Unit)? = null
    var onDeviceFound: ((BleDiscoveredDevice) -> Unit)? = null
    var onConnectedName: ((String?) -> Unit)? = null
    var onSample: ((EndoTwinBleSample) -> Unit)? = null
    var onError: ((String) -> Unit)? = null

    private val mainHandler = Handler(Looper.getMainLooper())
    private val ppgEstimator = BlePpgHeartRateEstimator(defaultFsHz = 25.0)
    private val estimatorLock = Any()

    private var gatt: BluetoothGatt? = null
    private var scanning = false
    private var servicesDiscovered = false
    private var serviceDiscoveryStarted = false
    private var negotiatedMtu = 23
    private var mtuRetryCount = 0
    private var cccdRetryCount = 0
    private var truncatedWarningLogged = false

    private val adapter: BluetoothAdapter?
        get() = (context.getSystemService(Context.BLUETOOTH_SERVICE) as? BluetoothManager)?.adapter

    private fun updateState(next: State) {
        state = next
        mainHandler.post { onState?.invoke(next) }
    }

    private fun logStatus(msg: String) {
        mainHandler.post { onStatusLog?.invoke(msg) }
    }

    private fun postError(msg: String) {
        updateState(State.ERROR)
        mainHandler.post { onError?.invoke(msg) }
    }

    @SuppressLint("MissingPermission")
    fun startScan(durationMs: Long = 12_000L) {
        val bt = adapter
        if (bt == null || !bt.isEnabled) {
            postError("Bluetooth is OFF. Turn on Bluetooth and try again.")
            return
        }
        val scanner = bt.bluetoothLeScanner
        if (scanner == null) {
            postError("BLE scanner unavailable on this phone.")
            return
        }
        stopScan()
        scanning = true
        updateState(State.SCANNING)
        logStatus("Scanning for ENDO-TWIN-BLE (ESP32-S3)…")

        val settings = ScanSettings.Builder()
            .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)
            .build()
        try {
            scanner.startScan(null, settings, scanCallback)
            mainHandler.postDelayed({
                if (scanning) {
                    stopScan()
                    if (state == State.SCANNING) {
                        updateState(State.IDLE)
                        logStatus("Scan finished. Tap Scan again or enable 'Show all BLE devices'.")
                    }
                }
            }, durationMs)
        } catch (e: SecurityException) {
            scanning = false
            postError("Bluetooth scan permission denied: ${e.message}")
        } catch (e: Exception) {
            scanning = false
            postError("Scan failed: ${e.message}")
        }
    }

    @SuppressLint("MissingPermission")
    fun stopScan() {
        if (!scanning) return
        scanning = false
        try {
            adapter?.bluetoothLeScanner?.stopScan(scanCallback)
        } catch (_: Exception) {
        }
    }

    @SuppressLint("MissingPermission")
    fun connect(device: BluetoothDevice) {
        stopScan()
        disconnect()
        servicesDiscovered = false
        serviceDiscoveryStarted = false
        negotiatedMtu = 23
        mtuRetryCount = 0
        cccdRetryCount = 0
        truncatedWarningLogged = false
        synchronized(estimatorLock) { ppgEstimator.reset() }
        updateState(State.CONNECTING)
        logStatus("Connecting to ${device.name ?: device.address}…")
        try {
            gatt = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                device.connectGatt(context, false, gattCallback, BluetoothDevice.TRANSPORT_LE)
            } else {
                device.connectGatt(context, false, gattCallback)
            }
        } catch (e: SecurityException) {
            postError("Bluetooth connect permission denied: ${e.message}")
        } catch (e: Exception) {
            postError("BLE connect failed: ${e.message}")
        }
    }

    @SuppressLint("MissingPermission")
    fun disconnect() {
        stopScan()
        try {
            gatt?.disconnect()
            gatt?.close()
        } catch (_: Exception) {
        }
        gatt = null
        servicesDiscovered = false
        serviceDiscoveryStarted = false
        negotiatedMtu = 23
        synchronized(estimatorLock) { ppgEstimator.reset() }
        mainHandler.post { onConnectedName?.invoke(null) }
        updateState(State.IDLE)
    }

    private val scanCallback = object : ScanCallback() {
        @SuppressLint("MissingPermission")
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            val dev = result.device ?: return
            val rawName = result.scanRecord?.deviceName ?: dev.name
            val uuids = result.scanRecord?.serviceUuids.orEmpty().map { it.uuid }
            val hasNexusUuid = SERVICE_NEXUS_UUID in uuids || SERVICE_HR_UUID in uuids
            val nameMatches = rawName != null && (
                rawName.contains("ENDO", ignoreCase = true) ||
                    rawName.contains("NEXUS", ignoreCase = true) ||
                    rawName.contains("ESP32", ignoreCase = true) ||
                    rawName.contains("CHRONO", ignoreCase = true)
                )
            val isEndo = hasNexusUuid || nameMatches
            if (!isEndo && !showAllDevices) return

            val displayName = rawName ?: if (isEndo) "ENDO-TWIN BLE (${dev.address})" else "BLE Device (${dev.address})"
            val found = BleDiscoveredDevice(
                name = displayName,
                address = dev.address,
                rssi = result.rssi,
                isEndoTwin = isEndo,
                device = dev
            )
            mainHandler.post { onDeviceFound?.invoke(found) }
        }

        override fun onScanFailed(errorCode: Int) {
            scanning = false
            postError("BLE scan failed (code $errorCode). Ensure Bluetooth & Location are ON.")
        }
    }

    @SuppressLint("MissingPermission")
    private fun startDiscoverServicesOnce(g: BluetoothGatt) {
        if (serviceDiscoveryStarted || servicesDiscovered) return
        serviceDiscoveryStarted = true
        logStatus("Discovering GATT services (MTU=$negotiatedMtu)…")
        try {
            g.discoverServices()
        } catch (e: Exception) {
            serviceDiscoveryStarted = false
            postError("GATT service discovery error: ${e.message}")
        }
    }

    @SuppressLint("MissingPermission")
    private fun enableCccdNotifications(g: BluetoothGatt, target: BluetoothGattCharacteristic) {
        g.setCharacteristicNotification(target, true)
        val descriptor = target.getDescriptor(CCCD_UUID) ?: return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            g.writeDescriptor(descriptor, BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE)
        } else {
            @Suppress("DEPRECATION")
            descriptor.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
            @Suppress("DEPRECATION")
            g.writeDescriptor(descriptor)
        }
    }

    private val gattCallback = object : BluetoothGattCallback() {
        @SuppressLint("MissingPermission")
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
            if (status != BluetoothGatt.GATT_SUCCESS && newState != BluetoothProfile.STATE_CONNECTED) {
                logStatus("Disconnected (GATT status $status)")
                try { g.close() } catch (_: Exception) {}
                if (gatt === g) gatt = null
                synchronized(estimatorLock) { ppgEstimator.reset() }
                mainHandler.post { onConnectedName?.invoke(null) }
                postError("BLE connection dropped (status $status). Move closer to ESP32-S3 and retry.")
                return
            }

            if (newState == BluetoothProfile.STATE_CONNECTED) {
                val devName = g.device?.name ?: g.device?.address
                mainHandler.post { onConnectedName?.invoke(devName) }
                try {
                    g.requestConnectionPriority(BluetoothGatt.CONNECTION_PRIORITY_HIGH)
                } catch (_: Exception) {}

                logStatus("Connected! Negotiating 128-byte MTU & low-latency interval…")
                val mtuRequested = try { g.requestMtu(128) } catch (_: Exception) { false }
                if (!mtuRequested) {
                    startDiscoverServicesOnce(g)
                } else {
                    mainHandler.postDelayed({
                        if (!servicesDiscovered && !serviceDiscoveryStarted && gatt === g) {
                            startDiscoverServicesOnce(g)
                        }
                    }, 1200L)
                }
            } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                synchronized(estimatorLock) { ppgEstimator.reset() }
                mainHandler.post { onConnectedName?.invoke(null) }
                logStatus("Disconnected from wearable.")
                updateState(State.IDLE)
            }
        }

        @SuppressLint("MissingPermission")
        override fun onMtuChanged(g: BluetoothGatt, mtu: Int, status: Int) {
            negotiatedMtu = mtu
            if (mtu < 32 && mtuRetryCount < 1) {
                mtuRetryCount++
                logStatus("MTU too small ($mtu bytes); retrying 128-byte MTU…")
                mainHandler.postDelayed({
                    if (gatt === g) {
                        val retried = try { g.requestMtu(128) } catch (_: Exception) { false }
                        if (!retried) startDiscoverServicesOnce(g)
                    }
                }, 250L)
                return
            }
            logStatus("MTU negotiated: $mtu bytes. Discovering services…")
            startDiscoverServicesOnce(g)
        }

        @SuppressLint("MissingPermission")
        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
            servicesDiscovered = true
            if (status != BluetoothGatt.GATT_SUCCESS) {
                postError("GATT service discovery failed (status $status)")
                return
            }
            val nexusChar = g.getService(SERVICE_NEXUS_UUID)?.getCharacteristic(CHAR_TELEMETRY_UUID)
            val hrChar = g.getService(SERVICE_HR_UUID)?.getCharacteristic(CHAR_HR_MEAS_UUID)
            val target = nexusChar ?: hrChar
            if (target == null) {
                val foundUuids = g.services.joinToString(", ") { it.uuid.toString().take(8) }
                postError("Connected, but ENDO-TWIN telemetry service not found (services: $foundUuids). Flash endo_twin_wearable_ble.ino on ESP32-S3.")
                return
            }

            try {
                g.requestConnectionPriority(BluetoothGatt.CONNECTION_PRIORITY_HIGH)
            } catch (_: Exception) {}

            logStatus("Subscribing to ${if (target == nexusChar) "ENDO-TWIN Fast Telemetry" else "Standard Heart Rate"}…")
            enableCccdNotifications(g, target)
            updateState(State.CONNECTED)
        }

        @SuppressLint("MissingPermission")
        override fun onDescriptorWrite(g: BluetoothGatt, descriptor: BluetoothGattDescriptor, status: Int) {
            if (status == BluetoothGatt.GATT_SUCCESS) {
                logStatus("Streaming live real telemetry (MTU=$negotiatedMtu, low-latency BLE)!")
            } else if (cccdRetryCount < 1) {
                cccdRetryCount++
                logStatus("Notification subscribe busy (status $status) — retrying…")
                mainHandler.postDelayed({
                    if (gatt === g) {
                        val ch = descriptor.characteristic
                        if (ch != null) enableCccdNotifications(g, ch)
                    }
                }, 250L)
            } else {
                logStatus("Warning: CCCD write returned status $status (telemetry may be paused).")
            }
        }

        @Deprecated("Deprecated in API 33")
        override fun onCharacteristicChanged(g: BluetoothGatt, characteristic: BluetoothGattCharacteristic) {
            @Suppress("DEPRECATION")
            val bytes = characteristic.value ?: return
            handleBytes(characteristic.uuid, bytes)
        }

        override fun onCharacteristicChanged(
            g: BluetoothGatt,
            characteristic: BluetoothGattCharacteristic,
            value: ByteArray
        ) {
            handleBytes(characteristic.uuid, value)
        }
    }

    @SuppressLint("MissingPermission")
    private fun handleBytes(uuid: UUID, bytes: ByteArray) {
        if (uuid == CHAR_TELEMETRY_UUID && bytes.size < NEXUS_LEGACY_PACKET_SIZE) {
            if (!truncatedWarningLogged) {
                truncatedWarningLogged = true
                logStatus("Truncated ${bytes.size}-byte BLE packet (MTU=$negotiatedMtu) — requesting 128-byte MTU…")
                try { gatt?.requestMtu(128) } catch (_: Exception) {}
            }
            return
        }
        val sample = when (uuid) {
            CHAR_TELEMETRY_UUID -> decodeNexusPacket(bytes)
            CHAR_HR_MEAS_UUID -> decodeStandardHr(bytes)
            else -> null
        } ?: return
        if (org.chronopcos.patient.extensions.ExtFlag.ENDO_EXT) org.chronopcos.patient.extensions.ExtBuffer.push(sample)
        onSample?.let { cb ->
            mainHandler.post { cb.invoke(sample) }
        }
    }

    private fun decodeStandardHr(bytes: ByteArray): EndoTwinBleSample? {
        if (bytes.size < 2) return null
        val flags = bytes[0].toInt() and 0xFF
        val hr = if ((flags and 0x01) == 0) {
            bytes[1].toInt() and 0xFF
        } else if (bytes.size >= 3) {
            ByteBuffer.wrap(bytes, 1, 2).order(ByteOrder.LITTLE_ENDIAN).short.toInt() and 0xFFFF
        } else {
            return null
        }
        return EndoTwinBleSample(
            heartRateBpm = hr,
            fingerPresent = hr > 0,
            hrLocked = hr > 0,
            timestampMs = System.currentTimeMillis()
        )
    }

    private fun decodeNexusPacket(bytes: ByteArray): EndoTwinBleSample? {
        if (bytes.size >= NEXUS_V9_PACKET_SIZE) {
            // Exact 29-byte struct from hardware/esp32s3/endo_twin_wearable_ble/endo_twin_wearable_ble.ino
            val buf = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
            val tsMs = buf.int.toLong() and 0xFFFFFFFFL
            val ppg = buf.short.toInt() and 0xFFFF
            val gsr = buf.short.toInt() and 0xFFFF
            val skinTempCenti = buf.short.toInt()
            val roomTempCenti = buf.short.toInt()
            buf.short // humidity_centi
            buf.short // pressure_deci
            buf.short // lux_val
            val axRaw = buf.short.toInt()
            val ayRaw = buf.short.toInt()
            val azRaw = buf.short.toInt()
            val fwHr = buf.get().toInt() and 0xFF
            val fwRr = buf.short.toInt() and 0xFFFF
            val flags = buf.short.toInt() and 0xFFFF

            val isAcCentered = (flags and FLAG_PPG_AC_CENTER) != 0
            val fwLocked = (flags and FLAG_PPG_HR_LOCKED) != 0
            val finger = if (isAcCentered) {
                ((flags and FLAG_FINGER_PRESENT) != 0) && ppg > 0
            } else {
                ((flags and FLAG_FINGER_PRESENT) != 0) || (ppg >= 500)
            }

            var finalHr = if (finger && fwHr in 40..195) fwHr else 0
            var finalRr = if (finger && fwRr in 300..1550) fwRr else 0
            val filteredAc: Float
            val quality: Float
            val acP2p: Float
            synchronized(estimatorLock) {
                ppgEstimator.update(ppg.toLong(), tsMs, finger, isAcCentered)
                filteredAc = ppgEstimator.filteredAc
                acP2p = ppgEstimator.acPeakToPeak
                // Prefer firmware's full 50 Hz DSP when locked; fallback to phone-side 25 Hz DSP
                if (finger && finalHr == 0 && ppgEstimator.estimatedHrBpm in 40..195) {
                    finalHr = ppgEstimator.estimatedHrBpm
                    finalRr = ppgEstimator.estimatedRrMs
                }
                quality = when {
                    !finger -> 0f
                    fwLocked && finalHr > 0 -> max(ppgEstimator.signalQuality, 0.85f)
                    else -> ppgEstimator.signalQuality
                }
            }

            return EndoTwinBleSample(
                ir = ppg.toLong(),
                red = ppg.toLong(),
                gsr = gsr,
                ax = axRaw / 981.0,
                ay = ayRaw / 981.0,
                az = azRaw / 981.0,
                heartRateBpm = finalHr,
                rrIntervalMs = finalRr,
                skinTempC = if (skinTempCenti > -5000) skinTempCenti / 100.0 else Double.NaN,
                statusFlags = flags,
                timestampMs = tsMs,
                roomTempC = if (roomTempCenti > -5000) roomTempCenti / 100.0 else Double.NaN,
                fingerPresent = finger,
                ppgFiltered = filteredAc,
                ppgQuality = quality,
                ppgAcPeakToPeak = acP2p,
                isAcCentered = isAcCentered,
                hrLocked = (finalHr > 0)
            )
        }
        if (bytes.size >= NEXUS_LEGACY_PACKET_SIZE) {
            val buf = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
            val tsMs = buf.int.toLong() and 0xFFFFFFFFL
            val ppg = buf.short.toInt() and 0xFFFF
            val gsr = buf.short.toInt() and 0xFFFF
            val skinTempCenti = buf.short.toInt()
            val axRaw = buf.short.toInt()
            val ayRaw = buf.short.toInt()
            val azRaw = buf.short.toInt()
            val fwHr = buf.get().toInt() and 0xFF
            val fwRr = buf.short.toInt() and 0xFFFF
            val flags = buf.short.toInt() and 0xFFFF
            val isAcCentered = (flags and FLAG_PPG_AC_CENTER) != 0
            val finger = ((flags and FLAG_FINGER_PRESENT) != 0) || (ppg >= 500)

            var finalHr = if (finger && fwHr in 40..195) fwHr else 0
            var finalRr = if (finger && fwRr in 300..1550) fwRr else 0
            val filteredAc: Float
            val quality: Float
            val acP2p: Float
            synchronized(estimatorLock) {
                ppgEstimator.update(ppg.toLong(), tsMs, finger, isAcCentered)
                filteredAc = ppgEstimator.filteredAc
                acP2p = ppgEstimator.acPeakToPeak
                if (finger && finalHr == 0 && ppgEstimator.estimatedHrBpm in 40..195) {
                    finalHr = ppgEstimator.estimatedHrBpm
                    finalRr = ppgEstimator.estimatedRrMs
                }
                quality = if (finger) ppgEstimator.signalQuality else 0f
            }

            return EndoTwinBleSample(
                ir = ppg.toLong(),
                red = ppg.toLong(),
                gsr = gsr,
                ax = axRaw / 100.0,
                ay = ayRaw / 100.0,
                az = azRaw / 100.0,
                heartRateBpm = finalHr,
                rrIntervalMs = finalRr,
                skinTempC = if (skinTempCenti > -5000) skinTempCenti / 100.0 else Double.NaN,
                statusFlags = flags,
                timestampMs = tsMs,
                fingerPresent = finger,
                ppgFiltered = filteredAc,
                ppgQuality = quality,
                ppgAcPeakToPeak = acP2p,
                isAcCentered = isAcCentered,
                hrLocked = (finalHr > 0)
            )
        }
        return null
    }
}
