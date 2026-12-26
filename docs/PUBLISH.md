# Публикация выпусков Isoliner

Общий список площадок линейки, учётные записи и особенности площадок
ведутся в `C:\Dev\planetx-lite\doc\PUBLISH.md`. Здесь порядок для
Isoliner, отличия от PlanetX и журнал публикаций.

## Правила

- Выпуск объявляется на всех площадках списка, слово автора от
  4 ноября 2026 года «публикуй».
- Порядок: релизный проход (версия, changelog, руководства, PDF, архивы),
  затем GitHub и каталог, затем анонсы.
- Мелкие выпуски подряд объединяются в один анонс под последним номером.
- Каждая публикация проверяется после отправки, ссылка заносится в журнал.
- Тексты на русском - Telegram, ВК, Facebook. На английском - LinkedIn,
  X, OSGeo Discourse, Reddit.

## Площадки

| Площадка | Как публиковать |
|---|---|
| GitHub, выпуск | `releases/new?tag=<номер>`, архив `grid_isolines.zip`. Publish только когда в Assets появилась строка с размером, загрузка идёт около двух минут |
| Каталог QGIS | `plugins.qgis.org/plugins/grid_isolines/version/add/`, архив без тестов. После Save ждать смены страницы, второй раз не жать |
| Dropbox | Три архива без номера в `ИИ\Isoliner` |
| Сайт | Лендинг `site/isoliner_landing.html`, когда меняется состав инструментов. Номера версии на нём нет |
| Telegram, @qgis_isolines | Приложение Telegram, текст через буфер, пост один раз. Перед постом проверить, нет ли его уже |
| ВК, vk.ru/qgismodules | Статья и запись на стене со ссылкой на статью, у вопроса к читателям опрос с несколькими вариантами |
| OSGeo Discourse | Раздел General (id 4), тег qgis. Первая тема Isoliner ждёт одобрения модератора |
| LinkedIn | Пост на английском с хештегами |
| Facebook | Пост на русском на странице автора |
| X, @Valery35 | До 280 знаков, ссылка считается за 23 |
| Форум OSM | General talk по-английски, тег qgis. Повод - загрузка топоосновы из OSM и построение ЦМР по ней. Новичку две ссылки на пост и ограничение числа тем в первый день |
| Mastodon, en.osm.town | До 500 знаков, язык поста English |
| linux.org.ru | Новости, группа Open Source, текст на русском, ссылка обязательна, вопросов в тексте нет. Две темы за сутки, публикация после проверки модератором |
| Reddit r/QGIS, r/gis | Только автор, текст в `_social.md` |

Не используются для Isoliner: форум Rust, winget и AlternativeTo (только
PlanetX Lite).

Особенности:

- ВК. Кнопка «Создать пост» в редакторе статьи заполняет черновик записи
  ссылкой на статью. Если потом открыть «Пост» и вводить текст, ссылка
  склеивается с первым словом. Перед публикацией проверить начало текста.
- Telegram. Список чатов пересортировывается, когда приходят новые
  сообщения, а между действиями фокус возвращается окну Claude. Поэтому
  клик по строке списка может открыть не тот чат. 5 ноября 2026 года текст
  вставился в черновик личного чата (стёрт, не отправлен). Рабочий порядок:
  поиск «qgis_isolines» и Enter, затем одним пакетом клик в поле «Публикация»
  и Ctrl+V, снимок, сверка заголовка «Модули QGIS и PlanetX Lite», и только
  потом кнопка отправки.
- Reddit. Браузер помощника сайт не открывает (ограничение безопасности),
  публикует автор.

## Журнал публикаций

### Isoliner 5.13.73 для QGIS, 26 декабря 2026 года

2.09. Снос точек на поверхность ЦМР и проверка горизонталей. На синтетической сетке с шагом 30 м по ячейке получено 404,893 м, билинейно 406,929 м. Архивы и установленный модуль проверены в QGIS 4.2.3.

- [GitHub](https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.73) · [Каталог QGIS](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.73/). Контрольная сумма SHA-256 совпала. На момент проверки версия ожидала одобрения. Сканер Qt6 отметил старую ветку совместимости в algorithms.py, строка 27694.
- [Руководство на русском, стр. 67](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.73/Isoliner.pdf) · [English manual, p. 63](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.73/Isoliner_en.pdf).
- Dropbox, /ИИ/Isoliner. Проверено наличие всех трёх архивов 5.13.73.
- [Telegram](https://github.com/Valery35/qgis-isoliner/actions/runs/51873560120). Бот уведомил автора. Публикация в канале требует подтверждения.

### Isoliner 5.13.72 для QGIS, 24 декабря 2026 года

Раздел 10. Поиск прямолинейных участков русел и берегов по векторам без ЦМР, проверка освещения рельефа, удаление дублей и сопоставление сетей. У Красноуфимска найдено 45 участков русел общей длиной 18,83 км. Десять участков канав отправлены на проверку.

- [GitHub](https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.72) · [Каталог QGIS](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.72/). SHA-256 скачанного ZIP совпала. Критических замечаний нет. Версия ожидает одобрения. Проверка Qt6 отметила ветку совместимости со старым QGIS. Проверены оба пакета в QGIS 4.2.3.
- Dropbox, /ИИ/Isoliner. Проверены три ZIP версии 5.13.72 — с тестами, для каталога и с исходниками и руководствами.
- [X](https://x.com/Valery35/status/2136144020862615881) · [LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7541909992208003072/) · [Facebook](https://www.facebook.com/valery35/posts/pfbid03pwiLLsz3uDamt9YrZtpJKwTzTNufTnt9sqYDviNTqQUEwtYCNqbUTtt4P2U3F2Rl) · [Статья ВК](https://vk.ru/@qgismodules-izolainer-51372-dlya-qgis-poisk-lineamentov-po-gidroseti) · [Запись ВК](https://vk.ru/wall-241229428_97).
- [Telegram](https://github.com/Valery35/qgis-isoliner/actions/runs/51629114457). Уведомление отправлено автору. Для публикации в канале требуется нажатие кнопки «Опубликовать».

### Isoliner 5.13.71 для QGIS, 24 декабря 2026 года

Раздел 10. Проверка связности сети линеаментов, круговые секущие, системы направлений, профили уступов и независимость источников. На участке 15 × 15 км у Красноуфимска при снижении порога продолжения со 100 до 60 % число кандидатов выросло с 271 до 370.

- [GitHub](https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.71) · [Каталог QGIS](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.71/). SHA-256 скачанного ZIP совпала. Критических замечаний нет. На момент проверки версия ожидала одобрения. Отдельная проверка Qt6 отметила ветку совместимости со старым QGIS.
- Dropbox, /ИИ/Isoliner. Проверены три ZIP версии 5.13.71 — с тестами, для каталога и с исходниками и руководствами.
- [X](https://x.com/Valery35/status/2135886064699220153) · [LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7541652150184140800/) · [Facebook](https://www.facebook.com/valery35/posts/pfbid0udmcHK8RHMeTKpR7wDM1jnwKzhoVzc19zaRuf46cnhPMPsw9ga5EV7WFFWRnxQAZl) · [Статья ВК](https://vk.ru/@qgismodules-izolainer-51371-dlya-qgis-proverka-seti-lineamentov) · [Запись ВК](https://vk.ru/wall-241229428_96).
- [Telegram](https://github.com/Valery35/qgis-isoliner/actions/runs/51466464142). Отправлено уведомление автору. Для публикации в канале требуется нажатие кнопки «Опубликовать».

### Isoliner 5.13.70 и предварительная сборка для RustGIS 0.1.54, 24 декабря 2026 года

Раздел 10. Совместный анализ снимков, разрывы цепочек, разворот осей роз, плотность по Копылову и контроль исключённой длины.

- [Выпуск QGIS](https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.70) · [Каталог QGIS](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.70/). Контрольная сумма ZIP совпала. На момент проверки ожидалось одобрение.
- [Сборка RustGIS](https://github.com/Valery35/isoliner-rustgis/releases/tag/rustgis-v0.1.54) · [Заявка в каталог](https://github.com/opengeos/rustgis-plugins/pull/153) переведена в черновик. Все команды раздела 10 пока зависят от PyQGIS. Дальнейшие анонсы приостановлены.
- [X](https://x.com/Valery35/status/2135861957395955897) · [LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7541628047007911938/) · [Facebook](https://www.facebook.com/valery35/posts/pfbid027BSqe5AS3mfTybt4YA8UE7ZMtgaThwqnsVdEDn9cjUPe8Uyih11TPSngpQigrppFl).
- Уведомления автору в Telegram по [QGIS](https://github.com/Valery35/qgis-isoliner/actions/runs/51450449346) и [RustGIS](https://github.com/Valery35/isoliner-rustgis/actions/runs/51450843478). Публикация в канале не подтверждена.

### Isoliner 5.13.69 и Isoliner для RustGIS 0.1.53, 24 декабря 2026 года

Группа 10. Фильтрация дорог и просек, локальные розы, круглые окна, доступная площадь и сопоставление масштабов.

- [Выпуск QGIS](https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.69) · [Руководство RU](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.69/Isoliner.pdf) · [Руководство EN](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.69/Isoliner_en.pdf).
- [Каталог QGIS](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.69/) · [ZIP без тестов](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.69/download/). SHA-256 скачанного ZIP совпал. При загрузке ожидалось одобрение. Проверка безопасности завершилась с информационными сообщениями. По замечанию Qt6 о DistanceMeters проверили установленный модуль в QGIS 4.2.3. Он принял EPSG:32640 и отклонил EPSG:4326 и EPSG:2263.
- [Предварительная сборка для RustGIS, Windows](https://github.com/Valery35/isoliner-rustgis/releases/tag/rustgis-v0.1.53) · [Заявка в каталог](https://github.com/opengeos/rustgis-plugins/pull/153).
- [Уведомление автора по QGIS](https://github.com/Valery35/qgis-isoliner/actions/runs/51441964948) · [по RustGIS](https://github.com/Valery35/isoliner-rustgis/actions/runs/51441324059).

### Isoliner 5.13.67, 23 декабря 2026 года

Группа 10 «Линеаментный анализ» и выбор области в примере 10.10.

- [Выпуск GitHub](https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.67) · [ZIP](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.67/grid_isolines.zip) · [Руководство RU](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.67/Isoliner.pdf) · [Руководство EN](https://github.com/Valery35/qgis-isoliner/releases/download/5.13.67/Isoliner_en.pdf)
- [Каталог QGIS](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.67/) · [ZIP без тестов](https://plugins.qgis.org/plugins/grid_isolines/version/5.13.67/download/). При загрузке ожидалось одобрение. Скачанный архив совпал с выгрузочным по SHA-256. Сканер Qt6 отметил QgsUnitTypes.DistanceMeters. В QGIS 4.2.3 проверка единиц приняла EPSG:32640 и отклонила EPSG:4326 и EPSG:2263.
- [Сборка и уведомление автора в Telegram](https://github.com/Valery35/qgis-isoliner/actions/runs/51237959548) завершены успешно.

### Isoliner 5.13.47 (вместе с 5.13.46), 4 ноября 2026 года

- GitHub: https://github.com/Valery35/qgis-isoliner/releases/tag/5.13.47
- Каталог QGIS: версия 5.13.47 загружена, ждёт проверки
- ВК, статья: https://vk.ru/@qgismodules-isoliner-51347-proekciya-na-razrez-v-geopackage-bez-poter
- ВК, запись с опросом: https://vk.com/wall-241229428_46
- OSGeo Discourse: тема «Isoliner - a free QGIS plugin for kriging, contours, relief, hydrology and geological sections (5.13.47)», ждёт одобрения модератора
- LinkedIn, Facebook, X - посты 4 ноября 2026 года
- Mastodon en.osm.town - пост 5 ноября 2026 года
- linux.org.ru - новость в Open Source ждёт проверки модератором
- Форум OSM - тема в General talk сохранена черновиком, форум не дал создать ещё одну тему в первый день (повторить через сутки)
- Dropbox - обновлён
- Telegram @qgis_isolines - пост 5 ноября 2026 года
- Reddit - не опубликовано, сайт закрыт для браузера помощника
