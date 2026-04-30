import os
import requests
from datetime import timedelta, datetime
# Certifique-se que o arquivo database.py está na mesma pasta
from database import buscar_clima_local, salvar_clima_local


def fahrenheit_to_celcius(temp):
    """Converte Fahrenheit para Celsius."""
    try:
        if temp is not None:
            celsius = (float(temp) - 32) * 5 / 9
            return round(celsius, 2)
    except (ValueError, TypeError):
        pass
    return None


def mph_to_kmph(v_mph):
    """Converte Milhas/h para Km/h."""
    try:
        if v_mph is not None:
            kmph = float(v_mph) * 1.60934
            return round(kmph, 2)
    except (ValueError, TypeError):
        pass
    return None


def validar_nome_cidade(cidade):
    if not cidade or not isinstance(cidade, str):
        return 'O nome da cidade é obrigatório.'
    if len(cidade.strip()) < 2:
        return 'O nome da cidade deve ter pelo menos 2 caracteres'
    return None


def transformar_dados_clima(dados_clima):
    """Organiza os dados da API Visual Crossing."""
    clima_atual = dados_clima.get('currentConditions', {})
    dias = dados_clima.get('days', [])[:7]
    data_atual = datetime.now().strftime('%d/%m/%Y')

    dados_processados = {
        'data': data_atual,
        'hora': clima_atual.get('datetime'),
        'cidade': dados_clima.get('resolvedAddress'),
        'temperatura': fahrenheit_to_celcius(clima_atual.get('temp')),
        'umidade': clima_atual.get('humidity'),
        'vento': mph_to_kmph(clima_atual.get('windspeed')),
        'precipitacao': clima_atual.get('precip'),
        'icon': clima_atual.get('icon'),
        'temp_min': fahrenheit_to_celcius(dias[0].get('tempmin')) if dias else None,
        'temp_max': fahrenheit_to_celcius(dias[0].get('tempmax')) if dias else None,
        'previsao': []
    }

    for dia in dias:
        dia_processado = {
            'data': datetime.strptime(dia['datetime'], "%Y-%m-%d").strftime('%d/%m/%Y'),
            'temperatura_max': fahrenheit_to_celcius(dia.get('tempmax')),
            'temperatura_min': fahrenheit_to_celcius(dia.get('tempmin')),
            'umidade': dia.get('humidity'),
            'vento': mph_to_kmph(dia.get('windspeed')),
            'precipitacao': dia.get('precip'),
            'icon': dia.get('icon')
        }
        dados_processados['previsao'].append(dia_processado)

    return dados_processados


def buscar_clima_por_cidade(cidade):
    msg_erro = validar_nome_cidade(cidade)
    if msg_erro:
        return {'erro': True, 'message': msg_erro, 'status': 400}

    data_hoje = datetime.now().strftime('%d/%m/%Y')

    # 1. REQUISITO: Verificar se já existe no banco
    registro_banco = buscar_clima_local(cidade, data_hoje)

    if registro_banco:
        print(f"--- [BANCO] Dados encontrados para {cidade} ---")
        # Transformamos o resultado do SQLite em um dicionário comum
        return {
            'erro': False,
            'data': dict(registro_banco),
            'status': 200
        }

    # 2. REQUISITO: Se NÃO existe, consulta a API externa
    print(f"--- [API] Consultando dados externos para {cidade} ---")
    base_url = os.getenv("BASE_URL_VISUAL_CROSSING")
    api_key = os.getenv("VISUAL_CROSSING_API_KEY")

    if not base_url or not api_key:
        return {'erro': True, 'message': 'Configurações de API ausentes.', 'status': 500}

    # Monta a URL para o dia de hoje + próximos dias
    url = f"{base_url.rstrip('/')}/{cidade}?key={api_key}&unitGroup=us&include=days,current&lang=pt"

    try:
        response = requests.get(url, timeout=10)

        if response.status_code == 404:
            return {'erro': True, 'message': f"Cidade '{cidade}' não encontrada.", 'status': 404}

        response.raise_for_status()
        dados_brutos = response.json()
        dados_formatados = transformar_dados_clima(dados_brutos)

        # 3. REQUISITO: Salvar no banco após a consulta com sucesso
        clima_para_salvar = {
            'cidade': dados_formatados['cidade'],
            'data': data_hoje,
            'umidade': dados_formatados['umidade'],
            'vento': dados_formatados['vento'],
            'precipitacao': dados_formatados['precipitacao'],
            'temp_min': dados_formatados['temp_min'],
            'temp_max': dados_formatados['temp_max']
        }
        salvar_clima_local(clima_para_salvar)

        return {
            'erro': False,
            'data': dados_formatados,
            'status': 200
        }

    except Exception as ex:
        return {'erro': True, 'message': f"Erro na consulta: {str(ex)}", 'status': 500}
