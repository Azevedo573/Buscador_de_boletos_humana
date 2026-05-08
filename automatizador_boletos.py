"""
Automatizador de Download de Boletos - Humana Saúde
Script para automatizar o login e download de boletos de todos os contratos
Fluxo: Login → Clicar Contrato → Boletos → Relação boletos → Expandir → Imprimir Boleto
Boletos são agrupados por data de vencimento
"""

import json
import time
import os
from pathlib import Path
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import logging
import requests
import sys

# Limpar configuração padrão do logging
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# Configurar logging apenas uma vez
logger = logging.getLogger(__name__)
logger.handlers.clear()
logger.propagate = False

# Criar handler personalizado com flush automático
class FlushingStreamHandler(logging.StreamHandler):
    def emit(self, record):
        super().emit(record)
        self.flush()

# Adicionar handler
handler = FlushingStreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('%(message)s'))
logger.addHandler(handler)
logger.setLevel(logging.INFO)


class AutomatizadorBoletos:
    def __init__(self, config_path='config.json'):
        """Inicializa o automatizador com configurações"""
        self.config = self._carregar_config(config_path)
        self.driver = None
        self.wait = None
        self.pasta_extracao = None  # Será criada com a data de execução
        self.relatorio = {
            'data_extracao': None,
            'contratos_processados': 0,
            'boletos_totais': 0,
            'boletos_sucesso': 0,
            'boletos_erro': 0,
            'detalhes': []  # Lista de detalhes de cada boleto
        }
        
    def _carregar_config(self, config_path):
        """Carrega configurações do arquivo JSON"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            logger.info(f"Configurações carregadas de {config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Arquivo de configuração {config_path} não encontrado!")
            raise
        except json.JSONDecodeError:
            logger.error(f"Erro ao decodificar JSON em {config_path}")
            raise
    
    def _criar_pasta_extracao(self):
        """Cria pasta de extração com data atual"""
        try:
            # Obter data atual no formato DD-MM-YYYY (sem barras para compatibilidade com Windows)
            data_atual = datetime.now().strftime("%d-%m-%Y")
            self.relatorio['data_extracao'] = data_atual
            
            # Criar caminho da pasta de extração
            pasta_downloads = Path(self.config['pasta_downloads'])
            pasta_boletos_humana = pasta_downloads / "Boletos Humana"
            self.pasta_extracao = pasta_boletos_humana / f"Extração {data_atual}"
            
            # Criar pasta se não existir
            self.pasta_extracao.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"Pasta de extração criada: {self.pasta_extracao}")
            return True
        except Exception as e:
            logger.error(f"Erro ao criar pasta de extração: {e}")
            return False
            return False
    
    def _inicializar_driver(self):
        """Inicializa o driver do Selenium"""
        try:
            options = Options()
            options.add_argument('--start-maximized')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Configurar preferências de download
            # Usar pasta de extração como diretório de download
            pasta_download = str(self.pasta_extracao) if self.pasta_extracao else self.config['pasta_downloads']
            prefs = {
                "download.default_directory": pasta_download,
                "download.prompt_for_download": False,
                "profile.default_content_settings.popups": 0
            }
            options.add_experimental_option("prefs", prefs)
            
            self.driver = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=options
            )
            
            # Maximizar a janela do navegador
            self.driver.maximize_window()
            
            self.wait = WebDriverWait(self.driver, self.config['timeout'])
            logger.info("Driver inicializado com sucesso")
            return True
        except Exception as e:
            logger.error(f"Erro ao inicializar driver: {e}")
            return False
    
    def _gerar_relatorio(self):
        """Gera relatório de extração em arquivo TXT"""
        try:
            # Adicionar contadores finais
            self.relatorio['contratos_processados'] = len(set(d['contrato'] for d in self.relatorio['detalhes']))
            self.relatorio['boletos_totais'] = self.relatorio['boletos_sucesso'] + self.relatorio['boletos_erro']
            
            # Criar caminho do arquivo de relatório
            arquivo_relatorio = self.pasta_extracao / "RELATORIO_EXTRACAO.txt"
            
            # Construir conteúdo do relatório
            conteudo = []
            conteudo.append("=" * 80)
            conteudo.append("RELATÓRIO DE EXTRAÇÃO DE BOLETOS - HUMANA SAÚDE")
            conteudo.append("=" * 80)
            conteudo.append("")
            conteudo.append(f"Data da Extração: {self.relatorio['data_extracao']}")
            conteudo.append(f"Hora: {datetime.now().strftime('%H:%M:%S')}")
            conteudo.append("")
            conteudo.append("-" * 80)
            conteudo.append("RESUMO EXECUTIVO")
            conteudo.append("-" * 80)
            conteudo.append(f"Contratos Processados: {self.relatorio['contratos_processados']}")
            conteudo.append(f"Boletos Totais: {self.relatorio['boletos_totais']}")
            conteudo.append(f"✓ Boletos com Sucesso: {self.relatorio['boletos_sucesso']}")
            conteudo.append(f"✗ Boletos com Erro: {self.relatorio['boletos_erro']}")
            
            if self.relatorio['boletos_totais'] > 0:
                taxa_sucesso = (self.relatorio['boletos_sucesso'] / self.relatorio['boletos_totais']) * 100
                conteudo.append(f"Taxa de Sucesso: {taxa_sucesso:.1f}%")
            
            conteudo.append("")
            conteudo.append("-" * 80)
            conteudo.append("DETALHES DOS BOLETOS")
            conteudo.append("-" * 80)
            conteudo.append("")
            
            # Agrupar por status
            boletos_sucesso = [d for d in self.relatorio['detalhes'] if d['status'] == 'SUCESSO']
            boletos_erro = [d for d in self.relatorio['detalhes'] if d['status'] == 'ERRO']
            
            # Listar sucessos
            if boletos_sucesso:
                conteudo.append(f"\n✓ BOLETOS EXTRAÍDOS COM SUCESSO ({len(boletos_sucesso)})")
                conteudo.append("-" * 80)
                for i, boleto in enumerate(boletos_sucesso, 1):
                    conteudo.append(f"\n  [{i}] Boleto ID: {boleto['boleto_id']}")
                    conteudo.append(f"      Contrato: {boleto['contrato']}")
                    conteudo.append(f"      Vencimento: {boleto['vencimento']}")
                    conteudo.append(f"      Situação: {boleto['situacao']}")
                    conteudo.append(f"      Arquivo: {boleto['arquivo']}")
            
            # Listar erros
            if boletos_erro:
                conteudo.append(f"\n\n✗ BOLETOS COM ERRO ({len(boletos_erro)})")
                conteudo.append("-" * 80)
                for i, boleto in enumerate(boletos_erro, 1):
                    conteudo.append(f"\n  [{i}] Boleto ID: {boleto['boleto_id']}")
                    conteudo.append(f"      Contrato: {boleto['contrato']}")
                    conteudo.append(f"      Vencimento: {boleto['vencimento']}")
                    conteudo.append(f"      Situação: {boleto['situacao']}")
                    conteudo.append(f"      Erro: {boleto['erro']}")
            
            conteudo.append("\n\n" + "=" * 80)
            conteudo.append("FIM DO RELATÓRIO")
            conteudo.append("=" * 80)
            
            # Escrever relatório em TXT
            with open(arquivo_relatorio, 'w', encoding='utf-8') as f:
                f.write("\n".join(conteudo))
            
            # Exibir resumo no log
            logger.info("\n" + "=" * 74)
            logger.info("RESUMO DA EXTRAÇÃO")
            logger.info("=" * 74)
            logger.info(f"Data da Extração: {self.relatorio['data_extracao']}")
            logger.info(f"Contratos Processados: {self.relatorio['contratos_processados']}")
            logger.info(f"Boletos Totais: {self.relatorio['boletos_totais']}")
            logger.info(f"✓ Boletos com Sucesso: {self.relatorio['boletos_sucesso']}")
            logger.info(f"✗ Boletos com Erro: {self.relatorio['boletos_erro']}")
            logger.info(f"Relatório salvo em: {arquivo_relatorio}")
            logger.info("=" * 74 + "\n")
            
            # Exibir detalhes de erros se houver
            if self.relatorio['boletos_erro'] > 0:
                logger.info("\n--- DETALHES DE ERROS ---")
                for detalhe in self.relatorio['detalhes']:
                    if detalhe['status'] == 'ERRO':
                        logger.info(f"• Boleto {detalhe['boleto_id']} - Contrato {detalhe['contrato']}: {detalhe['erro']}")
            
            return True
        except Exception as e:
            logger.error(f"Erro ao gerar relatório: {e}")
            return False
    
    def _fazer_login(self):
        """Realiza o login no portal"""
        try:
            logger.info("Acessando portal...")
            self.driver.get(self.config['url_base'])
            time.sleep(6)
            
            logger.info("Preenchendo credenciais...")
            
            # Tentar encontrar campo de usuario (name=operador)
            try:
                campo_usuario = self.wait.until(EC.presence_of_element_located((By.NAME, "operador")))
                logger.info("Campo usuario encontrado por NAME operador")
            except:
                logger.info("Tentando encontrar campo usuario por ID...")
                campo_usuario = self.wait.until(EC.presence_of_element_located((By.ID, "operador")))
                logger.info("Campo usuario encontrado por ID operador")
            
            # Tentar encontrar campo de senha
            try:
                campo_senha = self.driver.find_element(By.NAME, "senha")
                logger.info("Campo senha encontrado por NAME")
            except:
                logger.info("Tentando encontrar campo senha por ID...")
                campo_senha = self.driver.find_element(By.ID, "senha")
                logger.info("Campo senha encontrado por ID")
            
            # Preencher campos
            logger.info(f"Preenchendo usuario: {self.config['usuario']}")
            campo_usuario.clear()
            campo_usuario.send_keys(self.config['usuario'])
            time.sleep(1)
            
            logger.info("Preenchendo senha...")
            campo_senha.clear()
            campo_senha.send_keys(self.config['senha'])
            time.sleep(1)
            
            logger.info("Clicando botao de login...")
            try:
                botao_login = self.driver.find_element(By.ID, "entrar")
                logger.info("Botao de login encontrado por ID")
            except:
                logger.info("Tentando encontrar botao por XPATH...")
                botao_login = self.driver.find_element(By.XPATH, "//button[@type='button'][@onclick='efetuaLogin();']")
            botao_login.click()
            
            time.sleep(6)
            logger.info("Login realizado com sucesso")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao fazer login: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False
    
    def _obter_contratos(self):
        """Obtém lista de todos os contratos disponíveis"""
        try:
            logger.info("Obtendo lista de contratos...")
            
            # Procurar por todas as linhas da tabela de contratos
            linhas = self.driver.find_elements(By.XPATH, "//tr")
            
            contratos = []
            for linha in linhas:
                try:
                    colunas = linha.find_elements(By.XPATH, ".//td")
                    
                    # Tabela tem: ícone | Código | CNPJ | Nome | ... | Possui Boletos
                    if len(colunas) >= 8:
                        codigo = colunas[1].text.strip()
                        nome = colunas[3].text.strip()
                        
                        # Validar se tem dados
                        if codigo and nome and len(codigo) > 2:
                            contratos.append({
                                'codigo': codigo,
                                'nome': nome
                            })
                except:
                    pass
            
            logger.info(f"Total de {len(contratos)} contratos encontrados")
            return contratos
            
        except Exception as e:
            logger.error(f"Erro ao obter contratos: {e}")
            return []
    
    def _clicar_contrato(self, codigo_contrato):
        """Clica em um contrato específico"""
        try:
            # Procurar a linha do contrato pelo código
            xpath = f"//tr[contains(., '{codigo_contrato}')]"
            linha_contrato = self.driver.find_element(By.XPATH, xpath)
            
            # Clicar na linha
            linha_contrato.click()
            logger.info(f"Contrato {codigo_contrato} clicado")
            time.sleep(2)
            return True
            
        except Exception as e:
            logger.error(f"Erro ao clicar no contrato {codigo_contrato}: {e}")
            return False
    
    def _acessar_menu_boletos(self):
        """Acessa o menu de Boletos"""
        try:
            logger.info("Acessando menu Boletos...")
            
            # Procurar e clicar no menu Boletos
            menu_boletos = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Boletos')]"))
            )
            menu_boletos.click()
            time.sleep(1)
            logger.info("Menu Boletos clicado")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao acessar menu Boletos: {e}")
            return False
    
    def _acessar_relacao_boletos(self):
        """Acessa a relação de boletos"""
        try:
            logger.info("Acessando Relação de boletos...")
            
            # Procurar e clicar em "Relação boletos"
            relacao_boletos = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Relação boletos')]"))
            )
            relacao_boletos.click()
            logger.info("Relação de boletos clicada")
            
            # Aguardar 10 segundos para a página carregar
            logger.info("Aguardando 10 segundos para a página carregar...")
            time.sleep(10)
            logger.info("Página carregada")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao acessar Relação de boletos: {e}")
            return False
    
    def _expandir_boletos(self):
        """Expande os boletos clicando no ícone de expandir"""
        try:
            logger.info("Expandindo boletos...")
            
            # Procurar pelo ícone de expandir
            icone_expandir = self.driver.find_element(
                By.XPATH,
                "//i[@id='icon-button-change'] | //i[contains(@class, 'fa-minus-circle')] | //*[@id='icon-button-change']"
            )
            
            # Clicar no ícone
            icone_expandir.click()
            logger.info("Ícone de expandir clicado")
            time.sleep(1)
            return True
            
        except Exception as e:
            logger.warning(f"Erro ao expandir boletos: {e}")
            # Não é erro crítico
    
    def _extrair_datas_e_situacao(self):
        """Extrai as datas de vencimento e situacao de todos os boletos da tabela"""
        try:
            boletos_info = {}
            
            # Aguardar um pouco para garantir que a tabela foi renderizada
            time.sleep(1)
            
            # Procurar por todos os elementos <p class="respo"> que contém as datas
            # A data de vencimento fica em: //*[@id="row-doc..."]/div[1]/div/div[2]/p[@class='respo']
            elementos_data = self.driver.find_elements(By.XPATH, "//p[@class='respo']")
            
            logger.info(f"Encontrados {len(elementos_data)} elementos de data")
            
            indice_boleto = 0
            for i, elemento in enumerate(elementos_data):
                try:
                    texto = elemento.text.strip()
                    
                    # Verificar se é uma data no formato DD/MM/YYYY
                    if len(texto) >= 10 and '/' in texto:
                        data_str = texto[:10]
                        try:
                            dia, mes, ano = data_str.split('/')
                            if 1 <= int(dia) <= 31 and 1 <= int(mes) <= 12 and len(ano) == 4:
                                # Procurar pela situação do boleto
                                # A situação está na mesma linha, alguns divs acima
                                try:
                                    # Procurar elemento pai com id="row-doc..."
                                    row_element = elemento.find_element(By.XPATH, "./ancestor::div[@id]")
                                    row_id = row_element.get_attribute('id')
                                    
                                    # Procurar pela situação dentro desta linha
                                    # Situação está em um elemento com classe ou texto específico
                                    situacao_element = row_element.find_elements(By.XPATH, ".//*[contains(text(), 'Vencido') or contains(text(), 'Em aberto')]")
                                    
                                    if situacao_element:
                                        texto_situacao = situacao_element[0].text.strip()
                                        situacao = "vencido" if "Vencido" in texto_situacao else "em_aberto"
                                    else:
                                        situacao = "em_aberto"  # padrão
                                    
                                except:
                                    situacao = "em_aberto"  # padrão se não encontrar
                                
                                boletos_info[indice_boleto] = {
                                    'data': data_str,
                                    'situacao': situacao
                                }
                                logger.info(f"  Boleto {indice_boleto+1}: Data = {data_str}, Situacao = {situacao}")
                                indice_boleto += 1
                                continue
                        except:
                            pass
                    
                    # Se chegou aqui, é um elemento mas sem data válida
                    logger.debug(f"Elemento {i} não contém data válida: {texto}")
                
                except Exception as e:
                    logger.debug(f"Erro ao processar elemento {i}: {e}")
            
            logger.info(f"Total de boletos extraídos: {len(boletos_info)}")
            return boletos_info
            
        except Exception as e:
            logger.warning(f"Erro ao extrair datas e situacao: {e}")
            return {}
    
    def _voltar_pagina_contratos(self):
        """Volta para a página de contratos (Principal)"""
        try:
            logger.info("Voltando para página de contratos...")
            
            # Procurar e clicar em "Principal"
            link_principal = self.driver.find_element(By.XPATH, "//a[contains(text(), 'Principal')]")
            link_principal.click()
            logger.info("Link Principal clicado")
            time.sleep(3)
            logger.info("Voltado para página de contratos")
            return True
            
        except:
            # Se não conseguir clicar em Principal, tenta voltar com o navegador
            try:
                self.driver.back()
                time.sleep(2)
            except:
                pass
    
    def _baixar_boletos(self, contrato_codigo):
        """Baixa todos os boletos disponíveis agrupados por data de vencimento"""
        try:
            logger.info(f"Procurando boletos para contrato: {contrato_codigo}")
            
            boletos_baixados = 0
            
            # Extrair datas e situacao de todos os boletos APÓS expandir
            boletos_info = self._extrair_datas_e_situacao()
            
            # Procurar por todos os botões de impressão (fa-print)
            try:
                # Encontrar todos os botões com classe fa-print
                botoes_imprimir = self.driver.find_elements(
                    By.XPATH,
                    "//button[contains(@class, 'fa-print')] | //button[@title='Boleto']"
                )
                
                logger.info(f"Encontrados {len(botoes_imprimir)} boletos para baixar")
                
                if len(botoes_imprimir) == 0:
                    logger.info(f"Nenhum boleto disponivel para download neste contrato")
                    return 0
                
                # Adicionar ao total de boletos
                self.relatorio['boletos_totais'] += len(botoes_imprimir)
                
                for i, botao in enumerate(botoes_imprimir):
                    try:
                        # Obter data e situacao do boleto
                        info_boleto = boletos_info.get(i, {'data': 'sem_data', 'situacao': 'desconhecida'})
                        data_vencimento = info_boleto['data']
                        situacao = info_boleto['situacao']
                        
                        # Criar pasta com a data de vencimento
                        # Converter formato DD/MM/YYYY para DD-MM-YYYY
                        if data_vencimento != "sem_data":
                            data_formatada = data_vencimento.replace('/', '-')
                            # Se vencido, coloca em pasta vencido_DD-MM-YYYY
                            # Se em aberto, coloca em pasta vencimento_DD-MM-YYYY
                            if situacao == "vencido":
                                pasta_data = self.pasta_extracao / f"vencido_{data_formatada}"
                            else:
                                pasta_data = self.pasta_extracao / f"vencimento_{data_formatada}"
                        else:
                            pasta_data = self.pasta_extracao / "vencimento_sem_data"
                        
                        pasta_data.mkdir(parents=True, exist_ok=True)
                        
                        # Scroll para o elemento
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", botao)
                        time.sleep(0.5)
                        
                        # Guardar a guia atual
                        guia_atual = self.driver.current_window_handle
                        
                        # Clicar no botão de impressão
                        botao.click()
                        logger.info(f"Botão de impressão {i+1} clicado (Vencimento: {data_vencimento}, Situacao: {situacao})")
                        
                        # Aguardar a nova guia abrir
                        time.sleep(3)
                        
                        # Verificar se uma nova guia foi aberta
                        guias = self.driver.window_handles
                        if len(guias) > 1:
                            # Mudar para a nova guia
                            nova_guia = [g for g in guias if g != guia_atual][0]
                            self.driver.switch_to.window(nova_guia)
                            logger.info(f"Mudado para nova guia: {nova_guia}")
                            
                            # Aguardar a página do boleto carregar
                            time.sleep(2)
                            
                            # Capturar a URL atual
                            url_boleto = self.driver.current_url
                            logger.info(f"URL do boleto {i+1}: {url_boleto}")
                            
                            # Fazer download do boleto usando requests
                            try:
                                # Obter cookies da sessão
                                cookies = {cookie['name']: cookie['value'] for cookie in self.driver.get_cookies()}
                                
                                # Fazer requisição GET
                                response = requests.get(url_boleto, cookies=cookies)
                                
                                if response.status_code == 200:
                                    # Salvar arquivo
                                    nome_arquivo = f"boleto_{contrato_codigo}_{i+1}.pdf"
                                    caminho_arquivo = str(pasta_data / nome_arquivo)
                                    
                                    with open(caminho_arquivo, 'wb') as f:
                                        f.write(response.content)
                                    
                                    logger.info(f"Boleto {i+1} salvo em: {caminho_arquivo}")
                                    boletos_baixados += 1
                                    
                                    # Registrar sucesso no relatório
                                    self.relatorio['boletos_sucesso'] += 1
                                    self.relatorio['detalhes'].append({
                                        'boleto_id': i + 1,
                                        'contrato': contrato_codigo,
                                        'vencimento': data_vencimento,
                                        'situacao': situacao,
                                        'status': 'SUCESSO',
                                        'arquivo': nome_arquivo,
                                        'caminho': caminho_arquivo
                                    })
                                else:
                                    logger.warning(f"Erro ao baixar boleto {i+1}: Status {response.status_code}")
                                    
                                    # Registrar falha no relatório
                                    self.relatorio['boletos_erro'] += 1
                                    self.relatorio['detalhes'].append({
                                        'boleto_id': i + 1,
                                        'contrato': contrato_codigo,
                                        'vencimento': data_vencimento,
                                        'situacao': situacao,
                                        'status': 'ERRO',
                                        'erro': f'Status HTTP {response.status_code}'
                                    })
                            
                            except Exception as e:
                                logger.error(f"Erro ao fazer download do boleto {i+1}: {e}")
                                
                                # Registrar falha no relatório
                                self.relatorio['boletos_erro'] += 1
                                self.relatorio['detalhes'].append({
                                    'boleto_id': i + 1,
                                    'contrato': contrato_codigo,
                                    'vencimento': data_vencimento,
                                    'situacao': situacao,
                                    'status': 'ERRO',
                                    'erro': str(e)
                                })
                            
                            # Fechar a guia do boleto
                            self.driver.close()
                            logger.info(f"Guia do boleto {i+1} fechada")
                            
                            # Voltar para a guia anterior
                            self.driver.switch_to.window(guia_atual)
                            logger.info(f"Voltado para guia anterior")
                        
                        # Aguardar 2 segundos antes do próximo boleto
                        time.sleep(2)
                        
                    except Exception as e:
                        logger.error(f"Erro ao processar boleto {i+1}: {e}")
                        continue
                
                logger.info(f"Total de boletos processados para {contrato_codigo}: {boletos_baixados}")
                return boletos_baixados
                
            except Exception as e:
                logger.error(f"Erro ao procurar boletos: {e}")
                return 0
        
        except Exception as e:
            logger.error(f"Erro ao baixar boletos: {e}")
            return 0
    
    def executar(self):
        """Executa a automação completa"""
        try:
            # Criar pasta de extração com data
            logger.info("\n[1/6] Criando pasta de extração...")
            if not self._criar_pasta_extracao():
                return False
            
            # Inicializar driver
            logger.info("[2/6] Inicializando driver Selenium...")
            if not self._inicializar_driver():
                return False
            
            # Fazer login
            logger.info("[3/6] Realizando login...")
            if not self._fazer_login():
                return False
            
            # Obter contratos
            logger.info("[4/6] Obtendo lista de contratos...")
            contratos = self._obter_contratos()
            if not contratos:
                logger.error("Nenhum contrato encontrado")
                return False
            
            logger.info(f"[5/6] Processando {len(contratos)} contratos...\n")
            
            # Processar cada contrato
            for idx, contrato in enumerate(contratos, 1):
                try:
                    logger.info("")
                    logger.info("=" * 74)
                    logger.info(f"[{idx}/{len(contratos)}] Processando contrato: {contrato['codigo']}")
                    logger.info("=" * 74)
                    
                    # Clicar no contrato
                    logger.info("  • Clicando no contrato...")
                    if not self._clicar_contrato(contrato['codigo']):
                        continue
                    
                    # Acessar menu Boletos
                    logger.info("  • Acessando menu Boletos...")
                    if not self._acessar_menu_boletos():
                        continue
                    
                    # Acessar Relação de boletos
                    logger.info("  • Acessando Relação de boletos...")
                    if not self._acessar_relacao_boletos():
                        continue
                    
                    # Expandir boletos
                    logger.info("  • Expandindo boletos...")
                    self._expandir_boletos()
                    
                    # Baixar boletos
                    logger.info("  • Baixando boletos...")
                    self._baixar_boletos(contrato['codigo'])
                    
                    # Voltar para página de contratos
                    logger.info("  • Voltando para página de contratos...")
                    self._voltar_pagina_contratos()
                    
                    logger.info(f"  ✓ Contrato {contrato['codigo']} processado com sucesso!\n")
                    
                except Exception as e:
                    logger.error(f"  ✗ Erro ao processar contrato {contrato['codigo']}: {e}\n")
                    continue
            
            logger.info("")
            logger.info("=" * 74)
            logger.info("[6/6] Gerando relatório final...")
            logger.info("=" * 74)
            
            # Gerar relatório
            self._gerar_relatorio()
            
            logger.info("✓ Automação concluída com sucesso!")
            return True
            
        except Exception as e:
            logger.error(f"\n✗ Erro geral na automação: {e}")
            return False
        
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("Driver finalizado")


def main():
    """Função principal"""
    try:
        automatizador = AutomatizadorBoletos()
        sucesso = automatizador.executar()
        sys.exit(0 if sucesso else 1)
    except Exception as e:
        logger.error(f"Erro na execução: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
