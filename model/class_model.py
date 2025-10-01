import pandas as pd
import numpy as np
import joblib
import re
import html
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import SnowballStemmer
from datetime import datetime, date
from bs4 import BeautifulSoup
import logging
import unicodedata
import os
from dotenv import load_dotenv, dotenv_values
load_dotenv()
#nltk.download('punkt_tab') -- Desfazer comentário caso precise baixar o punkt_tab
#nltk.download('stopwords') -- Desfazer comentário caso precise baixar o stopwords

''
# Classe de compatibilidade para modelos salvos
class ClassificadorHibrido:
    pass

class ModeloProducaoComIdentificacao:
    """
    Modelo para produção que preserva informações de identificação
    das evoluções (nr_atendimento, cd_evolucao, dt_evolucao)
    """
    
    def __init__(self):
        self.modelo_original = None
        self.vetorizador_original = None
        self.stemmer = SnowballStemmer('portuguese')
        self.stop_words = set(stopwords.words('portuguese'))
        self.is_loaded = False 
        self.setup_logging()
    
    def setup_logging(self):
        """Configura logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def limpa_dados_medico(self, texto):
        """Limpeza específica para textos médicos"""
        if not texto or not isinstance(texto, str):
            return ""
        
        # Remove HTML e caracteres especiais
        texto = re.sub(r'<.*?>', '', texto)
        texto = html.unescape(texto)
        texto = re.sub(r'&#x200B;|&#8203;|\u200B|\xa0|[\u200C\u200D\u2060\uFEFF]', ' ', texto)
        
        # Preserva termos médicos importantes
        termos_importantes = {
            r'\baspir\w*': ' ASPIRACAO ',
            r'\btqt\b': ' TRAQUEOSTOMIA ',
            r'\biot\b': ' INTUBACAO ',
            r'\bvm\b': ' VENTILACAO_MECANICA ',
            r'\bspo2\b': ' SATURACAO_OXIGENIO ',
            r'\bpeep\b': ' PEEP ',
            r'\bfio2\b': ' FRACAO_OXIGENIO ',
            r'\bsecr\w*': ' SECRECAO ',
            r'\bpurulent\w*': ' PURULENTA ',
            r'\bmucoid\w*': ' MUCOIDE ',
            r'\bhigien\w*': ' HIGIENE ',
            r'\bbronquic\w*': ' BRONQUICA '
        }
        
        for padrao, substituto in termos_importantes.items():
            texto = re.sub(padrao, substituto, texto, flags=re.IGNORECASE)
        
        # Normaliza espaços
        texto = re.sub(r'\n+', ' ', texto)
        texto = re.sub(r'\s+', ' ', texto)
        
        return texto.strip().lower()
    
    def processar_metodo_original(self, texto):
        """Método original que alcançou 97% de acurácia"""
        # Aplica limpeza
        texto = self.limpa_dados_medico(texto)
        
        # Remove caracteres especiais (método original)
        rem = ''
        for i in texto:
            if i.isalnum():
                rem = rem + i
            else:
                rem = rem + ' '
        texto = rem
        
        # Remove stopwords
        words = word_tokenize(texto, language='portuguese')
        words_sem_stop = [w for w in words if w not in self.stop_words]
        
        # Aplica stemming
        words_stemmed = [self.stemmer.stem(w) for w in words_sem_stop]
        
        return " ".join(words_stemmed)
    
    def carregar_modelo(self, prefixo_modelo="modelo_hibrido"):
        """Carrega modelo treinado"""
        base_path = os.path.join('model\modelos')
        vectorizer_path = os.path.join(base_path, f"{prefixo_modelo}_original_vectorizer.pkl")
        classifier_path = os.path.join(base_path, f"{prefixo_modelo}_original_classifier.pkl")
        try:
            self.vetorizador_original = joblib.load(vectorizer_path)
            self.modelo_original = joblib.load(classifier_path)
            self.is_loaded = True
            self.logger.info("Modelo carregado com sucesso")
        except Exception as e:
            self.logger.error(f"Erro ao carregar modelo: {e}")
            raise
    
    def processar_evolucoes_do_banco(self, df_evolucoes, colunas_obrigatorias=None):
        """
        Processa DataFrame com evoluções vindas do banco de dados
        
        df_evolucoes: DataFrame com dados do banco
        colunas_obrigatorias: dict com mapeamento das colunas
        Exemplo: {
            'nr_atendimento': 'nr_atendimento',
            'cd_evolucao': 'cd_evolucao', 
            'dt_evolucao': 'dt_evolucao',
            'texto_evolucao': 'ds_evolucao_formatada_ascii'
        }
        """
        
        # Colunas padrão se não especificadas
        if colunas_obrigatorias is None:
            colunas_obrigatorias = {
                'nr_atendimento': 'nr_atendimento',
                'cd_evolucao': 'cd_evolucao', 
                'dt_evolucao': 'dt_evolucao',
                'texto_evolucao': 'ds_evolucao_formatada_ascii'
            }
        
        self.logger.info(f"Processando dados do banco: {df_evolucoes.shape[0]} linhas, {df_evolucoes.shape[1]} colunas")
        
        # Converte colunas para minúsculas para facilitar busca
        df_colunas_lower = {col.lower(): col for col in df_evolucoes.columns}
        
        # Verifica e mapeia colunas obrigatórias
        colunas_mapeadas = {}
        colunas_faltantes = []
        
        for coluna_esperada, nome_procurar in colunas_obrigatorias.items():
            # Busca case-insensitive
            coluna_encontrada = None
            for col_lower, col_original in df_colunas_lower.items():
                if col_lower == nome_procurar.lower():
                    coluna_encontrada = col_original
                    break
            
            if coluna_encontrada:
                colunas_mapeadas[coluna_esperada] = coluna_encontrada
                self.logger.info(f"Coluna mapeada: {coluna_esperada} -> {coluna_encontrada}")
            else:
                colunas_faltantes.append(nome_procurar)
        
        # Verifica se todas as colunas obrigatórias foram encontradas
        if colunas_faltantes:
            raise ValueError(f"Colunas não encontradas: {colunas_faltantes}. Colunas disponíveis: {list(df_evolucoes.columns)}")
        
        # Cria DataFrame resultado com as informações de identificação
        df_resultado = df_evolucoes[[colunas_mapeadas[col] for col in colunas_mapeadas.keys()]].copy()
        
        # Renomeia colunas para padrão interno
        df_resultado = df_resultado.rename(columns={
            colunas_mapeadas['nr_atendimento']: 'nr_atendimento',
            colunas_mapeadas['cd_evolucao']: 'cd_evolucao',
            colunas_mapeadas['dt_evolucao']: 'dt_evolucao',
            colunas_mapeadas['texto_evolucao']: 'texto_evolucao'
        })
        
        # Trata valores nulos no texto
        df_resultado['texto_evolucao'] = df_resultado['texto_evolucao'].fillna("")
        
        # Remove linhas sem texto (não há o que classificar)
        linhas_sem_texto = df_resultado['texto_evolucao'].str.strip() == ""
        if linhas_sem_texto.sum() > 0:
            self.logger.warning(f"Removendo {linhas_sem_texto.sum()} linhas sem texto de evolução")
            df_resultado = df_resultado[~linhas_sem_texto].copy()
        
        self.logger.info(f"Processando {len(df_resultado)} evoluções válidas")
        
        # Aplica o modelo
        resultados_classificacao = []
        
        for idx, row in df_resultado.iterrows():
            try:
                # Processa texto com o modelo
                texto_processado = self.processar_metodo_original(row['texto_evolucao'])
                X_vetorizado = self.vetorizador_original.transform([texto_processado])
                
                # Predição
                predicao = self.modelo_original.predict(X_vetorizado)[0]
                probabilidade = self.modelo_original.predict_proba(X_vetorizado)[0, 1]
                
                # Nível de confiança
                confianca_valor = max(probabilidade, 1 - probabilidade)
                if confianca_valor > 0.9:
                    confianca = 'MUITO_ALTA'
                elif confianca_valor > 0.8:
                    confianca = 'ALTA'
                elif confianca_valor > 0.7:
                    confianca = 'MEDIA'
                else:
                    confianca = 'BAIXA'
                
                resultado = {
                    'aspiracao': 'SIM' if predicao == 1 else 'NAO',
                    'probabilidade': float(probabilidade),
                    'confianca': confianca,
                    'timestamp_processamento': datetime.now().isoformat(),
                    'sucesso': True
                }
                
            except Exception as e:
                self.logger.error(f"Erro ao processar evolução {row['cd_evolucao']}: {e}")
                resultado = {
                    'aspiracao': 'ERRO',
                    'probabilidade': 0.0,
                    'confianca': 'ERRO',
                    'timestamp_processamento': datetime.now().isoformat(),
                    'erro': str(e),
                    'sucesso': False
                }
            
            resultados_classificacao.append(resultado)
        
        # Adiciona resultados ao DataFrame
        df_resultado['resultado_aspiracao'] = [r['aspiracao'] for r in resultados_classificacao]
        df_resultado['probabilidade_aspiracao'] = [r['probabilidade'] for r in resultados_classificacao]
        df_resultado['confianca'] = [r['confianca'] for r in resultados_classificacao]
        df_resultado['timestamp_processamento'] = [r['timestamp_processamento'] for r in resultados_classificacao]
        
        # Adiciona informações do modelo
        df_resultado['versao_modelo'] = '1.0'
        df_resultado['metodo_usado'] = 'ORIGINAL'
        
        # Estatísticas
        total_processado = len([r for r in resultados_classificacao if r['sucesso']])
        aspiracoes_detectadas = len([r for r in resultados_classificacao if r['aspiracao'] == 'SIM'])
        alta_confianca = len([r for r in resultados_classificacao if r['confianca'] in ['ALTA', 'MUITO_ALTA']])
        erros = len([r for r in resultados_classificacao if not r['sucesso']])
        
        print("\n=== RELATÓRIO DE PROCESSAMENTO ===")
        print(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        print(f"Total de evoluções processadas: {total_processado}")
        print(f"Aspirações detectadas: {aspiracoes_detectadas} ({aspiracoes_detectadas/total_processado*100:.1f}%)")
        print(f"Classificações alta confiança: {alta_confianca} ({alta_confianca/total_processado*100:.1f}%)")
        if erros > 0:
            print(f"Erros: {erros}")
        
        # Mostra alguns exemplos de resultados
        print("\n=== EXEMPLOS DE CLASSIFICAÇÃO ===")
        for i, (_, row) in enumerate(df_resultado.head(3).iterrows()):
            print(f"\nExemplo {i+1}:")
            print(f"  Atendimento: {row['nr_atendimento']}")
            print(f"  Código Evolução: {row['cd_evolucao']}")
            print(f"  Data: {row['dt_evolucao']}")
            print(f"  Resultado: {row['resultado_aspiracao']} (prob: {row['probabilidade_aspiracao']:.3f})")
            print(f"  Confiança: {row['confianca']}")
            print(f"  Texto (primeiros 100 chars): {str(row['texto_evolucao'])[:100]}...")
        
        return df_resultado
    
    def salvar_resultado(self, file_path, df_resultado, prefixo_arquivo):
        """Salva resultado com timestamp"""
        timestamp = date.today().strftime("%d-%m-%y")
        nome_arquivo = f"{prefixo_arquivo}_{timestamp}.xlsx"
        path = os.path.join(file_path,nome_arquivo)
        df_resultado.to_excel(path, index=False)
        self.logger.info(f"Resultado salvo: {nome_arquivo}")
        
        return nome_arquivo
    

MODEL_COLIGACAO = ModeloProducaoComIdentificacao()