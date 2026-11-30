# Atendimento pelo WhatsApp

Chatbot em Python com Django Admin em português, PostgreSQL, OpenAI e WhatsApp Cloud API. A instalação pode atender vários números comerciais com o mesmo perfil de empresa. Cada conversa mantém seu próprio histórico por até 24 horas.

## Instalação local

Use Git, Python 3.12 a 3.14 e Docker com o plugin Compose. O Docker executa o PostgreSQL. O servidor Django, o worker e a limpeza rodam no ambiente virtual Python. Se já usa PostgreSQL, crie um banco com um usuário proprietário, ajuste as variáveis `POSTGRES_*` no `.env` e pule os comandos `docker compose`.

### Linux (Bash)

Confira os pré-requisitos com `python3 --version` e `docker compose version`. No Ubuntu ou Debian, se a criação do ambiente virtual informar que falta o módulo `venv`, instale o pacote `python3-venv` correspondente ao Python da distribuição. Execute os comandos abaixo com uma conta que tenha acesso ao Docker e ao repositório privado.

```bash
git clone https://github.com/ju-c-santos/Chatbot-Whatsapp.git
cd Chatbot-Whatsapp
cp -n .env.example .env
chmod 600 .env
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
docker compose up -d --wait db
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver --insecure 127.0.0.1:8000
```

Deixe o servidor aberto. Em um **segundo terminal**, na pasta `Chatbot-Whatsapp`, inicie o processamento de mensagens.

```bash
.venv/bin/python manage.py worker
```

Em um **terceiro terminal**, na mesma pasta, inicie a limpeza periódica.

```bash
.venv/bin/python manage.py limpar_historico --continuo
```

### Windows (PowerShell)

Confira os pré-requisitos com `py --version` e `docker compose version`. No Docker Desktop, inicie o mecanismo de contêineres Linux.

```powershell
git clone https://github.com/ju-c-santos/Chatbot-Whatsapp.git
cd Chatbot-Whatsapp
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d --wait db
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver --insecure 127.0.0.1:8000
```

Abra mais dois terminais na pasta do projeto. Execute o worker no segundo e a limpeza no terceiro.

```powershell
# Terminal 2
.\.venv\Scripts\python.exe manage.py worker
```

```powershell
# Terminal 3
.\.venv\Scripts\python.exe manage.py limpar_historico --continuo
```

### Parar e retomar

Use `Ctrl+C` em cada processo. Se usou o Compose, execute `docker compose stop db` para parar o PostgreSQL. Para retomar, rode `docker compose up -d --wait db` e inicie novamente o servidor, o worker e a limpeza. O volume `dados` guarda o cadastro e o superusuário entre execuções. Se o banco demorar a iniciar, consulte `docker compose ps` e `docker compose logs db`.

## Configurar o atendimento

A opção `--insecure` nos exemplos serve os arquivos estáticos do Admin no servidor de desenvolvimento local com a depuração desligada.

Acesse o [painel administrativo local](http://127.0.0.1:8000/admin/), entre com o superusuário e abra **Perfil de atendimento → Configuração do atendimento**. A migração cria o perfil inicial. Preencha os campos com frases completas, uma informação por linha, por exemplo “A consulta inicial custa R$ 80.”. Salve e abra **Testar configurações salvas**. A prévia usa o mesmo agente, inclusive durante a pausa, e não registra a pergunta no histórico.

O modelo seleciona trechos do cadastro considerando a pergunta, o histórico disponível e as instruções do administrador. O aplicativo valida os índices e usa o texto cadastrado, a saudação do tom escolhido e a opção de emoji. O tamanho curto permite um trecho e o detalhado permite até seis. Ao faltar uma referência adequada, a resposta informa a lacuna e oferece o contato humano cadastrado. Instruções personalizadas orientam a seleção. O conteúdo factual é editado nos campos da empresa.

## Simular uma conversa

Mantenha `MODO_SIMULADO=true` no `.env`, cadastre o preço do exemplo e deixe o servidor e o worker em execução. Em um quarto terminal, na pasta do projeto, envie duas vezes o mesmo evento. O simulador assina os webhooks com o segredo local e o worker registra a resposta simulada.

### Linux

```bash
.venv/bin/python manage.py simular "Quais são os preços?" --id demonstracao-1
.venv/bin/python manage.py simular "Quais são os preços?" --id demonstracao-1
.venv/bin/python manage.py shell -c "from atendimento.models import Evento; print(list(Evento.objects.values_list('estado', flat=True)))"
```

### Windows

```powershell
.venv\Scripts\python manage.py simular "Quais são os preços?" --id demonstracao-1
.venv\Scripts\python manage.py simular "Quais são os preços?" --id demonstracao-1
.venv\Scripts\python manage.py shell -c "from atendimento.models import Evento; print(list(Evento.objects.values_list('estado', flat=True)))"
```

Em um banco novo, o resultado após o worker consumir os dois webhooks é um único estado `respondido`. Para ler a resposta fictícia no Linux, execute o comando abaixo.

```bash
.venv/bin/python manage.py shell -c "from atendimento.models import Mensagem; print(Mensagem.objects.filter(papel='assistant',numero='10001',contato='5511999990000').latest('pk').texto)"
```

No Windows, use o executável do ambiente virtual.

```powershell
.venv\Scripts\python manage.py shell -c "from atendimento.models import Mensagem; print(Mensagem.objects.filter(papel='assistant',numero='10001',contato='5511999990000').latest('pk').texto)"
```

Pause no painel, simule outro evento com um ID novo e reative. O evento fica `ignorado`. Envie uma nova pergunta após a reativação com outro ID. Use `--numero` e `--contato` para testar conversas distintas. Para consumir a fila uma única vez com o consumidor contínuo desligado, execute `manage.py worker --once`.

## Conectar a um número real

1. No painel de desenvolvedores da Meta, configure um aplicativo empresarial com o produto WhatsApp e vincule uma conta WhatsApp Business (WABA). Adicione o número em **WhatsApp → Configuração da API**, comprove a posse por SMS ou chamada e conclua o registro do número e do PIN conforme o fluxo da conta. Guarde o ID da WABA e o **ID do número de telefone**. O envio usa o ID do número recebido no webhook. [Coleção oficial da Meta](https://www.postman.com/meta/whatsapp-business-platform/collection/wlk6lh4/whatsapp-cloud-api)
2. Gere um token de usuário do sistema com acesso aos ativos da WABA e permissão `whatsapp_business_messaging` para envio. As operações de gerenciamento, incluindo a assinatura da WABA, podem exigir `whatsapp_business_management`. Configure `META_ACCESS_TOKEN`, `META_APP_SECRET` (segredo do aplicativo) e `META_GRAPH_VERSION` (versão habilitada para o aplicativo). Escolha um segredo independente para `META_VERIFY_TOKEN`.
3. Configure `AI_API_KEY` e `AI_MODEL` com uma chave OpenAI habilitada para faturamento e um modelo com suporte a Chat Completions e saída JSON. O histórico válido e o cadastro são transmitidos ao provedor para selecionar a resposta.
4. Publique a aplicação Django em uma URL HTTPS acessível à Meta. Para homologação local, um túnel HTTPS pode encaminhar apenas `/webhook/` ao servidor local. Inclua o domínio público em `DJANGO_ALLOWED_HOSTS`. Em produção, sirva `config.wsgi:application` com um servidor WSGI atrás de HTTPS, use `manage.py collectstatic` e sirva os arquivos de `staticfiles/` pelo servidor web. Gere uma nova `DJANGO_SECRET_KEY` e substitua a senha de exemplo do banco antes da primeira inicialização. Configure o proxy para omitir parâmetros de consulta, cabeçalhos de autorização e corpos dos logs.
5. Na configuração de webhooks do produto WhatsApp, informe **https://SEU-DOMINIO/webhook/** (com a barra final) e o mesmo `META_VERIFY_TOKEN`. A verificação GET devolve o desafio da Meta. Assine o campo **messages** do objeto **whatsapp_business_account** e confira a assinatura do aplicativo na WABA em `/{WABA_ID}/subscribed_apps`. [Recebimento de mensagens na plataforma da Meta](https://whatsapp.github.io/WhatsApp-Nodejs-SDK/receivingMessages/)
6. Ajuste `MODO_SIMULADO=false`, reinicie os processos para carregar as variáveis e mantenha worker e limpeza em execução. Confirme **Ativo** no painel. Envie uma pergunta a partir de outro WhatsApp e confira a resposta no aparelho. Com o número de teste da Meta, cadastre antes o destinatário permitido. Para um número próprio, conclua também as liberações solicitadas pela Meta para aquele aplicativo e conta.

## Processamento e retenção

- O webhook autentica o corpo bruto com HMAC-SHA256. Persiste o evento e a mensagem na mesma transação antes de confirmar o POST. Notificações de status e mídias são reconhecidas sem enfileirar resposta.
- Um consumidor por instalação mantém a ordem da fila. Um bloqueio de sessão PostgreSQL impede dois consumidores simultâneos. A pausa invalida pendências e muda a geração do atendimento. Antes do envio, o worker relê e bloqueia o controle global. Uma pausa durante a chamada à IA descarta o resultado, inclusive se houver reativação antes do retorno. A pausa aguarda um envio que já tenha começado.
- Eventos recebidos durante a pausa são registrados como ignorados. O horário da Meta também permite descartar primeiras entregas atrasadas anteriores à reativação. Como a Meta informa segundos inteiros, eventos do mesmo segundo em que se reativou podem ser ignorados.
- Cada consulta de memória filtra pelo número, contato e instante, com limite inferior estrito de 24 horas. O worker usa o horário da mensagem da Meta e, para respostas aceitas pela API, o horário do envio. O contexto expira mesmo enquanto a limpeza aguarda sua próxima execução. A limpeza roda a cada minuto ou uma vez com `manage.py limpar_historico`. Oito dias depois, também elimina os recibos de deduplicação, que contêm hash de identificador e estado. Eventos com conteúdo já vencido são descartados na entrada.
- Falhas da IA e de envio têm estados próprios e logs genéricos. A confirmação de envio é o aceite do POST pela Cloud API. Em caso de timeout, ou de interrupção do worker depois de reservar a mensagem, o sistema evita repetir um envio cujo resultado seja incerto. A equipe pode consultar os estados `falha_ia`, `falha_envio` ou `gerando` e assumir a conversa. Monitore também o processo de limpeza. Configure retenção compatível nos backups e nos serviços externos.

## Executar os testes

A suíte rápida usa SQLite em memória e pode ser executada sem iniciar o banco, o servidor ou o worker. O segundo comando verifica se os modelos têm migrações pendentes.

**Linux**

```bash
.venv/bin/python manage.py test --settings=config.test_settings -v 2
.venv/bin/python manage.py makemigrations --check --dry-run --settings=config.test_settings
```

**Windows**

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings -v 2
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.test_settings
```

Para testar com PostgreSQL, inicie o banco e use um usuário com permissão para criar o banco temporário de testes. No Linux, defina a variável apenas para essa execução.

```bash
TEST_POSTGRES=1 .venv/bin/python manage.py test --settings=config.test_settings -v 2
```

No Windows, remova a variável ao terminar para voltar à suíte em memória.

```powershell
$env:TEST_POSTGRES = '1'
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings -v 2
Remove-Item Env:TEST_POSTGRES
```

A suíte simula as integrações externas nos dois bancos. Para verificar credenciais, recebimento público do webhook e entrega no aparelho, siga a seção **Conectar a um número real**.

