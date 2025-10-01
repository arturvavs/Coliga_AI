from model.processador import *
from utils.queries import EVOLUCAO_COLIGACAO
from database.oracle_connection import TASY_DB
from datetime import datetime,date
from utils.filter_evolucoes import seleciona_atendimentos_positivos

db_connection = TASY_DB.connect()

path = os.path.join('data')
file = f"EVOLUCAO_COLIGACAO_" + f"{datetime.today().strftime('%d-%m-%y')}" + ".xlsx"
data = processar_evolucoes_oracle_producao(EVOLUCAO_COLIGACAO)
file_path = path + "/" + file


dados = seleciona_atendimentos_positivos(file_path)

atendimentos = dados['nr_atendimento'].to_list()

datas = [data.to_pydatetime() for data in dados['dt_evolucao']]

executa_conta = False

for i in range(0, len(atendimentos)):
    dados_convenio = TASY_DB.obter_convenio_execucao(atendimentos[i], datas[i])
    dados_conta = TASY_DB.hcd_obtem_dados_conta_coligacao(atendimentos[i],datas[i])
    cd_convenio = dados_convenio['cd_convenio']
    cd_categoria = dados_convenio['cd_categoria']
    ie_tipo_guia = dados_convenio['ie_tipo_guia']
    nr_conta = dados_conta['nr_conta']
    ie_tipo_guia = dados_convenio['ie_tipo_guia']
    cd_convenio = dados_convenio['cd_convenio']
    cd_categoria = dados_convenio['cd_categoria']
    cd_setor_atendimento = dados_conta['cd_setor_atendimento']
    nr_seq_atepacu = dados_conta['nr_seq_atepacu']
    dt_entrada_unidade = dados_conta['dt_entrada_unidade']
    dt_evolucao = datas[i]
    nr_atendimento = atendimentos[i]
    nm_usuario_original = 'ARTUR.VINICIUS'
    nm_usuario = 'ARTUR.VINICIUS'
    cd_material = 52837
    print("#################################################") 
    print(f"Atendimento: {nr_atendimento}")
    print(f"Convênio: {cd_convenio}")
    print(f"Categoria: {cd_categoria}")
    print(f"Tipo de Guia: {ie_tipo_guia}")
    print(f"Conta: {nr_conta}")
    print(f"Periodo Inicial: {dados_conta['dt_periodo_inicial']}")
    print(f"Perido Final: {dados_conta['dt_periodo_final']}")
    print(f"Plano: {dados_conta['cd_plano_convenio']}")
    print(f"Cod. Setor: {cd_setor_atendimento}")
    print(f"Dt. Entrada Unidade: {dt_entrada_unidade}")
    print(f"Dt. Evolucao: {dt_evolucao}")
    print(f"Seq. Pac_Unidade: {nr_seq_atepacu}")

    if executa_conta == True:
        if nr_conta:
            nr_seq_item = TASY_DB.inserir_coligacao(nr_conta,ie_tipo_guia,nm_usuario_original,cd_convenio,cd_categoria,nr_atendimento,cd_setor_atendimento,dt_entrada_unidade,dt_evolucao,nr_seq_atepacu,nm_usuario,cd_material)
            print(f"Nr Seq. Material: {nr_seq_item['nr_seq_item']}")
            TASY_DB.recalcular_conta_paciente(nr_conta,nm_usuario)
        else:
            continue
    else:
        pass
    