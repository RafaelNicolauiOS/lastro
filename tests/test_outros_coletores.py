from __future__ import annotations

import json
from pathlib import Path

import pytest

from lastro.collectors import certs, manual, mobile_manifest


def test_manual_converte_datas_e_localiza_blocos(root: Path) -> None:
    p = root / "lab/banco-falho/manual.yaml"
    d = manual.collect(p.read_text(), "manual.yaml")["dados"]
    assert d["pentest"]["data_execucao"] == "2025-08-15"
    assert d["pentest"]["local"] == {"arquivo": "manual.yaml", "linha": 6}
    assert d["inteligencia_cibernetica"]["contrato"]["fim"] == "2027-12-31"


def test_manual_localiza_cada_incidente(root: Path) -> None:
    p = root / "lab/banco-falho/manual.yaml"
    d = manual.collect(p.read_text(), "manual.yaml")["dados"]
    inc = {i["id"]: i for i in d["incidentes"]}
    linha = inc["INC-2027-002"]["local"]["linha"]
    assert p.read_text().splitlines()[linha - 1].strip() == "- id: INC-2027-002"
    assert d["procedimento_incidente_pix"]["ultimo_teste"] == "2027-01-15"


def test_manual_rejeita_bloco_desconhecido() -> None:
    with pytest.raises(ValueError, match="blocos desconhecidos: pentes"):
        manual.collect("pentes: {}\n", "m.yaml")
    with pytest.raises(ValueError, match="deve ser um objeto"):
        manual.collect("- 1\n", "m.yaml")


def test_certificados_do_banco_falho(root: Path, lab_pronto: Path) -> None:
    d = certs.collect(lab_pronto / "banco-falho/certificados", "lab/banco-falho/certificados")["dados"]
    by = {c["arquivo"]: c for c in d["certificados"]}
    assert by["spi-assinatura.pem"]["revogado"] is True
    assert by["str-mensageria.pem"]["revogado"] is False
    assert all(c["revogacao_verificada"] for c in by.values())
    assert by["legado.pem"]["dono"] is None
    assert by["api-interna.pem"]["nao_depois"] == "2027-03-28T00:00:00Z"
    assert d["crls"][0]["assinatura_valida"] is True
    assert d["crls"][0]["proxima_atualizacao"] == "2027-04-30T00:00:00Z"


def test_lcr_de_outra_ac_nao_vale(tmp_path: Path, lab_pronto: Path) -> None:
    import shutil

    a = tmp_path / "a"
    shutil.copytree(lab_pronto / "banco-falho/certificados", a)
    # AC trocada pela do outro banco: a assinatura da LCR deixa de bater.
    shutil.copy(lab_pronto / "banco-conforme/certificados/ac/ac-lab.pem", a / "ac/ac-lab.pem")
    d = certs.collect(a, "a")["dados"]
    assert d["crls"][0]["assinatura_valida"] is False
    assert not any(c["revogacao_verificada"] for c in d["certificados"])


def test_manifesto_mobile(root: Path, tmp_path: Path) -> None:
    schema = root / "schema/mobile-manifest.schema.json"
    d = mobile_manifest.collect(root / "lab/banco-falho/mobile", "mobile", schema)["dados"]
    assert sorted(a["app"] for a in d["apps"]) == ["banco-lab-android", "banco-lab-ios"]
    assert "$schema" not in d["apps"][0]
    ruim = json.loads((root / "lab/banco-conforme/mobile/banco-lab-ios.json").read_text())
    ruim["assinatura_transacao"]["armazenamento_chave"] = "pendrive"
    f = tmp_path / "m.json"
    f.write_text(json.dumps(ruim))
    with pytest.raises(mobile_manifest.ManifestError, match="inválido"):
        mobile_manifest.collect(f, "m.json", schema)
    vazio = tmp_path / "vazio"
    vazio.mkdir()
    with pytest.raises(mobile_manifest.ManifestError, match="nenhum"):
        mobile_manifest.collect(vazio, "x", schema)
