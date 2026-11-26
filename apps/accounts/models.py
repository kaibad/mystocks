
from django.contrib.auth.models import AbstractUser

from apps.core.models import BaseModel


class User(AbstractUser, BaseModel):
    pass
