package io.github.shengmojiaogexing.openflashtrigger

import org.junit.Assert.*
import org.junit.Test

/** Synthetic DFU device. Never open a USB connection in these tests. */
class DfuReliabilityTest {
    private class Trace : FlashDfuTransport {
        var erases = 0
        var boot = 0
        var shortBoot = false
        var shortErase = false
        var busyError = false
        var failEraseStatus = false
        var transient = false
        var polls = 0
        val pending = java.util.ArrayDeque<ByteArray>()
        val writes = mutableListOf<ByteArray>()
        private fun status(state: Int, error: Int = 0) =
            byteArrayOf(error.toByte(), 1, 0, 0, state.toByte(), 0)

        override fun controlOut(bmRequestType: Int, bRequest: Int, wValue: Int, wIndex: Int,
                                data: ByteArray, timeoutMs: Int): Int {
            if (bRequest != G1Flasher.DFU_DNLOAD) return data.size
            check(pending.isEmpty()) { "sent another command while device was busy" }
            if (data.contentEquals(G1Flasher.buildEraseChip()) ||
                (wValue == 0 && data.size == 5 && data[0] == G2Flasher.DFUSE_CMD_ERASE.toByte())) {
                erases++
                if (shortErase) return data.size - 1
                if (busyError) pending.add(status(4, 3))
                if (failEraseStatus) pending.add(byteArrayOf(0, 0))
            } else if (data.contentEquals(G1Flasher.buildStartApp())) {
                boot++
                if (shortBoot) return data.size - 1
            } else if (data.isNotEmpty() && data[0] == 1.toByte()) {
                writes.add(data)
            }
            if (transient && data.isNotEmpty() && boot == 0) {
                pending.add(status(3))
                pending.add(status(4))
                pending.add(status(5))
            }
            return data.size
        }

        override fun controlIn(bmRequestType: Int, bRequest: Int, wValue: Int, wIndex: Int,
                               length: Int, timeoutMs: Int): ByteArray {
            check(bRequest == G1Flasher.DFU_GETSTATUS)
            check(timeoutMs in 1..5000)
            polls++
            return pending.pollFirst() ?: status(2)
        }

        override fun getStringDescriptor(index: Int) = "@Internal Flash  /0x08000000/04*016Ka,01*064Kg,07*128Kg"
        override fun getDfuTransferSize() = 2048
        override fun getDfuInterfaceStringIndex(altSetting: Int) = 4
        override fun close() {}
    }

    private val bytes = ByteArray(1025) { it.toByte() }
    private val fri = FirmwareProbe.FirmwareInfo("G1", "G1_FRI", "mock.fri", bytes.size, bytes.size,
        "", "", true, payload = bytes)
    private val dfu = fri.copy(protocol = "G2", formatId = "G2_DFU", filename = "mock.dfu",
        g2Targets = listOf(FirmwareProbe.DfuTarget(0, "app",
            listOf(FirmwareProbe.DfuElement(0x08010000L, bytes)))))

    @Test fun g1CancelAtEraseProgressNeverSendsErase() {
        val tx = Trace()
        var stop = false
        assertThrows(G1ProtocolError::class.java) {
            G1Flasher(tx).flash(fri, false, progressCb = { stage, _, _, _ -> stop = stage == "erase" },
                cancelCheck = { stop })
        }
        assertEquals(0, tx.erases)
        assertEquals(0, tx.boot)
    }

    @Test fun g1WaitsForSyncAndBusyAtEveryStage() {
        val tx = Trace().apply { transient = true }
        G1Flasher(tx).flash(fri, verify = false)
        assertEquals(1, tx.erases)
        assertEquals(2, tx.writes.size)
        assertEquals(16, tx.polls)
        assertEquals(1, tx.boot)
    }

    @Test fun g1ShortStartCommandCannotSucceed() {
        val tx = Trace().apply { shortBoot = true }
        assertThrows(G1ProtocolError::class.java) { G1Flasher(tx).flash(fri, false) }
        assertEquals(1, tx.boot)
    }

    @Test fun busyWithWriteErrorDoesNotProceed() {
        val one = Trace().apply { busyError = true }
        assertThrows(G1ProtocolError::class.java) { G1Flasher(one).flash(fri, false) }
        assertTrue(one.writes.isEmpty())
        val two = Trace().apply { busyError = true }
        assertThrows(G2ProtocolError::class.java) { G2Flasher(two).flash(dfu, false) }
        assertEquals(1, two.erases)
    }

    @Test fun g2DoesNotRepeatEraseOnShortWriteOrLostAck() {
        for (shortWrite in listOf(true, false)) {
            val tx = Trace().apply { shortErase = shortWrite; failEraseStatus = !shortWrite }
            assertThrows(G2ProtocolError::class.java) { G2Flasher(tx).flash(dfu, false) }
            assertEquals(1, tx.erases)
        }
    }
}
