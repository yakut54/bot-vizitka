LEAD_NAME = "lead_name"
LEAD_CONTACT = "lead_contact"
LEAD_QUESTION = "lead_question"

ADMIN_MENU = "admin_menu"
ADMIN_SET = "admin_set"
PRICE_TITLE = "admin_price_title"
PRICE_PRICE = "admin_price_price"
PRICE_DESC = "admin_price_desc"

OWNER_CARD = "owner_card"

LEAD_STATES = frozenset({LEAD_NAME, LEAD_CONTACT, LEAD_QUESTION})
PRICE_STATES = frozenset({PRICE_TITLE, PRICE_PRICE, PRICE_DESC})
ADMIN_STATES = frozenset({ADMIN_MENU, ADMIN_SET}) | PRICE_STATES
ROOT_SCREEN = "root"
PRICE_SCREEN = "price"

MAX_TEXT = 3900
NAME_MAX = 100
CONTACT_MAX = 100
QUESTION_MAX = 2000
FIELD_MAX = 500

FIELD_LABELS = {
    "name": "Название",
    "description": "Описание",
    "address": "Адрес",
    "phone": "Телефон",
    "website": "Сайт",
    "working_hours": "Часы работы",
}

FIELD_ALIASES = {
    "название": "name",
    "имя": "name",
    "name": "name",
    "описание": "description",
    "description": "description",
    "адрес": "address",
    "address": "address",
    "телефон": "phone",
    "phone": "phone",
    "сайт": "website",
    "website": "website",
    "часы": "working_hours",
    "hours": "working_hours",
}

ADMIN_HELP = (
    "Управление визиткой\n\n"
    "Выберите, что изменить. Команды для быстрого ввода:\n"
    "/set название|описание|адрес|телефон|сайт|часы <текст>\n"
    "/price — прайс, /leads — заявки"
)
