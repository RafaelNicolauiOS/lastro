package dev.lastro.sdk

import kotlin.io.encoding.Base64

object Base64Url {
    fun std(bytes: ByteArray): String = Base64.encode(bytes)

    fun decodeStd(text: String): ByteArray = Base64.decode(text)
}

fun ByteArray.toHex(): String = joinToString("") { (it.toInt() and 0xff).toString(16).padStart(2, '0') }
