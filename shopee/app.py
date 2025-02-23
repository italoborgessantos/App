import os
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask import url_for
from pymysql import DatabaseError
from models.clientes import Cliente
from models.database import db

app = Flask(__name__)
app.config['SECRET_KEY'] = 'italotestes'


def create_app():

    load_dotenv()

    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    try:
        with app.app_context():
            db.create_all()
    except DatabaseError as err:
        if 'already exists' in err._sql_message():
            print("Databases already exist.")
        else:
            print(err)


@app.route('/')
def index():
    return 'Olá, mundo!'


@app.route('/cliente/<int:cliente_id>}', methods=['POST'])
def create(cliente_id):
    return render_template('arquivo.html')


@app.route('/cliente/int: <cliente_id>', methods=['PUT'])
def edit(cliente_id):
    return 'editei'


@app.route('/cliente/int: <cliente_id>', methods=['GET'])
def get_client(cliente_id):
    return 'busquei'


@app.route('/cliente/int: <cliente_id>', methods=['DELETE'])
def del_client(cliente_id):
    return 'deletei'


if __name__ == '__main__':
    app.run()

create_app()
