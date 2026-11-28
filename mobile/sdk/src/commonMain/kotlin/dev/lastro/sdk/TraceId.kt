package dev.lastro.sdk

import kotlin.uuid.Uuid

/** End-to-end trace id (32 lowercase hex chars, W3C trace-id format) created at the user's tap. */
object TraceId {
    private val FORMAT = Regex("^[0-9a-f]{32}$")

    fun new(): String = Uuid.random().toHexString()

    fun isValid(value: String?): Boolean = value != null && FORMAT.matches(value) && value != "0".repeat(32)
}
