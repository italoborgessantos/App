import pymysql
import random
from datetime import datetime
import time

# =========================
# CONFIGURAÇÕES
# =========================

RANSOM_NOTE_FILE = "/home/ubuntu/shopee/README_RECOVER_FILES.txt"
LOG_FILE = "/home/ubuntu/shopee/rto_log.txt"

BATCH_SIZE = 1000           # tamanho do update por transação
CANDIDATES_PER_BATCH = 20000  # quantos IDs aleatórios gerar por rodada
SLEEP_SECONDS = 0.5
MAX_ITER = 100000


# =========================
# CONEXÃO COM RDS
# =========================

connection = pymysql.connect(
    host='webshopdb.cg1i0mwk2ggb.us-east-1.rds.amazonaws.com',
    user='admin',
    password='emp280556.',
    database='db_shop',
    charset='utf8mb4',
    cursorclass=pymysql.cursors.DictCursor,
    autocommit=False  # DESLIGADO — muito mais performance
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


# -------------------------
# COLETA DOS LIMITES
# -------------------------

def get_min_max(cursor):
    cursor.execute("SELECT MIN(id) AS mn, MAX(id) AS mx FROM order_products")
    r = cursor.fetchone()
    return r["mn"], r["mx"]


# -------------------------
# GERADOR DE IDs ALEATÓRIOS (sem ORDER BY RAND)
# -------------------------

def generate_random_ids(min_id, max_id, qty):
    return random.sample(range(min_id, max_id + 1), qty)


# -------------------------
# FILTRAGEM PARA PEGAR SOMENTE IDs NÃO ENCRIPTADOS
# -------------------------

def filter_existing_ids(cursor, ids):
    if not ids:
        return []

    format_str = ",".join(["%s"] * len(ids))
    sql = f"SELECT id FROM order_products WHERE id IN ({format_str}) AND is_encrypted = FALSE"
    cursor.execute(sql, ids)
    rows = cursor.fetchall()
    return [r["id"] for r in rows]


# -------------------------
# UPDATE DO BATCH
# -------------------------

def update_batch(cursor, ids):
    if not ids:
        return 0

    fmt = ",".join(["%s"] * len(ids))
    sql = f"UPDATE order_products SET is_encrypted = TRUE WHERE id IN ({fmt})"

    cursor.execute(sql, ids)
    return cursor.rowcount


# =========================
# SCRIPT PRINCIPAL
# =========================
create_ransom_note()
log("[RANSOMWARE] Ataque simulado iniciado — versão otimizada")

try:
    with connection:
        with connection.cursor() as cursor:

            min_id, max_id = get_min_max(cursor)

            if min_id is None or max_id is None:
                log("Tabela vazia. Abortando.")
                raise SystemExit()

            total_updated = 0

            for it in range(1, MAX_ITER + 1):

                # 1. Gerar uma grande lista totalmente aleatória
                candidate_ids = generate_random_ids(
                    min_id, max_id, CANDIDATES_PER_BATCH)

                # 2. Filtrar apenas os IDs válidos (não-encriptados)
                valid_ids = filter_existing_ids(cursor, candidate_ids)

                if not valid_ids:
                    log("Nenhum ID válido restante. Encerrando o ataque.")
                    break

                # 3. Seleciona os que vão ser encriptados neste batch
                batch_ids = valid_ids[:BATCH_SIZE]

                # 4. Atualiza
                updated = update_batch(cursor, batch_ids)
                connection.commit()
                total_updated += updated

                log(f"[BATCH {it}] IDs selecionados: {len(batch_ids)} | Atualizados: {updated} | Total até agora: {total_updated}")

                time.sleep(SLEEP_SECONDS)

            log(
                f"[RANSOMWARE] Finalizado. Total de registros afetados: {total_updated}")

except Exception as e:
    log(f"[ERRO] {e}")
    try:
        connection.rollback()
    except:
        pass
    raise
