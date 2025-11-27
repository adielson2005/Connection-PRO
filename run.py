import os
import sys

# Adiciona o diretório raiz do projeto ao path do Python para resolver problemas de importação
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
