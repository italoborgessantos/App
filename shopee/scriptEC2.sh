#!/bin/bash

# Ativa modo de erro para falhas no script
set -e

echo "Verificando e instalando Python..."

# Atualiza os pacotes e instala Python e venv se necessário
sudo apt update -y
sudo apt install -y python3 python3-venv python3-pip

echo "Python instalado com sucesso."

echo "Preparando ambiente virtual..."

# Criação de ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Instala dependências do projeto
pip install -r requirements.txt

# Define permissões corretas para os certificados SSL
chmod 600 mycerts/private_key.pem
chmod 644 mycerts/certificate.pem

TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" \
  -H "X-aws-ec2-metadata-token-ttl-seconds: 21600")

PUBLIC_DNS=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" \
  http://169.254.169.254/latest/meta-data/public-hostname)

HTML_PATH="/home/ubuntu/shopee/static/login.html"
sed -i "s|window.API_URL = .*|window.API_URL = \"https://$PUBLIC_DNS:443/\";|" "$HTML_PATH"

echo "DNS público da instância: $PUBLIC_DNS"

# Roda a aplicação com HTTPS na porta 443
echo "🚀 Rodando a aplicação com HTTPS (porta 443)..."
sudo ./venv/bin/python app.py
