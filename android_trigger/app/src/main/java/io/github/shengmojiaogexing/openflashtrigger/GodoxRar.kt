package io.github.shengmojiaogexing.openflashtrigger

import me.zhanghai.android.libarchive.Archive
import me.zhanghai.android.libarchive.ArchiveEntry
import java.nio.ByteBuffer

/** Read known Godox RARs in memory. No archive entry is ever a filesystem path. */
internal object GodoxRar {
    // The native reader keeps a pointer into this direct buffer until readFree.
    // On API 26+ pin one input per synchronous worker, including during cleanup.
    private val reading = ThreadLocal<ByteBuffer>()

    private fun close(archive: Long) {
        try {
            Archive.readFree(archive)
        } finally {
            reading.remove()
        }
    }

    private val signature = byteArrayOf(0x52, 0x61, 0x72, 0x21, 0x1A, 0x07)

    fun matches(bytes: ByteArray) =
        bytes.size >= 8 && signature.indices.all { bytes[it] == signature[it] }

    fun extract(raw: ByteArray, item: FirmwarePatcher.DeviceCatalogItem): ByteArray {
        require(raw.size <= 64 * 1024 * 1024 && matches(raw))
        require(item.stockSha256.isNotBlank() && FirmwareProbe.sha256Hex(raw) in item.rarSha256) {
            "该 RAR 不在此机型已核对的官网包中，请解压后导入原厂固件"
        }
        val source = ByteBuffer.allocateDirect(raw.size).apply { put(raw); flip() }
        val archive = Archive.readNew()
        try {
            Archive.setCharset(archive, "UTF-8".toByteArray(Charsets.UTF_8))
            Archive.readSupportFormatRar(archive)
            Archive.readSupportFormatRar5(archive)
            reading.set(source)
            Archive.readOpenMemory(archive, source)
            var remaining = 64L * 1024 * 1024
            repeat(1024) {
                val entry = Archive.readNextHeader(archive)
                if (entry == 0L) throw IllegalArgumentException("此 RAR 中没有匹配主板的固件")
                require(!ArchiveEntry.isEncrypted(entry)) { "不支持加密 RAR" }
                val size = ArchiveEntry.size(entry)
                require(size in 0..remaining) { "RAR 解包大小异常" }
                remaining -= size
                if (ArchiveEntry.filetype(entry) != ArchiveEntry.AE_IFREG || size !in 1..(16L * 1024 * 1024)) {
                    Archive.readDataSkip(archive)
                } else {
                    // Member names vary across the two Godox domains. Only a full
                    // digest match selects the firmware, including multi-image RARs.
                    val buffer = ByteBuffer.allocateDirect(size.toInt())
                    while (buffer.hasRemaining()) {
                        val before = buffer.position()
                        Archive.readData(archive, buffer)
                        require(buffer.position() > before) { "RAR 成员数据不完整" }
                    }
                    buffer.flip()
                    val data = ByteArray(size.toInt())
                    buffer.get(data)
                    if (item.acceptsStock(FirmwareProbe.sha256Hex(data))) return data
                }
            }
            throw IllegalArgumentException("RAR 内文件过多")
        } finally {
            close(archive)
        }
    }
}
