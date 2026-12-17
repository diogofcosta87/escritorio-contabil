from app.agents.financeiro import degrau_para, rascunho_cobranca


def test_degrau():
    assert degrau_para(-12) == "Atrasado D+10"
    assert degrau_para(-6) == "Atrasado D+5"
    assert degrau_para(-3) == "Atrasado D+1"
    assert degrau_para(0) == "Vence hoje"
    assert degrau_para(2) == "Revisa D-3"
    assert degrau_para(30) == "Revisa D-30"


def test_rascunho_exige_aprovacao_e_nao_envia():
    r = rascunho_cobranca(cliente="ACME", valor=1500.0, vencimento="10/01/2027", dias=-3)
    assert r["status"] == "PENDENTE_APROVACAO"
    assert r["enviado"] is False
    assert r["degrau"] == "Atrasado D+1"
    assert "1.500,00" in r["texto"]
    assert "ACME" in r["texto"]
