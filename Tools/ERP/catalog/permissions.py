from core.models import Membership


def can_manage_releases(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return Membership.objects.filter(
        user=user,
        workspace__kind="staff",
        role__in=[Membership.Role.ADMIN, Membership.Role.RELEASE_MANAGER],
    ).exists()
