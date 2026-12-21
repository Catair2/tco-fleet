MANAGER = "manager"
MECHANIC = "mechanic"
ACCOUNTANT = "accountant"
DRIVER = "driver"

GROUP_NAMES = {
    MANAGER: "Руководители автопарка",
    MECHANIC: "Механики",
    ACCOUNTANT: "Бухгалтеры",
    DRIVER: "Водители",
}


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser or user.groups.filter(name=GROUP_NAMES[MANAGER]).exists():
        return MANAGER
    for role in (MECHANIC, DRIVER, ACCOUNTANT):
        if user.groups.filter(name=GROUP_NAMES[role]).exists():
            return role
    return None
