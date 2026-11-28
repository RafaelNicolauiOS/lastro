package dev.lastro.sdk

import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertContentEquals
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertTrue

class CanonicalTest {
    private fun parse(s: String) = Json.parseToJsonElement(s)

    @Test
    fun ordemDasChavesEEspacosNaoMudamACanonicalizacao() {
        val a = parse("""{"valor_centavos": 1000, "chave_destino":"pix@banco-lab.example", "x": {"b":1,"a":[true,null,"ç"]}}""")
        val b = parse("""{"x":{"a":[true,null,"ç"],"b":1},"chave_destino":"pix@banco-lab.example","valor_centavos":1000}""")
        assertEquals(Canonical.encode(a), Canonical.encode(b))
        assertEquals("""{"chave_destino":"pix@banco-lab.example","valor_centavos":1000,"x":{"a":[true,null,"ç"],"b":1}}""", Canonical.encode(a))
        assertContentEquals(Canonical.signingBytes(a), Canonical.signingBytes(b))
    }

    @Test
    fun qualquerAlteracaoDeValorMudaOsBytesAssinados() {
        val a = parse("""{"valor_centavos":1000}""")
        val b = parse("""{"valor_centavos":100000}""")
        assertNotEquals(Canonical.encode(a), Canonical.encode(b))
    }

    @Test
    fun escapaAspasEControle() {
        assertEquals("""{"d":"a\"b\nc"}""", Canonical.encode(parse("""{"d":"a\"b\nc"}""")))
    }

    @Test
    fun bytesAssinadosTemSeparadorDeDominio() {
        assertTrue(Canonical.signingBytes(parse("{}")).decodeToString().startsWith("lastro-tx-v1\n"))
    }

    @Test
    fun traceIdNoFormatoW3c() {
        val t = TraceId.new()
        assertTrue(TraceId.isValid(t), t)
        assertNotEquals(t, TraceId.new())
        assertFalse(TraceId.isValid("0".repeat(32)))
        assertFalse(TraceId.isValid("ABC"))
        assertFalse(TraceId.isValid(null))
    }

    @Test
    fun pinDeSpkiNoFormatoSha256Base64() {
        val pin = SpkiPin.of(byteArrayOf(1, 2, 3))
        assertTrue(pin.startsWith("sha256/") && pin.length == 7 + 44, pin)
        assertTrue(SpkiPin.matches(byteArrayOf(1, 2, 3), listOf("sha256/x", pin)))
    }
}
