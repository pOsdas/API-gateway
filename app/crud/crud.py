"""
create
read
update
delete
"""
# import json
# import httpx
from django.db import IntegrityError
from typing import Sequence, Optional
from django.core.exceptions import ObjectDoesNotExist, ValidationError

from backend.app.models import User


# ---- users ----
def create_simple_user() -> Optional[User]:
    try:
        return User.objects.create(role="employer")
    except IntegrityError as e:
        raise
    except ValidationError as e:
        raise


def create_super_user() -> Optional[User]:
    try:
        return User.objects.create(role="administrator")
    except IntegrityError as e:
        raise
    except ValidationError as e:
        raise


def get_all_users() -> Sequence[User]:
    return list(User.objects.order_by("user_id"))


def get_user(
        user_id: int,
) -> Optional[User]:
    try:
        user = User.objects.get(user_id=user_id)
        return user
    except ObjectDoesNotExist:
        raise


def delete_auth_user(
        user_id: int,
) -> None:
    user = get_user(user_id)
    if user:
        user.delete()
