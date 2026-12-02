from django.db.models import Q
from guardian.shortcuts import get_objects_for_user
from rest_framework.permissions import SAFE_METHODS, BasePermission


def visible_to(model, user):
    """Objetos que `user` puede ver: públicos, propios o compartidos vía Guardian."""
    qs = model.objects.all()
    if not user.is_authenticated:
        return qs.filter(is_public=True)
    if user.is_superuser:
        return qs
    perm = f"{model._meta.app_label}.view_{model._meta.model_name}"
    shared = get_objects_for_user(user, perm, klass=model, accept_global_perms=False)
    return qs.filter(Q(is_public=True) | Q(owner=user) | Q(pk__in=shared.values("pk")))


class ObjectLevelPermission(BasePermission):
    """
    Lectura: cualquier objeto visible (el queryset ya filtra).
    Escritura: requiere el permiso Guardian `change_<modelo>` o `delete_<modelo>` sobre ese objeto.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        action = "delete" if request.method == "DELETE" else "change"
        perm = f"{obj._meta.app_label}.{action}_{obj._meta.model_name}"
        return request.user.has_perm(perm, obj)
