from functools import wraps

from django.core.exceptions import PermissionDenied


def manager_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_manager:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper


def technician_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_technician:
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper
