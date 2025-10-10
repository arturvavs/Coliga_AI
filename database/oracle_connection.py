import os
from dotenv import load_dotenv, dotenv_values
import oracledb
import logging
from datetime import datetime
from contextlib import contextmanager


load_dotenv()
class OracleDatabase:
    def __init__(self, user=None, password=None, dsn=None):
        self.connection = None
        self.user = os.environ.get("USER_DB")
        self.password = os.environ.get("PASSWORD_DB")
        self.host = os.environ.get("HOST_DB")
        self.port = os.environ.get('PORT_DB')
        self.service_name = os.environ.get("SERVICE_NAME_DB")
        self.dsn = dsn or os.getenv('ORACLE_DSN')
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)

    def connect(self):
        try:
            self.connection = oracledb.connect(
                    user=self.user, 
                    password=self.password, 
                    host=self.host, 
                    port=self.port, 
                    service_name=self.service_name)
            #self.logger.info("Conexão estabelecida com sucesso")
            return self.connection
        except oracledb.Error as e:
            self.logger.error(f"Erro ao conectar ao Oracle: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Erro inesperado: {e}")
            raise
    
    def disconnect(self):
        if self.connection:
            try:
                self.connection.close()
                self.connection = None
                self.logger.info("Conexão fechada com sucesso")
            except oracledb.Error as e:
                self.logger.error(f"Erro ao fechar conexão: {e}")

    @contextmanager
    def get_cursor(self):
        """
        Context manager para obter cursor da conexão.
        Garante que a conexão seja estabelecida e o cursor seja fechado.
        """
        if not self.connection:
            self.connect()
        
        cursor = None
        try:
            cursor = self.connection.cursor()
            yield cursor
            
        except Exception as e:
            if self.connection:
                self.connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()

    def obter_convenio_execucao(self, nr_atendimento_p, dt_execucao_p):
        try:
            with self.get_cursor() as cursor:
                # Declarar variáveis de saída usando oracledb
                cd_convenio = cursor.var(oracledb.DB_TYPE_NUMBER)
                cd_categoria = cursor.var(oracledb.DB_TYPE_VARCHAR)
                nr_doc_convenio = cursor.var(oracledb.DB_TYPE_VARCHAR)
                ie_tipo_guia = cursor.var(oracledb.DB_TYPE_VARCHAR)
                cd_senha = cursor.var(oracledb.DB_TYPE_VARCHAR)
                
                # Executar a procedure
                cursor.callproc(
                    'Obter_Convenio_Execucao',
                    [
                        nr_atendimento_p,
                        dt_execucao_p,
                        cd_convenio,
                        cd_categoria,
                        nr_doc_convenio,
                        ie_tipo_guia,
                        cd_senha
                    ]
                )

                resultado = {
                    'cd_convenio': cd_convenio.getvalue(),
                    'cd_categoria': cd_categoria.getvalue(),
                    'nr_doc_convenio': nr_doc_convenio.getvalue(),
                    'ie_tipo_guia': ie_tipo_guia.getvalue(),
                    'cd_senha': cd_senha.getvalue()
                }
                
                #self.logger.info(f"Procedure executada com sucesso para atendimento: {nr_atendimento_p}")
                return resultado
                
        except oracledb.Error as e:
            self.logger.error(f"Erro ao executar procedure: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Erro inesperado ao executar procedure: {e}")
            raise

    def hcd_obtem_dados_conta_coligacao(self, 
                                            nr_atendimento_p, 
                                            dt_evolucao_p, 
                                            cd_item_p):
        try:
            with self.get_cursor() as cursor:
                nr_conta_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                dt_periodo_inicial_out = cursor.var(oracledb.DB_TYPE_DATE)
                dt_periodo_final_out = cursor.var(oracledb.DB_TYPE_DATE)
                cd_convenio_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                cd_categoria_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                cd_plano_convenio_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                cd_setor_atendimento_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                nr_seq_atepacu_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                dt_entrada_unidade_out = cursor.var(oracledb.DB_TYPE_DATE)
                qt_item_out = cursor.var(oracledb.DB_TYPE_NUMBER)
                ds_convenio_out =cursor.var(oracledb.DB_TYPE_VARCHAR)

                cursor.callproc('hcd_obtem_dados_conta_coligacao',
                                [
                                    nr_atendimento_p,
                                    dt_evolucao_p,
                                    cd_item_p,
                                    nr_conta_out,
                                    dt_periodo_inicial_out,
                                    dt_periodo_final_out,
                                    cd_convenio_out,
                                    cd_categoria_out,
                                    cd_plano_convenio_out,
                                    cd_setor_atendimento_out,
                                    nr_seq_atepacu_out,
                                    dt_entrada_unidade_out,
                                    qt_item_out,
                                    ds_convenio_out
                                ])
                resultado = {
                    'nr_conta': nr_conta_out.getvalue(),
                    'dt_periodo_inicial': dt_periodo_inicial_out.getvalue(),
                    'dt_periodo_final': dt_periodo_final_out.getvalue(),
                    'cd_convenio': cd_convenio_out.getvalue(),
                    'cd_categoria': cd_categoria_out.getvalue(),
                    'cd_plano_convenio': cd_plano_convenio_out.getvalue(),
                    'cd_setor_atendimento': cd_setor_atendimento_out.getvalue(),
                    'nr_seq_atepacu': nr_seq_atepacu_out.getvalue(),
                    'dt_entrada_unidade': dt_entrada_unidade_out.getvalue(),
                    'qt_item_conta': qt_item_out.getvalue(),
                    'ds_convenio': ds_convenio_out.getvalue()
                }
                #self.logger.info(f"Dados obtidos com sucesso.")
                return resultado
        
        except oracledb.Error as e:
            self.logger.error(f"Erro ao executar procedure: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Erro inesperado ao executar procedure hcd_obtem_dados_conta_coligacao: {e}")
            raise

    def inserir_coligacao(self,
                          nr_interno_conta_in,
                          ie_tipo_guia_in,
                          nm_usuario_original_in,
                          cd_convenio_in,
                          cd_categoria_in,
                          nr_atendimento_in,
                          cd_setor_atendimento_in,
                          dt_entrada_unidade_in,
                          dt_atendimento_in,
                          nr_seq_atepacu_in,
                          nm_usuario_in,
                          cd_material_in,
                          qt_material_in):

        try:
            with self.get_cursor() as cursor:
                nr_seq_item_out = cursor.var(oracledb.DB_TYPE_NUMBER)

                cursor.callproc('hcd_insert_coligacao_conta',
                                [
                                    nr_interno_conta_in,
                                    ie_tipo_guia_in,
                                    nm_usuario_original_in,
                                    cd_convenio_in,
                                    cd_categoria_in,
                                    nr_atendimento_in,
                                    cd_setor_atendimento_in,
                                    dt_entrada_unidade_in,
                                    dt_atendimento_in,
                                    nr_seq_atepacu_in,
                                    nm_usuario_in,
                                    cd_material_in,
                                    qt_material_in,
                                    nr_seq_item_out
                                ])
                self.connection.commit()
                resultado = {
                    'nr_seq_item': nr_seq_item_out.getvalue()
                }
                self.logger.info(f"Item inserido na conta {nr_interno_conta_in}")
                return resultado
        except oracledb.Error as e:
            self.logger.error(f"Erro ao executar procedure hcd_insert_coligacao_conta: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Erro ao inserir material: {e}")
            raise

    def recalcular_conta_paciente(self, nr_seq_conta_in ,nm_usuario_in):

        try:
            with self.get_cursor() as cursor:
                cursor.callproc(
                    'recalcular_conta_paciente',
                    [
                        nr_seq_conta_in,
                        nm_usuario_in             
                    ]
                )
        except oracledb.Error as e:
            self.logger.error(f"Erro ao executar recalcular_conta_paciente: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Erro ao atualizar valor da conta {e}")
            raise   
        
    def recalcular_item_conta(self, nr_seq_item_conta_p, nm_usuario_p):
        try:
            with self.get_cursor() as cursor:
                cursor.callproc(
                    'atualiza_preco_material',
                    [
                        nr_seq_item_conta_p,
                        nm_usuario_p
                    ]
                )
            self.connection.commit()
            self.logger.info(f"Item atualizado na conta. Seq: {nr_seq_item_conta_p}")
        except oracledb.Error as e:
            self.logger.error(f"Erro ao executar recalcular_item_conta: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Erro ao atualizar valor do item: {e}")
            raise   


TASY_DB = OracleDatabase()