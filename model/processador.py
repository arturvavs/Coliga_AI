import pandas as pd
import logging
import unicodedata
import os
from datetime import datetime
from model.class_model import MODEL_COLIGACAO
from bs4 import BeautifulSoup
from database.oracle_connection import TASY_DB


def processar_evolucoes_oracle_producao(sql_query):

    '''Função completa para executar classificação em produção'''
    
    # 1. Carrega modelo
    #modelo = ModeloProducaoComIdentificacao()
    MODEL_COLIGACAO.carregar_modelo("modelo_hibrido")  # Ajuste o prefixo se necessário
    
    try:
        # 3. Query
        connection = TASY_DB.connect()
        print(f"Executando query para buscar evoluções...")
        df_evolucoes = pd.read_sql(sql_query, connection)
        
        if df_evolucoes.empty:
            print("Nenhuma evolução encontrada para os atendimentos especificados")
            return
            
        print(f"Encontradas {len(df_evolucoes)} evoluções para processar")
        #print(f"Atendimentos: {df_evolucoes['NR_ATENDIMENTO'].unique()}")
        
        # 4. Processa com modelo de ML
        df_resultado = MODEL_COLIGACAO.processar_evolucoes_do_banco(df_evolucoes)
        
        # 5. Prepara dados para log (se quiser inserir de volta no Oracle)
        df_para_log = df_resultado[[
            'nr_atendimento', 'cd_evolucao', 'dt_evolucao',
            'resultado_aspiracao', 'probabilidade_aspiracao', 'confianca',
            'timestamp_processamento', 'versao_modelo'
        ]].copy()
        
        # 6. Relatório de processamento
        aspiracoes = len(df_resultado[df_resultado['resultado_aspiracao'] == 'SIM'])
        taxa_aspiracao = aspiracoes/len(df_resultado)*100
        
        print(f"\n=== RELATÓRIO FINAL ===")
        print(f"Total processado: {len(df_resultado)}")
        print(f"Aspirações detectadas: {aspiracoes} ({taxa_aspiracao:.1f}%)")
        
        # Detalhes por atendimento
        for atendimento in df_resultado['nr_atendimento'].unique():
            df_atend = df_resultado[df_resultado['nr_atendimento'] == atendimento]
            aspiracoes_atend = len(df_atend[df_atend['resultado_aspiracao'] == 'SIM'])
            #print(f"  Atendimento {atendimento}: {len(df_atend)} evoluções, {aspiracoes_atend} aspirações")
        
        print(f"Processamento concluído em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        
        def remover_tags(text):
            soup = BeautifulSoup(text, 'html.parser')
            formatted_text = soup.get_text()
            return formatted_text
        #Função que remove os caracteres especiais
        def formatar_ascii(text):
            formatted_text = unicodedata.normalize('NFKD', text).encode('ASCII', 'ignore').decode('ASCII')
            return formatted_text
        # 7. Salva resultado
        df_resultado_final = df_resultado.copy()
        df_resultado_final['texto_evolucao'] = df_resultado_final['texto_evolucao'].apply(remover_tags)
        path = os.path.join('data')
        arquivo = MODEL_COLIGACAO.salvar_resultado(path,df_resultado_final,'EVOLUCAO_COLIGACAO')
        print(f"Resultado salvo: {arquivo}")
        
        # 8. Retorna dados processados
        return df_resultado
        
    except Exception as e:
        logging.error(f"Erro no processamento: {e}")
        print(f"ERRO: {e}")
        raise
        
    finally:
        # Fecha conexão
        TASY_DB.disconnect()