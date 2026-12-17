from app.services.dates import vencimento_do_mes


def test_vencimento_dia_normal():
    assert vencimento_do_mes(2026, 1, 10).day == 10


def test_vencimento_ajusta_fim_de_mes():
    assert vencimento_do_mes(2026, 2, 30).day == 28  # fev/2026
    assert vencimento_do_mes(2026, 4, 31).day == 30  # abril


def test_vencimento_bissexto():
    assert vencimento_do_mes(2024, 2, 29).day == 29
    assert vencimento_do_mes(2024, 2, 31).day == 29
