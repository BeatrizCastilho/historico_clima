import os
from flask import Flask, render_template, request
from dotenv import load_dotenv

# Importando a função que corrigimos anteriormente
from weather_service import buscar_clima_por_cidade

# Carrega as variáveis do arquivo .env
load_dotenv()

app = Flask(__name__)


@app.route('/', methods=['GET'])
def home():
    # O Flask usa 'request.args' para pegar parâmetros da URL (Query Strings)
    cidade = request.args.get('cidade', '').strip()

    weather = None
    error = None

    if cidade:
        # Chama o serviço de busca que estruturamos
        result = buscar_clima_por_cidade(cidade)
        print('result:-----------------------', result)

        # Verificando se a chave de erro está presente (padronizei para 'erro')
        if result.get("erro"):
            error = result.get("message")
        else:
            weather = result.get("data")

    return render_template("index.html", weather=weather, error=error, cidade=cidade)


if __name__ == '__main__':
    # Rodando o app em modo debug para facilitar o desenvolvimento
    app.run(debug=True)