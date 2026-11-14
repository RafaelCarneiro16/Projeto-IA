from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class OwnedModel(models.Model):
    """Account-owned data. Relations must belong to that same account."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    owned_relations = ()

    class Meta:
        abstract = True

    def clean(self):
        super().clean()
        for name in self.owned_relations:
            if getattr(self, f"{name}_id", None) and self.user_id:
                related = getattr(self, name)
                if related.user_id != self.user_id:
                    raise ValidationError({name: "Selecione um registro da sua própria conta."})

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)
