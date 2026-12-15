import os
import json
import requests

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
ARQUIVO_ESTADO = "estado.json"

PRODUTOS = [
    {
        "nome": 'Camiseta "a" Preta',
        "url_js": "https://adultoideal.com.br/products/camiseta-a-preta.js",
        "url_loja": "https://adultoideal.com.br/products/camiseta-a-preta?variant=45754468368435",
        "alertar_reposicao": ["M"],  # Avisa quando estes tamanhos voltarem
    },
    {
        "nome": 'Camiseta "a" Branca',
        "url_js": "https://adultoideal.com.br/products/camiseta-a-branca.js",
        "url_loja": "https://adultoideal.com.br/products/camiseta-a-branca",
        "alertar_reposicao": [],     # Apenas monitora sold out (ou adicione ["M"] se quiser)
    },
]


def carregar_estado():
    if os.path.exists(ARQUIVO_ESTADO):
        with open(ARQUIVO_ESTADO, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def salvar_estado(estado):
    with open(ARQUIVO_ESTADO, "w", encoding="utf-8") as f:
        json.dump(estado, f, indent=2, ensure_ascii=False)


def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensagem,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()


def verificar():
    estado_anterior = carregar_estado()
    novo_estado = {}
    mensagens = []

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    for produto in PRODUTOS:
        nome = produto["nome"]
        resp = requests.get(produto["url_js"], headers=headers, timeout=15)
        if resp.status_code != 200:
            print(f"Erro ao acessar {produto['url_js']}: HTTP {resp.status_code}")
            continue

        dados = resp.json()
        variantes_atuais = {}
        novos_soldout = []
        reposicoes = []

        for v in dados.get("variants", []):
            tamanho = v.get("option1") or v.get("title")
            disponivel = bool(v.get("available"))
            variantes_atuais[tamanho] = disponivel

            # Busca como estava na última execução (se for a 1ª vez, assume None)
            estava_disponivel = estado_anterior.get(nome, {}).get(tamanho)

            # 1. Alerta de reposição da Preta M (inclusive na primeira execução se já estiver disponível)
            if tamanho in produto["alertar_reposicao"] and disponivel:
                if estava_disponivel is not True:
                    reposicoes.append(tamanho)

            # 2. Alerta quando um tamanho que estava disponível acaba de dar Sold Out
            if estava_disponivel is True and disponivel is False:
                novos_soldout.append(tamanho)

        novo_estado[nome] = variantes_atuais

        if reposicoes:
            tamanhos_str = ", ".join(reposicoes)
            mensagens.append(
                f"🚨 <b>DISPONÍVEL EM ESTOQUE!</b>\n"
                f"👕 <b>{nome}</b> — Tamanho: <b>{tamanhos_str}</b>\n"
                f"🔗 <a href='{produto['url_loja']}'>Comprar agora</a>"
            )

        if novos_soldout:
            tamanhos_str = ", ".join(novos_soldout)
            todos_esgotados = [t for t, disp in variantes_atuais.items() if not disp]
            mensagens.append(
                f"❌ <b>NOVO SOLD OUT!</b>\n"
                f"👕 <b>{nome}</b> acabou no tamanho: <b>{tamanhos_str}</b>\n"
                f"📉 Todos esgotados agora: {', '.join(todos_esgotados) if todos_esgotados else 'Nenhum'}"
            )

    if mensagens:
        enviar_telegram("\n\n".join(mensagens))
        print("Notificação enviada com sucesso!")
    else:
        print("Nenhuma mudança relevante de estoque.")

    salvar_estado(novo_estado)


if __name__ == "__main__":
    verificar()
