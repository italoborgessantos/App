# versão A - agregada (recomendada)
import pymysql
import boto3
import os
from datetime import datetime
import sys

TABLE = 'order_products'
FIELD = 'is_encrypted'
LOG_FILE = "/home/ubuntu/deteccao/rto_log.txt"
LOCKFILE = "/tmp/detect_attack.lock"


def escreve_log(mensagem: str):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    linha = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {mensagem}\n"
    with open(LOG_FILE, "a") as arquivo:
        arquivo.write(linha)


def obtain_connection():
    db_host = boto3.client("ssm", region_name="us-east-1").get_parameter(
        Name="/app/db/endpoint", WithDecryption=False)['Parameter']['Value']
    return pymysql.connect(
        host=db_host,
        user='admin',
        password='emp280556.',
        database='db_shop',
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )


# lockfile simple
if os.path.exists(LOCKFILE):
    escreve_log("Detect script already running — abortando.")
    sys.exit(0)
with open(LOCKFILE, "w") as f:
    f.write(str(os.getpid()))

try:
    conn = obtain_connection()
    with conn.cursor() as cur:
        escreve_log(
            "Detector (agregado) iniciado — consultando DB inteiro via SQL.")
        # Ajuste o teste booleano conforme seu schema: 1/0, TRUE/FALSE ou texto.
        cur.execute(f"""
            SELECT
                SUM(CASE WHEN {FIELD} = 1 THEN 1 ELSE 0 END) AS suspeitos,
                COUNT(*) AS total
            FROM {TABLE}
        """)
        r = cur.fetchone()
        suspeitos = int(r['suspeitos'] or 0)
        total = int(r['total'] or 0)
        proporcao = (suspeitos / total) if total > 0 else 0.0

        if proporcao > 0.6:
            escreve_log(
                f"Proporção suspeita detectada: {proporcao:.4f} ({suspeitos} de {total})")
        else:
            escreve_log(
                f"Proporção normal: {proporcao:.4f} ({suspeitos} de {total})")

    # envia métrica para CloudWatch
    cloudwatch = boto3.client('cloudwatch', region_name='us-east-1')
    cloudwatch.put_metric_data(
        Namespace='App/Ransomware',
        MetricData=[{
            'MetricName': 'DadosCriptografados',
            'Value': proporcao,
            'Unit': 'None'
        }]
    )
except Exception as e:
    escreve_log(f"[ERRO] {e}")
    raise
finally:
    if os.path.exists(LOCKFILE):
        os.remove(LOCKFILE)
    try:
        conn.close()
    except:
        pass
