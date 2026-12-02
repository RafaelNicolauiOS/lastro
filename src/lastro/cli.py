"""CLI do Lastro."""

from __future__ import annotations

import datetime as dt
import os
import tempfile
from pathlib import Path
from typing import Annotated

import typer
import yaml

from lastro import __version__, lab
from lastro.catalog import filter_catalog, load_catalog, validate_catalog
from lastro.collectors import certs, dict_fraude, keycloak, manual, mobile_manifest, terraform
from lastro.engine import STATUS_FALHA, EngineError
from lastro.normalize import InputError, load_input_dir, write_json
from lastro.paths import RootNotFoundError, find_root, relative_to_cwd
from lastro.reports import FORMATOS, write_all
from lastro.runner import ConfigError, ScanResult, load_config, run, scan

app = typer.Typer(
    help="Lastro: prova técnica e recorrente de conformidade cibernética (CMN 4.893 / BCB 85).",
    no_args_is_help=True,
    add_completion=False,
)
catalog_app = typer.Typer(help="Catálogo normativo.", no_args_is_help=True)
collect_app = typer.Typer(help="Coletores de evidência.", no_args_is_help=True)
lab_app = typer.Typer(help="Banco de laboratório fictício.", no_args_is_help=True)
app.add_typer(catalog_app, name="catalog")
app.add_typer(collect_app, name="collect")
app.add_typer(lab_app, name="lab")

Out = Annotated[Path, typer.Option("-o", "--output", help="Arquivo JSON de saída")]
Formatos = Annotated[
    list[str],
    typer.Option("--format", "-f", help="md, html, json, sarif, anual ou all (pode repetir)"),
]
FalharEm = Annotated[str, typer.Option("--falhar-em", help="nunca | nao_conforme: sai com código 1 se houver lacunas")]


def _root() -> Path:
    try:
        return find_root()
    except RootNotFoundError as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(2) from exc


def _formatos(values: list[str]) -> list[str]:
    out: list[str] = []
    for v in values:
        for f in v.split(","):
            f = f.strip()
            if f == "all":
                out.extend(FORMATOS)
            elif f in FORMATOS:
                out.append(f)
            else:
                raise typer.BadParameter(f"formato desconhecido: {f}")
    return list(dict.fromkeys(out))


def _print_summary(res: ScanResult) -> None:
    cores = {"conforme": "green", "nao_conforme": "red", "sem_evidencia": "yellow", "nao_aplicavel": "blue"}
    for r in res.resultados:
        typer.secho(f"  {r['status']:<14} {r['id']:<14} {len(r['violacoes'])} violação(ões)", fg=cores[r["status"]])
    s = res.resumo
    typer.echo(
        f"Resumo: {s['conforme']} conforme · {s['nao_conforme']} não conforme · "
        f"{s['sem_evidencia']} sem evidência · {s['nao_aplicavel']} não aplicável"
    )


def _finish(res: ScanResult, formatos: list[str], out_dir: Path, falhar_em: str) -> None:
    for p in write_all(res, _formatos(formatos), out_dir):
        typer.echo(f"gerado: {p}")
    _print_summary(res)
    if falhar_em == "nao_conforme" and any(r["status"] in STATUS_FALHA for r in res.resultados):
        raise typer.Exit(1)


@app.callback(invoke_without_command=True)
def _main(
    version: Annotated[bool, typer.Option("--version", help="Mostra a versão")] = False,
) -> None:
    if version:
        typer.echo(f"lastro {__version__}")
        raise typer.Exit()


# ----------------------------------------------------------------------- catalog


@catalog_app.command("list")
def catalog_list(
    tema: Annotated[str | None, typer.Option(help="Filtra por tema (ex.: pix-str)")] = None,
    tipo: Annotated[str | None, typer.Option(help="automatico | manual | hibrido | ...")] = None,
    situacao: Annotated[str | None, typer.Option(help="implementado | planejado")] = None,
) -> None:
    """Lista os controles do catálogo."""
    for c in filter_catalog(load_catalog(_root()), tema, tipo, situacao):
        artigo = c["normas"][0]["artigo"]
        typer.echo(f"{c['id']:<15} {c['tipo']:<14} {c['situacao']:<12} {c['severidade']:<8} {artigo:<32} {c['titulo']}")


@catalog_app.command("validate")
def catalog_validate() -> None:
    """Valida o catálogo contra o schema e as regras do projeto."""
    root = _root()
    errors = validate_catalog(root)
    if errors:
        for e in errors:
            typer.secho(str(e), fg="red", err=True)
        typer.secho(f"{len(errors)} erro(s) no catálogo", fg="red", err=True)
        raise typer.Exit(1)
    typer.secho(f"Catálogo válido: {len(load_catalog(root))} controles", fg="green")


# ----------------------------------------------------------------------- collect


@collect_app.command("keycloak")
def collect_keycloak(
    output: Out,
    export: Annotated[Path | None, typer.Option(help="Realm export (JSON), modo offline")] = None,
    url: Annotated[str | None, typer.Option(help="URL do Keycloak, modo online")] = None,
    realm: Annotated[str | None, typer.Option(help="Realm a coletar")] = None,
) -> None:
    """Coleta usuários, papéis, clientes e fluxos do Keycloak.

    No modo online, as credenciais vêm de LASTRO_KEYCLOAK_USER e LASTRO_KEYCLOAK_PASSWORD.
    """
    if export:
        doc = keycloak.collect_export(export.read_text(), relative_to_cwd(export))
    elif url and realm:
        doc = keycloak.collect_online(
            url,
            realm,
            os.environ.get("LASTRO_KEYCLOAK_USER", ""),
            os.environ.get("LASTRO_KEYCLOAK_PASSWORD", ""),
        )
    else:
        raise typer.BadParameter("informe --export ou --url e --realm")
    write_json(doc, output)
    typer.echo(f"{len(doc['dados']['users'])} usuários e {len(doc['dados']['clients'])} clientes -> {output}")


@collect_app.command("terraform")
def collect_terraform(
    path: Annotated[Path, typer.Argument(help="Diretório .tf ou JSON do 'terraform show -json'")],
    output: Out,
) -> None:
    """Lê a infraestrutura declarada em Terraform (sem credenciais nem deploy)."""
    doc = terraform.collect(path, relative_to_cwd(path))
    write_json(doc, output)
    typer.echo(f"{len(doc['dados']['instancias'])} recursos computacionais -> {output}")


@collect_app.command("manual")
def collect_manual(path: Annotated[Path, typer.Argument(help="manual.yaml")], output: Out) -> None:
    """Normaliza as evidências manuais (pentest, inteligência, incidentes...)."""
    doc = manual.collect(path.read_text(), relative_to_cwd(path))
    write_json(doc, output)
    typer.echo(f"blocos: {', '.join(sorted(doc['dados']))} -> {output}")


@collect_app.command("certificados")
def collect_certs(path: Annotated[Path, typer.Argument(help="Diretório de certificados")], output: Out) -> None:
    """Lê certificados em uso, ACs, LCRs e inventário de responsáveis."""
    doc = certs.collect(path, relative_to_cwd(path))
    write_json(doc, output)
    typer.echo(f"{len(doc['dados']['certificados'])} certificados -> {output}")


@collect_app.command("mobile")
def collect_mobile(path: Annotated[Path, typer.Argument(help="Manifesto .json ou diretório")], output: Out) -> None:
    """Lê manifestos de segurança gerados pelo SDK Lastro Mobile."""
    schema = _root() / "schema" / "mobile-manifest.schema.json"
    doc = mobile_manifest.collect(path, relative_to_cwd(path), schema)
    write_json(doc, output)
    typer.echo(f"{len(doc['dados']['apps'])} app(s) -> {output}")


@collect_app.command("dict")
def collect_dict(
    path: Annotated[Path, typer.Argument(help="Diretório com marcacoes.csv, avisos.csv e pedidos_revisao.csv")],
    output: Out,
) -> None:
    """Lê as marcações de fraude no DICT, com CPF/CNPJ e chave Pix pseudonimizados.

    Defina LASTRO_SAL_PSEUDONIMIZACAO para hashes estáveis entre execuções.
    """
    doc = dict_fraude.collect(path, relative_to_cwd(path))
    write_json(doc, output)
    typer.echo(f"{len(doc['dados']['marcacoes'])} marcações ({doc['dados']['pseudonimizacao']}) -> {output}")


# ------------------------------------------------------------------- scan / run


@app.command("scan")
def scan_cmd(
    input_dir: Annotated[Path, typer.Option("--input", "-i", help="Diretório com as coletas .json")],
    output: Annotated[Path, typer.Option("-o", "--output", help="Diretório de saída")] = Path("out"),
    formato: Formatos = ["md"],  # noqa: B006
    data_referencia: Annotated[str | None, typer.Option(help="YYYY-MM-DD (padrão: hoje)")] = None,
    parametros: Annotated[Path | None, typer.Option(help="YAML com parâmetros")] = None,
    nome: Annotated[str, typer.Option(help="Nome da instituição no relatório")] = "instituição",
    falhar_em: FalharEm = "nunca",
) -> None:
    """Avalia coletas já feitas com as políticas Rego."""
    root = _root()
    params = yaml.safe_load(parametros.read_text()) if parametros else {}
    try:
        res = scan(
            root,
            load_input_dir(input_dir),
            nome,
            data_referencia or dt.date.today().isoformat(),
            params,
        )
    except (InputError, EngineError) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(2) from exc
    _finish(res, formato, output, falhar_em)


@app.command("run")
def run_cmd(
    config: Annotated[Path, typer.Option("--config", "-c", help="lastro.yaml")] = Path("lastro.yaml"),
    output: Annotated[Path, typer.Option("-o", "--output", help="Diretório de saída")] = Path("out"),
    formato: Formatos = ["md"],  # noqa: B006
    data_referencia: Annotated[str | None, typer.Option(help="Sobrescreve a data do lastro.yaml")] = None,
    falhar_em: FalharEm = "nunca",
) -> None:
    """Coleta todas as fontes do lastro.yaml e gera os relatórios."""
    root = _root()
    try:
        res = run(root, load_config(config, data_referencia))
    except (ConfigError, InputError, EngineError, ValueError, OSError) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise typer.Exit(2) from exc
    _finish(res, formato, output, falhar_em)


# --------------------------------------------------------------------------- lab


@lab_app.command("up")
def lab_up() -> None:
    """Sobe Keycloak e LocalStack (Docker Compose)."""
    lab.compose(_root(), "up", "-d")


@lab_app.command("down")
def lab_down() -> None:
    """Derruba o laboratório."""
    lab.compose(_root(), "down", "-v")


@lab_app.command("preparar")
def lab_preparar(
    banco: Annotated[str | None, typer.Argument(help="banco-conforme ou banco-falho (padrão: ambos)")] = None,
) -> None:
    """Gera a AC fictícia e os certificados dos bancos de laboratório."""
    root = _root()
    for b in [banco] if banco else lab.BANCOS:
        lab.prepare(root, lab.bank_dir(root, b), force=True)
        typer.echo(f"certificados de {b} gerados")


@lab_app.command("scan")
def lab_scan(
    banco: Annotated[str, typer.Argument(help="banco-conforme ou banco-falho")],
    output: Annotated[Path, typer.Option("-o", "--output")] = Path("out"),
    formato: Formatos = ["md"],  # noqa: B006
) -> None:
    """Prepara e avalia um banco de laboratório."""
    root = _root()
    d = lab.bank_dir(root, banco)
    lab.prepare(root, d)
    _finish(run(root, load_config(d / "lastro.yaml")), formato, output, "nunca")


@lab_app.command("mutate")
def lab_mutate(
    control_id: Annotated[str, typer.Argument(help="ID do controle, ex.: MFA-PIX-01")],
    destino: Annotated[Path | None, typer.Option(help="Diretório do banco mutado")] = None,
    avaliar: Annotated[bool, typer.Option(help="Roda o scan no banco mutado")] = True,
) -> None:
    """Parte do banco conforme e quebra só um controle."""
    root = _root()
    alvo = destino or root / "lab" / ".work" / control_id
    lab.mutate(root, control_id, alvo)
    typer.echo(f"banco mutado em {alvo}")
    if avaliar:
        res = run(root, load_config(alvo / "lastro.yaml"))
        _print_summary(res)
        falhos = sorted(r["id"] for r in res.resultados if r["status"] in STATUS_FALHA)
        ok = falhos == [control_id]
        typer.secho(f"{'OK' if ok else 'FALHOU'}: controles reprovados = {falhos}", fg="green" if ok else "red")
        if not ok:
            raise typer.Exit(1)


@lab_app.command("mutacoes")
def lab_mutacoes() -> None:
    """Roda todas as mutações do catálogo e mostra a matriz de resultado."""
    root = _root()
    falhas = 0
    with tempfile.TemporaryDirectory() as tmp:
        for c in load_catalog(root):
            if not c.get("mutacao"):
                continue
            alvo = lab.mutate(root, c["id"], Path(tmp) / c["id"])
            res = run(root, load_config(alvo / "lastro.yaml"))
            falhos = sorted(r["id"] for r in res.resultados if r["status"] in STATUS_FALHA)
            ok = falhos == [c["id"]]
            falhas += not ok
            rotulo = "OK    " if ok else "FALHOU"
            typer.secho(f"{rotulo} {c['id']:<14} -> reprovados: {falhos}", fg="green" if ok else "red")
    if falhas:
        raise typer.Exit(1)


def main() -> None:  # pragma: no cover
    try:
        app()
    except (lab.LabError, ConfigError) as exc:
        typer.secho(str(exc), fg="red", err=True)
        raise SystemExit(2) from exc
