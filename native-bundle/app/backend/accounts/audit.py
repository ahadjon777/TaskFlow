from .models import AdminLog


def log_action(actor, action, target):
    AdminLog.objects.create(actor=actor, action=action[:200], target=str(target)[:300])


class AuditMixin:
    """Admin view'larda yaratish, o‘zgartirish va o‘chirishni jurnalga yozadi."""

    audit_label = "Obyekt"

    def perform_create(self, serializer):
        obj = serializer.save()
        log_action(self.request.user, "Yaratdi", f"{self.audit_label}: {obj}")

    def perform_update(self, serializer):
        instance = serializer.instance
        before = {f: getattr(instance, f, None) for f in serializer.validated_data if f != "password"}
        obj = serializer.save()
        changes = []
        for field, old in before.items():
            new = getattr(obj, field, None)
            if old != new:
                changes.append(f"{field}: {old or '—'} → {new or '—'}")
        if "password" in serializer.validated_data:
            changes.append("parol o‘zgartirildi")
        if changes:
            log_action(self.request.user, "O‘zgartirdi: " + "; ".join(changes),
                       f"{self.audit_label}: {obj}")

    def perform_destroy(self, instance):
        label = str(instance)
        instance.delete()
        log_action(self.request.user, "O‘chirdi", f"{self.audit_label}: {label}")
