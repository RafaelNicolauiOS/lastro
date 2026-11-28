#!/usr/bin/env python3
"""AC fictícia do laboratório (Banco Lab). Gera AC, certificados em uso e LCR.

Tudo é fictício e as chaves privadas ficam em ``certificados/.privado/`` (no .gitignore).
As datas são relativas à ``data_referencia`` do ``lastro.yaml`` do banco, para que o
resultado do laboratório seja determinístico em qualquer dia.

Uso:
    python lab/ca/gerar_ca.py gerar   --banco lab/banco-conforme
    python lab/ca/gerar_ca.py revogar --banco lab/banco-conforme --arquivo spi-assinatura.pem
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
from pathlib import Path

import yaml
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID


def _ref(banco: Path) -> dt.datetime:
    cfg = yaml.safe_load((banco / "lastro.yaml").read_text())
    d = dt.date.fromisoformat(str(cfg["data_referencia"]))
    return dt.datetime(d.year, d.month, d.day, tzinfo=dt.UTC)


def _name(cn: str) -> x509.Name:
    return x509.Name(
        [
            x509.NameAttribute(NameOID.COUNTRY_NAME, "BR"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Banco Lab (FICTICIO)"),
            x509.NameAttribute(NameOID.COMMON_NAME, cn),
        ]
    )


def _serial(*parts: str) -> int:
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:16], 16)


def _write_crl(banco: Path, ref: dt.datetime) -> None:
    certdir = banco / "certificados"
    spec = yaml.safe_load((certdir / "especificacao.yaml").read_text())
    priv = certdir / ".privado"
    key = serialization.load_pem_private_key((priv / "ac-lab.key").read_bytes(), password=None)
    assert isinstance(key, ec.EllipticCurvePrivateKey)
    ca = x509.load_pem_x509_certificate((certdir / "ac" / "ac-lab.pem").read_bytes())
    revogados = json.loads((priv / "revogados.json").read_text())
    lcr = spec.get("lcr", {})
    builder = (
        x509.CertificateRevocationListBuilder()
        .issuer_name(ca.subject)
        .last_update(ref + dt.timedelta(days=int(lcr.get("emitida_dias", -1))))
        .next_update(ref + dt.timedelta(days=int(lcr.get("proxima_dias", 30))))
    )
    for serial in sorted(revogados):
        builder = builder.add_revoked_certificate(
            x509.RevokedCertificateBuilder()
            .serial_number(int(serial, 16))
            .revocation_date(ref - dt.timedelta(days=2))
            .build()
        )
    crl = builder.sign(key, hashes.SHA256())
    (certdir / "lcr").mkdir(exist_ok=True)
    (certdir / "lcr" / "ac-lab.pem").write_bytes(crl.public_bytes(serialization.Encoding.PEM))


def gerar(banco: Path) -> None:
    ref = _ref(banco)
    certdir = banco / "certificados"
    spec = yaml.safe_load((certdir / "especificacao.yaml").read_text())
    for sub in ("ac", "em_uso", "lcr", ".privado"):
        shutil.rmtree(certdir / sub, ignore_errors=True)
        (certdir / sub).mkdir(parents=True)

    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = _name(spec["ac"]["cn"])
    ca = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(_serial("ac", spec["ac"]["cn"]))
        .not_valid_before(ref - dt.timedelta(days=365))
        .not_valid_after(ref + dt.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
        .sign(ca_key, hashes.SHA256())
    )
    (certdir / "ac" / "ac-lab.pem").write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    (certdir / ".privado" / "ac-lab.key").write_bytes(
        ca_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )

    revogados = []
    for c in spec["certificados"]:
        key = ec.generate_private_key(ec.SECP256R1())
        serial = _serial(c["arquivo"], c["cn"])
        inicio = ref + dt.timedelta(days=int(c.get("inicio_dias", -30)))
        cert = (
            x509.CertificateBuilder()
            .subject_name(_name(c["cn"]))
            .issuer_name(ca_name)
            .public_key(key.public_key())
            .serial_number(serial)
            .not_valid_before(inicio)
            .not_valid_after(inicio + dt.timedelta(days=int(c.get("validade_dias", 365))))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(c["cn"])]), critical=False)
            .sign(ca_key, hashes.SHA256())
        )
        (certdir / "em_uso" / c["arquivo"]).write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        if c.get("revogado"):
            revogados.append(format(serial, "x"))
    (certdir / ".privado" / "revogados.json").write_text(json.dumps(revogados))
    _write_crl(banco, ref)
    print(f"AC do laboratório gerada em {certdir} ({len(spec['certificados'])} certificados)")


def revogar(banco: Path, arquivo: str) -> None:
    certdir = banco / "certificados"
    cert = x509.load_pem_x509_certificate((certdir / "em_uso" / arquivo).read_bytes())
    priv = certdir / ".privado"
    revogados = set(json.loads((priv / "revogados.json").read_text()))
    revogados.add(format(cert.serial_number, "x"))
    (priv / "revogados.json").write_text(json.dumps(sorted(revogados)))
    _write_crl(banco, _ref(banco))
    print(f"{arquivo} revogado (serial {cert.serial_number:x})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gerar")
    g.add_argument("--banco", type=Path, required=True)
    r = sub.add_parser("revogar")
    r.add_argument("--banco", type=Path, required=True)
    r.add_argument("--arquivo", required=True)
    args = ap.parse_args()
    if args.cmd == "gerar":
        gerar(args.banco)
    else:
        revogar(args.banco, args.arquivo)


if __name__ == "__main__":
    main()
