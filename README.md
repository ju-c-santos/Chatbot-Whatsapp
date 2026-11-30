# Atendimento pelo WhatsApp

Chatbot em Python com Django Admin em português, PostgreSQL, OpenAI e WhatsApp Cloud API. A mesma instalação atende vários números comerciais com um perfil de empresa e uma pausa global. O histórico é individual para cada par de número comercial e contato.

## Rodar localmente

Use Python 3.12 a 3.14, Docker com Compose e PowerShell. O Compose sobe o banco. Para usar um PostgreSQL já instalado, crie um banco e um usuário proprietário e ajuste as variáveis `POSTGRES_*` no arquivo `.env`.

```powershell
Copy-Item .env.example .env
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
docker compose up -d --wait db
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver --insecure 127.0.0.1:8000
```

Em Linux/macOS, copie o arquivo com `cp`, crie o ambiente com `python3 -m venv .venv` e use `.venv/bin/python` nos comandos. A opção `--insecure` serve os arquivos estáticos do Admin no servidor de desenvolvimento local com o modo de depuração desligado.

Em dois outros terminais, a partir da mesma pasta, inicie respectivamente o consumidor e a limpeza.

```powershell
.venv\Scripts\python manage.py worker
```

```powershell
.venv\Scripts\python manage.py limpar_historico --continuo
```

Acesse o [painel administrativo local](http://127.0.0.1:8000/admin/), entre com o superusuário e abra **Perfil de atendimento → Configuração do atendimento**. A migração cria o perfil inicial. Preencha os campos com frases completas, uma informação por linha, por exemplo “A consulta inicial custa R$ 80.”. Salve e abra **Testar configurações salvas**. A prévia usa o mesmo agente, inclusive durante a pausa, e não registra a pergunta no histórico.

O modelo seleciona trechos do cadastro considerando a pergunta, o histórico disponível e as instruções do administrador. O aplicativo valida os índices e usa o texto cadastrado, a saudação do tom escolhido e a opção de emoji. O tamanho curto permite um trecho e o detalhado permite até seis. Ao faltar uma referência adequada, a resposta informa a lacuna e oferece o contato humano cadastrado. Instruções personalizadas orientam a seleção. O conteúdo factual é editado nos campos da empresa.

## Simular uma conversa

Mantenha `MODO_SIMULADO=true` em todos os processos. O simulador local seleciona trechos por palavras em comum e substitui a entrega por uma confirmação local. Ele permite testar o caminho do evento até o histórico sem contas externas. Cadastre o preço do exemplo e execute:

```powershell
.venv\Scripts\python manage.py simular "Quais são os preços?" --id demonstracao-1
.venv\Scripts\python manage.py simular "Quais são os preços?" --id demonstracao-1
.venv\Scripts\python manage.py shell -c "from atendimento.models import Evento; print(list(Evento.objects.values_list('estado', flat=True)))"
```

Em um banco novo, o resultado após o worker consumir os dois webhooks é um único estado `respondido`. Para ler a resposta **fictícia** desse teste no terminal, execute:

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

## Testes

```powershell
.venv\Scripts\python manage.py test --settings=config.test_settings -v 2
.venv\Scripts\python manage.py makemigrations --check --dry-run --settings=config.test_settings
```

A suíte rápida usa SQLite em memória. Para testar no PostgreSQL do Compose, rode a suíte acima com `$env:TEST_POSTGRES='1'` na sessão do PowerShell. O usuário do banco precisa poder criar o banco temporário de testes. A suíte usa integrações simuladas em ambos os casos. A verificação final das credenciais, do recebimento público e da entrega no aparelho exige a conta OpenAI, a WABA e um número configurado.

