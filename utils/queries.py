EVOLUCAO_COLIGACAO = '''
SELECT 
        A.NR_ATENDIMENTO,
        A.CD_EVOLUCAO,
        A.DT_LIBERACAO AS DT_EVOLUCAO,
        DS_EVOLUCAO
FROM 
    EVOLUCAO_PACIENTE A, 
    ATENDIMENTO_PACIENTE B,
    TIPO_EVOLUCAO C,
    SETOR_ATENDIMENTO D
    WHERE 1=1
    AND A.CD_SETOR_ATENDIMENTO = D.CD_SETOR_ATENDIMENTO
    AND A.NR_ATENDIMENTO = B.NR_ATENDIMENTO
    AND A.IE_SITUACAO = 'A'
    AND A.IE_EVOLUCAO_CLINICA = C.CD_TIPO_EVOLUCAO
    AND C.CD_TIPO_EVOLUCAO IN ('ENF','EM','EFM','EFR')
    AND B.IE_TIPO_ATENDIMENTO = 1
    AND B.NR_ATENDIMENTO_MAE IS NULL
    --AND A.DT_LIBERACAO BETWEEN TO_DATE(TO_CHAR(SYSDATE-1,'dd/mm/yyyy')||'00:00:00','dd/mm/yyyy hh24:mi:ss') AND TO_DATE(TO_CHAR(SYSDATE-1,'dd/mm/yyyy')||'23:59:59','dd/mm/yyyy hh24:mi:ss')
    AND A.DT_LIBERACAO BETWEEN TRUNC(SYSDATE-1) AND TRUNC(SYSDATE)-1/86400
    --AND D.CD_SETOR_ATENDIMENTO IN (121,301)
    AND D.CD_CLASSIF_SETOR IN (4)
    --AND OBTER_SE_ATEND_RN(B.NR_ATENDIMENTO) = 'N'
    --AND B.DT_ALTA IS NULL
'''

EVOLUCOES_POSITIVAS = '''
WITH evolucoes_positivas AS (
    SELECT
        x.cd_evolucao,
        x.nr_atendimento,
        x.dt_evolucao,
        x.texto_evolucao
    FROM 
        dataframe x
    WHERE x.resultado_aspiracao = 'SIM'
    )
SELECT
    a.cd_evolucao,
    a.nr_atendimento,
    a.dt_evolucao,
    a.texto_evolucao,

FROM 
    evolucoes_positivas a
WHERE 1=1
AND a.dt_evolucao = (SELECT MIN(y.dt_evolucao) from evolucoes_positivas y where y.nr_atendimento = a.nr_atendimento)


'''