"""
Interface Streamlit para Automatizador de Boletos - Humana Saúde
Exibe logs, controla a extração e monitora a pasta de destino
"""

import streamlit as st
import json
import os
import subprocess
import sys
from pathlib import Path
from datetime import datetime
import time

# Configurar página
st.set_page_config(
    page_title="Automatizador de Boletos",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        margin-bottom: 10px;
    }
    .status-success {
        color: #28a745;
        font-weight: bold;
    }
    .status-error {
        color: #dc3545;
        font-weight: bold;
    }
    .log-container {
        background-color: #f5f5f5;
        padding: 15px;
        border-radius: 5px;
        font-family: monospace;
        font-size: 0.9rem;
        max-height: 600px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar session state
if 'em_execucao' not in st.session_state:
    st.session_state.em_execucao = False
if 'relatorio' not in st.session_state:
    st.session_state.relatorio = None
if 'ultima_linha_lida' not in st.session_state:
    st.session_state.ultima_linha_lida = 0

# ==================== FUNÇÕES ====================

def carregar_config():
    """Carrega configurações do arquivo JSON"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("❌ Arquivo config.json não encontrado!")
        return None
    except json.JSONDecodeError:
        st.error("❌ Erro ao ler config.json")
        return None

def ler_logs_arquivo():
    """Lê logs do arquivo de log"""
    log_file = Path('execucao_atual.log')
    logs = []
    
    if log_file.exists():
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                linhas = f.readlines()
            
            # Retornar apenas as novas linhas
            for linha in linhas[st.session_state.ultima_linha_lida:]:
                logs.append(linha.strip())
            
            # Atualizar último índice lido
            st.session_state.ultima_linha_lida = len(linhas)
        except:
            pass
    
    return logs

def verificar_execucao():
    """Verifica se a execução terminou"""
    log_file = Path('execucao_atual.log')
    
    if not log_file.exists():
        return False
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Se terminou, deve ter "✅" ou "❌"
        return "✅ AUTOMAÇÃO CONCLUÍDA" in conteudo or "❌ ERRO:" in conteudo
    except:
        return False

def listar_arquivos_downloads():
    """Lista todos os boletos baixados"""
    config = carregar_config()
    if not config:
        return None
    
    pasta_boletos = Path(config['pasta_downloads']) / "Boletos Humana"
    
    if not pasta_boletos.exists():
        return None
    
    arquivos = []
    for item in pasta_boletos.rglob("*.pdf"):
        arquivos.append({
            'caminho': item,
            'nome': item.name,
            'tamanho': item.stat().st_size,
            'data_mod': datetime.fromtimestamp(item.stat().st_mtime)
        })
    
    return sorted(arquivos, key=lambda x: x['data_mod'], reverse=True)

def iniciar_automacao():
    """Inicia a automação via subprocess"""
    try:
        # Limpar logs antigos
        log_file = Path('execucao_atual.log')
        if log_file.exists():
            log_file.unlink()
        
        # Resetar contador
        st.session_state.ultima_linha_lida = 0
        st.session_state.em_execucao = True
        
        # Executar script em processo separado
        subprocess.Popen(
            [sys.executable, 'executar_automacao.py'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        return True
    except Exception as e:
        st.error(f"Erro ao iniciar automação: {e}")
        return False

# ==================== HEADER ====================

st.markdown('<h1 class="main-header">📋 Automatizador de Boletos</h1>', unsafe_allow_html=True)
st.markdown("**Humana Saúde** - Extração automática de boletos")
st.divider()

# ==================== SIDEBAR - CONFIGURAÇÃO ====================

with st.sidebar:
    st.header("⚙️ Configuração")
    
    config = carregar_config()
    
    if config:
        st.markdown("### Dados do Portal")
        st.text_input("Usuário", value=config.get('usuario', ''), disabled=True)
        st.text_input("URL Base", value=config.get('url_base', ''), disabled=True)
        
        st.markdown("### Caminho de Downloads")
        pasta_downloads = config.get('pasta_downloads', '')
        st.text_input("Pasta de Downloads", value=pasta_downloads, disabled=True)
        
        st.markdown("### Timeout")
        st.text_input("Timeout (segundos)", value=config.get('timeout', 30), disabled=True)
        
        st.info("💡 Para editar configurações, abra o arquivo `config.json`")
    else:
        st.error("❌ Não foi possível carregar as configurações")

# ==================== MAIN CONTENT ====================

# Tabs principais
tab1, tab2, tab3 = st.tabs(["🚀 Execução", "📁 Arquivos", "📊 Relatório"])

# ==================== TAB 1: EXECUÇÃO ====================

with tab1:
    st.header("Iniciar Extração")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown("""
        **O que este sistema faz:**
        - ✓ Conecta ao portal Humana Saúde
        - ✓ Acessa todos os contratos
        - ✓ Download dos boletos por vencimento
        - ✓ Organiza em pastas automáticas
        - ✓ Gera relatório de resultado
        """)
    
    with col2:
        botao_iniciar = st.button(
            "▶️ INICIAR",
            key="btn_iniciar",
            disabled=st.session_state.em_execucao,
            use_container_width=True,
            type="primary"
        )
    
    if botao_iniciar:
        iniciar_automacao()
        st.rerun()
    
    st.divider()
    
    # Status e Logs
    st.markdown("### 📝 Logs de Execução")
    
    if st.session_state.em_execucao:
        st.warning("⏳ Automação em execução... Acompanhe o progresso abaixo")
        
        # Placeholder para logs
        logs_placeholder = st.empty()
        
        # Loop para verificar execução
        max_iterations = 600  # ~10 minutos com 1 segundo de intervalo
        iteration = 0
        
        while st.session_state.em_execucao and iteration < max_iterations:
            # Ler novos logs
            novos_logs = ler_logs_arquivo()
            
            # Exibir logs
            with logs_placeholder.container(border=True):
                logs_html = '<div class="log-container">'
                
                # Ler arquivo completo
                log_file = Path('execucao_atual.log')
                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8') as f:
                        for linha in f.readlines():
                            linha = linha.strip()
                            if linha:
                                if "✓" in linha or "sucesso" in linha.lower():
                                    logs_html += f'<div class="status-success">{linha}</div>'
                                elif "❌" in linha or "erro" in linha.lower():
                                    logs_html += f'<div class="status-error">{linha}</div>'
                                elif any(x in linha for x in ["📂", "🌐", "🔐", "📊", "✅", "🚀"]):
                                    logs_html += f'<div style="color: #0066cc; font-weight: bold;">{linha}</div>'
                                elif "=" in linha:
                                    logs_html += f'<div style="color: #666;">{linha}</div>'
                                else:
                                    logs_html += f'<div>{linha}</div>'
                
                logs_html += '</div>'
                st.markdown(logs_html, unsafe_allow_html=True)
            
            # Verificar se terminou
            if verificar_execucao():
                st.session_state.em_execucao = False
                st.success("✅ Automação concluída!")
                time.sleep(1)
                st.rerun()
                break
            
            time.sleep(1)
            iteration += 1
            st.rerun()
    
    else:
        # Exibir logs históricos se existirem
        log_file = Path('execucao_atual.log')
        if log_file.exists():
            with st.container(border=True):
                logs_html = '<div class="log-container">'
                
                with open(log_file, 'r', encoding='utf-8') as f:
                    for linha in f.readlines():
                        linha = linha.strip()
                        if linha:
                            if "✓" in linha or "sucesso" in linha.lower() or "✅" in linha:
                                logs_html += f'<div class="status-success">{linha}</div>'
                            elif "❌" in linha or "erro" in linha.lower():
                                logs_html += f'<div class="status-error">{linha}</div>'
                            elif any(x in linha for x in ["📂", "🌐", "🔐", "📊", "✅", "🚀"]):
                                logs_html += f'<div style="color: #0066cc; font-weight: bold;">{linha}</div>'
                            elif "=" in linha:
                                logs_html += f'<div style="color: #666;">{linha}</div>'
                            else:
                                logs_html += f'<div>{linha}</div>'
                
                logs_html += '</div>'
                st.markdown(logs_html, unsafe_allow_html=True)
        else:
            st.info("Clique em 'INICIAR' para começar a extração")

# ==================== TAB 2: ARQUIVOS ====================

with tab2:
    st.header("📁 Boletos Baixados")
    
    arquivos = listar_arquivos_downloads()
    
    if arquivos:
        config = carregar_config()
        pasta_boletos = Path(config['pasta_downloads']) / "Boletos Humana"
        
        st.success(f"✓ Total de boletos: **{len(arquivos)}**")
        st.info(f"📂 Localização: `{pasta_boletos}`")
        
        st.divider()
        
        # Agrupar por pasta
        pastas = {}
        for arquivo in arquivos:
            pasta_relativa = arquivo['caminho'].parent.name
            if pasta_relativa not in pastas:
                pastas[pasta_relativa] = []
            pastas[pasta_relativa].append(arquivo)
        
        # Exibir por pasta
        for pasta_nome in sorted(pastas.keys(), reverse=True):
            with st.expander(f"📂 {pasta_nome} ({len(pastas[pasta_nome])} arquivos)"):
                cols = st.columns(4)
                
                for idx, arquivo in enumerate(pastas[pasta_nome]):
                    col = cols[idx % 4]
                    
                    with col:
                        tamanho_kb = arquivo['tamanho'] / 1024
                        data_fmt = arquivo['data_mod'].strftime("%d/%m/%Y %H:%M")
                        
                        st.markdown(f"""
                        **{arquivo['nome']}**
                        - Tamanho: {tamanho_kb:.1f} KB
                        - Data: {data_fmt}
                        """)
    else:
        st.info("Nenhum boleto foi baixado ainda. Execute a automação para começar.")
    
    # Botão para abrir pasta
    if arquivos:
        st.divider()
        
        config = carregar_config()
        pasta_boletos = Path(config['pasta_downloads']) / "Boletos Humana"
        
        if st.button("📂 Abrir Pasta de Boletos", use_container_width=True):
            os.startfile(str(pasta_boletos))
            st.success("Pasta aberta!")

# ==================== TAB 3: RELATÓRIO ====================

with tab3:
    st.header("📊 Relatório da Última Execução")
    
    # Tentar carregar relatório
    log_file = Path('execucao_atual.log')
    if log_file.exists():
        with open(log_file, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        if "✅ AUTOMAÇÃO CONCLUÍDA" in conteudo:
            st.success("✅ Última execução foi bem-sucedida!")
            st.info("📂 Acesse a aba 'Arquivos' para visualizar os boletos baixados")
        elif "❌ ERRO:" in conteudo:
            st.error("❌ Última execução teve erro")
            # Exibir erro
            linhas_erro = [l for l in conteudo.split('\n') if "❌" in l or "erro" in l.lower()]
            for linha in linhas_erro:
                st.write(linha)
    else:
        st.info("Nenhum relatório disponível. Execute a automação para gerar um.")

# ==================== FOOTER ====================

st.divider()
st.markdown("""
<div style="text-align: center; color: #666; margin-top: 30px;">
    <small>Automatizador de Boletos v2.0 | Humana Saúde</small>
</div>
""", unsafe_allow_html=True)
