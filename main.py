from pydantic import BaseModel
import csv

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
