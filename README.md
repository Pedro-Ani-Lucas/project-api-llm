# Automação de Contas a Receber (AR) com Python + Gemini API

Pipeline híbrido que ingere um CSV de faturas (Contas a Receber), utiliza um LLM (**Google Gemini** via SDK `google-genai`) com **Structured Outputs (Pydantic)** apenas para higienização e padronização semântica de texto, e realiza todo o agrupamento e soma financeira em **Python puro** para gerar um resumo mensal (`by_month`) em JSON.

## Arquitetura do Projeto

```text
CSV Bruto ─▶ [1. LLM: Limpeza & Padronização] ─▶ Mapa em O(1) ─▶ [2. Python: Agrupamento & Soma] ─▶ JSON Final
```

**Por que essa divisão?**
- **LLM (probabilístico):** lida bem com ambiguidade textual — unifica variações de portadores (ex.: `BCO BRASIL S.A.`, `BB - C/C` → `Banco do Brasil`), clientes com nomes invertidos e preenche vazios como `"Não informado"`.
- **Python (determinístico):** garante precisão nos cálculos financeiros e no agrupamento por `AAAA-MM`, evitando erros de soma e reduzindo consumo de tokens ao não enviar valores/datas para a IA.

## Funcionalidades e Boas Práticas
- **Structured Outputs:** contrato de saída garantido com `pydantic` (`BaseModel`) e `temperature=0.0`.
- **Cruzamento eficiente:** lookup em dicionário (O(1)) pela chave da nota fiscal.
- **Resiliência:** função de *retry* automático com backoff exponencial para erros transitórios (`429` e `503`).
- **Segurança:** gestão de credenciais via `.env` (`python-dotenv`) e `.gitignore`.

## Tecnologias
- Python 3.x
- `google-genai` (SDK oficial do Gemini)
- `pydantic`
- `python-dotenv`

## Como executar

1. Clone o repositório e entre na pasta:
   ```bash
   git clone <url-do-seu-repositorio>
   cd project-api-llm
   ```
2. Crie e ative o ambiente virtual:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/Mac:
   source venv/bin/activate
   ```
3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
4. Crie um arquivo `.env` na raiz com a sua chave do Google AI Studio:
   ```env
   GEMINI_API_KEY=sua_chave_aqui
   ```
5. Execute o script:
   ```bash
   python main.py
   ```

## Exemplo de Saída (`resultado.json`)

```json
{
  "by_month": [
    {
      "name": "2026-12",
      "amounts_receivable": 5650.75
    },
    {
      "name": "2027-01",
      "amounts_receivable": 6150.75
    },
    {
      "name": "2027-02",
      "amounts_receivable": 2750.0
    }
  ]
}
```
