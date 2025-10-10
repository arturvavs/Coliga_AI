from model.processador import *
from utils.queries import EVOLUCAO_COLIGACAO
from database.oracle_connection import TASY_DB
from datetime import datetime, date, timedelta
from services.services import filtra_atendimentos_positivos, carrega_arquivo
import warnings

warnings.filterwarnings("ignore")

yesterday = (date.today() - timedelta(days=1)).strftime('%d-%m-%y')
today = date.today().strftime('%d-%m-%y')

data = processar_evolucoes_oracle_producao(EVOLUCAO_COLIGACAO)
arquivo_dados_modelo = carrega_arquivo(
    file_name='EVOLUCAO_COLIGACAO_',
    file_folder='data',
    file_extension='.xlsx',
    date=today
)
evolucoes_positivas = filtra_atendimentos_positivos(arquivo_dados_modelo)

dados_inseridos = []
dados_nao_inseridos = []
dados_erros = []
executa_conta = False

for i, row in evolucoes_positivas.iterrows():
    nr_atendimento = row['nr_atendimento']
    cd_evolucao = row['cd_evolucao']
    dt_evolucao = row['dt_evolucao']
    ds_evolucao = row['texto_evolucao']
    nm_usuario_original = 'TASY'
    nm_usuario = 'TASY'
    cd_material = 52837

    try:
        dados_convenio = TASY_DB.obter_convenio_execucao(row['nr_atendimento'], row['dt_evolucao'])
        cd_convenio = dados_convenio['cd_convenio']
        cd_categoria = dados_convenio['cd_categoria']
        ie_tipo_guia = dados_convenio['ie_tipo_guia']
    except Exception as e:
        dados_erros.append({
            'cd_evolucao': cd_evolucao,
            'nr_atendimento': nr_atendimento,
            'dt_conta': dt_evolucao,
            'ds_evolucao': ds_evolucao,
            'motivo': 'Erro ao obter convênio execução'
        })
        continue

    try:
        dados_conta = TASY_DB.hcd_obtem_dados_conta_coligacao(
            row['nr_atendimento'], row['dt_evolucao'], cd_item_p=cd_material
        )
        cd_plano_convenio = dados_conta['cd_plano_convenio']
        ds_convenio = dados_conta['ds_convenio']
        nr_conta = dados_conta['nr_conta']
        qt_existente = dados_conta['qt_item_conta']
        dt_periodo_inicial = dados_conta['dt_periodo_inicial']
        dt_periodo_final = dados_conta['dt_periodo_final']
        cd_setor_atendimento = dados_conta['cd_setor_atendimento']
        nr_seq_atepacu = dados_conta['nr_seq_atepacu']
        dt_entrada_unidade = dados_conta['dt_entrada_unidade']
    except Exception as e:
        dados_erros.append({
            'cd_evolucao': cd_evolucao,
            'nr_atendimento': nr_atendimento,
            'dt_conta': dt_evolucao,
            'ds_evolucao': ds_evolucao,
            'motivo': 'Erro ao obter dados da conta'
        })
        continue

    print("#################################################") 
    print(f"Atendimento: {nr_atendimento}")
    print(f"Cod. Convênio: {cd_convenio}")
    print(f"Convênio: {ds_convenio}")
    print(f"Categoria: {cd_categoria}")
    print(f"Tipo de Guia: {ie_tipo_guia}")
    print(f"Conta: {nr_conta}")
    print(f"Qtd. Item: {qt_existente}")
    print(f"Periodo Inicial: {dt_periodo_inicial}")
    print(f"Perido Final: {dt_periodo_final}")
    print(f"Plano: {cd_plano_convenio}")
    print(f"Cod. Setor: {cd_setor_atendimento}")
    print(f"Seq. Pac_Unidade: {nr_seq_atepacu}")
    print(f"Dt. Entrada Unidade: {dt_entrada_unidade}")
    print(f"Dt. Evolucao: {dt_evolucao}")
    print(f"Cod. Evolucao: {cd_evolucao}")

    if not nr_conta:
        continue  # Se não há conta, passa para o próximo registro

    qt_total = 2
    qt_restante = qt_total - qt_existente  # evita erro se qt_existente for None

    try:
        if qt_restante <= 0:
            # Item já existe na conta, apenas registra
            dados_nao_inseridos.append({
                'cd_evolucao': cd_evolucao,
                'nr_atendimento': nr_atendimento,
                'nr_conta': nr_conta,
                'ds_convenio': ds_convenio,
                'dt_conta': dt_evolucao,
                'qt_conta': qt_existente,
                'ds_evolucao': ds_evolucao
            })
            continue

        # Se permitido, insere o item na conta
        if executa_conta:
            nr_seq_item = TASY_DB.inserir_coligacao(
                nr_conta,
                ie_tipo_guia,
                nm_usuario_original,
                cd_convenio,
                cd_categoria,
                nr_atendimento,
                cd_setor_atendimento,
                dt_entrada_unidade,
                dt_evolucao,
                nr_seq_atepacu,
                nm_usuario,
                cd_material,
                qt_restante
            )
            print(f"Nr Seq. Material: {nr_seq_item['nr_seq_item']}")
            TASY_DB.recalcular_item_conta(nr_seq_item['nr_seq_item'], nm_usuario)

        # Registro da inserção ou simulação
        dados_inseridos.append({
            'cd_evolucao': cd_evolucao,
            'dt_evolucao': dt_evolucao,
            'nr_atendimento': nr_atendimento,
            'ds_convenio': ds_convenio,
            'nr_conta': nr_conta,
            'dt_conta': dt_evolucao,
            'qt_inserido': qt_restante,
            'ds_evolucao': ds_evolucao
        })

    except Exception as e:
        dados_erros.append({
            'cd_evolucao': cd_evolucao,
            'nr_atendimento': nr_atendimento,
            'dt_conta': dt_evolucao,
            'ds_evolucao': ds_evolucao,
            'motivo': f'Erro ao inserir item em conta: {str(e)}'
        })
        continue
    
df_inseridos = pd.DataFrame(dados_inseridos)
df_erros = pd.DataFrame(dados_erros)
df_nao_inseridos = pd.DataFrame(dados_nao_inseridos)
    
dir_path = os.path.join('data/log_insercao')
file_inseridos = "ITENS_INSERIDOS_" + f"{datetime.today().strftime('%d-%m-%y')}" + ".xlsx"
file_nao_inseridos = "ITENS_NAO_INSERIDOS_" + f"{datetime.today().strftime('%d-%m-%y')}" + ".xlsx"
file_erros = "LOG_ERROS_" + f"{datetime.today().strftime('%d-%m-%y')}" + ".xlsx"


file_path_inseridos = dir_path + "/" + file_inseridos
file_path_nao_inseridos = dir_path + "/" + file_nao_inseridos
file_erros_path = dir_path + "/" + file_erros

print(f"Total inserções: {df_inseridos.shape[0]}")

if not df_erros.empty:
    df_erros.to_excel(file_erros_path,index=False)
if not df_inseridos.empty:
    df_inseridos.to_excel(file_path_inseridos,index=False)
if not df_nao_inseridos.empty:
    df_nao_inseridos.to_excel(file_path_nao_inseridos,index=False)
    