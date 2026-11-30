from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.views.decorators.http import require_POST
from .models import Controle, Perfil
from .fluxo import alternar
from .provedores import FalhaProvedor, responder

admin.site.site_header = "Central de atendimento"
admin.site.site_title = "Atendimento"
admin.site.index_title = "Administração"


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    change_form_template = "admin/perfil.html"
    fieldsets = [
        ("Empresa", {"fields":("nome","descricao","horarios","produtos","precos","politicas","faq","humano"),
                     "description":"Use uma informação completa por linha. Inclua o produto no preço e a pergunta na resposta da FAQ."}),
        ("Estilo de atendimento", {"fields":("tom","tamanho","emojis","instrucoes")}),
    ]

    def has_add_permission(self,request):
        return False

    def has_delete_permission(self,request,obj=None):
        return False

    def get_urls(self):
        wrap = self.admin_site.admin_view
        return [path("alternar/",wrap(require_POST(self.toggle)),name="alternar"),
                path("previa/",wrap(self.previa),name="previa")] + super().get_urls()

    def change_view(self,request,object_id,form_url="",extra_context=None):
        return super().change_view(request,object_id,form_url,{"controle":Controle.objects.get(pk=1)})

    def toggle(self,request):
        if not self.has_change_permission(request):
            raise PermissionDenied
        alternar()
        return HttpResponseRedirect(reverse("admin:atendimento_perfil_change",args=[1]))

    def previa(self,request):
        if not self.has_change_permission(request):
            raise PermissionDenied
        pergunta = request.POST.get("pergunta","").strip()[:4096]
        resposta = ""
        if pergunta:
            try:
                resposta = responder(Perfil.objects.get(pk=1),[],pergunta)
            except FalhaProvedor:
                resposta = "Não foi possível gerar a prévia. Verifique a configuração da IA."
        return TemplateResponse(request,"admin/previa.html",{**self.admin_site.each_context(request),
            "title":"Prévia do atendimento","pergunta":pergunta,"resposta":resposta})

