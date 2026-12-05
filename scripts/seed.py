import asyncio
from decimal import Decimal

from pwdlib import PasswordHash
from sqlalchemy import select

from app.db.models import Produto, Usuario
from app.db.session import SessionFactory

password_hash = PasswordHash.recommended()

USUARIOS = (
    {"nome": "Administrador", "email": "admin@erp.com", "senha": "admin123"},
    {"nome": "Usuário Teste", "email": "teste@erp.com", "senha": "teste123"},
)

PRODUTOS = (
    {"nome": "Caneta Esferográfica", "preco": Decimal("2.50"), "quantidade_em_estoque": 100},
    {"nome": "Caderno 200 folhas", "preco": Decimal("19.90"), "quantidade_em_estoque": 8},
    {"nome": "Mouse USB", "preco": Decimal("49.90"), "quantidade_em_estoque": 0},
    {"nome": "Teclado ABNT2", "preco": Decimal("89.90"), "quantidade_em_estoque": 25},
    {"nome": "Monitor 24 polegadas", "preco": Decimal("699.00"), "quantidade_em_estoque": 3},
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

        for dados in PRODUTOS:
            existe = await session.scalar(select(Produto).where(Produto.nome == dados["nome"]))
            if existe is not None:
                print(f"Produto {dados['nome']} já existe")
                continue

            session.add(Produto(**dados))
            print(f"Produto {dados['nome']} criado")

        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())
