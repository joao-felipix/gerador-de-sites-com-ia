# Gerador de Sites com IA

Descreva um site e a IA gera uma página HTML/CSS automaticamente. Depois você visualiza, edita o código e salva.

## O que faz
- Usuário descreve o site que deseja (ex: "landing page para uma barbearia em Recife")
- A IA gera uma página HTML completa, com CSS embutido
- Botão **Visualizar** mostra o site gerado em tempo real
- Botão **Editar** permite mudar o código HTML/CSS e ver o resultado na hora
- Botão **Salvar** guarda a criação em `data/generated/`
- Botão **Baixar** baixa o `.html` gerado

## Front-end
HTML, CSS e JavaScript puro — `frontend/index.html`, `frontend/style.css`, `frontend/app.js`. Sem build, sem framework.

## Back-end
Python + FastAPI — `backend/main.py`.

```bash
pip install -r requirements.txt
cp .env.example .env   # coloque sua chave aqui
uvicorn backend.main:app --reload --port 8000
```

Abra http://localhost:8000

## IA: Gemini ou Claude
Escolha o provedor na tela. A chave pode vir de:

1. Variável de ambiente no `.env`:
   - `GEMINI_API_KEY=...`
   - `ANTHROPIC_API_KEY=...`
2. Ou digitada na tela, só para aquela geração (não é salva em arquivo).

Sem chave, o gerador usa um **modelo local de fallback**: ele monta uma página bonita a partir da sua descrição, com hero, seções, cards e contato. Não é IA de verdade, mas serve para testar tudo sem gastar nada.

### Gemini
Modelo padrão: `gemini-2.5-flash`. Chamada via API REST do Google AI (`generativelanguage.googleapis.com`).

### Claude
Modelo padrão: `claude-sonnet-4-5`. Chamada via API de Messages da Anthropic (`api.anthropic.com`).

## API
- `GET /api/health` — status do servidor e quais provedores têm chave configurada
- `POST /api/generate` — `{ "prompt": "...", "style": "moderno", "provider": "auto|gemini|claude|local", "api_key": "opcional" }` → `{ "html": "...", "provider_used": "gemini", "saved_as": "nome.html" }`
- `GET /api/saved` — lista as criações salvas
- `GET /api/saved/{nome}` — abre uma criação salva
- `POST /api/save` — `{ "name": "minha-pagina", "html": "..." }` salva em `data/generated/`

## Estrutura
```
gerador-sites-ia/
├── backend/
│   ├── main.py        # FastAPI: gera, salva, lista e serve o front-end
│   └── ai_client.py   # Chamadas ao Gemini e ao Claude + fallback local
├── frontend/
│   ├── index.html     # Tela: descrição, estilo, provedor, preview e editor
│   ├── style.css
│   └── app.js
├── data/generated/    # Criações salvas (HTML gerado)
├── requirements.txt
└── .env.example
```

## Segurança
- Nunca suba o `.env` com chaves para o GitHub — ele já está no `.gitignore`.
- Chaves digitadas na tela não são salvas em disco, só usadas naquela requisição.
