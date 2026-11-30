from django.db import migrations


def iniciar(apps, schema_editor):
    for nome in ("Perfil", "Controle"):
        apps.get_model("atendimento", nome).objects.using(schema_editor.connection.alias).get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [("atendimento","0001_initial")]
    operations = [migrations.RunPython(iniciar, migrations.RunPython.noop)]

