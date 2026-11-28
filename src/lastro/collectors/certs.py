"""Coletor de certificados digitais.

Estrutura esperada do diretório::

    em_uso/*.pem       certificados em produção (avaliados)
    ac/*.pem           certificados das ACs emissoras
    lcr/*.pem          listas de certificados revogados (LCR/CRL)
    inventario.yaml    responsáveis: certificados: [{arquivo, dono, uso}]
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.hazmat.primitives.asymmetric.padding import PKCS1v15

from lastro.normalize import Json, envelope, local


def _iso(d: Any) -> str:
    return str(d.strftime("%Y-%m-%dT%H:%M:%SZ"))


def _crl_signed_by(crl: x509.CertificateRevocationList, ca: x509.Certificate) -> bool:
    key = ca.public_key()
    try:
        if isinstance(key, ec.EllipticCurvePublicKey):
            assert crl.signature_hash_algorithm is not None
            key.verify(crl.signature, crl.tbs_certlist_bytes, ec.ECDSA(crl.signature_hash_algorithm))
        elif isinstance(key, rsa.RSAPublicKey):
            assert crl.signature_hash_algorithm is not None
            key.verify(crl.signature, crl.tbs_certlist_bytes, PKCS1v15(), crl.signature_hash_algorithm)
        else:
            return False
    except InvalidSignature:
        return False
    return True


def _load_pems(directory: Path) -> list[tuple[Path, bytes]]:
    if not directory.is_dir():
        return []
    return [(p, p.read_bytes()) for p in sorted(directory.glob("*.pem"))]


def collect(directory: Path, origem: str) -> Json:
    base = origem.rstrip("/")
    inventario_path = directory / "inventario.yaml"
    inventario: dict[str, Json] = {}
    if inventario_path.is_file():
        data = yaml.safe_load(inventario_path.read_text()) or {}
        inventario = {c["arquivo"]: c for c in data.get("certificados", [])}

    acs: dict[str, x509.Certificate] = {}
    for _, pem in _load_pems(directory / "ac"):
        ca = x509.load_pem_x509_certificate(pem)
        acs[ca.subject.rfc4514_string()] = ca

    crls: dict[str, x509.CertificateRevocationList] = {}
    crl_out = []
    for path, pem in _load_pems(directory / "lcr"):
        crl = x509.load_pem_x509_crl(pem)
        emissor = crl.issuer.rfc4514_string()
        emissora = acs.get(emissor)
        assinatura_ok = bool(emissora and _crl_signed_by(crl, emissora))
        if assinatura_ok:
            crls[emissor] = crl
        next_update = crl.next_update_utc
        crl_out.append(
            {
                "emissor": emissor,
                "assinatura_valida": assinatura_ok,
                "ultima_atualizacao": _iso(crl.last_update_utc),
                "proxima_atualizacao": _iso(next_update) if next_update else "1970-01-01T00:00:00Z",
                "local": local(f"{base}/lcr/{path.name}", None),
            }
        )

    certs = []
    for path, pem in _load_pems(directory / "em_uso"):
        cert = x509.load_pem_x509_certificate(pem)
        emissor = cert.issuer.rfc4514_string()
        crl_emissor = crls.get(emissor)
        inv = inventario.get(path.name, {})
        certs.append(
            {
                "arquivo": path.name,
                "subject": cert.subject.rfc4514_string(),
                "emissor": emissor,
                "serial": format(cert.serial_number, "x"),
                "nao_antes": _iso(cert.not_valid_before_utc),
                "nao_depois": _iso(cert.not_valid_after_utc),
                "revogacao_verificada": crl_emissor is not None,
                "revogado": bool(
                    crl_emissor and crl_emissor.get_revoked_certificate_by_serial_number(cert.serial_number)
                ),
                "dono": inv.get("dono") or None,
                "uso": inv.get("uso"),
                "local": local(f"{base}/em_uso/{path.name}", None),
            }
        )
    return envelope("certificados", "ca-lab", base, {"certificados": certs, "crls": crl_out})
