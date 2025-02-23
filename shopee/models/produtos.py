from models.database import db


class Produto(db.Model):
    __tablename__ = "produtos"

    id = db.Column(
        db.Integer, primary_key=True, unique=True, autoincrement=True)

    estoque = db.Column(db.Integer, nullable=False)

    nome = db.Column(db.String(200), nullable=False)

    preco = db.Column(db.Float, nullable=False)

    descricao = db.Column(db.String(200), nullable=False)

    categoria = db.Column(db.String(45), nullable=False)
