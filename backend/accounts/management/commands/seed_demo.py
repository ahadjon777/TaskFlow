from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Department, Position, User

DEMO_PASSWORD = "demo12345"


class Command(BaseCommand):
    help = "Demo tashkiliy tuzilma va foydalanuvchilarni yaratadi (sinov uchun)."

    def add_arguments(self, parser):
        parser.add_argument("--yes", action="store_true",
                            help="Demo parolli hisoblarni yaratishni tasdiqlash (faqat sinov uchun)")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["yes"]:
            raise CommandError(
                "Demo hisoblar zaif parolga ega. Faqat sinov muhitida: "
                "`python manage.py seed_demo --yes`")
        director_pos, _ = Position.objects.get_or_create(name="Direktor", defaults={"level": 100})
        head_pos, _ = Position.objects.get_or_create(name="Bo‘lim boshlig‘i", defaults={"level": 50})
        staff_pos, _ = Position.objects.get_or_create(name="Mutaxassis", defaults={"level": 10})

        it, _ = Department.objects.get_or_create(name="Axborot texnologiyalari")
        ops, _ = Department.objects.get_or_create(name="Operatsiyalar")

        director, created = User.objects.get_or_create(
            username="direktor",
            defaults={"full_name": "Direktor Demo", "position": director_pos, "role": "superadmin"},
        )
        if created:
            director.set_password(DEMO_PASSWORD)
            director.must_change_password = True
            director.save()

        head, created = User.objects.get_or_create(
            username="bolim_boshligi",
            defaults={"full_name": "Bo‘lim boshlig‘i Demo", "position": head_pos,
                      "department": it, "manager": director, "role": "manager"},
        )
        if created:
            head.set_password(DEMO_PASSWORD)
            head.must_change_password = True
            head.save()

        for username, name in (("xodim1", "Xodim Bir"), ("xodim2", "Xodim Ikki")):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"full_name": name, "position": staff_pos,
                          "department": it, "manager": head},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.must_change_password = True
                user.save()

        ops_staff, created = User.objects.get_or_create(
            username="operator",
            defaults={"full_name": "Operator Demo", "position": staff_pos,
                      "department": ops, "manager": director},
        )
        if created:
            ops_staff.set_password(DEMO_PASSWORD)
            ops_staff.must_change_password = True
            ops_staff.save()

        self.stdout.write(self.style.SUCCESS(
            f"Demo foydalanuvchilar tayyor. Parol: {DEMO_PASSWORD} "
            "(ishlab chiqarishda darhol o‘zgartiring!)"))
