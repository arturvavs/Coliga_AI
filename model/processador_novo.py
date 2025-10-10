import pandas as pd
from database.oracle_connection import TASY_DB
from utils.queries import EVOLUCAO_COLIGACAO
import re
from bs4 import BeautifulSoup
import joblib
import numpy as np

def remover_tags(text):
    soup = BeautifulSoup(text, 'html.parser')
    formatted_text = soup.get_text()
    return formatted_text

def remove_special_characters(text):
        texto_sem_caracteres = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        texto_formatado = re.sub(r'[0-9]', '', texto_sem_caracteres)
        return texto_formatado

def text_formatt(text):

    new_texto = text.split()
    pattern = " ".join(new_texto)
    return pattern

try:
    connection = TASY_DB.connect()
    print(f"Executando query para buscar evoluções...")
    df_teste = pd.read_sql(EVOLUCAO_COLIGACAO, connection)
    #df_teste = pd.read_sql()

    # Identificar coluna de texto
    
    df_teste['DS_EVOLUCAO'] = df_teste['DS_EVOLUCAO'].apply(remover_tags)
    df_teste['DS_EVOLUCAO'] = df_teste['DS_EVOLUCAO'].apply(remove_special_characters)
    df_teste['DS_EVOLUCAO'] = df_teste['DS_EVOLUCAO'].apply(text_formatt).str.upper()

    

    X_teste = df_teste['DS_EVOLUCAO']

    vectorizer = joblib.load('model/modelos/vectorizer_tfidf.pkl')
    modelo = joblib.load('model/modelos/modelo_random_forest.pkl')

    # Vetorizar
    X_teste_vectorized = vectorizer.transform(X_teste)
    
    # Fazer predições
    predicoes = modelo.predict(X_teste_vectorized)
    #probabilidades = modelo.predict_proba(X_teste_vectorized)

    df_teste['PREDICAO'] = ['SIM' if p == 1 else 'NÃO' for p in predicoes]
    #df_teste['CONFIANCA_NAO'] = probabilidades[:, 0]
    #df_teste['CONFIANCA_SIM'] = probabilidades[:, 1]
    #df_teste['CONFIANCA_PERCENTUAL'] = np.max(probabilidades, axis=1) * 100

    df_teste.to_excel('df_teste_processador_novo.xlsx',index=False)
    
except Exception as e:
    print(f"Erro ao processar: {e}")
    