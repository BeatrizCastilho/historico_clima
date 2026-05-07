import psycopg2
from psycopg2.extras import RealDictCursor
import os
from urllib.parse import urlparse
url = urlparse(os.getenv("DATABASE_URL"))




DB_CONFIG = {
    "host":     url.hostname,
    "port":     url.port,
    "dbname":   url.path[1:],
    "user":     url.username,
    "password": url.password,
    "sslmode":  "require"
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def inicializar_banco():
    conn = get_connection()
    cursor = conn.cursor()
    # Em Postgres, usamos SERIAL para autoincremento
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico_clima (
            id SERIAL PRIMARY KEY,
            cidade TEXT NOT NULL,
            data TEXT NOT NULL,
            umidade REAL,
            vento REAL,
            precipitacao REAL,
            temp_min REAL,
            temp_max REAL
        )
    ''')
    conn.commit()
    cursor.close()
    conn.close()


# Inicializa as tabelas
inicializar_banco()


def buscar_clima_local(cidade, data):
    conn = get_connection()
    # RealDictCursor faz o papel do row_factory do SQLite (retorna dicionário)
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    # Postgres usa %s como placeholder
    query = "SELECT * FROM historico_clima WHERE LOWER(cidade) = LOWER(%s) AND data = %s"
    cursor.execute(query, (cidade, data))

    resultado = cursor.fetchone()
    cursor.close()
    conn.close()
    return resultado


def salvar_clima_local(dados):
    conn = get_connection()
    cursor = conn.cursor()

    query = '''
        INSERT INTO historico_clima (cidade, data, umidade, vento, precipitacao, temp_min, temp_max)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    '''
    cursor.execute(query, (
        dados['cidade'],
        dados['data'],
        dados['umidade'],
        dados['vento'],
        dados['precipitacao'],
        dados['temp_min'],
        dados['temp_max']
    ))

    conn.commit()
    cursor.close()
    conn.close()
