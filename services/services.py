import pandas as pd
import duckdb as ddb
import os
from utils.queries import EVOLUCOES_POSITIVAS
from datetime import date,datetime


def filtra_atendimentos_positivos(file):
    dataframe = pd.read_excel(file,engine='openpyxl')

    df_lancamento = ddb.query(EVOLUCOES_POSITIVAS).to_df()

    return df_lancamento

def carrega_arquivo(file_name,file_folder,file_extension,date):
    dir_path = os.path.join(f'{file_folder}')
    file = f"{file_name}" + f"{date}" + f"{file_extension}"
    file_path = dir_path + "/" + file

    return file_path
