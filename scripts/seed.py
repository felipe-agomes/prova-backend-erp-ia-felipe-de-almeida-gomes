import asyncio

from pwdlib import PasswordHash
from sqlalchemy import select

from app.db.models import Usuario
from app.db.session import SessionFactory

password_hash = PasswordHash.recommended()

USUARIOS = (
    {"nome": "Administrador", "email": "admin@erp.com", "senha": "admin123"},
    {"nome": "Usuário Teste", "email": "teste@erp.com", "senha": "teste123"},
)


async def main() -> None:
    async with SessionFactory() as session:
        for dados in USUARIOS:
            existe = await session.scalar(select(Usuario).where(Usuario.email == dados["email"]))
            if existe is not None:
                print(f"Usuário {dados['email']} já existe")
                continue

            session.add(
                Usuario(
                    nome=dados["nome"],
                    email=dados["email"],
                    senha_hash=password_hash.hash(dados["senha"]),
                )
            )
            print(f"Usuário {dados['email']} criado")

        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())
