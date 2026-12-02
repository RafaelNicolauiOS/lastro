package lastro.lib_test

import rego.v1

import data.lastro.lib

meta(ref) := {"data_referencia": ref, "parametros": {}, "vigencias": {"x_01": "2027-02-01"}}

test_controle_ainda_nao_vigente if {
	lib.nao_vigente("x_01") with input as {"meta": meta("2027-01-31")}
}

test_controle_vigente_no_primeiro_dia if {
	not lib.nao_vigente("x_01") with input as {"meta": meta("2027-02-01")}
}

test_controle_sem_vigencia_sempre_vigente if {
	not lib.nao_vigente("y_01") with input as {"meta": meta("2020-01-01")}
}

test_evento_antes_da_vigencia_nao_conta if {
	not lib.desde_vigencia("x_01", "2027-01-20") with input as {"meta": meta("2027-03-31")}
	lib.desde_vigencia("x_01", "2027-02-01") with input as {"meta": meta("2027-03-31")}
	lib.desde_vigencia("y_01", "1999-01-01") with input as {"meta": meta("2027-03-31")}
}

test_motivo_de_nao_vigencia if {
	lib.motivo_nao_vigente("x_01") == "ainda não exigível: vigência a partir de 2027-02-01" with input as {"meta": meta("2026-12-01")}
}
