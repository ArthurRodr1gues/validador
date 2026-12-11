"""Etapa 2: as duas conversas com o Ollama (modelos locais)."""
import json
import os

import httpx

OLLAMA = os.environ.get('OLLAMA_URL', 'http://ollama:11434')
cliente = httpx.Client(timeout=600)


def vetores(textos: list[str], prefixo: str) -> list[list[float]]:
    """Transforma cada texto em 768 números (embedding). Textos de assunto parecido ficam com números parecidos.
    O nomic-embed-text pede um prefixo: 'search_document: ' para o que se guarda e 'search_query: ' para o que se busca."""
    r = cliente.post(f'{OLLAMA}/api/embed', json={'model': 'nomic-embed-text', 'input': [prefixo + t for t in textos]})
    return r.json()['embeddings']


def perguntar(instrucoes: str, pergunta: str) -> dict:
    """Pergunta ao qwen2.5:3b e devolve a resposta em JSON. temperature 0 = sempre a resposta mais provável."""
    r = cliente.post(f'{OLLAMA}/api/chat', json={
        'model': 'qwen2.5:3b', 'stream': False, 'format': 'json',
        'options': {'temperature': 0, 'num_ctx': 4096},
        'messages': [{'role': 'system', 'content': instrucoes}, {'role': 'user', 'content': pergunta}],
    })
    try:
        return json.loads(r.json()['message']['content'])
    except (KeyError, ValueError):
        return {}   # resposta quebrada: a trava manda para revisão humana
