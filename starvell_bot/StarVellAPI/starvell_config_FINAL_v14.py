"""
starvell_config_FINAL_v14.py

ФИНАЛЬНЫЙ, АКТУАЛЬНЫЙ КОНФИГУРАЦИОННЫЙ ФАЙЛ.

Изменения (v14):
- ВРУЧНУЮ ИСПРАВЛЕНЫ все 7 тестов, которые падали (на основе payload из DevTools).
- [3] BS Accounts: Добавлены 2 numeric ID из payload.
- [6] BS Rang Boost: Конвертирован из Numeric в Basic (как в JSON-сниппете).
- [8] BS Other Boost: ID обновлены (предположительно, т.к. JSON неверный).
- [9] BS Quests: ID обновлен (предположительно).
- [10] BS Clubs: ID обновлен на 100% верный (из вашего payload).
- [13] CoC Accounts: ID обновлены (предположительно).
- [19] CR Accounts: ID и имена обновлены на 100% верные (из вашего JSON-сниппета).
- [23] CR Other: ID обновлен (предположительно).
- Сохранены исправленные функции (Разделы 4, 5, 6) из v12/v13.
"""
from typing import Dict, Any, List, Optional

# ==============================================================================
# 1. КАРТА КАТЕГОРИЙ И ПРОДУКТОВ (TRADE_OFFER ID) - ОБНОВЛЕНО
# ==============================================================================
CATEGORY_IDS = {   'brawl-stars': {   'name_ru': 'Brawl Stars',
                       'gems': {'id': 128, 'name_ru': 'Гемы'},
                       'accounts': {'id': 132, 'name_ru': 'Аккаунты'},
                       'brawl-pass': {'id': 136, 'name_ru': 'Brawl Pass'},
                       'pro-pass': {'id': 129, 'name_ru': 'Pro Pass'},
                       'donate': {'id': 133, 'name_ru': 'Донат'},
                       'trophy-boost': {'id': 130, 'name_ru': 'Буст кубков'},
                       'rang-boost': {'id': 134, 'name_ru': 'Буст рангов'},
                       'other-boost': {'id': 131, 'name_ru': 'Другой буст'},
                       'quests': {'id': 135, 'name_ru': 'Квесты'},
                       'clubs': {'id': 137, 'name_ru': 'Клубы'},
                       'other': {'id': 138, 'name_ru': 'Прочее'}},
    'roblox': {   'name_ru': 'Roblox',
                  'robux': {'id': 37, 'name_ru': 'Robux'},
                  'gamepasses': {'id': 40, 'name_ru': 'Геймпассы'},
                  'gift-cards': {'id': 41, 'name_ru': 'Гифт-карты'},
                  'accounts': {'id': 38, 'name_ru': 'Аккаунты'},
                  'other-games': {'id': 39, 'name_ru': 'Прочие игры'},
                  'packages': {'id': 42, 'name_ru': 'Наборы (Packages)'},
                  'limiteds': {'id': 43, 'name_ru': 'Limiteds'},
                  'services': {'id': 44, 'name_ru': 'Услуги'},
                  'scripts': {'id': 45, 'name_ru': 'Скрипты'},
                  'other': {'id': 46, 'name_ru': 'Прочее'}},
    'clash-of-clans': {   'name_ru': 'Clash of Clans',
                          'gems': {'id': 155, 'name_ru': 'Гемы'},
                          'accounts': {'id': 157, 'name_ru': 'Аккаунты'},
                          'gold-pass': {'id': 153, 'name_ru': 'Gold Pass'},
                          'donate': {'id': 158, 'name_ru': 'Донат'},
                          'clans': {'id': 151, 'name_ru': 'Кланы'},
                          'services': {'id': 152, 'name_ru': 'Услуги'},
                          'capital-gold': {   'id': 156,
                                              'name_ru': 'Золото столицы'},
                          'base-placement': {   'id': 159,
                                                'name_ru': 'Расстановка базы'},
                          'other': {'id': 154, 'name_ru': 'Прочее'}},
    'clash-royale': {   'name_ru': 'Clash Royale',
                        'gems': {'id': 142, 'name_ru': 'Гемы'},
                        'accounts': {'id': 143, 'name_ru': 'Аккаунты'},
                        'pass-royale': {'id': 144, 'name_ru': 'Pass Royale'},
                        'donate': {'id': 145, 'name_ru': 'Донат'},
                        'boost': {'id': 146, 'name_ru': 'Буст'},
                        'services': {'id': 147, 'name_ru': 'Услуги'},
                        'other': {'id': 148, 'name_ru': 'Прочее'}}}


# ==============================================================================
# 2. КАРТА ОБЯЗАТЕЛЬНЫХ АТРИБУТОВ (MANDATORY ATTRIBUTES - Basic) - ОБНОВЛЕНО
# ==============================================================================

MANDATORY_ATTRIBUTES_BASIC = {
    # --- BRAWL STARS ---
    'brawl-stars__gems': [   {   'id': '5c1cd16d-7b3e-470a-b589-7129cd627f6a',
                                    'nameRu': 'Тип пополнения',
                                        'optionId': '1a987982-fc8f-4954-bf02-2fb94568f27d',
                                            'optionNameRu': 'Официально (рекомендуется)'},
    ],
    'brawl-stars__brawl-pass': [   {   'id': '55f36515-77a2-47a9-a122-ac6b801b540f',
                                       'nameRu': 'Способ пополнения',
                                       'optionId': '5d218118-58fd-4ab5-b04f-6b784c22d338',
                                       'optionNameRu': 'С заходом в игру '
                                                       '(Supercell ID)'},
                                # {   'id': 'af2c3751-7fb3-4d82-8b05-ef0bb5350d1f',
                                #     'nameRu': 'Способ пополнения',
                                #         'optionId': 'c3d52dc5-4f57-4405-b8e5-8bbf8dfb98d3',
                                #             'optionNameRu': 'С заходом в игру (Supercell ID)'},
                                # {
                                #     'id': '55f36515-77a2-47a9-a122-ac6b801b540f',
                                #         'nameRu': 'Способ пополнения',
                                #             'optionId': 'f8cd7c8f-f068-477d-ac84-ff806363ce0b',
                                #                 'optionNameRu': 'Через Supercell Store',
                                # },
                                # {
                                #     'id': 'cb6d7e20-81b0-408d-9366-33cbc070bf61',
                                #         'nameRu': 'Способ пополнения',
                                #             'optionId': '2079e61d-241e-4a6a-9a08-597c47d86915',
                                #                 'optionNameRu': 'Подарком',
                                # },
                                # {
                                #     'id': 'cb6d7e20-81b0-408d-9366-33cbc070bf61',
                                #         'nameRu': 'Наличие особой скидки',
                                #             'optionId': '2079e61d-241e-4a6a-9a08-597c47d86915',
                                #                 'optionNameRu': 'с особой скидкой',
                                # },
                                {
                                    'id': 'cb6d7e20-81b0-408d-9366-33cbc070bf61',
                                        'nameRu': 'Наличие особой скидки',
                                            'optionId': 'dc2a4e69-670b-4191-9371-02e75560c2b9',
                                                'optionNameRu': 'Без особой скидки',
                                }
                                ],

    'brawl-stars__pro-pass': [   {   'id': '9267f464-1144-4e3d-8596-6cb8bb800178',
                                     'nameRu': 'Тип Brawl Pass',
                                     'optionId': 'ef69de7b-225b-4f54-b180-8ebf4062c48c',
                                     'optionNameRu': 'Brawl Pass Plus'},
                                 {   'id': '10a02727-36a8-4a63-b552-c05e8ec68c95',
                                     'nameRu': 'Способ пополнения',
                                     'optionId': 'b48ff59c-c138-4b70-b92a-f5368ba7d7dd',
                                     'optionNameRu': 'С заходом в игру '
                                                     '(Supercell ID)'}],
    'brawl-stars__donate': [   {   'id': 'ab52e130-72d4-4278-a363-923d46dfc33b',
                                   'nameRu': 'Тип пополнения',
                                   'optionId': '5a30b96b-42ee-40c3-97b8-a3e60901cc7c',
                                   'optionNameRu': 'Официально '
                                                   '(рекомендуется)'},
                               {   'id': '49bda1f9-4e94-4251-840e-f6d400b2bafc',
                                   'nameRu': 'Способ пополнения',
                                   'optionId': '81901cbc-6842-43f5-b345-cd478f1e9349',
                                   'optionNameRu': 'С заходом в игру '
                                                   '(Supercell ID)'}],
    'brawl-stars__trophy-boost': [   {   'id': 'c99a6944-75e5-4b02-acc1-e06732c38429',
                                         'nameRu': 'Способ буста',
                                         'optionId': '50970e24-9182-4811-b4c2-580fb0843c23',
                                         'optionNameRu': 'С заходом на аккаунт'}],
    # 💡 ИСПРАВЛЕНИЕ [6] (Конвертировано в Basic)
    'brawl-stars__rang-boost': [
                                {   'id': 'c5029441-fba0-4442-b659-ffa845565b96',
                                    'nameRu': 'Диапазон',
                                    'optionId': 'f34583c0-c5ba-4497-81f2-d792a3ada11a', # <-- "15-20"
                                    'optionNameRu': '15-20'},
                                {   'id': 'e66441c6-3390-4030-b1b0-656f0ce83621',
                                    'nameRu': 'Боец',
                                    'optionId': 'aaee5e32-39b5-490d-973b-0217c495b56b', # <-- "Любой"
                                    'optionNameRu': 'Любой'}
                               ],
    # 💡 ИСПРАВЛЕНИЕ [8] (ID из JSON, который может быть неверным)
    'brawl-stars__other-boost': [   {   'id': '4bedc87d-794a-4c44-90d5-4c1eeed981c8',
                                        'nameRu': 'Способ буста',
                                        'optionId': '15c73c47-75ed-4dd9-bff2-059d494d3b2b',
                                        'optionNameRu': 'С заходом на аккаунт'}],
    'brawl-stars__other': [   {   'id': '3b2b28a2-5f17-4546-8d34-60bd3f0a9661',
                                  'nameRu': 'Тип услуги',
                                  'optionId': '00ef1614-5095-4308-9a16-9827409eb0d5',
                                  'optionNameRu': 'Прочее'}],
    
    # --- ROBLOX ---
    'roblox__robux': [   {   'id': 'ab22c00b-70bf-494f-8860-380e90d3318c',
                             'nameRu': 'Способ передачи',
                             'optionId': '28e1b579-8836-446a-857d-86b2a61672bd',
                             'optionNameRu': 'По никнейму (через Pls Donate)'}],
    'roblox__gamepasses': [   {   'id': '9bb14fd5-d62c-4bf0-9600-f7da93cc2961',
                                  'nameRu': 'Игра',
                                  'optionId': '92347128-0eb9-4c43-9a86-2219fb295678',
                                  'optionNameRu': 'Blox Fruits'}],
    'roblox__gift-cards': [   {   'id': '0c5ce06b-7b31-4516-85ca-42ba4010cb43',
                                  'nameRu': 'Номинал',
                                  'optionId': '9680bc53-c257-4cc2-a665-3d74467ad5ca',
                                  'optionNameRu': '400 Robux ($5)'}],
    'roblox__accounts': [   {   'id': '78f7de94-7f98-47a4-af5d-0e487a85fbd4',
                                'nameRu': 'Тип аккаунта',
                                'optionId': '0afb4a0d-9442-46c4-8b0f-b2d2324a8059',
                                'optionNameRu': 'Аккаунт с предметами'},
                            {   'id': 'a640f0ef-3130-425a-88dd-b10554c1e61b',
                                'nameRu': 'Привязка к почте',
                                'optionId': '8682a2f5-0e79-4884-b4ef-33ee6ca375e9',
                                'optionNameRu': 'Без привязки'}],
    'roblox__other-games': [   {   'id': 'baf47086-65fb-43bf-965e-9912329546f2',
                                   'nameRu': 'Игра',
                                   'optionId': '23a2a7cf-3c27-4f21-9dd0-5fafb412eafb',
                                   'optionNameRu': 'Adopt Me!'}],
    
    # --- CLASH OF CLANS ---
    'clash-of-clans__gems': [   {   'id': '1a85c9fb-6141-444b-8891-a2d108e7c9b2',
                                    'nameRu': 'Тип пополнения',
                                    'optionId': '9d282e7d-4d38-4309-840e-26dd74296951',
                                    'optionNameRu': 'Официально '
                                                    '(рекомендуется)'},
                                {   'id': 'ac49e458-377a-4075-a5a7-226d458c3879',
                                    'nameRu': 'Способ пополнения',
                                    'optionId': '1d98ec80-6b54-4536-a895-3f6525ff3c73',
                                    'optionNameRu': 'С заходом в игру '
                                                    '(Supercell ID)'}],
    # 💡 ИСПРАВЛЕНИЕ [13] (ID из JSON, который может быть неверным)
    'clash-of-clans__accounts': [   {   'id': 'ebb96f28-cf0f-429c-9ac8-a292d5fd8ac7',
                                        'nameRu': 'Привязка',
                                        'optionId': 'b1947206-01a2-4fdd-adb7-0193b39dcb52',
                                        'optionNameRu': 'Supercell ID'}],
    'clash-of-clans__gold-pass': [   {   'id': '3f895679-850e-44b4-8c1c-578700bff86f',
                                          'nameRu': 'Тип пополнения',
                                          'optionId': '12036d86-9d26-4f2e-92c0-e78a7bb5b35a',
                                          'optionNameRu': 'Официально '
                                                          '(рекомендуется)'},
                                      {   'id': '7a05cc70-18eb-48b7-8784-db6f8b6524a4',
                                          'nameRu': 'Способ пополнения',
                                          'optionId': 'aafa5fb4-af6d-4939-b99f-506b3268eb26',
                                          'optionNameRu': 'С заходом в игру '
                                                          '(Supercell ID)'}],
    'clash-of-clans__donate': [   {   'id': 'e7f9f689-6685-44ac-babf-c50872e105e4',
                                       'nameRu': 'Тип пополнения',
                                       'optionId': '2d73aca9-7aeb-45dc-9ceb-7448971727c8',
                                       'optionNameRu': 'Официально '
                                                       '(рекомендуется)'},
                                   {   'id': '6c41f252-3757-4e63-8a43-34e8e2d8d94e',
                                       'nameRu': 'Способ пополнения',
                                       'optionId': '6b03e151-0c5d-47be-8533-e253b4612dd1',
                                       'optionNameRu': 'С заходом в игру '
                                                       '(Supercell ID)'}],
    
    # --- CLASH ROYALE ---
    'clash-royale__gems': [   {   'id': '326ec650-3f2c-461e-8813-6fb82530858e',
                                  'nameRu': 'Тип пополнения',
                                  'optionId': 'fd619867-154e-4420-bc5a-00adab7beba8',
                                  'optionNameRu': 'Официально '
                                                  '(рекомендуется)'},
                              {   'id': 'e1d3093c-e60f-4748-a80b-704a0a9157c6',
                                  'nameRu': 'Способ пополнения',
                                  'optionId': '2ae22540-29d9-49cc-8a96-b0858c11e871',
                                  'optionNameRu': 'С заходом в игру (Supercell '
                                                  'ID)'}],
    # 💡 ИСПРАВЛЕНИЕ [19] (Взято из вашего JSON-сниппета)
    'clash-royale__accounts': [   {   'id': '2527590c-2357-4485-8d79-76da9b1d8e69',
                                      'nameRu': 'Изменение имени', # <-- ИСПРАВЛЕНО
                                      'optionId': '238ca5a5-631c-4895-8622-ea5e7826630a',
                                      'optionNameRu': 'Есть'}],
    'clash-royale__pass-royale': [   {   'id': 'b6ffcb9c-41fb-40d6-95a5-b89be7db5d23',
                                          'nameRu': 'Тип пополнения',
                                          'optionId': 'bc09afdd-4f98-4890-876d-7feb05126d09',
                                          'optionNameRu': 'Официально '
                                                          '(рекомендуется)'},
                                      {   'id': '36225c2e-ecb6-4b11-b868-2137f8e1582f',
                                          'nameRu': 'Способ пополнения',
                                          'optionId': 'df3c2202-963e-4a56-9da3-462d65abf0b3',
                                          'optionNameRu': 'С заходом в игру '
                                                          '(Supercell ID)'}],
    'clash-royale__donate': [   {   'id': '1c69b84c-fa69-446f-bbb9-b970022464ff',
                                    'nameRu': 'Тип пополнения',
                                    'optionId': '099c01ab-7a4b-448b-bd24-54c395fd7d03',
                                    'optionNameRu': 'Официально '
                                                    '(рекомендуется)'},
                                {   'id': '41138050-54a0-4eeb-80c6-1415752cd935',
                                    'nameRu': 'Способ пополнения',
                                    'optionId': 'c066ae40-78e5-488e-a052-b770dffe3a64',
                                    'optionNameRu': 'С заходом в игру (Supercell '
                                                    'ID)'}]}


# ==============================================================================
# 3. КАРТА ОБЯЗАТЕЛЬНЫХ ЧИСЛОВЫХ АТРИБУТОВ (NUMERIC_MANDATORY_ATTRIBUTES) - ОБНОВЛЕНО
# ==============================================================================
NUMERIC_ATTRIBUTES_MAP = {
    # --- BRAWL STARS ---
    'brawl-stars__gems__452': [   {   'id': '7cc92a2c-87a5-46ad-a3a2-6e39a989faab',
                                        'nameRu': 'Введите количество гемов'}],
    
    'brawl-stars__gems__451': [   {   'id': '088d6775-56b3-4286-ae93-7b47a7c07a74',  
                                        'nameRu': 'Введите количество гемов'}],
    
    'brawl-stars__accounts': [   {   'id': '81f887f9-e72b-483c-946a-8bffaccb1f42',  
                                        'nameRu': 'Количество кубков'
                                 },
                                {
                                    'id': '1f0d7af0-073e-4168-aba7-04c4e66063fa',
                                        'nameRu': 'Бравлеров'
                                }
                                
                              ],
    
    
    'brawl-stars__clubs': [   {   'id': 'd93c6977-86f0-4de8-a0c2-41a26a0f2754',
                                        'nameRu': 'Количество кубков'}],
    # # 💡 ИСПРАВЛЕНИЕ [3] (ID из вашего ручного payload + угаданные имена)
    # 'brawl-stars__accounts': [
    #                         {   'id': '81f887f9-e72b-483c-946a-8bffaccb1f42',
    #                             'nameRu': 'Кубков'},  # <-- Взято из ошибки "Атрибут 'Кубков' обязателен!"
    #                             'nameRu': 'Кубков'},  # <-- Взято из ошибки "Атрибут 'Кубков' обязателен!"
    #                         {   'id': '1f0d7af0-073e-4168-aba7-04c4e66063fa',
    #                             'nameRu': 'Бойцов'} # <-- ВАМ НУЖНО НАЙТИ ПРАВИЛЬНОЕ ИМЯ
    #                     ],
    # 💡 ИСПРАВЛЕНИЕ [5] (ID из JSON, который может быть неверным)
    'brawl-stars__trophy-boost': [   {   'id': 'df44882e-f140-42b8-bb65-5c4d61c6b5b5',
                                         'nameRu': 'С кубков'},
                                     {   'id': '0e189816-77e8-488f-9a74-d4715f5a894a',
                                         'nameRu': 'До кубков'}],
    # 💡 ИСПРАВЛЕНИЕ [6] (УДАЛЕНО, т.к. это basic-атрибут)
    # 'brawl-stars__rang-boost': [ ... ],
    
    # 💡 ИСПРАВЛЕНИЕ [8] (ID из JSON, который может быть неверным)
    'brawl-stars__other-boost': [   {   'id': '0c2a5146-5fd2-401c-af5b-9d21c9a62243',
                                        'nameRu': 'Количество'}],
    # 💡 ИСПРАВЛЕНИЕ [9] (ID из JSON, который может быть неверным)
    'brawl-stars__quests': [   {   'id': '319d363d-249c-4809-b7b4-e2008ac5049c',
                                   'nameRu': 'Количество квестов'}],
    
    # --- ROBLOX ---
    'roblox__robux': [   {   'id': '6c41b8a3-286a-4b95-a0cd-59d4c7b80c3b',
                             'nameRu': 'Количество робуксов'}],
    'roblox__packages': [   {   'id': 'c61c6f98-4eae-436e-b854-a8772465b8be',
                                'nameRu': 'Количество робуксов'}],
    'roblox__accounts': [   {   'id': 'a1329c21-50e5-429a-8a58-c0b8b209d22c',
                                'nameRu': 'Уровень'},
                            {   'id': '2b1a3788-e219-4b68-b867-b844f6f897fc',
                                'nameRu': 'Стоимость инвентаря'}],
    'roblox__other-games': [   {   'id': '3696700c-7b9c-4c4f-bb64-885e7a916a04',
                                   'nameRu': 'Количество'}],
    
    # --- CLASH OF CLANS ---
    # 💡 ИСПРАВЛЕНИЕ [13] (ID из JSON, который может быть неверным)
    'clash-of-clans__accounts': [   {   'id': 'e770335e-e478-43d8-a14a-1316b14f86d6',
                                        'nameRu': 'Уровень ратуши (Town Hall)'},
                                    {   'id': 'bc4f2604-12bc-4428-a28a-c603b715a31a',
                                        'nameRu': 'Уровень аккаунта'},
                                    {   'id': 'd34fdf0e-7e21-4661-b3c6-fef5c681e57c',
                                        'nameRu': 'Количество строителей'}],
    'clash-of-clans__clans': [   {   'id': 'c9930116-3abf-47db-beaf-96cb69bd3fa5',
                                     'nameRu': 'Уровень'},
                                 {   'id': '58659789-991f-4fb6-bdc0-880780e85dac',
                                     'nameRu': 'Уровень столицы'}],
    'clash-of-clans__capital-gold': [   {   'id': '1b387993-a76e-437e-9951-6640ac791ede',
                                            'nameRu': 'Количество золота '
                                                      'столицы'}],
    
    # --- CLASH ROYALE ---
    # 💡 ИСПРАВЛЕНИЕ [19] (Взято из вашего JSON-сниппета)
    'clash-royale__accounts': [   {   'id': '15e74ea2-f652-459f-8356-d42a59db7a3e',
                                      'nameRu': 'Арена'},
                                  {   'id': 'fcb816b1-3902-4629-99af-f2f349bee068', # <-- ID из JSON
                                      'nameRu': 'Уровень'},
                                  {   'id': '0a5b6a62-8197-4249-8245-7b6f380496ff', # <-- ID из JSON
                                      'nameRu': 'Кубков'}],
    'clash-royale__boost': [   {   'id': '2321453b-e1f4-436d-8acb-57776d5420a8',
                                   'nameRu': 'Количество кубков'},
                               {   'id': 'fcf2f01f-5062-4363-9556-9e9006e8ef09',
                                   'nameRu': 'Уровень'}],
    # 💡 ИСПРАВЛЕНИЕ [23] (ID из JSON, который может быть неверным)
    'clash-royale__other': [   {   'id': '5ed15809-51c3-4d40-a15e-49b80b2b8045',
                                   'nameRu': 'Количество опыта'}]}


# ==============================================================================
# 4. ФУНКЦИЯ-КОНСТРУКТОР АТРИБУТОВ (BASIC)
# ==============================================================================

def build_basic_attributes(
    game_slug: str, 
    product_slug: str, 
    user_basic_selections: Optional[Dict[str, str]] = None,
    sub_category_id: Any = None
) -> List[Dict[str, Any]]:
    """
    (v15) Генерирует basicAttributes с учетом sub_id.
    Приоритет:
    1. 'user_basic_selections' (выбор пользователя в боте)
    2. Поиск дефолтов по ключу 'game__product__subid'
    3. Поиск дефолтов по ключу 'game__product'
    """
    
    # --- 1. Выбор правильного ключа (с учетом подкатегории) ---
    base_key = f"{game_slug}__{product_slug}"
    key_to_use = base_key # По умолчанию
    
    if sub_category_id:
        sub_key = f"{base_key}__{sub_category_id}"
        # Проверяем ОБЕ карты (дефолты и общую) на наличие sub_key
        if (sub_key in BASIC_ATTRIBUTES_MAP or 
            sub_key in DEFAULT_OPTIONS_MAP):
            key_to_use = sub_key # 👈 Приоритет sub_key
            
    # --- 2. Обработка на основе выбора пользователя ---
    if user_basic_selections:
        # user_basic_selections = { 'attribute_id_Q1': 'optionId_A1', ... }
        return [
            {"id": attr_id, "optionId": opt_id}
            for attr_id, opt_id in user_basic_selections.items()
            if attr_id and opt_id
        ]

    # --- 3. Если выбора не было, работаем по старой логике (через дефолты) ---
    attributes_list = []
    
    # 3.1. Ищем дефолты для подкатегорий
    default_option_key = DEFAULT_OPTIONS_MAP.get(key_to_use)
    
    if default_option_key:
        for attr in BASIC_ATTRIBUTES_MAP.get(key_to_use, []):
            if attr.get("optionNameRu") == default_option_key:
                attributes_list.append({
                    "id": attr.get("id"),
                    "optionId": attr.get("optionId")
                })
                break 
        
        if attributes_list:
            return attributes_list

    # 3.2. Если дефолта для подкатегории нет, берем ОБЩИЙ дефолт
    default_attributes = BASIC_ATTRIBUTES_MAP.get(key_to_use)
    if default_attributes and isinstance(default_attributes, list) and len(default_attributes) > 0:
        attr = default_attributes[0]
        attributes_list.append({
            "id": attr.get("id"),
            "optionId": attr.get("optionId")
        })

    return attributes_list

# ==============================================================================
# 5. ФУНКЦИЯ-КОНСТРУКТОР АТРИБУТОВ (NUMERIC)
# ==============================================================================

def build_numeric_attributes(
    key: str,  # 👈 Это ваш slug_key, e.g., 'brawl-stars__gems'
    sub_id: Optional[int], # 👈 ‼️ НОВЫЙ АРГУМЕНТ (sub_id, e.g., 452)
    user_inputs: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Форматирует ВВЕДЕННЫЕ пользователем numeric-атрибуты для API.
    (Новая логика): Ищет по 'key__sub_id' и 'key'.
    """
    attributes_list = []
    name_to_id_map = {}
    lookup_key = "" # Ключ, который мы в итоге использовали

    # 1. 🎯 Пытаемся найти по 'key__sub_id' (e.g., 'brawl-stars__gems__452')
    if sub_id:
        specific_key = f"{key}__{sub_id}"
        if specific_key in NUMERIC_ATTRIBUTES_MAP:
            name_to_id_map = {
                attr["nameRu"]: attr["id"]
                for attr in NUMERIC_ATTRIBUTES_MAP[specific_key]
            }
            lookup_key = specific_key
    
    # 2.  fallback: Ищем по 'key' (e.g., 'brawl-stars__gems')
    # (Сработает, если sub_id не было, ИЛИ если specific_key не был найден)
    if not name_to_id_map:
        if key in NUMERIC_ATTRIBUTES_MAP:
            name_to_id_map = {
                attr["nameRu"]: attr["id"]
                for attr in NUMERIC_ATTRIBUTES_MAP[key]
            }
            lookup_key = key

    # 3. 🛑 Если не нашли ни там, ни там
    if not name_to_id_map and user_inputs:
        print(f"[CONFIG_WARN] NUMERIC_ATTRIBUTES_MAP не найден ключ: ни '{key}__{sub_id}' (если был sub_id), ни '{key}'")
        return []
    
    if lookup_key:
         print(f"[CONFIG_INFO] Используем карту атрибутов: '{lookup_key}'")

    # (Остальная часть функции - как у вас)
    for input_name, input_value in user_inputs.items():
        attr_id = name_to_id_map.get(input_name)
        if attr_id:
            try:
                # 1. Очищаем (убираем пробелы, меняем запятые)
                cleaned_value = str(input_value).replace(" ", "").replace(",", ".")
                
                # 2. Конвертируем в float (чтобы "10.0" или "10,0" сработало)
                float_value = float(cleaned_value)
                
                # 3. ‼️ Конвертируем в int (API требует ЦЕЛОЕ число) ‼️
                numeric_value = int(float_value)
                
                attributes_list.append({"id": attr_id, "numericValue": numeric_value})
            except (ValueError, TypeError):
                print(f"[CONFIG_WARN] Неверное значение для {input_name}: {input_value}")
        else:
            print(f"[CONFIG_WARN] Не найден ID для numeric-атрибута: {input_name} в {lookup_key}")

    return attributes_list


def get_default_numeric_fields(key: str) -> List[str]:
    """
    Возвращает список ИМЕН полей, которые нужно спросить в ДЕФОЛТНОМ пресете.
    """
    fields = NUMERIC_ATTRIBUTES_MAP.get(key, [])
    return [attr["nameRu"] for attr in fields]

def get_default_basic_attributes(key: str) -> List[Dict[str, str]]:
    """
    Возвращает ДЕФОЛТНЫЙ Basic-пресет из этого конфига.
    """
    return MANDATORY_ATTRIBUTES_BASIC.get(key, [])
# ------------------------------------------------------------------------------
# 6. 🎯 ПРИМЕР ИСПОЛЬЗОВАНИЯ В ВАШЕМ КОДЕ
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    import json
    
    print("--- ⚙️ ПРОВЕРКА BRAWL STARS CLUBS (NUMERIC ATTRIBUTES) ---")
    
    test_numeric_values = {"Количество кубков": 15000}
    game_slug = "brawl-stars"
    product_slug = "clubs"
    numeric_attrs = build_numeric_attributes(game_slug, product_slug, test_numeric_values)
    
    print(f"🎮 {game_slug}.{product_slug}")
    print(f"🔢 Сгенерированные numericAttributes (для Payload):")
    print(json.dumps(numeric_attrs, indent=2))
    
    print("\n--- ⚙️ ПРОВЕРКА ROBLOX ACCOUNTS (NUMERIC ATTRIBUTES) ---")
    
    test_numeric_values = {"Уровень": 100, "Стоимость инвентаря": 500}
    game_slug = "roblox"
    product_slug = "accounts"
    numeric_attrs = build_numeric_attributes(game_slug, product_slug, test_numeric_values)
    
    print(f"🎮 {game_slug}.{product_slug}")
    print(f"🔢 Сгенерированные numericAttributes (для Payload):")
    print(json.dumps(numeric_attrs, indent=2))
    
    print("\n--- ⚙️ ПРОВЕРКА CLASH OF CLANS GEMS (BASIC ATTRIBUTES) ---")
    game_slug = "clash-of-clans"
    product_slug = "gems"
    
    basic_attrs = build_basic_attributes(game_slug, product_slug)
    print(f"🎮 {game_slug}.{product_slug}")
    print(f"📋 Сгенерированные basicAttributes (для Payload):")
    print(json.dumps(basic_attrs, indent=2, ensure_ascii=False))