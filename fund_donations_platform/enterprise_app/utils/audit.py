from enterprise_app.models import AuditLog

def log_action(user, action_type, entity_id, notes=None):
    AuditLog.objects.create(
        action_type=action_type,
        entity_id=entity_id,
        performed_by=user,
        notes=notes
    )
