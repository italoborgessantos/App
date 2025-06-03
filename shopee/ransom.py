import pymysql
from Crypto.Cipher import AES
import base64

# --- dados de conexao com rds ---
connection = pymysql.connect(
    host='webshopdb.cg1i0mwk2ggb.us-east-1.rds.amazonaws.com',
    user='admin',
    password='emp280556.',
    database='db_shop',
    charset='utf8mb4',
    cursorclass=pymysql.cursors.DictCursor
)

# --- Chave criptografica-----
key = b'este_e_um_exemplo_de_chave_32_bytes!!'
cipher = AES.new(key, AES.MODE_ECB)


def pad(s):
    return s + (16 - len(s) % 16) * chr(16 - len(s) % 16)


def encrypt(text):
    padded = pad(text)
    encrypted = cipher.encrypt(padded.encode('utf-8'))
    return base64.b64encode(encrypted).decode('utf-8')


try:
    with connection:
        with connection.cursor() as cursor:
            print("Iniciando ataque simulado...")

            cursor.execute(
                "SELECT id, description, order_quantity, order_date FROM order_products")
            rows = cursor.fetchall()

            for i, row in enumerate(rows):

                desc = row['description'] or ""
                qty = str(row['order_quantity']
                          ) if row['order_quantity'] is not None else "0"
                date = str(row['order_date']
                           ) if row['order_date'] is not None else ""

                encrypted_desc = encrypt(desc)
                encrypted_qty = encrypt(qty)
                encrypted_date = encrypt(date)

                cursor.execute(
                    """
                    UPDATE order_products
                    SET description = %s,
                        order_quantity = %s,
                        order_date = %s
                    WHERE id = %s
                    """,
                    (encrypted_desc, encrypted_qty, encrypted_date, row['id'])
                )

                if i % 100 == 0:
                    print(f"  -> Processados {i} registros...")

        connection.commit()
        print("Todas as colunas foram criptografadas com sucesso.")
except Exception as e:
    print("Erro durante o ataque simulado:", e)
