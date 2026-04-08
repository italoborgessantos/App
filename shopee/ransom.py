import pymysql
# from Crypto.Cipher import AES
# import base64
from datetime import datetime
import time

# --- Dados de conexão com o RDS ---
connection = pymysql.connect(
    host='webshopdb.cg1i0mwk2ggb.us-east-1.rds.amazonaws.com',
    user='admin',
    password='emp280556.',
    database='db_shop',
    charset='utf8mb4',
    cursorclass=pymysql.cursors.DictCursor
)


LOG_FILE = "/home/ubuntu/shopee/rto_log.txt"
with open(LOG_FILE, "a") as f:
    f.write(f"[{datetime.now()}] [RANSOMWARE] Ataque simulado iniciado\n")


BATCH_SIZE = 1000
SLEEP_SECONDS = 3
try:
    with connection:
        with connection.cursor() as cursor:
            print("Iniciando ataque simulado (com batches e intervalo)...")
            total_atualizados = 0

            while True:

                cursor.execute(
                    f"SELECT id FROM order_products WHERE is_encrypted = FALSE LIMIT {BATCH_SIZE}"
                )
                rows = cursor.fetchall()
                if not rows:
                    break

                ids = [row["id"] for row in rows]
                format_strings = ",".join(["%s"] * len(ids))

                cursor.execute(
                    f"UPDATE order_products SET is_encrypted = TRUE WHERE id IN ({format_strings})",
                    ids
                )
                connection.commit()
                time.sleep(SLEEP_SECONDS)

              #  total_atualizados += cursor.rowcount
               # print(
                #    f"  -> Atualizados {total_atualizados} registros até agora...")

            """
            print("Iniciando ataque simulado COM criptografia...")

            cursor.execute("SELECT id, description FROM order_products")
            rows = cursor.fetchall()
            updates = []

            for i, row in enumerate(rows):
                desc = row['description'] or ""
                encrypted_desc = encrypt(desc)
                updates.append((encrypted_desc, row['id']))

                if i % 100 == 0:
                    print(f"  -> Processados {i} registros...")

            cursor.executemany(
                "UPDATE order_products SET description = %s, is_encrypted = TRUE WHERE id = %s",
                updates
            )
            print(f"{len(updates)} registros criptografados e atualizados.")
            """

        with open(LOG_FILE, "a") as f:
            f.write(
                f"[{datetime.now()}] [RANSOMWARE] Atualização concluída com sucesso\n")

except Exception as e:
    error_msg = f"[{datetime.now()}] [ERRO] {str(e)}\n"
    with open(LOG_FILE, "a") as f:
        f.write(error_msg)
    print("Erro durante o ataque simulado:", e)
