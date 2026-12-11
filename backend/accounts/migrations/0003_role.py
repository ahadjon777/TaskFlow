from django.db import migrations, models


def assign_roles(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    for user in User.objects.all():
        if user.is_superuser or user.is_staff:
            user.role = "superadmin"
        elif user.subordinates.exists():
            user.role = "manager"
        else:
            user.role = "employee"
        user.save(update_fields=["role"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_user_must_change_password"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[("superadmin", "Super admin"), ("manager", "Rahbar"), ("employee", "Xodim")],
                default="employee",
                help_text="Hisob va tuzilmani faqat super admin boshqaradi.",
                max_length=12,
                verbose_name="Rol",
            ),
        ),
        migrations.RunPython(assign_roles, migrations.RunPython.noop),
    ]
