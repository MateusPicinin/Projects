import os
import re
import time
import random
import pandas as pd
from playwright.sync_api import sync_playwright

PASTA_DOWNLOADS = os.path.abspath("./das_emitidos")
os.makedirs(PASTA_DOWNLOADS, exist_ok=True)

URL_PGMEI = "https://www8.receita.fazenda.gov.br/SimplesNacional/Aplicacoes/ATSPO/pgmei.app/Identificacao"

MESES_PT = {
    "janeiro": 1, "fevereiro": 2, "março": 3, "marco": 3,
    "abril": 4, "maio": 5, "junho": 6, "julho": 7,
    "agosto": 8, "setembro": 9, "outubro": 10,
    "novembro": 11, "dezembro": 12,
}

STATUS_IGNORAR = (
    "LIQUIDADO",
    "PAGO",
    "A VENCER",
    "NÃO OPTANTE",
    "NAO OPTANTE",
    "BENEFÍCIO",
    "BENEFICIO",
    "ISENTO",
)

def espera_aleatoria(min_seg=1, max_seg=3):
    time.sleep(random.uniform(min_seg, max_seg))

def limpar_nome_arquivo(texto: str) -> str:
    """Remove caracteres proibidos pelo Windows para nomes de arquivos"""
    return re.sub(r'[\\/*?:"<>|]', "", texto).strip()

def registrar_pendencia(cnpj, nome, meses):
    """Salva os meses pendentes em um arquivo de texto para controle posterior"""
    with open("relatorio_pendencias.txt", "a", encoding="utf-8") as f:
        f.write(f"CNPJ: {cnpj} | Nome: {nome} | Pendentes/Vencidos: {', '.join(meses)}\n")

def carregar_concluidos(caminho_controle: str) -> set:
    if not os.path.exists(caminho_controle):
        return set()
    with open(caminho_controle, "r", encoding="utf-8") as f:
        return {linha.strip() for linha in f if linha.strip()}

def marcar_concluido(caminho_controle: str, cnpj_limpo: str):
    with open(caminho_controle, "a", encoding="utf-8") as f:
        f.write(f"{cnpj_limpo}\n")

def esta_nos_ultimos_6_meses(periodo_str: str, mes_ref: str, ano_ref: str) -> bool:
    """Retorna True se o período (ex: 'Outubro/2026') estiver entre 1 e 6 meses antes da referência."""
    try:
        mes_str, ano_str = periodo_str.split("/")
        idx_linha = int(ano_str) * 12 + MESES_PT[mes_str.strip().lower()]
        idx_ref = int(ano_ref) * 12 + MESES_PT[mes_ref.strip().lower()]
        diferenca = idx_ref - idx_linha
        return 1 <= diferenca <= 6
    except (ValueError, KeyError):
        return False

def clicar_como_humano(page, locator):
    """Move o mouse até o elemento antes de clicar para melhorar o score do hCaptcha"""
    try:
        locator.scroll_into_view_if_needed()
        box = locator.bounding_box()
        if box:
            x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
            y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
            page.mouse.move(x, y, steps=random.randint(8, 18))
            espera_aleatoria(0.3, 0.8)
    except Exception:
        pass
    locator.click()

def encerrar_sessao_pagina(page):
    """Clica em 'Sair' no PGMEI para encerrar a sessão do CNPJ mantendo a mesma aba e cookies do hCaptcha"""
    try:
        btn_sair = page.locator("a:has-text('Sair'), button:has-text('Sair')").first
        if btn_sair.count() > 0 and btn_sair.is_visible():
            btn_sair.click(timeout=5000)
            page.wait_for_load_state("domcontentloaded", timeout=10000)
            espera_aleatoria(1, 2)
    except Exception:
        pass

def emitir_das_mei(page, cnpj: str, mes_apuracao: str, ano_calendario: str) -> bool:
    cnpj_limpo = "".join(filter(str.isdigit, str(cnpj))).zfill(14)
    max_tentativas = 3
    pendencia_registrada = False

    for tentativa in range(1, max_tentativas + 1):
        try:
            print(f"\nProcessando CNPJ: {cnpj_limpo} para {mes_apuracao}/{ano_calendario} (Tentativa {tentativa}/{max_tentativas})...")

            page.goto(URL_PGMEI, wait_until="domcontentloaded", timeout=60000)
            espera_aleatoria(3, 5)

            # 1. Preenchimento do CNPJ
            campo_cnpj = page.locator("input[name='cnpj']")
            campo_cnpj.wait_for(state="visible", timeout=30000)
            clicar_como_humano(page, campo_cnpj)
            campo_cnpj.fill("")
            campo_cnpj.press_sequentially(cnpj_limpo, delay=random.randint(120, 220))

            espera_aleatoria(2, 4)
            btn_submit = page.locator("button[type='submit']").first
            clicar_como_humano(page, btn_submit)

            # 2. Acesso à opção de emissão (com pausa manual se o hCaptcha travar)
            btn_emitir = page.locator("text=Emitir Guia de Pagamento (DAS)").first
            try:
                btn_emitir.wait_for(state="visible", timeout=25000)
            except Exception:
                print(f"\n⚠️ [TRAVADO] O PGMEI/hCaptcha segurou o envio do CNPJ {cnpj_limpo}.")
                print("   -> No Chrome, aguarde ou resolva o captcha se aparecer (ou dê F5 após 1-2 min).")
                input("   -> Aperte ENTER aqui no terminal quando quiser continuar...")
                if not btn_emitir.is_visible():
                    raise Exception("Página de emissão ainda não abriu após a pausa manual.")

            espera_aleatoria(1, 2)
            btn_emitir.click()

            page.wait_for_load_state("domcontentloaded")
            espera_aleatoria(2, 3)

            # --- Extração do Nome do MEI ---
            nome_mei = f"MEI_{cnpj_limpo}"
            try:
                elemento_nome = page.locator("text=Nome:").first
                if elemento_nome.count() > 0:
                    texto_cabecalho = elemento_nome.locator("..").text_content()
                    if "Nome:" in texto_cabecalho:
                        nome_extraido = texto_cabecalho.split("Nome:")[1].strip()
                        nome_extraido = nome_extraido.split("\n")[0].strip()
                        if nome_extraido:
                            nome_mei = limpar_nome_arquivo(nome_extraido)
            except Exception:
                pass

            # 3. Seleção do Ano-Calendário
            campo_ano = page.locator("select").first
            campo_ano.wait_for(state="visible", timeout=30000)
            campo_ano.select_option(value=ano_calendario)

            espera_aleatoria(1, 2)

            btn_continuar = page.locator("button:has-text('OK'), button:has-text('Continuar'), input[type='submit']").first
            btn_continuar.click()

            # 4. Verificações na tabela
            page.wait_for_selector("table", timeout=30000)
            texto_mes_ano = f"{mes_apuracao}/{ano_calendario}"

            # --- Escaneia somente os últimos 6 meses para achar pendências ---
            meses_pendentes = []
            linhas_tabela = page.locator("table tr")

            for i in range(1, linhas_tabela.count()):
                linha_atual = linhas_tabela.nth(i)
                texto_linha_bruto = linha_atual.text_content() or ""
                texto_linha_upper = texto_linha_bruto.upper()

                match_periodo = re.search(
                    r"(Janeiro|Fevereiro|Março|Marco|Abril|Maio|Junho|Julho|Agosto|Setembro|Outubro|Novembro|Dezembro)/\d{4}",
                    texto_linha_bruto,
                    re.IGNORECASE,
                )
                if not match_periodo:
                    continue

                periodo_linha = match_periodo.group(0)

                if not esta_nos_ultimos_6_meses(periodo_linha, mes_apuracao, ano_calendario):
                    continue

                if any(status in texto_linha_upper for status in STATUS_IGNORAR):
                    continue

                checkbox = linha_atual.locator("input[type='checkbox']")
                if checkbox.count() > 0 and checkbox.first.is_enabled():
                    meses_pendentes.append(periodo_linha)

            if meses_pendentes and not pendencia_registrada:
                print(f" ⚠️ [ALERTA] ATENÇÃO! O CNPJ possui pendências nos últimos 6 meses: {', '.join(meses_pendentes)}")
                registrar_pendencia(cnpj_limpo, nome_mei, meses_pendentes)
                pendencia_registrada = True
            # -----------------------------------------------------------------

            linha_mes = page.locator(f"tr:has-text('{texto_mes_ano}')")

            if linha_mes.count() > 0:
                texto_linha = linha_mes.text_content().upper()
                if "LIQUIDADO" in texto_linha or "PAGO" in texto_linha:
                    print(f"[OK] A guia de {texto_mes_ano} já consta como PAGA (Liquidada). Pulando...")
                    encerrar_sessao_pagina(page)
                    return True

                checkbox_periodo = linha_mes.locator("input[type='checkbox']")
                if checkbox_periodo.count() == 0 or not checkbox_periodo.first.is_enabled():
                    print(f"[AVISO] O botão de seleção da guia de {texto_mes_ano} está indisponível. Pulando...")
                    encerrar_sessao_pagina(page)
                    return True

                # --- Extração da Data de Vencimento ---
                data_vencimento = ""
                try:
                    celulas = linha_mes.locator("td")
                    for i in range(celulas.count()):
                        texto_celula = celulas.nth(i).text_content().strip()
                        if re.match(r'^\d{2}/\d{2}/\d{4}$', texto_celula):
                            data_vencimento = texto_celula.replace("/", "-")
                            break
                except Exception:
                    pass

                checkbox_periodo.first.scroll_into_view_if_needed()
                checkbox_periodo.first.check()
                espera_aleatoria(1, 2)

                btn_apurar = page.locator("button:has-text('Apurar/Gerar DAS'), a:has-text('Apurar/Gerar DAS')").first
                btn_apurar.scroll_into_view_if_needed()
                btn_apurar.click()

                # 5. Processamento e download do PDF
                print("   -> Aguardando a Receita Federal processar o PDF...")
                page.wait_for_url("**/gerarDas**", timeout=60000)
                page.wait_for_load_state("domcontentloaded")
                espera_aleatoria(2, 4)

                if not data_vencimento:
                    try:
                        texto_tela_final = page.locator("table").text_content()
                        datas_encontradas = re.findall(r'\d{2}/\d{2}/\d{4}', texto_tela_final)
                        if datas_encontradas:
                            data_vencimento = datas_encontradas[-1].replace("/", "-")
                    except Exception:
                        pass

                btn_imprimir = page.locator("a, button").filter(has_text="Imprimir/Visualizar PDF").first
                btn_imprimir.wait_for(state="visible", timeout=60000)
                espera_aleatoria(1, 2)

                with page.expect_download(timeout=60000) as download_info:
                    btn_imprimir.click()

                download = download_info.value

                venc_str = f" - Venc {data_vencimento}" if data_vencimento else ""
                nome_arquivo_final = f"{nome_mei} - {mes_apuracao} {ano_calendario}{venc_str}.pdf"
                caminho_final = os.path.join(PASTA_DOWNLOADS, nome_arquivo_final)

                download.save_as(caminho_final)
                print(f"[OK] DAS salvo com sucesso como: {nome_arquivo_final}")
            else:
                print(f"[AVISO] Mês {texto_mes_ano} não encontrado na tabela para o CNPJ {cnpj_limpo}")

            encerrar_sessao_pagina(page)
            return True

        except Exception as e:
            print(f"[AVISO] Falha na tentativa {tentativa}: {str(e)}")

            if tentativa == max_tentativas:
                screenshot_path = f"erro_{cnpj_limpo}.png"
                try:
                    page.screenshot(path=screenshot_path)
                except Exception:
                    pass
                print(f"[ERRO] Limite de tentativas atingido para o CNPJ {cnpj_limpo}. Print salvo em: {screenshot_path}")
            else:
                pausa_erro = random.randint(30, 45)
                print(f"   -> Aguardando {pausa_erro}s antes de tentar novamente...")
                time.sleep(pausa_erro)

    return False

def processar_planilha(caminho_excel: str, mes: str, ano: str):
    df = pd.read_excel(caminho_excel, dtype={"CNPJ": str})
    caminho_controle = f"concluidos_{mes}_{ano}.txt"
    concluidos = carregar_concluidos(caminho_controle)

    if not os.path.exists("relatorio_pendencias.txt"):
        with open("relatorio_pendencias.txt", "w", encoding="utf-8") as f:
            f.write("--- Relatório de Pendências Verificadas ---\n\n")

    with sync_playwright() as p:
        print("A conectar ao Google Chrome real (Porta 9222)...")
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
        except Exception:
            print("ERRO: O Chrome não está aberto na porta 9222.")
            return

        context = browser.contexts[0]
        page = context.new_page()
        cnpjs = list(df["CNPJ"].dropna())
        processados_nesta_execucao = 0

        try:
            for cnpj in cnpjs:
                cnpj_limpo = "".join(filter(str.isdigit, str(cnpj))).zfill(14)

                if cnpj_limpo in concluidos:
                    print(f"[PULADO] CNPJ {cnpj_limpo} já foi processado anteriormente.")
                    continue

                sucesso = emitir_das_mei(page, cnpj=cnpj_limpo, mes_apuracao=mes, ano_calendario=ano)
                if sucesso:
                    marcar_concluido(caminho_controle, cnpj_limpo)
                    concluidos.add(cnpj_limpo)

                processados_nesta_execucao += 1

                if processados_nesta_execucao % 5 == 0:
                    pausa_lote = random.randint(120, 180)
                    print(f"\n[PAUSA] {processados_nesta_execucao} CNPJs processados. Aguardando {pausa_lote}s para evitar bloqueio do IP...")
                    time.sleep(pausa_lote)
                else:
                    pausa_cnpj = random.randint(20, 35)
                    print(f"   -> Aguardando {pausa_cnpj}s antes do próximo CNPJ...")
                    time.sleep(pausa_cnpj)
        finally:
            try:
                page.close()
            except Exception:
                pass

        print("\nProcessamento da lista concluído!")
        print("Verifique o arquivo 'relatorio_pendencias.txt' para checar CNPJs com guias atrasadas.")

if __name__ == "__main__":
    nome_planilha = "cnpjs.xlsx.xlsx" if os.path.exists("cnpjs.xlsx.xlsx") else "cnpjs.xlsx"
    processar_planilha(nome_planilha, mes="Novembro", ano="2026")