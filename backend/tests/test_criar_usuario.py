import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from criar_usuario import read_account  # noqa: E402


def answers(*values):
    it = iter(values)
    return lambda _prompt: next(it)


def test_read_account_accepts_valid_input() -> None:
    account = read_account(answers("Gestora Teste", "Gestora@Exemplo.org", "gestor", ""), answers("senha-forte-123", "senha-forte-123"))
    assert account == {"nome": "Gestora Teste", "email": "gestora@exemplo.org", "perfil": "gestor", "escola_id": None, "senha": "senha-forte-123"}


@pytest.mark.parametrize(
    "fields, secrets",
    [
        (("Teste", "gestor@sga.local", "gestor", ""), ("senha-forte-123", "senha-forte-123")),
        (("Teste", "a@exemplo.org", "root", ""), ("senha-forte-123", "senha-forte-123")),
        (("Teste", "a@exemplo.org", "professor", "x"), ("senha-forte-123", "senha-forte-123")),
        (("Teste", "a@exemplo.org", "professor", "2"), ("curta", "curta")),
        (("Teste", "a@exemplo.org", "professor", "2"), ("senha-forte-123", "outra-senha-123")),
    ],
)
def test_read_account_rejects_unsafe_input(fields, secrets) -> None:
    with pytest.raises(SystemExit):
        read_account(answers(*fields), answers(*secrets))
