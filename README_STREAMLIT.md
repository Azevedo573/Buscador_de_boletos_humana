# 🎨 Interface Streamlit - Automatizador de Boletos

Interface visual moderna para controlar o automatizador de boletos da Humana Saúde.

## 📋 Funcionalidades

✅ **Executar automação** - Interface para iniciar a extração de boletos
✅ **Logs em tempo real** - Acompanhe cada passo da execução
✅ **Pasta de boletos** - Visualize todos os arquivos baixados organizados
✅ **Relatório detalhado** - Estatísticas e detalhes de cada boleto
✅ **Configurações** - Visualize as configurações atuais (config.json)

## 🚀 Como usar

### 1️⃣ Instalar dependências

```bash
pip install -r requirements.txt
```

### 2️⃣ Executar a interface

```bash
streamlit run app_streamlit.py
```

A interface abrirá automaticamente no navegador em `http://localhost:8501`

## 📑 Abas da Interface

### 1. 🚀 Execução
- Botão para iniciar a automação
- Visualização de logs em tempo real
- Indicador de progresso
- Status colorido (sucesso/erro)

### 2. 📁 Arquivos
- Lista de todos os boletos baixados
- Organizados por pasta de extração
- Tamanho e data de cada arquivo
- Botão para abrir pasta de destino

### 3. 📊 Relatório
- Métricas gerais (contratos, boletos, taxa de sucesso)
- Gráfico de pizza com distribuição
- Detalhes expandíveis de cada boleto
- Informações de erro para diagnóstico

## ⚙️ Configuração

A interface lê as configurações do arquivo `config.json`:

```json
{
  "usuario": "SEU_USUARIO",
  "senha": "SUA_SENHA",
  "url_base": "https://solus.humanasaude.com.br/empresa/index.php",
  "pasta_downloads": "C:\\Users\\seu_usuario\\Downloads",
  "timeout": 30
}
```

Para alterar configurações, edite o arquivo `config.json` diretamente.

## 🔧 Requisitos

- Python 3.8+
- Chrome/Chromium instalado
- Conexão com internet
- Credenciais de acesso ao portal Humana

## 📊 Estrutura de saída

```
Downloads/
└── Boletos Humana/
    ├── Extração 08-05-2026/
    │   ├── vencimento_20-05-2026/
    │   │   └── boleto_*.pdf
    │   ├── vencimento_25-05-2026/
    │   │   └── boleto_*.pdf
    │   └── RELATORIO_EXTRACAO.txt
    └── Extração 09-05-2026/
        └── ...
```

## 💡 Dicas

- **Primeira execução**: Pode levar alguns minutos para download de dependências
- **Logs**: Os logs aparecem em tempo real na interface
- **Erros**: Se houver problemas, verifique o relatório para diagnóstico
- **Pasta**: Você pode abrir a pasta de boletos direto pela interface clicando em "Abrir Pasta de Boletos"

## 🐛 Troubleshooting

**A interface não abre?**
```bash
streamlit run app_streamlit.py --logger.level=debug
```

**Chrome não encontrado?**
- Certifique-se que o Chrome está instalado
- O webdriver-manager baixará automaticamente o driver compatível

**Erro de credenciais?**
- Verifique usuario e senha no config.json
- Teste o acesso manual ao portal primeiro

## 📝 Versão

Interface Streamlit v1.0 | maio 2026
