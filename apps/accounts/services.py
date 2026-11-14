from django.db import transaction

from .models import StudentProfile


@transaction.atomic
def register_student(form):
    """Create identity and profile together; never attach browser drafts implicitly."""
    user = form.save()
    StudentProfile.objects.create(user=user)
    return user
