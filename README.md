# EcoTree — finanças pessoais e sustentabilidade

<img src="EcoTree-frontend/src/assets/branding/ecotree-logo-horizontal.png" alt="Logo EcoTree" width="260">

**Aplicação web que combina organização financeira, metas e gamificação por meio da evolução de uma árvore virtual.**

Desenvolvido como projeto educacional, o EcoTree transforma registros financeiros e progresso em metas em uma experiência visual. O objetivo é incentivar a organização financeira e hábitos sustentáveis, aplicando conceitos de desenvolvimento full stack.

## O que a aplicação oferece

- Cadastro, verificação de e-mail e login com JWT.
- Dashboard com resumo da jornada e das finanças.
- Registro, listagem e exclusão de transações financeiras.
- Criação, acompanhamento, edição e exclusão de metas.
- Árvore virtual com evolução, pontos e estágios.
- Perfil, dicas e interface responsiva.
- PWA instalável pelo navegador, com cache de arquivos estáticos.

## Tecnologias

| Camada | Tecnologias |
| --- | --- |
| Interface | React, JavaScript, Vite, CSS e Vite PWA |
| API | Python, FastAPI, Uvicorn e Pydantic |
| Banco de dados | SQLAlchemy, SQLite (desenvolvimento) e PostgreSQL (produção) |
| Autenticação | JWT, Argon2 e verificação de e-mail |
| Testes | unittest, bancos temporários e mocks |
| Infraestrutura | Configuração para Vercel, Render e PostgreSQL |

## Arquitetura

```text
EcoTree/
├── EcoTree-frontend/    # Interface React e PWA
│   ├── src/pages/       # Telas da aplicação
│   ├── src/components/  # Componentes de interface
│   └── src/services/    # Cliente da API
├── EcoTree-backend/     # API FastAPI
│   ├── routes/          # Usuários, árvore, transações e metas
│   ├── tests/           # Testes de banco, API e verificação
│   ├── auth.py          # Autenticação JWT
│   └── database.py      # Persistência
├── DEPLOY.md            # Guia de implantação
└── render.yaml          # Configuração do backend
```

O frontend consome a API REST. Nas rotas principais autenticadas, a identidade do usuário é derivada do token JWT, em vez de depender de um identificador enviado pelo frontend.

## Executar localmente

Clone o repositório:

```bash
git clone https://github.com/kleber288/EcoTree.git
cd EcoTree
```

### Backend

Requisitos: Python instalado. Em um terminal na raiz do repositório:

```bash
cd EcoTree-backend
python -m venv .venv
```

Ative o ambiente virtual:

- Linux/macOS: `source .venv/bin/activate`
- Windows (PowerShell): `.\.venv\Scripts\Activate.ps1`

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

- API: http://127.0.0.1:8000
- Documentação interativa: http://127.0.0.1:8000/docs

Consulte [EcoTree-backend/.env.example](EcoTree-backend/.env.example) para configurar o ambiente. Em desenvolvimento, a API pode utilizar SQLite quando não há `DATABASE_URL`. Para enviar códigos reais de verificação de e-mail, configure o serviço de e-mail conforme o guia de deploy.

### Frontend

Em outro terminal, na raiz do repositório, com Node.js e npm instalados:

```bash
cd EcoTree-frontend
npm ci
npm run dev
```

Abra http://127.0.0.1:5173.

O Vite encaminha requisições de `/api` para a API local; use [EcoTree-frontend/.env.example](EcoTree-frontend/.env.example) para configurar outra URL.

Para verificar o build e a versão PWA:

```bash
npm run build
npm run preview
```

## API — principais recursos

| Recurso | Endpoints |
| --- | --- |
| Conta | `POST /users/register`, `POST /users/verify-email`, `POST /users/login`, `GET /users/me` |
| Árvore | `GET /tree/status`, `PATCH /tree/add-points`, `PUT /tree/update` |
| Transações | `GET /transactions/`, `POST /transactions/`, `GET /transactions/summary` |
| Metas | `GET /goals/`, `POST /goals/`, `PATCH /goals/{goal_id}/progress` |
| Saúde da API | `GET /health` |

As demais rotas e seus parâmetros podem ser consultados pelo Swagger em `/docs` durante a execução.

## Testes

Com o ambiente virtual e as dependências do backend instalados, a partir de `EcoTree-backend/`:

```bash
python -m unittest discover -s tests
```

A suíte inclui testes de cadastro e login, contratos de dados, transações, metas, migração e isolamento de usuários, CORS e verificação de e-mail. Os testes usam bancos temporários; o repositório não inclui dados reais.

## Implantação e segurança

Veja o [guia completo de deploy](DEPLOY.md) para configurar Vercel, Render e PostgreSQL, além das variáveis de ambiente e origens CORS.

- Use `ECOTREE_ENV=production`, uma chave JWT forte e privada e uma `DATABASE_URL` de PostgreSQL para implantação real.
- Configure `VITE_API_URL` e `ECOTREE_CORS_ORIGINS` com as URLs reais.
- Configure o serviço de e-mail quando for utilizar verificação de cadastro real.
- Nunca versione arquivos de ambiente reais, chaves de API, credenciais ou bancos de dados locais.
- A aplicação PWA armazena arquivos estáticos em cache; as operações que dependem da API precisam de conexão.

## Estado do projeto e próximos passos

Projeto educacional em evolução. Alguns indicadores visuais do perfil, como conquista recente e sequência de dias, ainda são demonstrativos. Entre os próximos passos estão persistir esses indicadores no backend, ampliar a cobertura de testes do frontend, revisar as regras de administração da API e validar o deploy.

**Autor:** [Kleber da Silva Pires](https://github.com/kleber288) · [LinkedIn](https://www.linkedin.com/in/kleber-da-silva-pires-0b7176378/)
