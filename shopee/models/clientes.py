from models.database import db


class Cliente(db.Model):
    __tablename__ = "clientes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True, nullable=False)
    telefone = db.Column(db.String(12), nullable=True)
    endereço = db.Column(db.String(100), nullable=True)
    cadastrado_em = db.Column(db.DateTime, nullable=False)
