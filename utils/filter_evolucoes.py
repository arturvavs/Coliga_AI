import pandas as pd
import duckdb as ddb


def seleciona_atendimentos_positivos(file):
    dataframe = pd.read_excel(file,engine='openpyxl')

    df_lancamento = ddb.query(''' 
    SELECT 
            nr_atendimento,
            MIN(dt_evolucao) AS dt_evolucao
        FROM dataframe
        WHERE resultado_aspiracao = 'SIM'
        GROUP BY 
            nr_atendimento,
            DATE_TRUNC('day', dt_evolucao)
        ORDER BY 
            nr_atendimento, dt_evolucao
    ''').to_df()
    return df_lancamento