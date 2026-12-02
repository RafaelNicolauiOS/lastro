from __future__ import annotations

import json
from pathlib import Path

import pytest

from lastro.collectors import dict_fraude


def _export(d: Path) -> Path:
    d.mkdir()
    (d / "marcacoes.csv").write_text(
        "id,data_marcacao,documento,chave_pix\n"
        "M-1,2027-03-01,CPF-FICTICIO-0001,cliente1@banco-lab.example\n"
        "M-2,2027-03-03,CNPJ-FICTICIO-0002,\n"
    )
    (d / "avisos.csv").write_text(
        "marcacao_id,enviado_em,canal,informa_data,informa_revisao,canal_revisao\n"
        "M-1,2027-03-02,app,sim,sim,app > Ajuda\n"
    )
    (d / "pedidos_revisao.csv").write_text(
        "marcacao_id,recebido_em,respondido_em,decisao\nM-1,2027-03-05,2027-03-08,mantida\nM-1,2027-03-20,,\n"
    )
    return d


def test_junta_marcacoes_avisos_e_pedidos(tmp_path: Path) -> None:
    dados = dict_fraude.collect(_export(tmp_path / "dict"), "lab/dict")["dados"]
    m1, m2 = dados["marcacoes"]
    assert m1["aviso"] == {
        "enviado_em": "2027-03-02",
        "canal": "app",
        "informa_data": True,
        "informa_revisao": True,
        "canal_revisao": "app > Ajuda",
    }
    assert m1["pedidos_revisao"][1] == {"recebido_em": "2027-03-20", "respondido_em": None, "decisao": None}
    assert m2["aviso"] is None and m2["chave_hash"] is None
    assert m1["local"] == {"arquivo": "lab/dict/marcacoes.csv", "linha": 2}
    assert m2["local"]["linha"] == 3


def test_nenhum_dado_pessoal_sai_em_claro(tmp_path: Path) -> None:
    doc = json.dumps(dict_fraude.collect(_export(tmp_path / "dict"), "x"))
    for segredo in ("CPF-FICTICIO-0001", "CNPJ-FICTICIO-0002", "cliente1@banco-lab.example"):
        assert segredo not in doc


def test_sal_estavel_por_variavel_e_aleatorio_sem_ela(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    d = _export(tmp_path / "dict")
    monkeypatch.setenv(dict_fraude.SAL_ENV, "sal-de-teste")
    a = dict_fraude.collect(d, "x")["dados"]
    b = dict_fraude.collect(d, "x")["dados"]
    assert a["marcacoes"][0]["documento_hash"] == b["marcacoes"][0]["documento_hash"]
    assert a["pseudonimizacao"] == "hmac-sha256 com sal estável"
    monkeypatch.delenv(dict_fraude.SAL_ENV)
    c = dict_fraude.collect(d, "x")["dados"]
    assert c["marcacoes"][0]["documento_hash"] != a["marcacoes"][0]["documento_hash"]
    assert "aleatório" in c["pseudonimizacao"]


def test_erros_de_export(tmp_path: Path) -> None:
    with pytest.raises(dict_fraude.DictExportError, match="não encontrado"):
        dict_fraude.collect(tmp_path, "x")
    (tmp_path / "marcacoes.csv").write_text("id,documento\nM-1,x\n")
    with pytest.raises(dict_fraude.DictExportError, match="data_marcacao"):
        dict_fraude.collect(tmp_path, "x")
