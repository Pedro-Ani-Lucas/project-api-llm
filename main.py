from pydantic import BaseModel
import csv
from collections import defaultdict

import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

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

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=ListInvoices,
        temperature=0.0,
    ),
)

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

print(json.dumps(final_result, f, ensure_ascii=False, indent=2))