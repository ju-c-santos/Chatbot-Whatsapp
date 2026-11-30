from django.db import models


class Perfil(models.Model):
    nome = models.CharField("nome da empresa", max_length=160, blank=True)
    descricao = models.TextField("descrição", blank=True)
    horarios = models.TextField("horários", blank=True)
    produtos = models.TextField("produtos ou serviços", blank=True)
    precos = models.TextField("preços", blank=True)
    politicas = models.TextField("políticas", blank=True)
    faq = models.TextField("perguntas frequentes", blank=True)
    humano = models.CharField("contato para atendimento humano", max_length=200, blank=True)
    tom = models.CharField("tom de voz", max_length=12, default="cordial",
                           choices=[("direto","Direto"), ("cordial","Cordial"), ("formal","Formal")])
    tamanho = models.CharField("tamanho da resposta", max_length=12, default="curta",
                               choices=[("curta","Curta"), ("detalhada","Detalhada")])
    emojis = models.BooleanField("usar emojis", default=False)
    instrucoes = models.TextField("instruções personalizadas", blank=True)

    def __str__(self):
        return self.nome or "Configuração do atendimento"

    class Meta:
        verbose_name = "perfil de atendimento"
        verbose_name_plural = "perfil de atendimento"


class Controle(models.Model):
    ativo = models.BooleanField(default=True)
    geracao = models.PositiveBigIntegerField(default=0)
    reativado = models.DateTimeField(null=True)


class Mensagem(models.Model):
    numero = models.CharField(max_length=64)
    contato = models.CharField(max_length=64)
    instante = models.DateTimeField(db_index=True)
    papel = models.CharField(max_length=10)
    texto = models.TextField()

    class Meta:
        indexes = [models.Index(fields=["numero","contato","instante"])]


class Evento(models.Model):
    chave = models.CharField(max_length=64, unique=True)
    mensagem = models.OneToOneField(Mensagem, null=True, on_delete=models.SET_NULL)
    geracao = models.PositiveBigIntegerField()
    estado = models.CharField(max_length=16, db_index=True)
    recebido = models.DateTimeField(auto_now_add=True, db_index=True)

