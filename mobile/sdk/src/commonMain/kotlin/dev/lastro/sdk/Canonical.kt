package dev.lastro.sdk

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

/**
 * Canonical JSON used for transaction signatures: keys sorted, no whitespace, standard JSON escaping.
 * The app and the backend share this exact code, so a byte-for-byte match is guaranteed.
 */
object Canonical {
    const val DOMAIN = "lastro-tx-v1"

    fun encode(element: JsonElement): String = buildString { write(element) }

    /** Bytes that are signed: a domain separator plus the canonical body. */
    fun signingBytes(body: JsonElement): ByteArray = "$DOMAIN\n${encode(body)}".encodeToByteArray()

    private fun StringBuilder.write(e: JsonElement) {
        when (e) {
            is JsonObject -> {
                append('{')
                e.keys.sorted().forEachIndexed { i, k ->
                    if (i > 0) append(',')
                    append(JsonPrimitive(k).toString())
                    append(':')
                    write(e.getValue(k))
                }
                append('}')
            }
            is JsonArray -> {
                append('[')
                e.forEachIndexed { i, x ->
                    if (i > 0) append(',')
                    write(x)
                }
                append(']')
            }
            JsonNull -> append("null")
            is JsonPrimitive -> append(e.toString())
        }
    }
}
