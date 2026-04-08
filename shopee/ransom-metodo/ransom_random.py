import pymysql
import random
from datetime import datetime
import time

RANSOM_NOTE_FILE = "/home/ubuntu/shopee/README_RECOVER_FILES.txt"


def create_ransom_note():
    ransom_message = f"""
====================================================
 ALL YOUR FILES HAVE BEEN ENCRYPTED
====================================================

Your database and files are no longer accessible.

All important data has been locked using strong encryption.
Any attempt to restore without our permission may cause permanent loss.

What happened?
You became a victim of a ransomware attack.
Your system activity was detected and your data was processed.

How to recover your data?
To restore access, follow the instructions provided by the operator.

Time is limited.
If no action is taken, the decryption key will be destroyed.

Attack ID: SIM-{datetime.now().strftime("%Y%m%d%H%M%S")}

"""
    with open(RANSOM_NOTE_FILE, "w") as f:
        f.write(ransom_message)


def create_ransom_note():
    ransom_message = f"""
================= RANSOMWARE SIMULADO =================

SEUS DADOS FORAM CRIPTOGRAFADOS (SIMULAÇÃO)

Este arquivo foi criado como parte de um experimento acadêmico
para simulação de ataque ransomware em ambiente controlado.

Nenhum dado foi realmente sequestrado.
Nenhum pagamento é exigido.
Nenhuma ação maliciosa real está sendo executada.

Objetivo:
Avaliar detecção, tempo de resposta (RTO) e eficácia do DRP.

Data/Hora do início do ataque simulado:
{datetime.now()}

========================================================
"""
    with open(RANSOM_NOTE_FILE, "w") as f:
        f.write(ransom_message)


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

# Parâmetros de execução
BATCH_SIZE = 1000
POOL_SIZE = 20000
SLEEP_SECONDS = 3
RANDOM_METHOD = "pool_sample"
MAX_ITER = 100000


def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] {msg}\n")
    print(msg)


def update_batch(cursor, connection, ids):
    if not ids:
        return 0
    format_strings = ",".join(["%s"] * len(ids))
    sql = f"UPDATE order_products SET is_encrypted = TRUE WHERE id IN ({format_strings})"
    cursor.execute(sql, ids)
    connection.commit()
    return cursor.rowcount


def fetch_pool_ids(cursor, pool_size):

    cursor.execute(
        f"SELECT id FROM order_products WHERE is_encrypted = FALSE LIMIT %s", (pool_size,))
    rows = cursor.fetchall()
    return [r["id"] for r in rows]


def fetch_rand_sql_ids(cursor, batch_size):

    cursor.execute(
        f"SELECT id FROM order_products WHERE is_encrypted = FALSE ORDER BY RAND() LIMIT %s", (batch_size,))
    rows = cursor.fetchall()
    return [r["id"] for r in rows]


def fetch_min_max(cursor):
    cursor.execute("SELECT MIN(id) AS mn, MAX(id) AS mx FROM order_products")
    r = cursor.fetchone()
    return r["mn"], r["mx"]


def fetch_existing_ids(cursor, ids):
    if not ids:
        return []
    format_strings = ",".join(["%s"] * len(ids))
    cursor.execute(
        f"SELECT id FROM order_products WHERE id IN ({format_strings}) AND is_encrypted = FALSE", ids)
    rows = cursor.fetchall()
    return [r["id"] for r in rows]


def random_ids_method(cursor, batch_size):
    mn, mx = fetch_min_max(cursor)
    if mn is None:
        return []
    attempts = 0
    candidates = set()
    needed_attempts = batch_size * 5
    while len(candidates) < batch_size and attempts < needed_attempts:
        rnd = random.randint(mn, mx)
        candidates.add(rnd)
        attempts += 1
    valid = fetch_existing_ids(cursor, list(candidates))
    # se for menos que batch_size, retorna o que houver
    return valid[:batch_size]


# Execução principal
log("[RANSOMWARE] Ataque simulado iniciado (aleatório)")

try:
    with connection:
        with connection.cursor() as cursor:
            total_updated = 0
            it = 0
            while it < MAX_ITER:
                it += 1

                if RANDOM_METHOD == "pool_sample":
                    pool = fetch_pool_ids(cursor, POOL_SIZE)
                    if not pool:
                        break

                    if len(pool) <= BATCH_SIZE:
                        batch_ids = pool
                    else:
                        batch_ids = random.sample(pool, BATCH_SIZE)

                elif RANDOM_METHOD == "rand_sql":
                    batch_ids = fetch_rand_sql_ids(cursor, BATCH_SIZE)
                    if not batch_ids:
                        break

                elif RANDOM_METHOD == "random_ids":
                    batch_ids = random_ids_method(cursor, BATCH_SIZE)
                    if not batch_ids:
                        # fallback: se não encontramos por geração aleatória, tenta pegar um pool simples
                        pool = fetch_pool_ids(cursor, POOL_SIZE)
                        if not pool:
                            break
                        batch_ids = random.sample(
                            pool, min(BATCH_SIZE, len(pool)))
                else:
                    raise ValueError("RANDOM_METHOD inválido")

                # Atualiza os selecionados
                updated = update_batch(cursor, connection, batch_ids)
                total_updated += updated

                log(f"[BATCH {it}] Selecionados {len(batch_ids)} ids, atualizados: {updated}. Total até agora: {total_updated}")
                time.sleep(SLEEP_SECONDS)

            log(
                f"[RANSOMWARE] Atualização concluída. Total atualizados: {total_updated}")

except Exception as e:
    error_msg = f"[ERRO] {str(e)}"
    log(error_msg)
    print("Erro durante o ataque simulado:", e)
