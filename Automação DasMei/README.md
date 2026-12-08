# Automação de Emissão de Guias DAS-MEI (PGMEI)

Script em Python desenvolvido para automatizar a consulta, verificação de pendências e emissão em lote de guias de pagamento **DAS (Documento de Arrecadação do Simples Nacional)** para Microempreendedores Individuais (MEI) diretamente no portal PGMEI da Receita Federal.

## Funcionalidades

- **Leitura em Lote:** Importa uma lista de CNPJs a partir de uma planilha Excel
- **Conexão com Navegador Real (CDP):** Conecta-se a uma instância ativa do Google Chrome via *Chrome DevTools Protocol* (porta `9222`), mantendo cookies e sessão para lidar de forma fluida com verificações de segurança (hCaptcha).
- **Comportamento Humanizado:** Simula movimentação gradual de mouse, digitação cadenciada e intervalos aleatórios entre requisições e lotes para evitar bloqueios por *rate limit*.
- **Auditoria de Pendências:** Verifica automaticamente os últimos 6 meses de apuração de cada CNPJ e registra eventuais guias em aberto ou vencidas no arquivo `relatorio_pendencias.txt`.
- **Controle de Retomada (Checkpoint):** Salva os CNPJs já processados em um arquivo de controle (`concluidos_<Mes>_<Ano>.txt`), permitindo interromper e retomar a execução sem duplicar downloads.
- **Organização Automática:** Renomeia e salva os PDFs gerados na pasta `./das_emitidos` seguindo o padrão: `Nome do MEI - Mês Ano - Venc DD-MM-AAAA.pdf`.

## Tecnologias Utilizadas

- **Python 3**
- **Playwright** (automação web via CDP)
- **Pandas** & **OpenPyXL** (leitura e tratamento da planilha Excel)
