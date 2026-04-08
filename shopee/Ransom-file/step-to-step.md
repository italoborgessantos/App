
###para ver onde ficam os arquivos do bd
sudo mysql -e "SHOW VARIABLES LIKE 'datadir';"


# importar
mysql -u root -p < dump_before.sql
# testa
mysql -u root -p -e "USE $RDS_DB; SHOW TABLES; SELECT COUNT(*) FROM <uma_tabela>;"


sudo systemctl stop mysqld
ps aux | grep -E 'mysqld'

mysql -u admin -p -e "SHOW VARIABLES LIKE 'datadir';"

## diretorio copia para o mysql rodar
sudo mkdir -p /mnt/data_backup /mnt/data_sim
sudo chown mysql:mysql /mnt/data_backup /mnt/data_sim

# copiar (pode demorar conforme tamanho)
sudo cp -a /var/lib/mysql/. /mnt/data_backup/
sudo cp -a /var/lib/mysql/. /mnt/data_sim/

# gerar hashes para prova
sudo find /mnt/data_backup -type f -exec sha256sum {} \; > ~/mysql_sim/data_backup_files.sha256


##CIFRAGEM
sudo find /mnt/data_sim -name "*.ibd" -exec bash -c 'for f; do mv "$f" "$f.orig"; echo "SIMULACAO_RANSOM" | sudo tee "$f" > /dev/null; done' bash {} +

# renomear original datadir para segurança (opcional)
sudo mv /var/lib/mysql /var/lib/mysql.orig

# montar data_sim em /var/lib/mysql
sudo mount --bind /mnt/data_sim /var/lib/mysql
sudo chown -R mysql:mysql /var/lib/mysql

sudo systemctl start mysqld  
# aguardar e checar status
sudo systemctl status mysqld -l
