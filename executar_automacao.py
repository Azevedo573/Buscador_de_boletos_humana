"""
Script independente para executar a automação
Roda sem interferência do Streamlit
"""

import json
import logging
import sys
from pathlib import Path
from automatizador_boletos import AutomatizadorBoletos

# Configurar logging para arquivo
log_file = Path('execucao_atual.log')

# Limpar log anterior
if log_file.exists():
    log_file.unlink()

# Configurar logging para escrever em arquivo
logging.basicConfig(
    filename=str(log_file),
    level=logging.INFO,
    format='%(message)s',
    encoding='utf-8'
)

logger = logging.getLogger(__name__)

def main():
    """Executa a automação de boletos"""
    try:
        logger.info("=" * 70)
        logger.info("INICIANDO AUTOMAÇÃO")
        logger.info("=" * 70)
        
        # Carregar config
        logger.info("📂 Carregando configurações...")
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        logger.info("✓ Configurações carregadas")
        
        # Criar automatizador
        logger.info("🚀 Inicializando automatizador...")
        automatizador = AutomatizadorBoletos('config.json')
        
        # Criar pasta
        logger.info("📁 Criando pasta de extração...")
        if not automatizador._criar_pasta_extracao():
            logger.error("❌ Erro ao criar pasta")
            return False
        logger.info(f"✓ Pasta criada: {automatizador.pasta_extracao}")
        
        # Inicializar driver
        logger.info("🌐 Inicializando navegador...")
        if not automatizador._inicializar_driver():
            logger.error("❌ Erro ao inicializar navegador")
            return False
        logger.info("✓ Navegador iniciado")
        
        # Fazer login
        logger.info("🔐 Efetuando login...")
        if not automatizador._fazer_login():
            logger.error("❌ Erro ao fazer login")
            return False
        logger.info("✓ Login realizado com sucesso")
        
        # Processar contratos
        logger.info("📊 Processando contratos...")
        automatizador._obter_contratos()
        
        # Gerar relatório
        logger.info("📋 Gerando relatório...")
        automatizador._gerar_relatorio()
        
        logger.info("=" * 70)
        logger.info("✅ AUTOMAÇÃO CONCLUÍDA COM SUCESSO!")
        logger.info("=" * 70)
        
        # Fechar driver
        if automatizador.driver:
            automatizador.driver.quit()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ ERRO: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
