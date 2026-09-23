# Renomeador de Recibos (Ceará Sem Fome)

Script em Python que lê PDFs escaneados, faz OCR página por página, identifica automaticamente o **nome da pessoa** e o **mês/ano** de cada recibo, e gera cópias renomeadas no padrão:

```
RECIBO <MES> <NOME>.pdf
```

Os arquivos originais **nunca são apagados ou alterados** — o script sempre trabalha em cópias.

## Novidade: separação automática de recibos múltiplos

Se um único PDF de entrada contiver **mais de um recibo** (por exemplo, o recibo da Maria em fevereiro seguido do recibo do João em março, tudo escaneado junto), o script detecta isso página a página e separa automaticamente em PDFs individuais — cada um levando também as páginas de anexo/comprovante que vierem até o início do próximo recibo.

## Como funciona

1. Cada página do PDF é convertida em imagem e passa por OCR (Tesseract, em português).
2. O texto de cada página é analisado em busca de dois padrões:
   - **Nome**: frases como `EU, <NOME>, AGENTE...` / `PORTADOR` / `RG` / `CPF`.
   - **Mês**: frases como `MÊS DE <MES>/<ANO>`.
3. Páginas onde nome **e** mês são encontrados são consideradas o início de um recibo.
4. A partir daí:
   - **1 recibo encontrado** → o PDF inteiro (a partir dessa página) é copiado e renomeado.
   - **Vários recibos encontrados** → o PDF é dividido em vários arquivos, um por recibo.
   - **Nenhum recibo encontrado** → o PDF original é copiado para revisão manual.
   - **Páginas antes do primeiro recibo identificado** → são copiadas separadamente para revisão manual (não é possível saber a quem pertencem).

## Requisitos

### Dependências de sistema
```bash
sudo apt-get install tesseract-ocr tesseract-ocr-por poppler-utils
```

### Dependências Python
```bash
pip install pdf2image pytesseract pillow pypdf
```

### Windows
No Windows, o Tesseract e o Poppler geralmente não são encontrados automaticamente. Se necessário, ajuste os caminhos no topo do script:

```python
CAMINHO_TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
CAMINHO_POPPLER = r"C:\poppler\Library\bin"
```

## Como usar

1. Coloque os PDFs escaneados dentro da pasta `recibos_entrada/` (criada automaticamente na primeira execução, se não existir).
2. Rode o script:
   ```bash
   python3 main.py
   ```
3. Os arquivos renomeados aparecem em `recibos_renomeados/`.
4. Confira o resumo impresso no final do processo:
   - Recibos que **não** puderam ser identificados automaticamente (nome ou mês ilegíveis) vão para `recibos_renomeados/revisar_manualmente/` e precisam ser renomeados à mão.

## Estrutura de pastas gerada

```
.
├── main.py
├── recibos_entrada/            # PDFs escaneados originais (entrada)
└── recibos_renomeados/         # Saída
    ├── RECIBO FEVEREIRO MARIA SILVA.pdf
    ├── RECIBO MARÇO JOÃO SOUZA.pdf
    └── revisar_manualmente/    # Casos que precisam de conferência manual
```

## Configurações ajustáveis

No início do arquivo `main.py`:

| Variável | Descrição | Padrão |
|---|---|---|
| `PASTA_ENTRADA` | Pasta onde ficam os PDFs escaneados | `recibos_entrada` |
| `PASTA_SAIDA` | Pasta onde ficam os arquivos renomeados | `recibos_renomeados` |
| `DPI_OCR` | Resolução usada para converter o PDF em imagem antes do OCR | `300` |
| `IDIOMA_OCR` | Idioma usado pelo Tesseract | `por` |

## Limitações conhecidas

- Depende da qualidade do escaneamento e do OCR — recibos com texto borrado, torto ou de baixa resolução podem não ser identificados corretamente e cairão em `revisar_manualmente/`.
- Os padrões de reconhecimento de nome e mês são específicos para o formato do recibo da Ceará Sem Fome (frases como "EU, <NOME>, AGENTE..." e "MÊS DE <MES>/<ANO>"). Recibos com redação diferente podem exigir ajustes nas expressões regulares (`extrair_nome` e `extrair_mes`).
- Se dois recibos tiverem exatamente o mesmo nome e mês, o segundo arquivo gerado recebe um sufixo `(2)`, `(3)` etc. para não sobrescrever o primeiro.
