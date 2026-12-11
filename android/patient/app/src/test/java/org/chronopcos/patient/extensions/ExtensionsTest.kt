package org.chronopcos.patient.extensions

import org.chronopcos.patient.ble.EndoTwinBleSample
import org.junit.Assert.*
import org.junit.Test

class ExtensionsTest {
    private fun ppg(n: Int) = FloatArray(n) { 50000f + 400f * kotlin.math.sin(it / 4.0).toFloat() }

    @Test fun calmGoodSignalPasses() =
        assertTrue(QualityGate.flags(FloatArray(250) { 1f }, ppg(250)).isEmpty())

    @Test fun motionFlagged() {
        val acc = FloatArray(250) { if (it % 2 == 0) 0.6f else 1.4f }
        val f = QualityGate.flags(acc, ppg(250))
        assertTrue("motion" in f); assertTrue(QualityGate.forcesAbstain(f))
    }

    @Test fun flatPpgIsPoorContact() =
        assertTrue("poor_contact" in QualityGate.flags(FloatArray(250) { 1f }, FloatArray(250) { 1000f }))

    @Test fun bannedWordingRejected() {
        assertThrows(IllegalArgumentException::class.java) { safe("Your diagnosis is ready") }
        assertThrows(IllegalArgumentException::class.java) { safe("you are normal") }
        assertFalse(ABSTAIN.lowercase().contains("normal"))
    }

    @Test fun bufferNoFingerAbstains() {
        ExtBuffer.push(EndoTwinBleSample(ir = 0L, fingerPresent = false))
        assertEquals(listOf("poor_contact"), ExtBuffer.status.value)
    }

    @Test fun bufferFillsThenUsable() {
        repeat(250) {
            ExtBuffer.push(EndoTwinBleSample(ir = (50000 + 400 * kotlin.math.sin(it / 4.0)).toLong(),
                fingerPresent = true, az = 1.0))
        }
        assertTrue(ExtBuffer.status.value.isEmpty())
    }
}
