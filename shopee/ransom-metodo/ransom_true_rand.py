import pymysql
import random
from datetime import datetime
import time

# =========================
# CONFIGURAÇÕES
# =========================

RANSOM_NOTE_FILE = "/home/ubuntu/shopee/README_RECOVER_FILES.txt"
LOG_FILE = "/home/ubuntu/shopee/rto_log.txt"

BATCH_SIZE = 20000
POOL_SIZE = 20000
SLEEP_SECONDS = 0.5
MAX_ITER = 100000

# Escolha do método:
# "pool_rand"  -> usa ORDER BY RAND()
# "min_max"    -> usa MIN/MAX + random.randint
RANDOM_METHOD = "pool_rand"


# =========================
# CONEXÃO COM RDS
# =========================

connection = pymysql.connect(
    host='webshopdb.cg1i0mwk2ggb.us-east-1.rds.amazonaws.com',
    user='admin',
    password='emp280556.',
    database='db_shop',
    charset='utf8mb4',
    cursorclass=pymysql.cursors.DictCursor
)


# =========================
# UTILITÁRIOS
# =========================

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(f"[{datetime.now()}] {msg}\n")
    print(msg)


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


def update_batch(cursor, connection, ids):
    if not ids:
        return 0

    format_strings = ",".join(["%s"] * len(ids))
    sql = f"UPDATE order_products SET is_encrypted = TRUE WHERE id IN ({format_strings})"

    cursor.execute(sql, ids)
    connection.commit()
    return cursor.rowcount


def fetch_pool_ids_random(cursor, pool_size):
    cursor.execute(
        "SELECT id FROM order_products WHERE is_encrypted = FALSE ORDER BY RAND() LIMIT %s",
        (pool_size,)
    )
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
        f"SELECT id FROM order_products WHERE id IN ({format_strings}) AND is_encrypted = FALSE",
        ids
    )
    rows = cursor.fetchall()
    return [r["id"] for r in rows]


def random_ids_method(cursor, batch_size):
    mn, mx = fetch_min_max(cursor)
    if mn is None:
        return []

    candidates = set()
    attempts = 0
    limit = batch_size * 10

    while len(candidates) < batch_size and attempts < limit:
        rnd = random.randint(mn, mx)
        candidates.add(rnd)
        attempts += 1

    valid = fetch_existing_ids(cursor, list(candidates))
    return valid[:batch_size]


create_ransom_note()
log("[RANSOMWARE] Ataque simulado iniciado")

try:
    with connection:
        with connection.cursor() as cursor:

            total_updated = 0
            it = 0

            while it < MAX_ITER:
                it += 1

                if RANDOM_METHOD == "pool_rand":

                    pool = fetch_pool_ids_random(cursor, POOL_SIZE)

                    if not pool:
                        break

                    batch_ids = random.sample(pool, min(BATCH_SIZE, len(pool)))

                elif RANDOM_METHOD == "min_max":

                    batch_ids = random_ids_method(cursor, BATCH_SIZE)

                    if not batch_ids:
                        break

                else:
                    raise ValueError("RANDOM_METHOD inválido")

                updated = update_batch(cursor, connection, batch_ids)
                total_updated += updated

                log(
                    f"[BATCH {it}] Selecionados: {len(batch_ids)} | Atualizados: {updated} | Total: {total_updated}"
                )

                time.sleep(SLEEP_SECONDS)

            log(
                f"[RANSOMWARE] Finalizado. Total de registros afetados: {total_updated}")

except Exception as e:
    error_msg = f"[ERRO] {str(e)}"
    log(error_msg)
    print("Erro durante o ataque simulado:", e)
