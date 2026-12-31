package io.github.shengmojiaogexing.openflashtrigger

import android.app.Activity
import android.app.Instrumentation
import android.content.ContextWrapper
import android.os.Bundle
import java.io.File
import java.util.UUID

/**
 * Supply an app-private vectors/ directory with archives.tsv and outputs.tsv.
 * Offline by default. No USB commands; only liveDownloads contacts Godox.
 */
class FirmwareArchiveRunner : Instrumentation() {
    private var archivesOnly = false
    private var liveDownloads = false
    private var rarStress = false

    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        archivesOnly = arguments?.getString("archivesOnly") == "true"
        liveDownloads = arguments?.getString("liveDownloads") == "true"
        rarStress = arguments?.getString("rarStress") == "true"
        start()
    }

    private fun exerciseCache(dir: File, item: FirmwarePatcher.DeviceCatalogItem) {
        val other = listOf(item.stockSha256, item.alternateStockSha256).single { it != item.officialSha256 }
        val factory = File(dir, "${item.officialSha256}.raw").readBytes()
        val local = File(dir, "$other.raw").readBytes()
        val temporary = File(dir, "stock-test-${UUID.randomUUID()}")
        check(temporary.mkdir())
        val context = object : ContextWrapper(targetContext) {
            override fun getFilesDir(): File = temporary
        }
        try {
            val patcher = FirmwarePatcher
            val name = item.expectedFilename
            patcher.saveImportedStock(context, item, local, name)
            check(patcher.fetchOrLoadStock(context, item).contentEquals(local))
            check(runCatching { patcher.validatedStock(item, local, name, official = true) }.isFailure)
            check(runCatching { patcher.saveImportedStock(context, item, local.copyOf(13), name) }.isFailure)
            check(patcher.fetchOrLoadStock(context, item).contentEquals(local))
            val switched = if (liveDownloads) patcher.fetchOrLoadStock(context, item, forceOfficial = true)
                           else patcher.saveImportedStock(context, item, factory, name)
            check(switched.contentEquals(factory))
            check(patcher.stockRevisions(context, item) == (item.officialSha256 to listOf(other)))
            check(patcher.restoreStock(context, item, other).contentEquals(local))
            check(patcher.stockRevisions(context, item) == (other to listOf(item.officialSha256)))
            check(patcher.restoreStock(context, item, item.officialSha256).contentEquals(factory))
            val cache = patcher.stockCacheFile(context, item)
            File(cache.parentFile, "revisions/$other/${cache.name}").writeBytes(byteArrayOf(0))
            check(patcher.stockRevisions(context, item).second.isEmpty())
            check(runCatching { patcher.restoreStock(context, item, other) }.isFailure)
            check(cache.readBytes().contentEquals(factory))
        } finally {
            check(temporary.canonicalFile.parentFile == dir.canonicalFile)
            temporary.deleteRecursively()
        }
    }

    override fun onStart() {
        val log = StringBuilder()
        var errors = 0
        var archives = 0
        var rarChecks = 0
        var generated = 0
        try {
            val dir = File(targetContext.filesDir, "vectors")
            val models = MobileKeypatchBridge.loadAllDevices(targetContext).associateBy { it.id }
            fun runRows(index: String, verify: (List<String>, ByteArray) -> Unit) {
                File(dir, index).forEachLine { row ->
                    val fields = row.split('\t')
                    try {
                        val input = File(dir, fields[1])
                        require(input.canonicalFile.parentFile == dir.canonicalFile)
                        val bytes = input.readBytes()
                        check(FirmwareProbe.sha256Hex(bytes) == input.nameWithoutExtension)
                        verify(fields, bytes)
                    } catch (failure: Throwable) {
                        ++errors
                        if (errors <= 40) log.appendLine(fields.first() + " " + fields[1].take(12) + " " + failure.toString().take(200))
                    }
                }
            }
            runRows("archives.tsv") { fields, bytes ->
                val item = models.getValue(fields[0]).toCatalogItem()
                val firmware = FirmwarePatcher.validatedStock(item, bytes, item.expectedFilename, official = true)
                check(FirmwareProbe.sha256Hex(firmware) == fields[2])
                require(FirmwareProbe.inspect(firmware, item.expectedFilename).valid)
                if (rarStress && GodoxRar.matches(bytes)) {
                    // Exercise repeated reads on the optimized runtime under GC pressure.
                    repeat(3) {
                        if (rarChecks % 8 == 0) System.gc()
                        check(GodoxRar.extract(bytes, item).contentEquals(firmware))
                        rarChecks++
                    }
                }
                archives++
            }
            if (rarStress) {
                check(rarChecks > 0) { "No RAR fixtures were exercised" }
                log.appendLine("repeat RAR checks=$rarChecks")
            }
            if (!archivesOnly) {
                val dual = models.values.map { it.toCatalogItem() }.filter { it.alternateStockSha256.isNotEmpty() }
                check(dual.map { it.id }.toSet() == setOf("it32r", "x3pron"))
                dual.forEach { exerciseCache(dir, it) }
                log.appendLine("revision switches=${dual.size} live=$liveDownloads")
            }
            if (!archivesOnly) runRows("outputs.tsv") { fields, input ->
                val id = fields[0]
                val item = models.getValue(id).toCatalogItem()
                val stock = FirmwarePatcher.validatedStock(item, input, item.expectedFilename)
                val result = MobileKeypatchBridge.generateFirmware(
                    targetContext, id, stock, 0x6B21, "", emptyMap(), fields[2] == "1"
                )
                check(result.info.valid)
                check(result.filename == fields[4]) { result.filename + " != " + fields[4] }
                check(FirmwareProbe.sha256Hex(result.bytes) == fields[3]) { "output digest mismatch" }
                generated++
                if (generated % 20 == 0) sendStatus(1, Bundle().apply { putString("progress", generated.toString()) })
            }
            check(archives > 0 && (archivesOnly || generated > 0))
        } catch (failure: Throwable) {
            errors++
            log.appendLine(failure.stackTraceToString().take(1000))
        }
        log.appendLine("archives=$archives generated=$generated errors=$errors")
        finish(if (errors == 0) Activity.RESULT_OK else Activity.RESULT_CANCELED,
            Bundle().apply { putString("stream", "\n$log") })
    }
}
