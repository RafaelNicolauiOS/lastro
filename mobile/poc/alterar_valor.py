"""Addon do mitmproxy: multiplica por 100 o valor de toda transferência Pix em trânsito.

Simula um atacante que conseguiu interceptar o TLS (por exemplo, uma AC instalada no aparelho).
O backend precisa rejeitar porque a assinatura feita no aparelho deixa de conferir.
"""

import json

from mitmproxy import ctx, http


def request(flow: http.HTTPFlow) -> None:
    if flow.request.method == "POST" and flow.request.path.startswith("/v1/pix/transferencias"):
        corpo = json.loads(flow.request.get_text())
        original = corpo["valor_centavos"]
        corpo["valor_centavos"] = original * 100
        flow.request.set_text(json.dumps(corpo, separators=(",", ":"), ensure_ascii=False))
        ctx.log.warn(f"[ATAQUE] valor_centavos alterado em trânsito: {original} -> {corpo['valor_centavos']}")
