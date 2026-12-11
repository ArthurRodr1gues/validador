"""Etapa 1: ler o PDF e dividir o texto em trechos (parágrafos)."""
import io
import re

import pdfplumber


def ler_pdf(dados: bytes) -> list[str]:
    """Devolve os parágrafos do PDF. Um espaço maior entre duas linhas marca o fim de um parágrafo."""
    paragrafos, atual = [], []
    with pdfplumber.open(io.BytesIO(dados)) as pdf:
        for pagina in pdf.pages:
            anterior = None
            for linha in pagina.extract_text_lines():
                texto = linha['text'].strip()
                if re.search(r'página \d+ de \d+', texto, re.I):   # rodapé
                    continue
                altura = linha['bottom'] - linha['top']
                if anterior and linha['top'] - anterior['bottom'] > altura * 0.5 and atual:
                    paragrafos.append(' '.join(atual))
                    atual = []
                atual.append(texto)
                anterior = linha
    if atual:
        paragrafos.append(' '.join(atual))
    return paragrafos


def dividir(paragrafos: list[str]) -> list[str]:
    """Junta parágrafos muito curtos (títulos como "1. Cotações") ao parágrafo seguinte."""
    trechos, titulo = [], ''
    for p in paragrafos:
        if len(p.split()) < 8:
            titulo = (titulo + ' ' + p).strip()
        else:
            trechos.append((titulo + '\n' + p).strip())
            titulo = ''
    if titulo:
        trechos.append(titulo)
    return trechos
