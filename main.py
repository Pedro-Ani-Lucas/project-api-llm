from pydantic import BaseModel
import csv
from collections import defaultdict

import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError
import time

load_dotenv()

class SanitizedInvoice(BaseModel):
    invoice: str
    standardized_carrier: str
    standardized_client: str

class ListInvoices(BaseModel):
    items: list[SanitizedInvoice]

collumms = ['nota_fiscal', 'portador', 'cliente']

#Comprehensions simples
with open('invoices.csv', encoding='utf-8') as archive:
    result = [{k: v for k, v in row.items() if k in collumms}
            for row in csv.DictReader(archive)]

# Gerador (memória eficiente)
# def reader_collumms(archive, *keys):
#    with open(archive, encoding='utf-8') as f:
#        for row in csv.DictReader(f):
#            yield {k: row[k] for k in keys} 

#for r in reader_collumms('invoices.csv', 'nota_fiscal', 'portador', 'cliente'):
    #print(r)

client = genai.Client()

prompt = f"""
Você é um especialista em limpeza de dados financeiros (Contas a Receber).
Analise a lista de faturas abaixo e padronize os nomes de 'portador'e 'cliente'.

Regras: 
1. Unifique variações da mesma instituição financeira (ex: 'BCO BRASIL S.A. ', 'BB - C/C' -> 'Banco do Brasil).
2. Unifique variações do mesmo cliente (ex: 'TECH SOLUTIONS', 'Tech Solutions Ltda' -> 'Tech Solutions Ltda').
3. Se 'portador' estiver vazio ou contiver apenas espaços, preencha exatamente com 'Não informado'.
4. Unifique variações do mesmo cliente que estão com nomes invertidos (ex: 'Comercio Silva ME', 'Silva Comercio' -> 'Comercio Silva ME').

Dados brutos: 
{json.dumps(result, ensure_ascii=False)}
"""

def call_gemini_with_retry(client, model, prompt, config, max_attempts=3, initial_wait=2):
    for attempt in range(1, max_attempts + 1):
        try:
            return client.models.generate_content(
                model=model,
                contents=prompt,
                config=config
            )
        except APIError as e:
            # 503 = Servidor sobrecarregado | 429 = limite de taxa temporário
            if getattr(e, "code", None) in (429, 503) and attempt < max_attempts:
                waiting_time = initial_wait * (2 ** (attempt - 1))
                print(f"[Warning] Error {e.code} on attempt {attempt}/{max_attempts}."
                    f"Waiting {waiting_time}s before retrying...")
                time.sleep(waiting_time)
            else:
                raise

response = call_gemini_with_retry(
    client=client,
    model="gemini-3.5-flash-lite",
    prompt=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ListInvoices,
        temperature=0.0,
    ),
)
#for item in response.parsed.items:
    #print(item)

clean_datas = {item.invoice: item for item in response.parsed.items}

totals_per_month = defaultdict(float)
details_invoices = []

with open('invoices.csv', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        nf = row['nota_fiscal']
        ano_mes = row['vencimento'][:7] # '2026-12-15' -> '2026-12'
        valor = float(row['valor'])

        totals_per_month[ano_mes] += valor

        clean_nf = clean_datas.get(nf)
        if clean_nf:
            details_invoices.append({
                "invoices": nf,
                "due_date": row['vencimento'],
                "amount": valor,
                "carrier": clean_nf.standardized_carrier,
                "client": clean_nf.standardized_client, 
            })

final_result = { 
    "by_month": [
        {
            "name": mes,
            "amounts_receivable": round(total, 2)
        }
        for mes, total in sorted(totals_per_month.items())
    ]
}

with open('output.json', 'w', encoding='utf-8') as f:
    json.dump(final_result, f, ensure_ascii=False, indent=2)

print(json.dumps(final_result, ensure_ascii=False, indent=2))