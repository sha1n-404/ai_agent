import logging

# Временный алиас: чтобы постепенно переносить имя Cardinal -> Nexus,
# экспортируем Nexus = Cardinal и даём одинаковый API.
from cardinal import Cardinal as _Cardinal


logger = logging.getLogger("Nexus.alias")


class Nexus(_Cardinal):
    pass


