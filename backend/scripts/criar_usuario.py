"""Cria ou atualiza uma conta individual do SGA, sem exibir a senha.

Na produção: docker exec -it <container-da-api> python scripts/criar_usuario.py
"""
from __future__ import annotations

import asyncio
import getpass
import os
import sys

from app.api.deps import PERFIS_FREQUENCIA


def read_account(ask=input, secret=getpass.getpass) -> dict:
    nome = ask("Nome: ").strip()
    email = ask("E-mail: ").strip().lower()
    perfil = ask(f"Perfil ({', '.join(sorted(PERFIS_FREQUENCIA))}): ").strip().lower()
    escola = ask("ID da escola (vazio para conta da rede inteira): ").strip()
    if not nome or "@" not in email or perfil not in PERFIS_FREQUENCIA or (escola and not escola.isdigit()):
        raise SystemExit("Dados inválidos. Nada foi gravado.")
    if email.endswith("@sga.local"):
        raise SystemExit("Use um e-mail real: @sga.local é das contas de demonstração.")
    senha = secret("Senha (mínimo 12 caracteres): ")
    if len(senha) < 12 or senha != secret("Repita a senha: "):
        raise SystemExit("Senha curta ou diferente na repetição. Nada foi gravado.")
    return {"nome": nome, "email": email, "perfil": perfil, "escola_id": int(escola) if escola else None, "senha": senha}


async def save(account: dict) -> str:
    from sqlalchemy import text

    from app.core.config import get_settings
    from app.core.security import hash_password
    from app.db.session import engine

    params = {**account, "senha_hash": hash_password(account.pop("senha")), "rede_id": get_settings().default_rede_id}
    params.pop("senha", None)
    async with engine.begin() as conn:
        updated = await conn.execute(
            text("UPDATE sga.usuario SET nome = :nome, senha_hash = :senha_hash, perfil = :perfil, escola_id = :escola_id WHERE email = :email"),
            params,
        )
        if not updated.rowcount:
            await conn.execute(
                text("INSERT INTO sga.usuario (rede_id, escola_id, nome, email, senha_hash, perfil) VALUES (:rede_id, :escola_id, :nome, :email, :senha_hash, :perfil)"),
                params,
            )
    await engine.dispose()
    return "atualizada" if updated.rowcount else "criada"


def main() -> None:
    if "DATABASE_URL" not in os.environ:
        # No container a URL só existe no processo da API; monta igual ao entrypoint.
        sys.path.insert(0, os.path.dirname(__file__))
        from entrypoint import ensure_database_url

        ensure_database_url()
    account = read_account()
    print(f"Conta {asyncio.run(save(account))}: {account['email']} ({account['perfil']}).")


if __name__ == "__main__":
    main()
