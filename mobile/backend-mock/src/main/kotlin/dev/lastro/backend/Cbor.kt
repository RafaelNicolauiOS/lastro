package dev.lastro.backend

/** Minimal CBOR decoder (RFC 8949): enough for App Attest attestation objects. */
class Cbor private constructor(private val b: ByteArray) {
    private var pos = 0

    companion object {
        fun decode(bytes: ByteArray): Any? = Cbor(bytes).read().also { }
    }

    private fun u8(): Int = b[pos++].toInt() and 0xff

    private fun length(info: Int): Long = when {
        info < 24 -> info.toLong()
        info == 24 -> u8().toLong()
        info == 25 -> ((u8() shl 8) or u8()).toLong()
        info == 26 -> (0 until 4).fold(0L) { acc, _ -> (acc shl 8) or u8().toLong() }
        info == 27 -> (0 until 8).fold(0L) { acc, _ -> (acc shl 8) or u8().toLong() }
        else -> throw IllegalArgumentException("CBOR: comprimento indefinido não suportado")
    }

    private fun read(): Any? {
        require(pos < b.size) { "CBOR truncado" }
        val head = u8()
        val major = head shr 5
        val info = head and 0x1f
        return when (major) {
            0 -> length(info)
            1 -> -1 - length(info)
            2 -> bytes(length(info).toInt())
            3 -> bytes(length(info).toInt()).decodeToString()
            4 -> List(length(info).toInt()) { read() }
            5 -> buildMap { repeat(length(info).toInt()) { put(read(), read()) } }
            7 -> when (info) { 20 -> false; 21 -> true; 22 -> null; else -> throw IllegalArgumentException("CBOR: simples $info") }
            else -> throw IllegalArgumentException("CBOR: tipo $major não suportado")
        }
    }

    private fun bytes(n: Int): ByteArray {
        require(n >= 0 && pos + n <= b.size) { "CBOR truncado" }
        return b.copyOfRange(pos, pos + n).also { pos += n }
    }
}
