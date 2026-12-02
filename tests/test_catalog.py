from __future__ import annotations

from pathlib import Path

import yaml

from lastro.catalog import FONTE_PARA_TIPO, filter_catalog, load_catalog, package_name, validate_catalog

MVP = {"MFA-PIX-01", "ISOL-PIX-01", "ACESSO-EXT-01", "REDE-01", "LOG-01", "CERT-01", "PENTEST-01", "INTEL-01"}


def test_catalogo_oficial_valida(root: Path) -> None:
    assert [str(e) for e in validate_catalog(root)] == []


def test_mvp_implementado_com_politica_teste_e_mutacao(root: Path) -> None:
    by_id = {c["id"]: c for c in load_catalog(root)}
    assert set(by_id) >= MVP
    for cid in MVP:
        c = by_id[cid]
        assert c["situacao"] == "implementado"
        pol = root / c["politica"]
        assert pol.is_file() and pol.with_name(pol.stem + "_test.rego").is_file()
        assert (root / c["mutacao"]).is_file()


def test_todo_controle_cita_as_duas_normas_menos_art_24(root: Path) -> None:
    for c in load_catalog(root):
        normas = {n["norma"] for n in c["normas"]}
        if normas == {"BCB 587/2026"}:  # regras do Pix: regulamento anexo à Res. BCB 1/2020
            assert c.get("vigente_desde") == "2027-02-01", c["id"]
        else:
            esperado = {"CMN 5.274/2025"} if c["id"] == "REG-FUTURA-01" else {"CMN 5.274/2025", "BCB 538/2025"}
            assert normas == esperado, c["id"]
        assert all(n.get("verificado_em") for n in c["normas"]), c["id"]
        assert all(n["artigo"] != "VERIFICAR" for n in c["normas"]), c["id"]


def test_fontes_implementadas_tem_coletor(root: Path) -> None:
    for c in filter_catalog(load_catalog(root), situacao="implementado"):
        assert all(f in FONTE_PARA_TIPO for f in c["fontes"]), c["id"]


def test_filtros(root: Path) -> None:
    cat = load_catalog(root)
    assert {c["id"] for c in filter_catalog(cat, tema="pix-str", situacao="implementado")} == {
        "MFA-PIX-01",
        "ISOL-PIX-01",
        "INTEG-MOB-01",
        "INCID-PIX-01",
        "FRAUDE-DICT-01",
    }
    assert all(c["tipo"] == "manual" for c in filter_catalog(cat, tipo="manual"))


def test_package_name() -> None:
    assert package_name("ACESSO-EXT-01") == "acesso_ext_01"


def _copia(tmp_path: Path, root: Path) -> Path:
    import shutil

    for d in ("schema", "controls", "policies", "lab"):
        shutil.copytree(
            root / d, tmp_path / d, ignore=shutil.ignore_patterns(".work", "em_uso", "ac", "lcr", ".privado")
        )
    return tmp_path


def test_detecta_erros(tmp_path: Path, root: Path) -> None:
    r = _copia(tmp_path, root)
    f = r / "controls" / "rede" / "REDE-01.yaml"
    data = yaml.safe_load(f.read_text())
    data["severidade"] = "gravissima"
    data.pop("mutacao")
    f.write_text(yaml.safe_dump(data, allow_unicode=True))
    (r / "controls" / "rede" / "REDE-99.yaml").write_text(
        yaml.safe_dump({**data, "id": "LOG-01", "severidade": "alta", "mutacao": "lab/mutations/nao_existe.sh"})
    )
    (r / "controls" / "acesso" / "QUEBRADO-01.yaml").write_text("id: [")
    msgs = "\n".join(str(e) for e in validate_catalog(r))
    assert "gravissima" in msgs
    assert "'mutacao' is a required property" in msgs
    assert "duplicado" in msgs
    assert "nome do arquivo deve ser LOG-01.yaml" in msgs
    assert "tema rede difere da pasta" not in msgs
    assert "nao_existe.sh não existe" in msgs
    assert "YAML inválido" in msgs


def test_detecta_politica_sem_pacote_ou_teste(tmp_path: Path, root: Path) -> None:
    r = _copia(tmp_path, root)
    (r / "policies" / "rede_test.rego").unlink()
    (r / "policies" / "mfa_pix.rego").write_text("package outra.coisa\n")
    msgs = "\n".join(str(e) for e in validate_catalog(r))
    assert "rede_test.rego não existe" in msgs
    assert "deve declarar 'package lastro.controles.mfa_pix_01'" in msgs


def test_controle_com_vigencia_futura_precisa_tratar_na_politica(tmp_path: Path, root: Path) -> None:
    r = _copia(tmp_path, root)
    f = r / "controls" / "rede" / "REDE-01.yaml"
    data = yaml.safe_load(f.read_text())
    data["vigente_desde"] = "2027-02-01"
    f.write_text(yaml.safe_dump(data, allow_unicode=True))
    msgs = "\n".join(str(e) for e in validate_catalog(r))
    assert "vigente_desde exige lib.nao_vigente" in msgs
