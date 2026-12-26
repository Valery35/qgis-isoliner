# -*- coding: utf-8 -*-
#
# Isoliner - грид и изолинии (QGIS).
# © 2026 ООО «Информ++» (www.informpp.ru).
# SPDX-License-Identifier: GPL-2.0-or-later
#
"""Двуязычие интерфейса и справки (RU/EN).

Простой словарный слой: исходные строки в коде - русские, при английском
языке они подменяются на английские по таблице TRANSLATIONS. Если перевода
нет, возвращается исходная (русская) строка - плагин остаётся рабочим. Модуль
не импортирует QGIS на верхнем уровне, поэтому таблицу переводов можно
проверять обычным Python (см. tests/test_i18n.py).

Языков два, и они независимы. Язык интерфейса - подписи, меню, названия
инструментов, журнал. Язык справки - боковая справка инструмента, подсказки
параметров и PDF-руководство. Развели их по просьбе пользователя: интерфейс
QGIS у него английский, потому что русский перевод самого QGIS местами
кривой, а справку ему удобнее читать по-русски.

Каждый язык задаётся значением «auto», «ru» или «en». «auto» значит «как в
QGIS». Выбор хранится в общих ключах QSettings с приставкой informpp/, одних
на все двуязычные модули Информ++: выставил в одном - действует во всех.
Имена ключей - часть договора между модулями, менять их нельзя.

Языки определяются лениво, при первом вызове tr() или tr_help().
"""

# Общие ключи на все двуязычные модули Информ++. Не переименовывать.
SETTINGS_UI = "informpp/language_ui"
SETTINGS_HELP = "informpp/language_help"
CHOICES = ("auto", "ru", "en")

_LANG = None  # язык интерфейса: 'ru' | 'en' (None = ещё не определён)
_HELP = None  # язык справки:    'ru' | 'en' (None = ещё не определён)


def _norm(lang):
    code = str(lang or "").strip().lower().replace("-", "_").split("_")[0]
    return "ru" if code == "ru" else "en"


def set_language(lang, help=None):
    """Задать язык интерфейса. Справка идёт за ним, если её не задали явно.

    Так вызов из тестов и из старого кода, знавшего один язык, ведёт себя
    как раньше: одна команда переключает всё.
    """
    global _LANG, _HELP
    if lang is None:
        _LANG = None
        _HELP = None if help is None else _norm(help)
        return
    _LANG = _norm(lang)
    _HELP = _LANG if help is None else _norm(help)


def set_help_language(lang):
    """Задать один язык справки, не трогая интерфейс."""
    global _HELP
    _HELP = None if lang is None else _norm(lang)


def language():
    """Язык интерфейса."""
    if _LANG is None:
        init_from_qgis()
    return _LANG or "en"


def help_language():
    """Язык справки: боковая справка, подсказки параметров, PDF."""
    if _HELP is None:
        init_from_qgis()
    return _HELP or "en"


def qgis_language():
    """Язык самого QGIS, без учёта выбора в модулях."""
    loc = ""
    try:
        from qgis.core import QgsApplication
        loc = QgsApplication.instance().locale() or ""
    except Exception:
        loc = ""
    if not loc:
        try:
            from qgis.PyQt.QtCore import QSettings
            s = QSettings()
            override = s.value("locale/overrideFlag", False, type=bool)
            loc = s.value("locale/userLocale", "") if override else ""
        except Exception:
            loc = ""
    return _norm(loc or "en")


def stored_choices():
    """Выбор пользователя: пара значений из CHOICES, по умолчанию «auto»."""
    out = []
    for key in (SETTINGS_UI, SETTINGS_HELP):
        val = "auto"
        try:
            from qgis.PyQt.QtCore import QSettings
            val = str(QSettings().value(key, "auto") or "auto").lower()
        except Exception:
            val = "auto"
        out.append(val if val in CHOICES else "auto")
    return tuple(out)


def resolve(choice, qgis_lang):
    """Значение из CHOICES в язык: «auto» берёт язык QGIS."""
    return qgis_lang if choice not in ("ru", "en") else choice


def init_from_qgis():
    """Определить оба языка. Уже заданный явно язык не перезаписывается."""
    global _LANG, _HELP
    q = qgis_language()
    ui, hl = stored_choices()
    if _LANG is None:
        _LANG = resolve(ui, q)
    if _HELP is None:
        _HELP = resolve(hl, q)
    return _LANG


def save_choices(ui, help):
    """Записать выбор в общие ключи и перечитать оба языка."""
    try:
        from qgis.PyQt.QtCore import QSettings
        s = QSettings()
        s.setValue(SETTINGS_UI, ui if ui in CHOICES else "auto")
        s.setValue(SETTINGS_HELP, help if help in CHOICES else "auto")
    except Exception:  # nosec - без QGIS записывать некуда
        pass
    reload()


def reload():
    """Забыть определённые языки, следующий вызов прочтёт настройки заново."""
    global _LANG, _HELP
    _LANG = None
    _HELP = None


def tr(s):
    """Строка интерфейса."""
    if _LANG is None:
        init_from_qgis()
    if _LANG == "en":
        return TRANSLATIONS.get(s, s)
    return s


def tr_help(s):
    """Строка справки: идёт за языком справки, а не интерфейса."""
    if _HELP is None:
        init_from_qgis()
    if _HELP == "en":
        return TRANSLATIONS.get(s, s)
    return s


def missing_keys(keys):
    """Какие из переданных русских строк не имеют английского перевода.

    Удобно для теста покрытия: keys - множество строк, реально обёрнутых в
    _tr()/tr() в коде (извлекается AST-обходом)."""
    return [k for k in keys if k not in TRANSLATIONS]


# --- Таблица переводов RU -> EN -------------------------------------------
# Ключ - русская строка ровно как в коде (включая %d/%s, переносы, символы).
# Значение - английский перевод. Покрывает статический интерфейс:
# имена инструментов, подписи параметров, варианты списков, панели справки,
# живые подписи виджетов. Логи и HTML-отчёты переводятся отдельным проходом.

TRANSLATIONS = {
    'Добавьте вершины на карте. Минимум: %d': 'Add vertices on the map. Minimum: %d',
    'Слишком много горизонталей. Увеличьте сечение.': 'Too many contours. Increase the interval.',
    'Не удалось построить горизонтали.': 'Contour generation failed.',
    ' · Баланс площадки с учётом выхода %+.2f м³': ' · Adjusted surplus %+.2f m³',
    'Выберите новое имя файла.': 'Choose a new file name.',

    '2.18 Редактор рельефа': '2.18 Terrain editor',
    'Для рисования выберите ЦМР и откройте редактор на панели Isoliner. Здесь можно повторить расчёт по сохранённому JSON на сетке в той же СК. Плановые координаты и высоты в метрах. Укажите новый файл GeoTIFF.': 'Select a DEM and open the editor on the Isoliner toolbar to draw. Here you can replay a saved JSON design on a grid in the same CRS. Use metres for horizontal coordinates and heights. Choose a new GeoTIFF file.',
    'Проект рельефа (JSON)': 'Terrain project (JSON)',
    'Взять активную ЦМР': 'Use active DEM',
    'Рисовать': 'Draw',
    'Править': 'Edit',
    'Удалить': 'Delete',
    'Площадка': 'Pad',
    'Насыпь': 'Fill',
    'Выемка': 'Cut',
    'Карьер': 'Pit',
    'Дорога': 'Road',
    'Дамба': 'Dam',
    'Русло': 'Channel',
    'Кисть': 'Brush',
    'Сглаживание': 'Smooth',
    'Ширина / диаметр, м': 'Width / diameter, m',
    'Поднять (+) / снять (-), м': 'Raise (+) / lower (-), m',
    'Уклон, %': 'Grade, %',
    'Азимут стока, °': 'Downslope azimuth, °',
    'Выемка 1 : m': 'Cut slope 1 : m',
    'Насыпь 1 : m': 'Fill slope 1 : m',
    'Ширина бермы, м': 'Berm width, m',
    'Поиск подошвы, м': 'Slope search, m',
    'Выход уплотнённого грунта': 'Compacted yield',
    'Целевой избыток, м³': 'Target surplus, m³',
    'Горизонтали, м (0 выкл.)': 'Contours, m (0 off)',
    'Направления стока': 'Flow directions',
    'Подобрать отметку': 'Balance pad',
    'Отменить': 'Undo',
    'Повторить': 'Redo',
    'Применить объект': 'Apply object',
    'Открыть проект': 'Open project',
    'Сохранить проект': 'Save project',
    'Проектная ЦМР': 'Design DEM',
    'Разность высот': 'Height difference',
    'Поперечный уклон, %': 'Crossfall, %',
    'Обведите полигон. Отметка задана в первой вершине.': 'Draw a polygon. Elevation is anchored at the first vertex.',
    'Проведите ось от начала к концу.': 'Draw a centreline from start to end.',
    'Щёлкните или проведите кистью.': 'Click or drag the brush.',
    'Правая кнопка применяет объект.': 'Right-click to apply.',
    'Выберите слой ЦМР в списке слоёв.': 'Select a DEM in the Layers panel.',
    'Закрыть текущий проект без сохранения?': 'Close the current design without saving?',
    'ЦМР': 'DEM',
    'Для рисования задайте СК проекта по ЦМР и поворот карты 0°.': 'Set project CRS to the DEM CRS and map rotation to 0°.',
    'Проверьте контур полигона.': 'Check polygon geometry.',
    'Задайте объект на карте.': 'Draw on the map.',
    'Выемка (синий) %.2f м³ · Насыпь (оранжевый) %.2f м³ · Разность %+.2f м³': 'Cut (blue) %.2f m³ · Fill (orange) %.2f m³ · Net %+.2f m³',
    'Откос или объект обрезан. Проверьте охват ЦМР и расстояние поиска.': 'Slope or footprint truncated. Check DEM coverage and search distance.',
    'Сначала примените текущий объект или отмените ввод.': 'Apply or cancel the current object first.',
    'Для баланса начертите площадку последним объектом.': 'Draw the pad as the last object to balance it.',

    '2.09 Снести отметки на поверхность и проверить горизонтали': '2.09 Drape points on a DEM and check contours',
    'Точки для сноса на поверхность или горизонтали для проверки': 'Points to drape or contours to check',
    'Поле отметки (для точек можно оставить пустым)': 'Elevation field (optional for points)',
    'Точки на поверхности или точки невязок': 'Draped points or residual points',
    'Сводка или отчёт о невязках (HTML)': 'Summary or residual report (HTML)',
    'Выборка растра для Z и проверки': 'Raster sampling for Z and checks',
    'Укажите системы координат точек и ЦМР.': 'Set both the point and DEM coordinate reference systems.',
    'Вырожденная сетка ЦМР.': 'Singular DEM transform.',
    'Укажите выходной слой точек.': 'Specify an output point layer.',
    'Сначала разделите составные точки на простые.': 'Convert multipart points to single parts first.',
    'Не удалось записать высоту точки.': 'Could not write point elevation.',
    'Точки на поверхности ЦМР': 'Points on the DEM',
    'Для точек со статусом кроме OK исходная Z оставлена без изменения.': 'For all statuses except OK the original Z is unchanged.',
    'Укажите поле отметки горизонталей.': 'Select the contour elevation field.',
    'Проверьте поле отметки.': 'Check the elevation field.',
    'Нужны точки или горизонтали и растр ЦМР.': 'Provide points or contours and a DEM.',
    'Для точек создаётся копия с Z по ЦМР. XY и атрибуты сохраняются. Z_ORIG хранит прежнюю Z, Z_SRC берётся из выбранного поля или из геометрии. Z_CELL и Z_BILIN показывают обе оценки, Z_DEM хранит выбранную высоту, DZ = Z_DEM − Z_SRC. Только OK означает успешный снос. OUTSIDE означает выход за растр, EDGE - нехватку соседей у края, NODATA - пропуск данных, EMPTY - пустую геометрию. Шаг и сечение нужны только для линий.': 'Points are copied with DEM elevations. XY and attributes are preserved. Z_ORIG stores the original Z, Z_SRC uses the selected field or geometry. Z_CELL and Z_BILIN show both estimates, Z_DEM is the chosen elevation, DZ = Z_DEM − Z_SRC. Only OK means success. OUTSIDE means outside the DEM, EDGE means missing neighbours at the edge, NODATA means missing data, EMPTY means empty geometry. Step and interval apply to lines only.',

    'Ранг 1–6 рассчитывается относительно среднего индекса с границами −1, 0, 1, 2 и 3 стандартных отклонения. Устойчивость равна 100 минус модуль разности индексов двух расчётов на одной сетке. Высокое сходство возможно и при низких индексах. Для геологической интерпретации нужна независимая проверка.': 'Rank 1–6 uses index thresholds of −1, 0, 1, 2 and 3 standard deviations from the mean. Stability equals 100 minus the absolute difference between two aligned index maps. Two low indices can also agree. Geological interpretation requires independent validation.',
    'Для магнитного и гравитационного полей в той же проекции берётся среднее по профилю вдоль опорной линии. Шаг не превышает размер пикселя. Поля с суффиксом _n показывают число пригодных проб.': 'Magnetic and gravity fields must share the reference CRS. Samples at up to one pixel spacing are averaged along each trace. Fields ending in _n count valid samples.',
    'Для каждого кольца подсчитаны соседи с общим центром в пределах пикселя, вложенные и пересекающиеся окружности. Для дуг сравниваются полные окружности. Карты показывают число центров на км² доступной площади и средний радиус в метрах. Шаг округляется до пикселя.': 'Counts describe concentric (within one pixel), nested and intersecting circles. Arcs are compared as full circles. Maps report centres per valid square kilometre and mean radius in metres. Grid spacing rounds to whole pixels.',
    'В отдельном слое I означает конец, V - стык двух ветвей, Y - три ветви, X - четыре, M - больше четырёх.': 'The optional layer labels ends I, two arms V, three Y, four X and higher degrees M.',
    'Границы шести классов проходят на −1, 0, 1, 2 и 3 стандартных отклонениях от среднего по доступным ячейкам. Постоянное поле получает класс 2. Влияние дорог равно доле исключённой длины в исходной сети после отбора площади и азимута. Если линий не было, значение отсутствует.': 'Class limits are −1, 0, 1, 2 and 3 standard deviations from the valid cell mean. Constant fields get class 2. Impact is the share of length removed after area and direction filtering. Empty windows are NoData.',
    'Разворот осей от 0 до 90° вычисляется по четырём соседям. Используется наибольшая разность. Слабые оси и изолированные ячейки пропускаются.': 'The largest axial turn (0–90°) uses four adjacent cells. Weak axes and isolated cells are omitted.',
    'Слой цепочек сохраняет фрагменты с общим zone_id. Нужно три и более фрагмента. Длина total_m исключает разрывы.': 'Chains retain at least three input fragments with a shared zone_id. The total_m length excludes gaps.',
    'Для раздельного анализа задайте выход второго набора линий. Выберите другой снимок или укажите номер канала исходного растра. CSV содержит число и длину линий, направление и вытянутость после масок до отбора по устойчивости.': 'Request the second trace output to process another date or band separately. CSV reports count, length, direction and elongation after masking and before persistence filtering.',
    'Класс плотности по Копылову (1–6)': 'Density class (Kopylov, 1–6)',
    'Повторные выборки для проверки осей (0 - пропустить)': 'Bootstrap samples for axis checks (0 to skip)',
    'Порог продолжения, % от основного': 'Continuation threshold, % of primary threshold',
    'Допуск проверки концов, м': 'Endpoint check tolerance, m',
    'Разрывы, перебеги и наложения до объединения': 'Gaps, overshoots and overlaps before merging',
    'Максимальное число систем направлений': 'Maximum number of orientation sets',
    'Системы направлений и вероятность принадлежности': 'Orientation sets and membership probability',
    'Контур наблюдений для секущих': 'Survey boundary for scanlines',
    'Интенсивность по круговой секущей, км/км²': 'Circular scanline intensity, km/km²',
    'Число трасс на км² по окончаниям': 'Traces per km² from endpoint counts',
    'Оценка средней длины трассы, м': 'Estimated mean trace length, m',
    'Пересечения с окружностью': 'Circle crossings',
    'Окончания внутри круга': 'Ends inside the circle',
    'Для секущей задайте положительный радиус окна.': 'Use a positive radius for the circular scanline.',
    'Проверьте проекцию контура наблюдений.': 'Check the survey boundary CRS.',
    'Проверьте контур наблюдений.': 'Check the survey boundary.',
    'Нет полных кругов. Проверьте радиус, границы и маски.': 'No complete circles. Check the radius, boundaries and masks.',
    'Ветви и компоненты сети': 'Network branches and components',
    'Контур наблюдений для граничных узлов': 'Survey boundary for edge nodes',
    'ЦМР для профилей уступов': 'DEM for scarp profiles',
    'Шаг профилей вдоль линии, м': 'Profile spacing along trace, m',
    'Половина длины профиля, м': 'Profile half-length, m',
    'Поперечные профили уступов': 'Transverse scarp profiles',
    'Задайте половину профиля от 6 до 10 000 ячеек ЦМР.': 'Set the profile half-length between 6 and 10,000 DEM cells.',
    'Нет пригодных профилей уступов. Проверьте ЦМР и длину профиля.': 'No usable scarp profiles. Check the DEM and profile length.',
    'Сети для проверки воспроизводимости': 'Networks for reproducibility checks',
    'Источники по порядку через запятую, включая опорный': 'Comma-separated sources in order, reference first',
    'Допуск совпадения сетей, м': 'Network matching distance, m',
    'Допуск направлений сетей, градусы': 'Network bearing tolerance, degrees',
    'Порог подтверждения длины, %': 'Minimum length coverage, %',
    'Воспроизводимость линий по источникам': 'Trace reproducibility across sources',
    'Укажите источник опорной сети и каждого слоя проверки через запятую.': 'List the reference source and each comparison source, separated by commas.',
    'Концы и узлы сети I, Y, X, V, M, E': 'Network endpoints and nodes I, Y, X, V, M, E',
    'При пороге продолжения 100 % действуют прежние настройки. Попробуйте 60 %, чтобы проследить слабую часть уступа от сильного участка. Слабый отклик сам по себе не начинает линию. После выделения проверьте результат с маской дорог.': 'At 100% the tracing threshold stays unchanged. Try 60% to follow a weaker segment from a strong seed. A weak response alone cannot start a line. Check the extracted traces against the road mask.',
    'Для проверки исходной сети задайте отдельный допуск концов и выберите слой ошибок. Поле issue различает близкие концы (gap), короткие перебеги (overshoot), дубли (duplicate) и общие участки (overlap). Просмотрите пары линий перед правкой. Допуск проверки не меняет параметры объединения.': 'Choose the diagnostic layer and set the endpoint tolerance independently of the merge distance. The issue field flags near misses (gap), short overshoots, duplicates and overlaps. Review each pair before editing. The diagnostic tolerance does not change the merge parameters.',
    'В слое систем направлений каждая линия имеет один голос. Смесь распределений фон Мизеса учитывает, что 1° и 179° относятся к близким осям. Критерий BIC выбирает число систем до заданного предела. Поля axis_deg и spread_deg дают направление и разброс в градусах, share_pct и prob_pct показывают долю системы и вероятность отнесения линии к ней. Сопоставьте результат с розой по длине. Для оценки разброса задайте 100 повторных выборок. Поле boot95_deg показывает 95-й процентиль отклонения оси в градусах при фиксированном составе модели.': 'Each line carries one vote in the orientation layer. An axial von Mises mixture treats 1° and 179° as close directions. BIC selects the number of sets up to the specified limit. Read axis_deg and spread_deg in degrees. The fields share_pct and prob_pct give the set share and membership probability in percent. Compare the result with the length-weighted rose. Try 100 bootstrap samples. The boot95_deg field gives the 95th percentile of axis deviations in degrees for the fitted mixture.',
    'Для метода Молдона задайте радиус больше нуля. По возможности укажите контур наблюдений. По умолчанию границы задаёт прямоугольный охват исходных линий. Для полного круга радиуса r число пересечений n и число окончаний m дают интенсивность n/(4r), плотность m/(2πr²) и оценку длины πrn/(2m). Выходные единицы указаны в названиях слоёв. При m = 0 длина не определена. Круги, выходящие за контур или задевающие маску площади либо удалённые отрезки, получают NoData.': 'Use a positive radius for the Mauldon method. Supply the survey polygon if available. The input line extent is the default boundary. For a full circle of radius r, count crossings n and interior endpoints m. Intensity is n/(4r), trace density is m/(2πr²) and estimated length is πrn/(2m). Layer names indicate output units. Mean length is undefined when m = 0. Circles extending outside the survey or touching excluded areas or removed segments receive NoData.',
    'В поле kind буква E отмечает конец на срезе. Поле cut_by различает дорожную маску (mask), исключённую площадь (area) и заданную границу (border). Передайте исходную сеть вместе с масками. В заранее обрезанном слое причина разрыва теряется. Ветви I-I, I-C и C-C имеют ноль, один и два связанных конца. Показатель conn_br учитывает ветви с известными концами. Поле unknown_pc показывает процент ветвей с неопределённым продолжением, comp_pct даёт долю компоненты в длине сети. Пересечение на плане не доказывает гидравлическую связь.': 'The kind field marks clipped ends with E. The cut_by field identifies infrastructure (mask), excluded polygons (area) and the supplied boundary (border). Supply the original network with its masks. Previously clipped geometry loses this information. Branches I-I, I-C and C-C have zero, one and two connected ends. Only branches with known ends enter conn_br. The unknown_pc field reports the percentage of branches with uncertain continuation. The comp_pct field gives the component share of network length. A map crossing alone cannot establish hydraulic connectivity.',
    'Для поперечных профилей укажите ЦМР и выберите выход профилей. Можно работать с одной сетью. Программа подбирает прямые по крайним четвертям профиля и измеряет перепад в центре. Ширина соответствует переходу от 10 до 90 % перепада. Проверьте азимут спуска down_deg, ошибку подбора rmse_m и разброс высот height_sd. Пропуски и неоднозначные переходы уменьшают число принятых профилей valid_n относительно total_n. Проверьте насыпи и дорожные выемки.': 'Choose a DEM and request transverse profiles. One network is enough. Straight lines fitted to the outer quarters give the offset at the centre. Width spans 10% to 90% of the transition. Check downslope azimuth down_deg, fit error rmse_m and height deviation height_sd. Missing samples and ambiguous transitions reduce the accepted count valid_n relative to total_n. Inspect embankments and road cuts.',
    'Для карты воспроизводимости укажите сети и перечислите источники через запятую, начиная с опорного. Например, ЦМР, Радар, Радар, ЦМР. Совпадающие части двух радарных сетей учитываются один раз. Повторная ЦМР видна в поле support и не добавляет независимого подтверждения. Поле n_match даёт число подтверждений среди n_src источников, best_m показывает наибольшую совпавшую длину в метрах. Поле mean_pct удобно для раскраски линий. Индекс аномалии рассчитывается отдельно.': 'For a reproducibility map, supply networks and list the sources in order, starting with the reference. For example, DEM, SAR, SAR, DEM. Shared intervals in both SAR layers count once. The repeated DEM appears in support and adds no independent confirmation. The n_match field counts confirmations among n_src independent sources. The best_m field gives the greatest matching length in metres. Style lines by mean_pct. The anomaly index remains separate.',
    'Доля длины, исключённая по дорогам и просекам, %': 'Length removed by infrastructure mask, %',
    'Концы и узлы сети I, Y, X, V, M': 'Network endpoints and nodes I, Y, X, V, M',
    'Максимальный разворот осей соседних роз, °': 'Maximum turn between adjacent rose axes, degrees',
    'Цепочки из трёх и более линий без заполнения разрывов': 'Chains of at least three traces, gaps preserved',
    'Плотность центров колец, шт./км²': 'Ring centres per square kilometre',
    'Средний радиус по центрам, м': 'Mean radius by centre location, m',
    'Шаг карты центров, м': 'Centre grid spacing, m',
    'Концентрические': 'Concentric',
    'Вложенные': 'Nested',
    'Пересекающиеся': 'Intersecting',
    'Магнитное поле, канал 1': 'Magnetic field, band 1',
    'Гравитационное поле, канал 1': 'Gravity field, band 1',
    'Проверьте растр и его систему координат.': 'Check the raster and its coordinate system.',
    'Ранг структурной аномалии (1–6)': 'Structural anomaly rank (1–6)',
    'Индекс другого расчёта на той же сетке (0–100)': 'Another index on the same grid (0–100)',
    'Устойчивость индекса, %': 'Index stability, %',
    'Для устойчивости нужен индекс на той же сетке.': 'Stability requires a reference index on the same grid.',
    'Индекс должен быть в диапазоне 0–100.': 'Index must be in the range 0–100.',
    'Второй растр или дата съёмки': 'Second raster or acquisition date',
    'Выражение QGIS для отбора исходных линий': 'QGIS expression to select input lines',
    'Для векторов очистите поле поверхности и выберите природные объекты. Для географических координат задайте метрическую проекцию. Цепочки точек и оси вытянутых полигонов выводятся только на проверку. Для растров число отмывок характеризует устойчивость к освещению.': 'For vector input clear the surface and select natural features. Specify a metric projection for geographic coordinates. Point chains and elongated polygon axes are for review only. For rasters the number of matching hillshades measures sensitivity to lighting.',
    'Природные объекты вместо растра (линии, полигоны, точки)': 'Natural features instead of raster (lines, polygons, points)',
    'Метрическая проекция для векторов': 'Projected CRS in metres for vector data',
    'Поле класса (пусто = по тегам OSM)': 'Class field (empty for OSM tags)',
    'Выражение QGIS для исключения объектов': 'QGIS expression to exclude features',
    'Длина окна на линии, м': 'Window length along a line, m',
    'Шаг поиска, м': 'Search step, m',
    'Отклонение от хорды, м': 'Deviation from chord, m',
    'Предел отношения длины к хорде': 'Maximum length to chord ratio',
    'Минимум внутренних вершин': 'Minimum interior vertices',
    'Расстояние между соседними точками цепочки, м': 'Maximum spacing of consecutive points, m',
    'Минимальное удлинение полигона для оси (0 = отключить)': 'Minimum polygon aspect ratio for axis (0 disables)',
    'На проверку - искусственные линии, редкие вершины и оси точек': 'Review artificial lines, sparse vertices and inferred axes',
    'Автоматически выбрать масштабы по длине окна': 'Select scales automatically from window length',
    'Минимум совпадающих отмывок из восьми (0 = отключить)': 'Minimum matching hillshades out of eight (0 disables)',
    'Укажите систему координат источника.': 'Specify the source CRS.',
    'Нет поля класса в слое ': 'Missing class field in layer ',
    'Получен только слой проверки.': 'Only review features were found.',
    'Нет наблюдаемых участков. Задайте выход проверки для осей точек и отбракованных линий.': 'No observed traces. Set the review output to see point axes and rejected lines.',
    'Запустите векторный и растровый поиск отдельно. Для векторов очистите поля растров и статистики масштабов.': 'Run vector and raster searches separately. Clear raster inputs and scale statistics for vector data.',
    'Задайте поверхность или природные объекты.': 'Specify a surface or natural features.',
    'Число масштабов по длине окна: {}': 'Number of scales based on window length {}',
    'Для расчёта плотности выберите только наблюдаемые части. Поля obs_m и gap_m относятся ко всей группе zone_id. Спорные соединения проверяйте в слое перемычек. Удаление дублей включайте только для сопоставимых объектов.': 'For density use observed parts only. obs_m and gap_m describe the entire zone_id. Inspect ambiguous links in the links layer. Deduplicate only comparable features.',
    'Дополнительные сети для поиска продолжений': 'Additional networks to search for continuations',
    'Проверять касательные и оставлять спорные концы раздельно': 'Check end tangents and keep ambiguous ends separate',
    'Сохранять только наблюдаемые части без перемычек': 'Keep only observed segments without bridges',
    'Коридор удаления дублей, м (0 = отключить)': 'Duplicate removal corridor, m (0 disables)',
    'Минимальное перекрытие короткой линии, %': 'Minimum overlap of shorter trace, %',
    'Исключённые совпадающие участки': 'Removed overlapping portions',
    'Предложенные перемычки и причины отказа': 'Proposed links and rejection reasons',
    'Поле delta_pp показывает превышение местной доли длины над долей направления по всей отобранной сети в процентных пунктах.': 'delta_pp is the local length share minus the corresponding share in the selected network, in percentage points.',
    'Обратная проверка измеряет покрытие каждой линии другого горизонта опорной сетью в том же коридоре.': 'Reverse comparison measures the coverage of each other horizon trace by the reference network with the same corridor.',
    'Обратная проверка - доля покрытия линий другого горизонта': 'Reverse check of coverage on other horizons',
    'В слое совпадений на каждую опорную линию приходится запись по каждой группе. Повторные съёмки одного источника объединяются. Не используйте этот слой для плотности.': 'Each reference trace has one record per source group. Repeat observations of a source are combined. Do not use this layer for density.',
    'Совпадение по каждой группе источников': 'Overlap by source group',
    'Канал второго растра или исходной поверхности': 'Band of second raster or original surface',
    'Линии второго канала или даты': 'Second band or date traces',
    'Статистика масштабов по источникам': 'Scale statistics by source',
    'Канал отсутствует в растре.': 'Raster band not found.',
    'Проверьте геометрию полигонов исключения.': 'Check the exclusion polygons.',
    'Недостаточно ячеек для выбранного числа масштабов.': 'Too few pixels for the selected number of scales.',
    'Нет линий с заданной устойчивостью.': 'No lines meet the persistence threshold.',
    'Площади исключения (вода, застройка и др.)': 'Excluded areas (water, built-up areas, etc.)',
    'Тип структур': 'Structure type',
    'Уступы и границы': 'Scarps and edges',
    'Долины': 'Valleys',
    'Хребты': 'Ridges',
    'Число масштабов (шаг ×2)': 'Scale count (factor 2)',
    'Минимальная устойчивость, %': 'Minimum persistence, %',
    'Шаг локальных роз, м': 'Local rose spacing, m',
    'Радиус окна, м (0 - квадрат)': 'Window radius, m (0 for square)',
    'Минимум доступной площади, %': 'Minimum usable area, %',
    'Азимут отбора от севера, °': 'Selection bearing from north, °',
    'Допуск отбора ±°, 90 - все направления': 'Selection tolerance ±°, 90 for all directions',
    'Локальные розы по длине': 'Local length roses',
    'Линии вытянутости': 'Elongation lines',
    'Минимальная вытянутость (0–1)': 'Minimum elongation (0–1)',
    'Доступная площадь окна, %': 'Usable window area, %',
    'Градиент плотности, км/км² на км': 'Density gradient, km/km² per km',
    'Вытянутость направлений (0–1)': 'Orientation elongation (0–1)',
    'Крестообразность направлений (0–1)': 'Orthogonal pattern strength (0–1)',
    'Возможные границы блоков': 'Candidate block boundaries',
    'Порог градиента границ, процентиль': 'Boundary gradient percentile',
    'Выберите границы (form 0), долины (1) или хребты (2). Для долин и хребтов ищутся поперечные экстремумы высоты. Каждый следующий масштаб усредняет блоки 2 × 2. Для каждой исходной линии stable_pct показывает процент масштабов с совпадением не менее половины длины при допуске 15° и расстоянии до 1,5 ячейки соответствующего масштаба. Исходный масштаб учитывается. Для проверки устойчивости задайте хотя бы два масштаба.': 'Select edges (form 0), valleys (1) or ridges (2). Valleys and ridges use transverse elevation extrema. Each level averages 2 × 2 cells. For each original line stable_pct measures the percentage of levels with at least half the length matched within 15° and 1.5 cells at that level. The original level counts. Use two or more levels to evaluate persistence.',
    'Радиус 0 задаёт квадратное окно. При положительном радиусе шаг сетки определяет расстояние между центрами кругов. Для перекрытия задайте радиус больше половины шага. Полигон исключается из площади и из сети. Ниже заданного процента доступной площади ячейка получает NoData. Без полигонов учитывается полная площадь окна, включая края.': 'Radius 0 uses squares. For circles the grid spacing controls centre separation. Use a radius greater than half the spacing for overlap. Polygon masks remove both area and lines. Cells below the usable area threshold receive NoData. Without polygons the whole window counts, including edges.',
    'Отбор по направлению использует азимут хорды по модулю 180°. Для восток-запад задайте 90° и допуск, например 15°.': 'Selection uses the chord bearing modulo 180°. For east-west use 90° with a tolerance such as 15°.',
    'Задайте выходные слои локальных роз и линий вытянутости. Лучи показывают суммарную длину отрезков каждого направления в окне. Самый длинный луч в каждом окне нормирован отдельно. Линии соединяют соседние согласованные оси. Вытянутость 1 соответствует параллельным отрезкам.': 'Select local roses and elongation lines as outputs. Spokes represent total segment length per bearing, scaled to the peak in each window. Lines link coherent neighbouring axes. Elongation 1 means parallel segments.',
    'Градиент показывает скорость изменения плотности линий. Возможные границы проводятся поперёк градиента в ячейках выше порога по ненулевым значениям. Это ориентиры для проверки. Вытянутость равна модулю второго углового момента с весом по длине. Крестообразность равна модулю четвёртого момента, умноженному на единицу минус вытянутость. Для двух равных взаимно перпендикулярных систем она равна 1.': 'The gradient measures changes in line density. Candidate boundaries follow the normal to the gradient above the nonzero percentile threshold and require interpretation. Elongation is the magnitude of the length-weighted second angular moment. Orthogonality is the fourth moment magnitude times one minus elongation, reaching 1 for two equally strong perpendicular sets.',

    'Дороги, просеки и другие искусственные линии': 'Roads, clearings and other artificial lines',
    'Исключать дороги, просеки, железные дороги, ЛЭП, трубопроводы и каналы из OSM': 'Exclude OSM roads, clearings, railways, power lines, pipelines and canals',
    'Расстояние до оси, м': 'Distance from centreline, m',
    'Допуск направления, градусы': 'Direction tolerance, degrees',
    'Минимальная доля совпадения с искусственными линиями, %': 'Minimum overlap with artificial lines, %',
    'Исключённые участки': 'Excluded sections',
    'Для исключения дорог и просек выберите линейный слой или включите OSM. Запрос OSM передаёт границы участка. Покрытие может быть неполным. Удаляются только близкие по направлению участки в пределах заданного расстояния. Доля совпадения считается от длины исходной линии. При 0 % исключаются даже короткие совпадения. Поперечные пересечения сохраняются. Проверьте исключённые участки отдельно.': 'Choose a line layer or enable OSM to exclude roads and clearings. OSM receives the study bounds and coverage may be incomplete. Only aligned sections within the distance threshold are removed. Overlap is measured against original line length. At 0% even short matches are removed. Crossings are preserved. Inspect excluded sections separately.',
    'Исключено, м: {}': 'Excluded, m: {}',
    'Все линии исключены. Проверьте параметры фильтра.': 'All lines excluded. Check filter settings.',
    'Отрезков в слое исключений: {}': 'Mask segments: {}',
    'Укажите систему координат слоя исключений.': 'Define the mask CRS.',
    'Неполный ответ OSM. Уменьшите участок.': 'Incomplete OSM response. Reduce the area.',

    'Ячейка %.6g м. Для 10.03 разрыв %.6g м, смещение %.6g м. Для 10.07 радиусы %.6g–%.6g м. Для 10.08 полуширина %.6g м. Для 10.05, 10.06 и 10.09 квадрат %.6g м.': 'Cell %.6g m. For 10.03 use gap %.6g m and offset %.6g m. For 10.07 use radii %.6g–%.6g m. For 10.08 use half-width %.6g m. For 10.05, 10.06 and 10.09 use square side %.6g m.',
    'По градиентам поверхности ищет центры и радиусы колец. Шаг радиуса равен размеру ячейки. Минимальная дуга задаётся в процентах окружности. Слой показывает наиболее длинную непрерывную дугу каждого кандидата. Колонки hit_pct и arc_deg дают долю всех подтверждённых секторов и угол показанной дуги. Проверьте результат на растре из 10.10.': 'Finds ring centres and radii from surface gradients in one-cell radius steps. Minimum arc is a percentage of the circumference. Each candidate shows its longest continuous arc. Fields hit_pct and arc_deg give the share of all supported sectors and the displayed angle. Test on the raster from 10.10.',
    'Сравнивает открытые линии опорной сети с сетями других горизонтов в той же проекции. Для каждого слоя считает долю длины опорной линии в коридорах линий близкого азимута. Поле cover_pct следует порядку выбранных слоёв. Число горизонтов включает опорный и слои выше порога. Общая доля показывает совпадение сразу на всех слоях, включая слабые. Азимут измеряется по хорде.': 'Compares open reference lines to networks in the same CRS. For each layer the tool measures the percentage of each reference line covered by buffered lines of similar chord bearing. Field cover_pct follows input order. Horizon count includes the reference and layers meeting the threshold. Common coverage measures simultaneous overlap across every layer.',
    'Индекс от 0 до 100 для квадратов сети. Плотности линий и узлов делятся на свои максимумы. Разнообразие направлений равно единице минус длина среднего вектора удвоенных азимутов с весами по длине. Три показателя усредняются с заданными весами. Нулевой вес исключает показатель. Сравнивайте ячейки в пределах одного расчёта. Индекс не даёт вероятность месторождения.': 'Index from 0 to 100 per square. Line and node densities are divided by their respective maxima. Directional diversity is one minus the magnitude of the length-weighted mean vector of doubled bearings. The index is a weighted mean of these three factors. Zero disables a factor. Compare cells within one run. This index does not predict deposit probability.',
    'По умолчанию учебная поверхность 4 × 3 км, ячейка 10 м, три уступа на складчатом фоне с шумом. Эталон даёт три узла. Подайте растр в 10.02, затем линии в 10.03 и сравните с эталоном. При одинаковом начальном числе шум повторяется. Нулевое стандартное отклонение отключает шум. Дополнительно создаются растр с кольцом 600 м и дугой 450 м для 10.07 и две сети для 10.08. Сравните эталон с обеими сетями. Ожидается 3, 2 и 1 горизонт. Для 10.09 используйте эталон и шаг 250 м. Область можно взять по слою, по холсту, нарисовать или задать координатами. Выберите проекцию в метрах. Демо вписывается по центру с сохранением пропорций. Без области используется участок 4 × 3 км в UTM 40N. Для местной площади берите параметры из журнала.': 'Default synthetic 4 × 3 km surface with 10 m cells, three scarps, a fold and noise. The reference has three nodes. Run 10.02 and 10.03. A fixed seed repeats the noise. Zero noise disables it. Extra outputs include a 600 m ring and a 450 m arc for 10.07 plus two networks for 10.08. Compare the reference with both networks to get 3, 2 and 1 horizons. Run 10.09 on the reference with 250 m cells. Select the area from a layer or the map canvas, draw it or enter coordinates. Use a projected CRS in metres. The example fits centrally at a uniform scale. An empty extent uses the original 4 × 3 km area in UTM 40N. For a local area use the settings reported in the log.',
    'Центр X, м': 'Centre X, m',
    'Центр Y, м': 'Centre Y, m',
    'Радиус, м': 'Radius, m',
    'Угол дуги, градусы': 'Arc angle, degrees',
    'Подтверждённые секторы, %': 'Supported sectors, %',
    'Номер опорной линии': 'Reference line number',
    'Число горизонтов': 'Horizon count',
    'Общая доля длины, %': 'Common length, %',
    'Покрытие по слоям, %': 'Coverage by layer, %',
    '10.07 Выделение кольцевых структур': '10.07 Ring structure detection',
    'Минимальный радиус, м': 'Minimum radius, m',
    'Максимальный радиус, м': 'Maximum radius, m',
    'Минимальная дуга, % окружности': 'Minimum arc, % of circumference',
    'Кольца и дуги': 'Rings and arcs',
    '10.08 Сопоставление сетей разных горизонтов': '10.08 Compare networks across horizons',
    'Полуширина коридора, м': 'Corridor half-width, m',
    'Минимальная доля совпадения, %': 'Minimum overlap, %',
    'Согласованность горизонтов': 'Horizon agreement',
    '10.09 Комплексная карта структурных аномалий': '10.09 Composite structural anomaly map',
    'Вес плотности линий': 'Line density weight',
    'Вес плотности узлов': 'Node density weight',
    'Вес разнообразия направлений': 'Directional diversity weight',
    'Индекс структурных аномалий': 'Structural anomaly index',
    'Задайте диапазон радиусов от шести ячеек с шагом в ячейку.': 'Specify radii of six cells or more in one-cell steps.',
    'Кольца и дуги не найдены. Проверьте радиусы и порог дуги.': 'No rings or arcs found. Check radii and minimum arc.',
    'Сети других горизонтов': 'Other horizon networks',
    'Выберите хотя бы один другой горизонт.': 'Select at least one other horizon.',
    'Задайте хотя бы один положительный вес.': 'Set at least one positive weight.',
    'Поверхность с кольцом и дугой': 'Ring and arc surface',
    'Сеть второго горизонта': 'Second horizon network',
    'Сеть третьего горизонта': 'Third horizon network',
    'Выберите разные сети в одной системе координат.': 'Choose distinct networks in the same CRS.',
    'Восемь каналов отмывки от севера по часовой стрелке через 45°. Высота света 45°. Высоты в метрах. Для 10.02 используйте исходную поверхность. В однотонном сером стиле переключайте каналы 1-8. Сравните противоположные направления, чтобы увидеть затенённые склоны.': 'Eight hillshade bands clockwise from grid north in 45° steps. Sun elevation 45°. Elevations in metres. Use the original surface for 10.02. Use single-band gray and switch between bands 1-8. Compare opposite directions to inspect slopes in shadow.',
    'По локальным максимумам градиента находит прямые участки уступов. Чем выше процентиль, тем меньше слабых границ. Линии требуют геологической проверки. Для начала возьмите поверхность из 10.10. Длина задаётся в ячейках. Сглаживание уменьшает шум, но может скрыть слабые уступы. Участки рядом с пропусками исключаются.': 'Traces straight scarp segments at local gradient maxima. Higher percentiles suppress weaker edges. Check candidates against geological evidence. Start with the surface from 10.10. Length is in cells. Smoothing suppresses noise but can obscure weak scarps. Areas near missing data are excluded.',
    'Соединяет ближайшие встречные концы с близкими азимутами. Перемычки входят в длину. Проверьте их на исходной поверхности. На демо сравните разрывы 100 и 250 м. Поперечное смещение ограничивает отклонение конца от оси соседней линии. Допуск азимута задаётся в градусах. Короткие линии отсеиваются после объединения.': 'Joins facing ends of similar bearing. The length includes bridges. Verify them against the surface. Compare gaps of 100 and 250 m on the demo. Lateral offset limits endpoint distance from the neighbouring axis. Bearing tolerance is in degrees. The length filter applies after merging.',
    'Две розы по количеству и длине. Азимут хорды каждой незамкнутой части отсчитывается от севера сетки по часовой стрелке по модулю 180°. Противоположные секторы зеркальны. При 18 секторах шаг равен 10°. Радиус каждого сектора пропорционален величине из таблицы, шкала у каждой розы своя.': 'Two roses by count and length. Chord bearings of open parts are measured clockwise from grid north modulo 180°. Opposite sectors mirror each other. With 18 sectors the interval is 10°. Each radius scales linearly with its table value. The roses use independent scales.',
    'Сумма длин внутри каждого квадрата в километрах на квадратный километр. Начало сетки в левом верхнем углу охвата линий. Крайние квадраты учитываются целиком. Меньшая сторона квадрата даёт больше локальных деталей. На границе двух ячеек отрезок учитывается один раз.': 'Total length within each square in kilometres per square kilometre. Grid starts at the top left of the line extent. Edge cells use their full area. Smaller cells reveal local detail. A segment on a shared edge is counted once.',
    'Считает точечные пересечения разных линий, включая касания концами. Совпадающие узлы учитываются один раз. Общие отрезки пропускаются. Если пересечений нет, выдаётся только нулевая карта. Задайте ту же сторону квадрата, что и в 10.05, для сравнения карт на одной сетке.': 'Counts point intersections between lines including touching ends. Shared nodes count once. Overlapping segments are skipped. With no intersections only a zero raster is returned. Use the same cell size as in 10.05 to compare both maps on the same grid.',
    'Учебная поверхность 4 × 3 км, ячейка 10 м, три уступа на складчатом фоне с шумом. Эталон даёт три узла. Подайте растр в 10.02, затем линии в 10.03 и сравните с эталоном. При одинаковом начальном числе шум повторяется. Нулевое стандартное отклонение отключает шум. Координаты условные, проекция UTM 40N.': 'Synthetic 4 × 3 km surface with 10 m cells, three scarps, a fold and noise. The reference has three nodes. Run 10.02 on the raster, then 10.03 on the lines and compare with the reference. The same seed repeats the noise. Set its standard deviation to zero to disable it. Coordinates are synthetic in UTM 40N.',
    'Азимут оси, градусы': 'Axial bearing, degrees',
    'Длина линии, м': 'Line length, m',
    'Извилистость линии': 'Line sinuosity',
    'Число линий в узле': 'Lines at node',
    'Роза направлений': 'Orientation rose',
    '10. Линеаментный анализ': '10. Lineament analysis',
    '10.01 Многоазимутальная отмывка': '10.01 Multi-azimuth hillshade',
    'Отмывка по восьми азимутам': 'Eight hillshade directions',
    '10.02 Автоматическое выделение линеаментов': '10.02 Automatic lineament extraction',
    'Порог градиента, процентиль': 'Gradient threshold, percentile',
    'Число сглаживаний': 'Smoothing passes',
    'Минимальная длина, ячеек': 'Minimum length, cells',
    'Кандидаты в линеаменты': 'Candidate lineaments',
    '10.03 Объединение и фильтрация линеаментов': '10.03 Merge and filter lineaments',
    'Максимальный разрыв, м': 'Maximum gap, m',
    'Допуск азимута, градусы': 'Bearing tolerance, degrees',
    'Поперечное смещение, м': 'Lateral offset, m',
    'Минимальная длина после объединения, м': 'Minimum merged length, m',
    'Объединённые линеаменты': 'Merged lineaments',
    '10.04 Роза направлений линеаментов': '10.04 Lineament orientation rose',
    'Число секторов на 180°': 'Sectors per 180°',
    '10.05 Плотность линеаментов': '10.05 Lineament density',
    'Сторона квадрата, м': 'Square side, m',
    'Плотность линий, км/км²': 'Line density, km/km²',
    '10.06 Узлы пересечения и их плотность': '10.06 Intersection nodes and density',
    'Плотность узлов, шт./км²': 'Node density, nodes/km²',
    '10.10 Пример линеаментного анализа (демо)': '10.10 Lineament analysis example (demo)',
    'Начальное число генератора': 'Random seed',
    'Стандартное отклонение шума, м': 'Noise standard deviation, m',
    'Учебная поверхность с уступами': 'Synthetic scarp surface',
    'Эталонные линеаменты': 'Reference lineaments',
    'Число линий': 'Line count',
    'Длина линий, м': 'Line lengths, m',
    'Сеть линеаментов': 'Lineament network',
    'Канал растра': 'Raster band',
    'Выберите проекцию с единицами в метрах.': 'Select a projected CRS in metres.',
    'Нужны незамкнутые линии ненулевой длины.': 'Open lines of nonzero length are required.',
    'Расчёт отменён.': 'Calculation cancelled.',
    'Укажите растровый файл GDAL.': 'Select a GDAL raster file.',
    'Нужен растр от 5 × 5 ячеек без поворота, север сверху.': 'Use a north-up raster at least 5 × 5 cells in size without rotation.',
    'Линий не найдено. Уменьшите порог или длину.': 'No lines found. Lower the threshold or minimum length.',
    'Размер ячейки %.9g м по X и %.9g м по Y. Допуск 0,1 процента. Пересчитайте растр на квадратную сетку.': 'Cell size is %.9g m in X and %.9g m in Y. The tolerance is 0.1 percent. Resample the raster to square cells.',
    'Розы и таблица направлений': 'Roses and orientation table',
    'Узлы пересечения': 'Intersection nodes',
    'Слишком много ячеек. Увеличьте сторону квадрата.': 'Too many cells. Increase the square side.',
    'Центр сектора': 'Sector centre',
    "Создаёт синтетический рельеф: наклонная равнина, холмы, извилистая долина с постоянным падением. Рельеф детерминирован по зерну. Между холмами осознанно остаются локальные понижения, чтобы инструменту заполнения было что показывать. Служебный инструмент для примеров руководства и работы без сети, живые данные даёт инструмент 2.01. Выход: GeoTIFF float32 (или int16 флажком) в группе Топография.\n\nФлажок **Овражно-балочная сеть** врезает в рельеф тальвеги с крутыми бортами и отвершками под острым углом. Это самая трудная проверка для построения рельефа по горизонталям. Узкий врез между соседними горизонталями срезается, и на профиле поперёк оврага это видно сразу. Такой рельеф нужен как проверочный набор для инструментов 2.08 и 2.09.\n\nЗаодно выдаются три демо-точки створов возле тальвегов, нарочно сдвинутые в сторону от водотока. Это готовый вход для инструмента 6.04 «Отчёт по створу» и наглядная проверка притяжки. Рядом идут две демо-трассы канав поперёк тальвегов для инструмента 6.05 «Водосбор линии».\n\nДва необязательных выхода дают готовую пару для инструмента 2.12 «Насыпи и выемки»: проектную поверхность и полигоны участков работ. Площадка горизонтальная, её отметка берётся медианой рельефа внутри области. Это не произвольный выбор. Объём есть сумма разностей, и нетто обращается в ноль ровно при отметке, равной среднему, поэтому демо сразу даёт сошедшийся баланс. Сдвиг отметки в дополнительных параметрах уводит его в привозной или вывозной грунт. По умолчанию оба выхода выключены.": 'Creates a synthetic relief: a tilted plain, hills, a winding valley with a steady fall. The relief is deterministic by seed. Local depressions are deliberately left between the hills so the filling tool has something to show. A service tool for the manual examples and for work without a network, live data come from tool 2.01. Output: a float32 GeoTIFF (or int16 by a tick) in the Topography group.\n\nThe **Gully and ravine network** tick cuts thalwegs with steep sides and tributaries at an acute angle into the relief. This is the hardest test for building a relief from contours: a narrow cut between adjacent contours is shaved off, and on a profile across the gully this shows at once. Such a relief is needed as a validation set for tools 2.08 and 2.09.\n\nThree demo gauge points near the thalwegs are also produced, deliberately shifted aside from the stream - ready food for the 6.04 Gauge point report tool and a visual check of the snapping, plus two demo ditch traces across the thalwegs for the 6.05 Catchment of a line tool.\n\nTwo optional outputs give a ready pair for tool 2.12 Cut and fill: a design surface and work area polygons. The pad is horizontal and its elevation is the mean of the relief inside the area. That is not a matter of taste: volume is a sum of differences, and the net turns to zero exactly at the mean, so the demo comes out with a balance that closes. The elevation offset in the advanced parameters moves it into imported or exported soil. Both outputs are off by default.',
    '6.04 Отчёт по створу': '6.04 Gauge point report',
    "Морфометрия водосбора от створа - точки замыкания на водотоке. Каждая точка притягивается к ячейке наибольшей аккумуляции в радиусе (механика «Бассейнов»). От неё собирается полный водосбор и считается инженерный набор: площадь, средняя, минимальная и максимальная высота, средний уклон бассейна (Horn, градусы), отметка створа, длина главного водотока от створа до истока (вверх по наибольшей аккумуляции), падение и средний уклон водотока в промилле.\n\nВыход: полигоны водосборов с атрибутами и HTML-отчёт по каждому створу, ключевые цифры дублируются в журнал. Водосборы соседних створов на одном водотоке вкладываются друг в друга. Каждый створ получает свой полный бассейн, а не остаток.\n\nЕдиницы метрические: ЦМР в метрах в метровой СК. Расходы и модули стока сознательно не считаются, это морфометрия, а не расчётная гидрология.": 'Watershed morphometry from a gauge - a closure point on a stream. Each point is snapped to the cell of highest accumulation within a radius (the Basins mechanics), the full watershed is collected from it and the engineering set is computed: area, mean, minimum and maximum elevation, mean basin slope (Horn, degrees), gauge elevation, main stream length from the gauge to the source (upstream by highest accumulation), stream fall and mean stream slope in permille.\n\nOutput: watershed polygons with attributes and an HTML report per gauge, the key numbers are echoed to the log. Watersheds of neighbouring gauges on one stream properly nest into each other: every gauge gets its full basin, not a remainder.\n\nUnits are metric: a DEM in metres in a metric CRS. Discharges and runoff moduli are deliberately not computed, this is morphometry, not computational hydrology.',
    "Морфометрия водосбора от створа - точки замыкания на водотоке. Каждая точка притягивается к ячейке наибольшей аккумуляции в радиусе (механика «Бассейнов»). От неё собирается полный водосбор и считается инженерный набор: площадь, средняя, минимальная и максимальная высота, средний уклон бассейна (Horn, градусы), отметка створа, длина главного водотока от створа до истока (вверх по наибольшей аккумуляции), падение и средний уклон водотока в промилле.\n\nВыход: полигоны водосборов с атрибутами и HTML-отчёт по каждому створу, ключевые цифры дублируются в журнал. Водосборы соседних створов на одном водотоке вкладываются друг в друга. Каждый створ получает свой полный бассейн, а не остаток.\n\nЕдиницы метрические: ЦМР в метрах в метровой СК. Расходы и модули стока сознательно не считаются, это морфометрия, а не расчётная гидрология.\n\nВодосборы строятся по топологии рельефа. На территориях без чётких границ стока - плоские поймы, гидравлические перетоки, подпоры - результат следует проверять гидродинамическим моделированием.": 'Watershed morphometry from a gauge - a closure point on a stream. Each point is snapped to the cell of highest accumulation within a radius (the Basins mechanics), the full watershed is collected from it and the engineering set is computed: area, mean, minimum and maximum elevation, mean basin slope (Horn, degrees), gauge elevation, main stream length from the gauge to the source (upstream by highest accumulation), stream fall and mean stream slope in permille.\n\nOutput: watershed polygons with attributes and an HTML report per gauge, the key numbers are echoed to the log. Watersheds of neighbouring gauges on one stream properly nest into each other: every gauge gets its full basin, not a remainder.\n\nUnits are metric: a DEM in metres in a metric CRS. Discharges and runoff moduli are deliberately not computed, this is morphometry, not computational hydrology.\n\nCatchments are built from the topology of the relief. On terrain without clear flow boundaries - flat floodplains, hydraulic transfers, backwater - the result should be verified by hydrodynamic modelling.',
    'Точки створов': 'Gauge points',
    'Водосборы створов (полигоны)': 'Gauge watersheds (polygons)',
    'Отчёт по створам (HTML)': 'Gauge report (HTML)',
    'Нужен слой точек створов.': 'A gauge point layer is needed.',
    'Ни один створ не попал на грид.': 'No gauge point fell onto the grid.',
    'Створов принято: %d': 'Gauge points accepted: %d',
    'Створ %d:': 'Gauge %d:',
    'Уклон бассейна (Horn)...': 'Basin slope (Horn)...',
    'Отчёт по створам': 'Gauge point report',
    'Створ %d': 'Gauge %d',
    'Створ-%d': 'Gauge-%d',
    'Точки створов (демо)': 'Gauge points (demo)',
    'Опознавать пласты и межпластья по парам поверхностей': 'Identify beds and interbeds from surface pairs',
    'Полосы (кровля, подошва, тело):': 'Bands (roof, floor, body):',
    'пласт': 'bed',
    'межпластье': 'interbed',
    'не опознано': 'not identified',
    'справочник': 'reference',
    'Цвета полос: из справочника %d, серых %d.': 'Band colours: %d from the reference, %d grey.',
    'пропущены пласты': 'beds skipped',
    'пласты не показаны': 'beds not shown',
    'междупластье': 'interbed',
    '4.11 Образец справочника пластов': '4.11 Bed reference template',
    'Справочник пластов (образец)': 'Bed reference (template)',
    'Образец справочника не найден в поставке: %s': 'The bed reference template is missing from the package: %s',
    'Образец положен в проект. Подайте его в 4.01 и 4.02 как «Справочник пластов (таблица)».': 'The template has been added to the project. Feed it to 4.01 and 4.02 as the Bed reference (table).',
    "Кладёт в проект поставляемый образец справочника пластов - тот, что читают инструменты 4.01 и 4.02. Это таблица без геометрии: одна строка на пласт или междупластье, сверху вниз по разрезу, с кодом, порядком залегания, телом и цветом.\n\nОбразец собран по Верхнекамскому месторождению, 36 строк от покровных отложений до нижней каменной соли. Для другого месторождения он служит основой. Сохраните слой в файл и правьте коды, порядок и цвета под свою стратиграфию.\n\nТело («пласт» или «междупластье») заполняет геолог, и это не формальность. Из кода тело не выводится: АБ выглядит как «А плюс Б», но это цельный пласт, а Б-В - междупластье, хотя пласта Б в списке нет. Инструмент значения тела не пересчитывает.\n\nТот же файл лежит в папке templates внутри каталога плагина в видах xlsx и csv, если удобнее открыть его вне QGIS.": 'Adds the bundled bed reference template to the project - the one read by tools 4.01 and 4.02. It is a table without geometry: one row per bed or interbed, top to bottom down the section, with the code, the bedding order, the body kind and the colour.\n\nThe template is built for the Verkhnekamskoye deposit, 36 rows from the cover deposits down to the lower rock salt. For another deposit it serves as a skeleton: save the layer to a file and edit the codes, the order and the colours for your own stratigraphy.\n\nThe body (bed or interbed) is filled in by the geologist, and that is not a formality. The body cannot be derived from the code: АБ looks like A plus Б, yet it is a single bed, while Б-В is an interbed even though there is no bed Б in the list. The tool does not recompute the body values.\n\nThe same file lives in the templates folder inside the plugin directory in xlsx and csv forms, if it is easier to open it outside QGIS.',
    'Горизонтали': 'Contours',
    'Поле отметки (обычно elev)': 'Elevation field (usually elev)',
    'Направления секущих': 'Secant directions',
    'одно (90°)': 'one (90 deg)',
    'два (45°, 135°)': 'two (45, 135 deg)',
    'четыре, через 45°': 'four, every 45 deg',
    'шесть, через 30°': 'six, every 30 deg',
    'Шаг между секущими, ед. карты': 'Spacing between secants, map units',
    'Вес точек сгущения': 'Weight of the densified points',
    'Минимум пересечений на секущей': 'Minimum crossings per secant',
    'Не найдено ни одной горизонтали с числовой отметкой.': 'No contour with a numeric elevation was found.',
    'Пропущено линий без числовой отметки: %d': 'Lines skipped without a numeric elevation: %d',
    'Шаг между секущими по умолчанию: %.4g': 'Default spacing between secants: %.4g',
    'Шаг сгущения по умолчанию: %.4g': 'Default densification step: %.4g',
    'Горизонталей принято: %d, азимутов: %d.': 'Contours accepted: %d, azimuths: %d.',
    'Ни одна секущая не дала профиля: увеличьте охват или уменьшите шаг между секущими.': 'No secant produced a profile: widen the extent or reduce the spacing between secants.',
    'Шаг сгущения (%.4g) заметно мельче расстояния между секущими (%.4g). Плотность данных выйдет анизотропной, и на рельефе возможен муар по направлению секущих. Прореживание решёткой это гасит, но надёжнее взять шаги соизмеримыми.': 'The densification step (%.4g) is markedly finer than the spacing between secants (%.4g). The data density will come out anisotropic, and the relief may show a moire along the secant directions. Lattice thinning damps it, but comparable steps are the safer choice.',
    'Справочник пластов (таблица)': 'Bed reference (layer), optional',
    'Справочник не прочитан (%s), разрез строится без него.': 'The reference was not read (%s), the section is built without it.',
    'Справочник: принято %d из %d строк.': 'Reference: %d of %d rows accepted.',
    'без номера порядка: %d': 'without an order number: %d',
    'без вида тела: %d': 'without a body kind: %d',
    'свой цвет': 'own colour',
    'цвет не определён': 'colour not determined',
    'Слой с категорированной раскраской': 'Layer styled by categories',
    'Нужен векторный слой.': 'A vector layer is needed.',
    'Слой раскрашен не категориями. Откройте Свойства - Стиль, выберите «Категорированный», задайте поле и цвета, затем повторите.': 'The layer is not styled by categories. Open Properties - Symbology, choose Categorized, set the field and the colours, then repeat.',
    'В раскраске слоя нет категорий с кодом.': 'The styling of the layer has no categories with a code.',
    'Поле раскраски: %s': 'Styling field: %s',
    'Записано кодов: %d': 'Codes written: %d',
    'Пропущено категорий без кода: %d (обычно это «прочее»).': 'Categories without a code skipped: %d (usually the fallback one).',
    'Трассы канав (демо)': 'Ditch traces (demo)',
    'Нагорная канава': 'Hillside ditch',
    'Кювет': 'Road gutter',
    "Демо-трассы: %d, поперёк тальвегов (готовый вход для 6.05 «Водосбор линии»).": 'Demo traces: %d, across the thalwegs (ready food for 6.05 Catchment of a line).',
    '6.05 Водосбор линии (канавы)': '6.05 Catchment of a line (ditch)',
    # --- 2.03: трёхмерные тальвеги ---
    'Тальвеги с отметками: %d из %d, узлов добавлено %d. Отметки приведены к падающим вниз по течению, наибольшая правка %.3f м.': 'Thalwegs with elevations: %d of %d, %d nodes added. The elevations were brought to a downstream fall, the largest correction is %.3f m.',
    "Отметки тальвегов спорят с другими узлами в %d ячейках. Там окажется значение тальвега. Обычно это пересечение русла с горизонталью.": 'Thalweg elevations disagree with other nodes in %d cells: the thalweg value will win there. Usually this is a channel crossing a contour.',
    # --- 2.03: граница области построения ---
    'Граница области построения (полигон)': 'Boundary of the build area (polygon)',
    'В слое границы нет геометрии, обрезка не выполнена.': 'The boundary layer has no geometry, no clipping was applied.',
    "Граница не пересекает область построения. Проверьте систему координат слоя границы.": 'The boundary does not intersect the build area: check the CRS of the boundary layer.',
    'Граница области: внутри %d ячеек из %d (%.1f процента), снаружи поверхность не выдаётся.': 'Build boundary: %d cells inside out of %d (%.1f percent), no surface is output beyond it.',
    # --- 4.05: атрибуты на разрез ---
    'Линия рельефа на чертеже (обрезка сверху)': 'Terrain line on the drawing (clip from above)',
    'Поле нижней отметки полос и вертикалей': 'Field with the bottom elevation of bands and verticals',
    'Нижняя отметка это глубина от верха': 'The bottom value is a depth from the top',
    'Доля самородка (пусто = из подбора, 0 = точно через данные)': 'Nugget share (empty = as fitted, 0 = exact through the data)',
    "Ноль делает кригинг точным в точках замеров. Вероятность в узле со скважиной равна тогда её собственному индикатору, а не сглаженному среднему по соседям. Задаётся долей от нуля до единицы, пустое поле оставляет подбор как есть. Общая дисперсия сохраняется, меняется только гладкость. Подобранные и применённые доли идут в журнал.": 'The share of the nugget in the fitted variogram, from 0 to 1. An empty field leaves the fit as it is. Zero makes the kriging exact at the measured points: at a node holding a borehole the probability equals its own indicator rather than a smoothed average over the neighbours. The total variance is preserved, only the smoothness changes. The fitted and the applied shares are printed to the log.',
    'Класс «%s»: самородок из подбора %.2f, радиус %.0f.': 'Class "%s": nugget from the fit %.2f, range %.0f.',
    'Класс «%s»: самородок из подбора %.2f, применён %.2f, радиус %.0f.': 'Class "%s": nugget from the fit %.2f, applied %.2f, range %.0f.',
    "Самородок обнулён, оценка проходит через данные. В узле со скважиной вероятность равна её классу, если ячейка мельче расстояния между соседними скважинами.": 'The nugget is set to zero: the estimate passes through the data. At a node holding a borehole the probability equals its class, provided the cell is finer than the spacing between neighbouring boreholes.',
    'Собрано форм: %d (подошв %d, бровок при них %d). Непарных линий: %d. Одна подошва собирает несколько бровок, когда трассировка разрезала длинную бровку на куски.': 'Forms assembled: %d (%d toes, %d crests at them). Unpaired lines: %d. One toe gathers several crests when the tracing has cut a long crest into pieces.',
    'Наименьшая доля согласных проб в форме: %.2f. Низкая доля означает, что линия склеила два уступа.': 'The lowest share of agreeing probes in a form: %.2f. A low share means the line has glued two benches together.',
    '2.14 Бровки и подошвы в работу': '2.14 Crests and toes into work',
    'Кандидаты (выход 2.13)': 'Candidates (output of 2.13)',
    'ЦМР (та же, что в 2.13)': 'DEM (the same as in 2.13)',
    'Поле вида (brow, toe)': 'Kind field (brow, toe)',
    'Отсечка по перепаду, м': 'Drop cut-off, m',
    'Предел пути спуска, м': 'Descent path limit, m',
    'Доля согласных проб': 'Share of agreeing probes',
    'Верх (бровки)': 'Top (crests)',
    'Низ (подошвы)': 'Bottom (toes)',
    'Непарные линии': 'Unpaired lines',
    'Подано бровок %d, подошв %d, отсечено по перепаду %d.': 'Supplied: %d crests, %d toes, %d cut off by the drop.',
    'Нужны линии обоих видов. Проверьте поле вида: ожидаются значения brow и toe, как их пишет 2.13.': 'Lines of both kinds are needed. Check the kind field: the values brow and toe are expected, as 2.13 writes them.',
    'Собрано пар: %d. Непарных линий: %d.': 'Pairs assembled: %d. Unpaired lines: %d.',
    'Наименьшая доля согласных проб в паре: %.2f. Низкая доля означает, что линия склеила два уступа.': 'The lowest share of agreeing probes in a pair: %.2f. A low share means the line has glued two benches together.',
    'спуск не дошёл до подошвы': 'the descent did not reach a toe',
    'спуск разошёлся по разным подошвам': 'the descent scattered over different toes',
    'к подошве не спустилась ни одна бровка': 'no crest descended to this toe',
    "Превращает линии бровок и подошв в рабочие структурные линии: снимает отметки с ЦМР, собирает формы бровка-подошва и раскладывает их по двум слоям, Верх и Низ, с общим полем связи. Выход подаётся дальше как есть, править вручную нечего.\n\n**Два сценария.** Первый - линии пришли из 2.13 по плотной съёмке. Второй - линии уже есть в топографическом комплекте, потому что бровки там описываются обязательно и своими кодами классификатора. Детектор в этом случае не нужен вовсе, а нужно ровно то, что делает этот инструмент. Вид линии в комплекте закодирован, а какая бровка с какой подошвой образуют форму - нет, и связь приходится собирать. Таких комплектов много, а плотных съёмок мало.\n\n**ЦМР необязательна.** Спуск по склону отвечает на один вопрос: где низ. Когда у линий есть собственные отметки (выход 2.16), ответ уже в данных, и рельеф не нужен - подошвой считается ближайшая линия, лежащая ниже бровки. Это разрывает круг топографического сценария, где рельеф как раз и строится, и подать его в спуск нечего. С ЦМР работает прежний спуск, он точнее на кривом борту с узкими бермами.\n\nПары собираются спуском по склону, а не по близости. От каждой пробной вершины бровки идёт спуск по направлениям стока, пока не встретится подошва, и подошвы голосуют. Так работает физика уступа. Вода с бровки скатывается по откосу к его подошве. На кривом борту с узкими бермами ближайшая по расстоянию подошва часто принадлежит соседнему уступу, и выбор по близости ошибается там, где спуск прав.\n\nОдна подошва может собрать несколько бровок, и это норма. Трассировка режет длинную бровку на куски, и все куски спускаются к той же подошве. Результат группируется по подошве, поэтому в выходе форма это одна подошва и множество бровок при ней с общим полем связи, а подошва пишется один раз, а не по разу на каждую бровку.\n\nНепарные линии не пропадают молча, а уходят в третий слой с причиной в атрибуте. Спуск не дошёл до подошвы (обычно предел пути мал или бровка ложная) либо разошёлся по разным подошвам (обычно линия склеила два уступа).\n\n**Поле вида читается терпимо.** 2.13 пишет brow и toe, а в сдаточном комплекте будет «Бровка откоса, насыпи, выемки укреплённая» или код 62350400. Понимаются значения из 2.13, коды бровок из классификаторов и названия со словами «бровка» или «подошва». Как прочитано каждое значение, печатается в журнал таблицей, а неузнанные значения перечисляются отдельно и пропускаются. Значение, которое не удалось прочитать, не угадывается.\n\nОтсечка по перепаду повторяет фильтр 2.13: сюда можно подать весь слой кандидатов и отобрать значимые прямо здесь, не заводя отдельный отфильтрованный слой. Выходы: два линейных слоя LineStringZ с полями kind и link, готовые входы для построения поверхности, и слой непарных.": 'Turns crest and toe lines into working structural lines: takes the elevations off the DEM, assembles crest-toe pairs and lays them into two layers, Top and Bottom, with a shared link field. The output goes on as it is, with nothing to fix by hand.\n\n**Two scenarios, and the second matters more.** The first is obvious: the lines came from 2.13 over a dense survey. In the second the lines are already in a topographic deliverable, where crests are described as a matter of course and carry their own classifier codes. No detector is needed there, and what is needed is exactly what this tool does: the kind of a line is coded in the deliverable, but which crest goes with which toe is not, and the link has to be assembled. There are many such deliverables and few dense surveys.\n\nThe pairs are assembled by descending the slope rather than by proximity. From every probe vertex of a crest a descent follows the flow directions until a toe is met, and the toes vote. This is how a bench works physically: water from the crest runs down the face exactly to its toe. On a curved wall with narrow berms the nearest toe by distance often belongs to the neighbouring bench, and the choice by proximity errs where the descent is right.\n\nOne toe may gather several crests, and that is normal: the tracing cuts a long crest into pieces, and every piece descends to the same toe. The result is grouped by the toe, so in the output a form is one toe with a set of crests at it sharing a link field, and the toe is written once rather than once per crest.\n\nUnpaired lines do not vanish silently, they go into a third layer with the reason in an attribute: the descent did not reach a toe (usually the path limit is too small or the crest is false) or the descent scattered over different toes (usually the line has glued two benches together).\n\n**The DEM is optional.** The descent answers a single question: which way is down. When the lines carry elevations of their own (the output of 2.16) the answer is already in the data and no terrain is needed - the toe is the nearest line lying below the crest. This breaks the circle of the topographic scenario, where the terrain is being built in the first place and there is nothing to feed the descent. With a DEM the former descent is used, it is more accurate on a curved wall with narrow berms.\n\n**The kind field is read tolerantly.** 2.13 writes brow and toe, while a deliverable will carry something like a reinforced crest of a slope, a fill or a cut, or the code 62350400. The values of 2.13, the crest codes of the classifiers and names containing the words for a crest or a toe are all understood. How every value was read is printed to the log as a table, and unrecognised values are listed separately and skipped: guessing blindly is worse than saying it did not understand.\n\nThe drop cut-off repeats the filter of 2.13: the whole candidate layer can be supplied here and the significant ones selected right away, with no separate filtered layer. Outputs: two LineStringZ layers with the kind and link fields, ready inputs for surface building, and a layer of the unpaired.',
    'Детектор: ячейка %.2f м, отсечка %.2f м, база замера %d ячеек (%.1f м в каждую сторону). Перепад меряется в этой базе, и полную высоту уступа он показывает, только когда база покрывает ширину откоса.': 'Detector: cell %.2f m, cut-off %.2f m, probe base %d cells (%.1f m to each side). The drop is measured within this base, and it shows the full bench height only when the base covers the width of the face.',
    'все': 'all',
    'бровка уступа': 'bench crest',
    'подошва уступа': 'bench toe',
    'Верх форм (бровки, гребни, вершины)': 'Top of forms (crests, ridges, summits)',
    'Низ форм (подошвы, дно, урез)': 'Bottom of forms (toes, floor, waterline)',
    'Поле связи формы (одно на пару)': 'Form link field (one per pair)',
    'Поле отметки сторон форм (если нет Z)': 'Elevation field of form sides (when there is no Z)',
    'Функция формы поперёк': 'Shape function across',
    'линейная (проектный откос)': 'linear (a design slope)',
    'плавная (скругление у кромок)': 'smooth (rounded at the edges)',
    'Форма «%s»: %s, сторона осталась вне построения.': 'Form "%s": %s, the side has been left out of the build.',
    'Форма «%s»: ячеек тела %d, медианная ширина %.1f ячеек, расхождение отметок в схождениях %.2f м, пропущено объектов без отметок %d.': 'Form "%s": %d body cells, median width %.1f cells, elevation mismatch at the junctions %.2f m, %d objects skipped for want of elevations.',
    'Формы уже двух ячеек: %s. В растре такой формы нет, уменьшите размер ячейки.': 'Forms narrower than two cells: %s. Such a form does not exist in a raster, reduce the cell size.',
    'Подана только одна сторона форм. Формы собираются из верха и низа вместе, одинокая сторона пропущена (если нужен барьер, подайте её во вход Обрывы).': 'Only one side of the forms has been supplied. Forms are assembled from a top and a bottom together, and a lone side is skipped (if a barrier is what is needed, supply it to the Scarps input).',
    "Из слоёв форм не собралось ни одного тела. Проверьте поле связи и отметки сторон.": 'Not a single body was assembled out of the form layers: check the link field and the elevations of the sides.',
    '2.16 Отметки с примыкающих горизонталей': '2.16 Elevations from adjoining contours',
    'Линии без отметок (бровки, подошвы)': 'Lines without elevations (crests, toes)',
    'Поле высоты горизонталей': 'Contour elevation field',
    'Допуск примыкания, м': 'Adjoining tolerance, m',
    'Линии с отметками (LineStringZ)': 'Lines with elevations (LineStringZ)',
    'Немые линии (без примыканий)': 'Mute lines (no adjoinings)',
    'Горизонталей с отметкой: %d.': 'Contours with an elevation: %d.',
    'Профиль получили %d линий, остались немыми %d.': '%d lines received a profile, %d stayed mute.',
    'Опорных точек на линию: медиана %d, наименьшее %d. Одна точка означает постоянную отметку по всей линии.': 'Support points per line: median %d, minimum %d. One point means a constant elevation along the whole line.',
    'меньше двух вершин': 'fewer than two vertices',
    'ни одна горизонталь не примыкает': 'no contour adjoins the line',
    "Даёт немым линиям профиль по горизонталям, которые к ним примыкают. У бровки в топографическом чертеже своей отметки нет, но горизонтали по нормативу доводятся до линии описания объекта с формированием узловых точек. Каждая такая точка несёт отметку своей горизонтали, и по ним восстанавливается профиль всей линии - переменная отметка из самих данных, а не одна на весь объект.\n\nБерутся два вида встреч: пересечение с горизонталью насквозь и конец горизонтали в допуске от линии (узловая точка примыкания). Между точками отметка интерполируется по дуге линии, за крайними держится постоянной. Экстраполировать уклон вдоль бровки опасно, он часто меняется.\n\nЗачем: выход подаётся стороной формы в **Верх форм** или **Низ форм** инструмента 2.03 Topo2Raster. Вместе с 2.14 это закрывает площадные карьеры, выемки, насыпи и отвалы в топопланах. Горизонтали внутри них по нормативу не описываются, и бровки с подошвами - единственный источник рельефа там.\n\nМетод работает ровно настолько, насколько комплект топологически согласован. Если горизонтали до линии не доведены, линия остаётся немой и уходит в отдельный слой с причиной. Количество опорных точек пишется в атрибут n_samples и в журнал - по нему сразу видно, годится ли комплект.": 'Gives mute lines a profile from the contours that adjoin them. A crest in a topographic drawing carries no elevation of its own, but the standard requires contours to be brought up to the object line with node points formed. Every such point carries the elevation of its contour, and from them the profile of the whole line is recovered - a varying elevation out of the data itself rather than one value per object.\n\nTwo kinds of meetings are taken: a through intersection with a contour, and a contour end within the tolerance of the line (an adjoining node point). Between the points the elevation is interpolated along the arc of the line, beyond the extreme points it is held constant: extrapolating the gradient along a crest is unsafe, it often breaks.\n\nWhy: the output goes as a form side into the **Top of forms** or **Bottom of forms** of 2.03 Topo2Raster. Together with 2.14 this closes areal quarries, cuts, fills and dumps in topographic plans: contours inside them are not described by the standard, and crests with toes are the only source of terrain there.\n\nThe method works exactly as far as the deliverable is topologically consistent: if the contours are not brought up to the line, the line stays mute and goes into a separate layer with the reason. The number of support points is written into the n_samples attribute and into the log - it shows at once whether the deliverable is fit.',
    'Вес измеренных отметок': 'Weight of measured elevations',
    "Вес измеренных отметок %.2f против единицы у вершин изолиний. В общей ячейке измерение перевесит оцифровку.": 'Weight of measured elevations %.2f against one at contour vertices: in a shared cell the measurement outweighs the digitizing.',
    'Поле вида прочитано так:': 'The kind field was read as follows:',
    'Не опознаны и пропущены значения поля вида: %s.': 'Unrecognised and skipped values of the kind field: %s.',
    'Нужны линии обоих видов. В поле вида понимаются значения brow и toe из 2.13, коды бровок из классификаторов и названия со словами «бровка» или «подошва». Как прочитано каждое значение, напечатано в журнале выше.': 'Lines of both kinds are needed. The kind field understands the brow and toe values of 2.13, the crest codes of the classifiers and names containing the words for a crest or a toe. How every value was read is printed in the log above.',
    'бровка': 'crest',
    'ЦМР не задана: пары собираются по отметкам линий. Линии обязаны быть трёхмерными (выход 2.16), подошвой считается ближайшая линия, лежащая ниже бровки.': 'No DEM given: the pairs are assembled from the elevations of the lines. The lines must be three-dimensional (the output of 2.16), and the toe is the nearest line lying below the crest.',
    'Пропущено плоских линий без отметок: %d. Без ЦМР пары собираются по отметкам, поэтому линии обязаны нести Z: проведите их через 2.16.': 'Flat lines without elevations skipped: %d. Without a DEM the pairs are assembled from elevations, so the lines must carry Z: put them through 2.16.',
    'ниже этой бровки подошв нет': 'no toes lie below this crest',
    'ближайшая подошва дальше предела': 'the nearest toe is beyond the limit',
    'к подошве не отнесена ни одна бровка': 'no crest was assigned to this toe',
    'Имя поля угла падения, °': 'Name of the dip field, °',
    'Имя поля азимута падения, °': 'Name of the dip direction field, °',
    'Угол падения, ° (если нет поля)': 'Dip, ° (when there is no field)',
    'Азимут падения, ° (если нет поля, -1 нет)': 'Dip direction, ° (when there is no field, -1 none)',
    "Длина следа по горизонтали, м (0 = до рамки)": 'Trace length horizontally, m (0 = down to the frame)',
    'Структурные элементы (углы падения)': 'Structural elements (dips)',
    'Структурные элементы (демо)': 'Structural elements (demo)',
    'вкрест простирания': 'across the strike',
    'косо к простиранию': 'oblique to the strike',
    'по простиранию': 'along the strike',
    '4.12 Элементы залегания по следу выхода': '4.12 Attitude from an outcrop trace',
    'Следы выхода (линии с отметками)': 'Outcrop traces (lines with elevations)',
    "Окно, вершин (0 = одно залегание на след)": 'Window, vertices (0 = one attitude per trace)',
    'Наименьшая изогнутость следа (0..1)': 'Minimum curvature of the trace (0..1)',
    'Следы с элементами залегания': 'Traces with attitudes',
    'Следы без залегания (с причиной)': 'Traces without an attitude (with a reason)',
    'Залегание получили %d следов, отказано %d.': '%d traces received an attitude, %d refused.',
    'Угол падения: наименьший %.1f, наибольший %.1f. Наименьшая изогнутость следа %.2f - чем ближе к нулю, тем хуже определена плоскость.': 'Dip: smallest %.1f, largest %.1f. The smallest curvature of a trace is %.2f - the closer to zero, the worse the plane is defined.',
    'линия без отметок': 'a line without elevations',
    'меньше трёх вершин с отметками': 'fewer than three vertices with elevations',
    'все отметки одинаковы, плоскость горизонтальна': 'all the elevations are equal, the plane is horizontal',
    'след почти прямой в плане, плоскость не определена': 'the trace is nearly straight in plan, the plane is undefined',
    'ни одно окно не дало плоскости': 'no window yielded a plane',
    "Считает угол и азимут падения по трёхмерному следу выхода границы на поверхность. Если граница пласта или разлома оцифрована с отметками, плоскость по ней восстанавливается однозначно, а из плоскости выпадают оба элемента залегания. Правило трёх точек - минимальный случай, здесь считается по всем вершинам сразу.\n\nМетод по Альмендингеру: нормаль к плоскости это собственный вектор матрицы ориентации при наименьшем собственном значении. Подгонка вида z = a*x + b*y + c проще, но разваливается на крутых залеганиях, где коэффициенты уходят в бесконечность. Через собственные векторы крутизна перестаёт быть особым случаем.\n\n**Прямой в плане след залегания не определяет.** Через одну прямую в пространстве проходит бесконечно много плоскостей, они вращаются вокруг неё как страницы вокруг корешка. Инструмент это видит по отношению собственных значений и отказывает с причиной вместо уверенного числа из шума округления. Мера пишется в поле **planar**: ноль - точки на прямой, единица - размах в двух направлениях.\n\n**Складка ловится невязкой.** Метод предполагает, что след лежит на одной плоскости, а длинная граница редко лежит: флексура, смещение разломом, перегиб. Средняя невязка точек от плоскости пишется в поле **rms**, и большое значение означает, что одного залегания на весь след не существует. Тогда включайте **окно**. Залегание считается по скользящему участку, и на выходе будет его изменение вдоль границы, а не одно среднее значение.\n\nВыход подаётся прямо в 4.05: поля dip и dip_az там и ожидаются. Если рельеф задан горизонталями, а след плоский, проведите его сперва через 2.16 - отметки снимутся с примыкающих горизонталей.": 'Computes the dip and the dip direction from a three-dimensional trace of an outcrop. When the boundary of a bed or a fault is digitized with elevations, the plane through it is defined uniquely and both elements of the attitude follow from it. The three-point rule is the minimal case, here the computation runs over all the vertices at once.\n\nThe method follows Allmendinger: the normal to the plane is the eigenvector of the orientation matrix belonging to the smallest eigenvalue. A fit of the form z = a*x + b*y + c is simpler but falls apart on steep attitudes, where the coefficients run to infinity. Through the eigenvectors steepness stops being a special case.\n\n**A trace straight in plan does not define an attitude.** Infinitely many planes pass through one straight line in space, they rotate about it like pages about a spine. The tool sees this through the ratio of the eigenvalues and refuses with a reason instead of a confident number out of rounding noise. The measure goes into the **planar** field: zero for points on a line, one for a spread in two directions.\n\n**A fold is caught by the residual.** The method assumes the trace lies on one plane, and a long boundary rarely does: a flexure, a displacement by a fault, an inflection. The mean residual of the points from the plane goes into the **rms** field, and a large value means that no single attitude exists for the whole trace. Then turn on the **window**: the attitude is computed over a sliding stretch and the output carries its change along the boundary, which is more useful than one averaged number.\n\nThe output feeds straight into 4.05, which expects exactly the dip and dip_az fields. If the terrain is given by contours and the trace is flat, put it through 2.16 first - the elevations will be taken off the adjoining contours.',
    'Следы выхода (для 4.12)': 'Outcrop traces (for 4.12)',
    'Следы выхода (демо)': 'Outcrop traces (demo)',
    'след пологий': 'gentle trace',
    'след крутой': 'steep trace',
    'след прямой': 'straight trace',
    'изогнут, залегание определяется': 'curved, the attitude is defined',
    "крутое залегание, отметки по нему меняются быстро": 'a steep attitude, bad for a fit over z',
    'прямой в плане: 4.12 обязан отказать': 'straight in plan: 4.12 must refuse',
    "Прореживание вершин полос, м (0 = нет)": 'Thinning of band vertices, m (0 = none)',
    'Что построить': 'What to build',
    'карьер с бермами (по умолчанию)': 'a pit with berms (default)',
    'простой уступ': 'a simple bench',
    'отвал': 'a dump',
    'по своему (параметры ниже)': 'my own (the parameters below)',
    'карьер с бермами': 'a pit with berms',
    'есть': 'present',
    'отсутствует': 'absent',
    'Пресет «%s»: уступов %d по %.0f м, шум %.2f м, отвал %s, канава %s. Ручные значения ниже не действуют - для них выберите «по своему».': 'Preset "%s": %d benches of %.0f m, noise %.2f m, dump %s, ditch %s. The manual values below have no effect - choose "my own" for them.',
    'холмистая местность (по умолчанию)': 'hilly country (default)',
    'овражно-балочная сеть': 'a gully and ravine network',
    'площадка работ для объёмов': 'a work pad for volumes',
    'Пресет «холмистая местность»: овражной сети нет. Ручные значения ниже не действуют - для них выберите «по своему».': 'Preset "hilly country": no gully network. The manual values below have no effect - choose "my own" for them.',
    'Пресет «овражно-балочная сеть»: врезы включены, рельеф годится для 6.01 и 6.02. Ручные значения ниже не действуют.': 'Preset "a gully and ravine network": the incisions are on, the terrain suits 6.01 and 6.02. The manual values below have no effect.',
    'Пресет «площадка работ»: ровный рельеф под объёмы. Включите выходы проектной поверхности и участков работ - они нужны для 2.12. Ручные значения ниже не действуют.': 'Preset "a work pad": even terrain for volumes. Switch on the design surface and work area outputs - they are needed for 2.12. The manual values below have no effect.',
    '2.13 Кандидаты бровок и подошв': '2.13 Crest and toe candidates',
    'Кандидаты бровок и подошв': 'Crest and toe candidates',
    'Минимальный перепад (отсечка шума), м': 'Minimum drop (noise cut-off), m',
    'Минимальная длина линии, ячеек': 'Minimum line length, cells',
    'База замера перепада, ячеек': 'Drop probe base, cells',
    'Детектор: ячейка %.2f м, отсечка %.2f м, база %d ячеек.': 'Detector: cell %.2f m, cut-off %.2f m, probe %d cells.',
    'Кандидатов: %d (бровок %d, подошв %d).': 'Candidates: %d (%d crests, %d toes).',
    'Перепад по кандидатам, м: p25=%.2f, p50=%.2f, p75=%.2f, p90=%.2f, максимум %.2f. Отбор значимых - фильтром слоя по полю drop.': 'Drop over the candidates, m: p25=%.2f, p50=%.2f, p75=%.2f, p90=%.2f, maximum %.2f. Select the significant ones with a layer filter over the drop field.',
    "Находит кандидатов структурных линий: места, где уклон меняется быстрее всего. Бровки и подошвы уступов, борта карьеров, кромки насыпей и врезов. Признаком служит градиент уклона, гребни признака утоньшаются и трассируются в ломаные, знак кривизны делит их на бровки и подошвы. Работает на плотной съёмке. Шум в сантиметры на метровой ячейке гасится сглаживанием и правилом «излом без перепада не излом».\n\n**Перепад меряется в базе замера**, а не по всей ширине уступа. База по умолчанию 8 ячеек в каждую сторону от линии. На метровой ячейке это ±8 м, этого хватает на карьерный уступ. Если откос шире базы, drop покажет только её часть, и это видно сразу - у десятиметрового уступа при базе в три ячейки перепад прочитается как три метра. Базу задавайте по ширине откоса в ячейках.\n\nИнструмент нарочно отдаёт больше, чем нужно, вместе с числами для отбора. Каждая линия несёт перепад поперёк (drop, м), длину, средний уклон сторон и вид (brow, toe, flat). Слой приходит с раскраской по перепаду - малый перепад бледный, крупный яркий. Порог значимости задаёт человек. Двигайте фильтр слоя по полю drop, глядя на карту, а не пересчитывая. Формального признака бровки не существует, существует перепад, который вы готовы считать уступом.\n\nПроцентили перепада по всем кандидатам печатаются в журнал - готовая подсказка, где резать. Выход: линейный слой в группе Топография.": 'Finds candidate structural lines: the places where the slope changes fastest. Crest and toe lines of benches, pit walls, edges of fills and cuts. The evidence is the gradient of the slope, its ridges are thinned and traced into polylines, and the sign of the curvature splits them into crests and toes. Works on dense surveys: centimetre noise on a metre cell is damped by smoothing and by the rule that a break without a drop is not a break.\n\n**The drop is measured within the probe base**, not across the whole width of the bench. The base is 8 cells to each side of the line by default: on a metre cell that is ±8 m, which covers a quarry bench. If the face is wider than the base, the drop shows only its part, and that is plain to see - on a ten-metre bench with a three-cell base the drop reads as three metres. Set the base by the width of the face in cells.\n\nThe tool deliberately returns more than needed, together with the numbers for the selection. Every line carries the drop across it (m), the length, the mean side slope and the kind (brow, toe, flat). The layer comes coloured by the drop: minor lines pale, major ones bright. The significance threshold is a human decision: move the layer filter over the drop field while watching the map, with no recomputation. A formal definition of a crest does not exist, what exists is the drop you are prepared to call a bench.\n\nThe percentiles of the drop over all candidates are printed to the log - a ready hint where to cut. Output: a line layer in the Topography group.',
    "Демо кладётся в середину заданного охвата: начало %.1f %.1f. Размер берётся из параметров, %dx%d ячеек по %.2f м, а не из охвата. Формы карьера физичны, и растягивать их нельзя.": 'The demo is placed in the middle of the given extent: origin %.1f %.1f. The size comes from the parameters, %dx%d cells of %.2f m, not from the extent: the shapes of the pit are physical and must not be stretched.',
    'Внимание: охват задан в другой системе координат, и он пересчитан в СК выхода. Если у проекта система местная или неизвестная, пересчёт даст бессмыслицу - выберите в «СК выхода» систему своего проекта.': 'Warning: the extent is given in a different coordinate system and has been reprojected into the output CRS. If the project uses a local or an unknown system, the reprojection gives nonsense - choose your project system in the output CRS.',
    '2.15 Пример карьера (демо)': "2.15 Example open pit (demo)",
    'Демо-карьер (рельеф)': 'Demo pit (terrain)',
    'Истинные линии (бровки, подошвы)': 'True lines (crests, toes)',
    'Количество уступов': 'Number of benches',
    'Высота уступа, м': 'Bench height, m',
    'Шум съёмки, м': 'Survey noise, m',
    'Отвал': 'Dump',
    'Сходящаяся канава': 'Converging ditch',
    'Демо-карьер: %dx%d ячеек, уступов %d, зерно %d.': 'Demo pit: %dx%d cells, %d benches, seed %d.',
    'Истинных линий: %d. Это эталон для 2.13 и вход для поверхности между линиями.': 'True lines: %d. This is the reference for 2.13 and the input for the surface between lines.',
    "**Что построить** - выбор из трёх готовых наборов: карьер с бермами, простой уступ или отвал. Для первого знакомства берите как есть, менять ничего не нужно. Параметры ниже действуют только при выборе «по своему», а что поставил пресет, печатается в журнал.\n\nСоздаёт демо-карьер: волнистое основание, эллиптический карьер с уступами и бермами, съезд, прорезающий уступы, отвал с плоским верхом и сходящаяся нагорная канава. Всё детерминировано зерном.\n\nГлавная ценность - второй выход, истинные структурные линии с трёхмерными вершинами: бровки, подошвы и тальвег канавы с полем связи пары. На дуге съезда линии уступов разорваны, у канавы три линии сходятся в точку. Пара растр-линии служит эталоном для 2.13 (полнота и точность детектора меряются числом), готовым входом для построения поверхности и учебным примером - и всё это без закрытых данных.\n\n**Охват** только кладёт демо на место и не меняет его размер. Формы карьера физичны, уступ 10 м при откосе 7 м, и растягивать их до километров бессмысленно. Размер задают «Ширина» и «Высота» в ячейках. Если у проекта система координат местная или неизвестная, выберите её же в «СК выхода». Пересчёт охвата из неизвестной системы в UTM даёт бессмыслицу, и демо уедет неизвестно куда.\n\nВыходы: GeoTIFF float32 и линейный слой LineStringZ с полями kind (brow, toe, thalweg) и link, в группе Топография.": '**What to build** - a choice of three ready sets: a pit with berms, a simple bench or a dump. For a first acquaintance take it as it is, nothing needs changing. The parameters below take effect only with "my own" chosen, and what the preset set is printed to the log.\n\nCreates a demo open pit: an undulating base, an elliptical pit with benches and berms, a ramp cutting through the benches, a flat-top dump and a converging perimeter ditch. Everything is deterministic by the seed.\n\nThe main value is the second output, the true structural lines with 3D vertices: crests, toes and the ditch thalweg with a pair link field. On the ramp arc the bench lines are honestly broken, and the three ditch lines converge into a point. The raster-lines pair serves as a reference for 2.13 (the completeness and the precision of the detector are measured as numbers), as a ready input for surface building and as a teaching example - all without closed data.\n\n**The extent** only places the demo and does not change its size: the shapes of the pit are physical, a 10 m bench on a 7 m face, and stretching them to kilometres makes no sense. The size is set by the width and the height in cells. If the project uses a local or an unknown coordinate system, choose the same one in the output CRS: reprojecting an extent out of an unknown system into UTM gives nonsense and the demo lands nowhere.\n\nOutputs: a float32 GeoTIFF and a LineStringZ layer with the kind (brow, toe, thalweg) and link fields, in the Topography group.',
    'Обрезка сверху по линии рельефа: профилей %d.': 'Clipping from above by the terrain line: %d profiles.',
    'Сохранять имя исходного слоя': 'Keep the name of the source layer',
    'Сохранять стиль исходного слоя': 'Keep the style of the source layer',
    '%s на разрезе': '%s on the section',
    'точки на разрезе': 'points on the section',
    'вертикали на разрезе': 'verticals on the section',
    'полосы на разрезе': 'bands on the section',
    'Имя и стиль исходного слоя переносятся, только когда подан один слой. Подано слоёв %d, выходы остаются штатными.': 'The name and the style of the source layer are carried over only when a single layer is supplied. %d layers were supplied, so the outputs stay standard.',
    'Стиль исходного слоя не подходит выходу «%s»: другой тип геометрии. Остаётся штатный стиль.': 'The style of the source layer does not fit the "%s" output: a different geometry type. The standard style stays.',
    'Линия низа на чертеже (обрезка снизу)': 'Bottom line on the drawing (clip from below)',
    'Обрезка снизу по линии низа: профилей %d.': 'Clipping from below by the bottom line: %d profiles.',
    'Срезано кромками целиком: объектов %d. Обычно это зоны выше рельефа или ниже линии низа.': 'Cut away entirely by the edges: %d features. Usually these are zones above the terrain or below the bottom line.',
    'Переносить атрибуты объектов на разрез': 'Carry the feature attributes onto the section',
    'Атрибуты объектов переносятся на разрез: колонок %d.': 'Feature attributes are carried onto the section: %d columns.',
    # --- 4.10: справочник пластов демо ---
    "Справочник пластов демо: %d строк под коды интервалов. Подайте его в 4.02, и колонки скважин получат цвет и порядок в легенде. Полосы пластов 4.01 он не красит. Там пласт ищется по именам слоёв поверхностей, а поверхности демо кода пласта не несут.": 'Demo bed reference: %d rows matching the interval codes. Feed it into 4.02 and the borehole columns get their colour and legend order. It does not colour the bed bands of 4.01: there a bed is found by the names of the surface layers, and the demo surfaces carry no bed code.',
    'Справочник пластов (демо)': 'Bed reference (demo)',
    # --- 4.01: разрез по одной поверхности ---
    'Поверхность одна: полосы пластов и забор 3D не строятся, слои для них не создаются. Рельеф выходит слоем линий поверхностей.': 'A single surface: bed bands and the 3D fence are not built and no layers are created for them. The terrain comes out as the surface lines layer.',
    'Пластов нет, поэтому чертёж полос и забор 3D пустые и в проект не добавлены. Рельеф смотрите в слое линий поверхностей.': 'There are no beds, so the band drawing and the 3D fence came out empty and were not added to the project. The terrain is in the surface lines layer.',
    'Линии поверхностей на чертеже': 'Surface lines on the drawing',
    'Линии поверхностей': 'Surface lines',
    "Ни одной линии не удалось построить. Проверьте, что линия лежит в пределах поверхности.": 'No section could be built: check that the line lies within the surface.',
    "Низ рамки, отметка (пусто = по данным)": 'Frame bottom, elevation (empty = from the data)',
    'Нужна хотя бы одна поверхность.': 'At least one surface is required.',
    'Поверхность одна: пластов нет, построены линия рельефа, рамка, оси и определение разреза. Этого достаточно, чтобы наносить пересечения инструментом 4.05 и рисовать геологию вручную.': 'A single surface: there are no beds, the terrain line, the frame, the axes and the section definition were built. That is enough to plot intersections with tool 4.05 and to draw the geology by hand.',
    # --- 2.07: демо-пара для 2.12 ---
    'Сдвиг отметки площадки, м': 'Pad elevation offset, m',
    'Проектная площадка: отметка %.2f м, область %d на %d ячеек. Отметка равна среднему рельефа внутри области плюс сдвиг %.2f м, при нулевом сдвиге баланс сходится точно. Пара для 2.12 готова: «стало» это площадка, «было» это рельеф.': 'Design pad: elevation %.2f m, area %d by %d cells. The elevation is the mean of the relief inside the area plus an offset of %.2f m, and at a zero offset the balance closes exactly. The pair for 2.12 is ready: the pad is “after”, the relief is “before”.',
    'Доля площади под область работ': 'Fraction of the area used for the works',
    'Проектная поверхность (демо для 2.12)': 'Design surface (demo for 2.12)',
    'Проектная поверхность (демо)': 'Design surface (demo)',
    'Участки работ (демо для 2.12)': 'Work areas (demo for 2.12)',
    'Участки работ (демо)': 'Work areas (demo)',
    'Участок-%d': 'Area-%d',
    'Участки работ: %d, режут область по столбцам.': 'Work areas: %d, cutting the area by columns.',
    # --- 2.12 Насыпи и выемки ---
    'Обрезать растр разности по участкам': 'Clip the difference raster to the work areas',
    'Участки с объёмами (полигоны)': 'Work areas with volumes (polygons)',
    'Участки с объёмами': 'Work areas with volumes',
    "Обрезка запрошена, но участки не заданы. Растр разности выдан целиком.": 'Clipping was requested but no work areas were given: the difference raster is output in full.',
    'Растр разности обрезан по участкам. Числа в ведомости посчитаны до обрезки и не изменились.': 'The difference raster was clipped to the work areas. The figures in the statement were computed before clipping and did not change.',
    'баланс': 'balanced',
    'привоз': 'import',
    'вывоз': 'export',
    'нет работ': 'no works',
    'Насыпь %s, выемка %s, нетто %s (в кубах СК).': 'Fill %s, cut %s, net %s (in cubic units of the CRS).',
    'Наибольшая насыпь %s м, наибольшая выемка %s м.': 'Largest fill %s m, largest cut %s m.',
    'Участок %s: насыпь %s, выемка %s, нетто %s.': 'Area %s: fill %s, cut %s, net %s.',
    'площадь насыпи, га': 'fill area, hectares',
    'площадь выемки, га': 'cut area, hectares',
    'площадь без изменений, га': 'unchanged area, hectares',
    'итого': 'total',
    "Считает объёмы земляных работ между двумя поверхностями: что насыпано, что снято и сходится ли баланс.\n\nФормула простая: разность отметок по ячейкам, умноженная на площадь ячейки. Знак принят такой - разность считается «стало минус было», поэтому положительная разность это насыпь, а отрицательная выемка. В ArcGIS знак обратный, при сверке это стоит помнить.\n\nПоверхность сравнения задаётся растром или, если её нет, одной отметкой числом. Отметка удобна для площадки под планировку и для подсчёта от уреза воды.\n\n**Приведение к одной сетке.** Две матрицы почти никогда не лежат на одной сетке. Хозяином сетки берётся первая, вторая приводится билинейно. Ближайший сосед здесь не годится, он возвращает ступени. За краем данных объём не считается, высоты не экстраполируются.\n\n**Почему цифры расходятся с другими программами.** Почти никогда не из-за формулы. Билинейное приведение объём сохраняет, сдвиг сетки сам по себе ничего не меняет. Расхождение даёт состав ячеек: чуть иначе обрезанная рамка, другая маска, полшага на границе участка. Поэтому в журнал печатаются начало сетки, шаг и количество ячеек обеих матриц. Сверяйте сначала их, а потом уже объёмы.\n\n**Мёртвая зона** отсекает фон. Две поверхности, полученные разными способами, всегда шумят на сантиметры, и без отсечки весь этот шум попадает то в насыпь, то в выемку и раздувает обе цифры, не меняя нетто. По умолчанию отсечки нет, задавайте её осознанно и указывайте в отчёте.\n\nПолигоны участков считаются отдельно, каждый со своими числами. Поле участка может быть числовым или текстовым. Выход **Участки с объёмами** повторяет эти полигоны с объёмами в атрибутах, чтобы подписать их прямо на карте: ведомость HTML для согласования, атрибуты для оформления.\n\nФлажок **Обрезать растр разности по участкам** гасит разность за контуром работ. За контуром она складывается из шума съёмки, а растянутая на неё цветовая шкала прячет то, ради чего растр и смотрят. На числа обрезка не влияет. Статистика считается до неё, и в ведомости остаются оба итога, по всей площади и по участкам.\n\n**Чего инструмент не делает.** Это не САПР. Откосы с заложением, бермы, послойные ведомости и посадку проектной поверхности он не строит. Геометрический объём не равен объёму грунта. Разрыхление и уплотнение применяет проектировщик.\n\nЛиния нулевых работ отдельным инструментом не нужна. Постройте изолинию нуля по растру разности обычным инструментом изолиний из растра.\n\nВыход: растр разности (метры, положительное это насыпь) и отчёт HTML с числами по участкам и итогом.\n\n": 'Computes earthwork volumes between two surfaces: what was filled, what was removed and whether the balance closes.\n\nThe formula is plain: the difference of elevations per cell times the cell area. The sign convention is “after minus before”, so a positive difference is fill and a negative one is cut. ArcGIS uses the opposite sign, which is worth remembering when cross-checking.\n\nThe reference surface is given either as a raster or, when there is none, as a single elevation. A single elevation is handy for a pad to be graded and for counting from a water line.\n\n**Bringing both to one grid.** Two matrices almost never sit on the same grid. The first one owns the grid, the second is resampled bilinearly. Nearest neighbour will not do here, it brings back steps. Beyond the data no volume is computed, elevations are not extrapolated.\n\n**Why figures differ from other programs.** Almost never because of the formula. Bilinear resampling preserves the volume, and a grid shift on its own changes nothing. The difference comes from which cells took part: a slightly different clip, another mask, half a step at the boundary of a work area. That is why the log prints the origin, the step and the cell count of both matrices. Reconcile those first and the volumes after.\n\n**The dead band** cuts the background off. Two surfaces produced by different means always differ by centimetres, and without the band all that noise lands in fill or in cut and inflates both figures without changing the net. By default there is no band, set it deliberately and state it in the report.\n\nWork area polygons are counted separately, each with its own figures. The area field may be numeric or text. The **Work areas with volumes** output repeats those polygons with the volumes in the attributes so they can be labelled straight on the map: the HTML statement is for approval, the attributes are for presentation.\n\nThe **Clip the difference raster to the work areas** checkbox blanks the difference outside the outline of the works. Outside it the difference is made of survey noise, and a colour ramp stretched over it hides the very thing the raster is looked at for. Clipping does not affect the figures: the statistics are computed before it, and both totals stay in the statement, over the whole area and per work area.\n\n**What the tool does not do.** This is not a CAD system. It does not build side slopes, benches, layered statements or the fitting of a design surface. And a geometric volume is not a volume of soil: bulking and compaction are applied by the designer.\n\nA separate tool for the line of zero works is not needed: build the zero contour over the difference raster with the ordinary contours-from-raster tool.\n\nOutput: a difference raster (metres, positive is fill) and an HTML report with figures by area and a total.\n\n',
    '2.12 Насыпи и выемки (объёмы работ)': '2.12 Cut and fill (earthwork volumes)',
    'Поверхность «стало» (проектная, новая)': 'Surface “after” (design, new)',
    'Поверхность «было» (исходная)': 'Surface “before” (original)',
    'Канал поверхности «стало»': 'Band of the “after” surface',
    'Канал поверхности «было»': 'Band of the “before” surface',
    'Отметка сравнения, м (если растра «было» нет)': 'Reference elevation, m (when no “before” raster)',
    'Участки работ (полигоны)': 'Work areas (polygons)',
    'Поле названия участка': 'Area name field',
    'Мёртвая зона по высоте, м': 'Dead band in elevation, m',
    'Допуск баланса, доля оборота': 'Balance tolerance, fraction of turnover',
    'Растр разности (насыпь положительна)': 'Difference raster (fill is positive)',
    'Ведомость объёмов (HTML)': 'Earthwork volume report (HTML)',
    'Ведомость объёмов работ': 'Earthwork volume report',
    'Насыпи и выемки': 'Cut and fill',
    'Стало': 'After',
    'Было': 'Before',
    'Не задана поверхность «стало».': 'The “after” surface is not set.',
    'Не удалось открыть растр: %s': 'Could not open the raster: %s',
    '%s: сетка %dx%d, ячейка %.6g на %.6g, начало %.6f %.6f.': '%s: grid %dx%d, cell %.6g by %.6g, origin %.6f %.6f.',
    'Сетки совпадают, приведение не требуется.': 'The grids match, no resampling is needed.',
    'Сетки разные. Поверхность «было» приведена билинейно к сетке поверхности «стало». Объём считается только там, где данные есть у обеих.': 'The grids differ. The “before” surface was resampled bilinearly onto the grid of the “after” surface. Volume is computed only where both have data.',
    'Растр «было» не задан, сравнение с отметкой %.4g м.': 'No “before” raster, comparing against elevation %.4g m.',
    'Площадь ячейки %.6g, ячеек с данными %d, без данных %d.': 'Cell area %.6g, cells with data %d, without data %d.',
    'Мёртвая зона %.4g м: ячейки с меньшим модулем разности считаются неизменными.': 'Dead band %.4g m: cells with a smaller absolute difference count as unchanged.',
    'Баланс сходится в пределах допуска.': 'The balance closes within the tolerance.',
    "Насыпи больше выемки, грунт надо привозить.": 'Fill exceeds cut: soil has to be brought in.',
    "Выемки больше насыпи, грунт надо вывозить.": 'Cut exceeds fill: soil has to be hauled away.',
    "Работ не обнаружено, разности нет.": 'No earthwork found: there is no difference.',
    'В слое участков нет геометрии.': 'The work areas layer has no geometry.',
    'участок %d': 'area %d',
    'По участкам, куб. м': 'By area, cubic metres',
    'участок': 'area',
    'насыпь': 'fill',
    'выемка': 'cut',
    'нетто': 'net',
    'насыпь, куб. м': 'fill, cubic metres',
    'выемка, куб. м': 'cut, cubic metres',
    'нетто, куб. м': 'net, cubic metres',
    'наибольшая насыпь, м': 'largest fill, m',
    'наибольшая выемка, м': 'largest cut, m',
    'мёртвая зона, м': 'dead band, m',
    'начало сетки': 'grid origin',
    'ячейка': 'cell',
    'ячеек с данными': 'cells with data',
    'ячеек без данных': 'cells without data',
    'разность, м (насыпь положительна)': 'difference, m (fill is positive)',
    "Объём геометрический. Разрыхление, уплотнение и послойные грунты здесь не применяются, это работа проектировщика. Расхождение с другой программой сверяйте сначала по описанию сетки выше. Почти всегда дело в составе ячеек, а не в формуле.": 'The volume is geometric. Bulking, compaction and layered soils are not applied here, that is the designer\'s work. When figures differ from another program, check the grid description above first: almost always it is the set of cells rather than the formula.',
    '6.05 Водосбор. Линии и контуры (канавы, карьеры)': '6.05 Catchment of a line or an outline (ditches, open pits)',
    "Площадь водосбора приёмника: нагорной канавы, лотка, кювета дороги или контура карьера. Отвечает на вопрос, какую площадь приёмник перехватывает, когда самого приёмника на ЦМР нет.\n\nВходом служат линии или полигоны. Линия растеризуется в ячейки, все они берутся приёмниками, и водосбор это множество ячеек, чей путь стока приходит в любую ячейку трассы. Полигон считается приёмником целиком, и контур, и вся площадь внутри. Внутри залитой депрессии (карьера) направления стока условны, и опора на всю внутренность снимает от них зависимость. Дырки полигона входят в приёмник тоже. Трасса может быть ломаной, может пересекать водораздел и может выходить за рамку ЦМР: наружная часть просто не участвует.\n\nВрезка трассы - отдельная галочка и другой вопрос. Удержит ли канава поток, если она мельче местных форм рельефа. Врезка опускает рельеф вдоль трассы на заданную глубину и тем самым меняет гидрологию, поэтому результат зависит от глубины и по умолчанию она выключена.\n\nВыход: полигоны водосборов с атрибутами (площадь, высоты, средний уклон, длина трассы или контура, площадь приёмника) и HTML-отчёт. Единицы метрические: ЦМР в метрах в метровой системе координат.\n\nВодосборы строятся по топологии рельефа. На территориях без чётких границ стока - плоские поймы, гидравлические перетоки, подпоры - результат следует проверять гидродинамическим моделированием.": 'The catchment area of an intake: a hillside ditch, a chute, a road gutter or an open pit outline. It answers the question of how much area the intake intercepts when the intake itself is not present on the DEM.\n\nThe input is lines or polygons. A line is rasterised into cells, all of them are taken as seeds, and the catchment is the set of cells whose flow path arrives at any cell of the trace. A polygon is seeded by its whole interior together with the outline: inside a filled depression (an open pit) the flow directions are arbitrary, and seeding by the interior removes the dependence on them, the polygon holes are included in the seed as well. The trace may be a polyline, may cross a divide and may run outside the DEM frame: the outside part simply does not take part.\n\nBurning the trace is a separate checkbox and a different question: will the ditch hold the flow if it is shallower than the local landforms. Burning lowers the relief along the trace by a given depth and thereby changes the hydrology, so the result depends on the depth and it is off by default.\n\nOutput: catchment polygons with attributes (area, elevations, mean slope, trace or outline length, seed area) and an HTML report. Units are metric: a DEM in metres in a metric coordinate system.\n\nCatchments are built from the topology of the relief. On terrain without clear flow boundaries - flat floodplains, hydraulic transfers, backwater - the result should be verified by hydrodynamic modelling.',
    'Трассы и контуры (линии или полигоны)': 'Traces and outlines (lines or polygons)',
    'Все объекты как один водосбор': 'All features as one catchment',
    "Ни один объект не лёг на грид. Проверьте охват ЦМР и систему координат слоя трасс и контуров.": 'No feature fell onto the grid: check the DEM extent and the coordinate system of the trace and outline layer.',
    'Объектов принято: %d, ячеек приёмника: %d': 'Features accepted: %d, seed cells: %d',
    'Длина трассы или контура, км': 'Trace or outline length, km',
    'Площадь приёмника, км²': 'Seed area, sq. km',
    'Ячеек приёмника': 'Seed cells',
    'Метод: трасса или контур растеризованы в ячейки затравки, полигон считается приёмником целиком, водосбор собран как множество ячеек, чей путь стока приходит в приёмник. Заполнение понижений, направления D8. Морфометрия без расчётной гидрологии. Водосборы строятся по топологии рельефа, на территориях без чётких границ стока результат следует проверять гидродинамическим моделированием.': 'Method: the trace or the outline is rasterised into seed cells, a polygon is seeded by its whole interior, the catchment is assembled as the set of cells whose flow path arrives at the seed. Depression filling, D8 directions. Morphometry without computational hydrology. Catchments are built from the topology of the relief, on terrain without clear flow boundaries the result should be verified by hydrodynamic modelling.',
    "Площадь водосбора линейного приёмника: нагорной канавы, лотка, кювета дороги. Отвечает на вопрос, какую площадь линия перехватывает, когда самой канавы на ЦМР нет.\n\nВрезать трассу в рельеф для этого не нужно. Трасса растеризуется в ячейки, все они берутся семенами, и водосбор это множество ячеек, чей путь стока приходит в любую ячейку трассы. Трасса может быть ломаной, может пересекать водораздел и может выходить за рамку ЦМР: наружная часть просто не участвует.\n\nВрезка трассы - отдельная галочка и другой вопрос. Удержит ли канава поток, если она мельче местных форм рельефа. Врезка опускает рельеф вдоль трассы на заданную глубину и тем самым меняет гидрологию, поэтому результат зависит от глубины и по умолчанию она выключена.\n\nВыход: полигоны водосборов с атрибутами (площадь, высоты, средний уклон, длина трассы) и HTML-отчёт. Единицы метрические: ЦМР в метрах в метровой системе координат.": 'The catchment area of a linear intake: a hillside ditch, a chute, a road gutter. It answers the question of how much area the line intercepts when the ditch itself is not present on the DEM.\n\nBurning the trace into the relief is not needed for that. The trace is rasterised into cells, all of them are taken as seeds, and the catchment is the set of cells whose flow path arrives at any cell of the trace. The trace may be a polyline, may cross a divide and may run outside the DEM frame: the outside part simply does not take part.\n\nBurning the trace is a separate checkbox and a different question: will the ditch hold the flow if it is shallower than the local landforms. Burning lowers the relief along the trace by a given depth and thereby changes the hydrology, so the result depends on the depth and it is off by default.\n\nOutput: catchment polygons with attributes (area, elevations, mean slope, trace length) and an HTML report. Units are metric: a DEM in metres in a metric coordinate system.',
    'Трассы (линии канав, лотков, кюветов)': 'Traces (ditch, chute or gutter lines)',
    'Все трассы как один водосбор': 'All traces as one catchment',
    'Врезать трассу в рельеф (меняет гидрологию)': 'Burn the trace into the relief (changes the hydrology)',
    'Глубина врезки, м': 'Burn depth, m',
    'Водосборы трасс (полигоны)': 'Trace catchments (polygons)',
    'Отчёт по трассам (HTML)': 'Trace report (HTML)',
    'Нужен слой трасс.': 'A trace layer is needed.',
    'Ни одна трасса не легла на грид: проверьте охват ЦМР и систему координат слоя линий.': 'No trace fell onto the grid: check the DEM extent and the CRS of the line layer.',
    'Трасс принято: %d, ячеек трассы: %d': 'Traces accepted: %d, trace cells: %d',
    'Трасса врезана на %.2f м: гидрология изменена намеренно, результат зависит от глубины.': 'The trace is burned by %.2f m: the hydrology is changed deliberately, the result depends on the depth.',
    'Трасса %d:': 'Trace %d:',
    'Трасса %d': 'Trace %d',
    'Отчёт по водосборам трасс': 'Trace catchment report',
    'Площадь водосбора, км²': 'Catchment area, sq. km',
    'Средний уклон водосбора, °': 'Mean catchment slope, deg',
    'Длина трассы, км': 'Trace length, km',
    'Ячеек трассы': 'Trace cells',
    'Ячеек в водосборе': 'Cells in the catchment',
    'Метод: трасса растеризована в ячейки, водосбор собран как множество ячеек, чей путь стока приходит в трассу. Заполнение понижений, направления D8. Морфометрия без расчётной гидрологии.': 'Method: the trace is rasterised into cells, the catchment is collected as the set of cells whose flow path arrives at the trace. Depression filling, D8 directions. Morphometry without computational hydrology.',
    'Трасса врезана в рельеф на %.2f м, гидрология изменена намеренно.': 'The trace is burned into the relief by %.2f m, the hydrology is changed deliberately.',
    'Водосбор: %s км², высоты %s...%s м, средняя %s м.': 'Catchment: %s sq. km, elevations %s...%s m, mean %s m.',
    'Трасса: %s км, ячеек трассы %s, ячеек водосбора %s.': 'Trace: %s km, trace cells %s, catchment cells %s.',
    'без кода: %d': 'without a code: %d',
    'с нечитаемым цветом: %d': 'with an unreadable colour: %d',
    'повторов кода (взят первый): %d': 'duplicate codes (first kept): %d',
    'Охват не задан, демо кладётся к слоям проекта: начало %.1f %.1f.': 'No extent given, the demo is placed next to the project layers: origin %.1f %.1f.',
    'Охват не задан и проект пуст, демо кладётся в условное место %.0f %.0f. В местной системе координат задайте охват, иначе рельеф окажется далеко от ваших данных.': 'No extent given and the project is empty, the demo is placed at the conventional spot %.0f %.0f. In a local coordinate system set the extent, otherwise the relief will land far from your data.',
    'Демо-створы: %d, возле тальвегов со сдвигом в сторону (притяжка 6.04 вернёт их на водоток).': 'Demo gauges: %d, near the thalwegs and shifted aside (the 6.04 snapping will bring them back to the stream).',
    'Метод: заполнение понижений, направления D8, притяжка створа к наибольшей аккумуляции, главный водоток вверх по наибольшей аккумуляции до истока. Морфометрия без расчётной гидрологии.': 'Method: depression filling, D8 directions, gauge snapping to the highest accumulation, main stream traced upstream by highest accumulation to the source. Morphometry without computational hydrology.',
    'Площадь бассейна, км²': 'Basin area, sq. km',
    'Средняя высота, м': 'Mean elevation, m',
    'Минимальная высота, м': 'Minimum elevation, m',
    'Максимальная высота, м': 'Maximum elevation, m',
    'Средний уклон бассейна, °': 'Mean basin slope, deg',
    'Отметка створа, м': 'Gauge elevation, m',
    'Длина главного водотока, км': 'Main stream length, km',
    'Падение водотока, м': 'Stream fall, m',
    'Средний уклон водотока, промилле': 'Mean stream slope, permille',
    'Ячеек в бассейне': 'Cells in the basin',
    'Бассейн: %s км², высоты %s...%s м, средняя %s м.': 'Basin: %s sq. km, elevations %s...%s m, mean %s m.',
    'Водоток: %s км, падение %s м, уклон %s промилле, отметка створа %s м.': 'Stream: %s km, fall %s m, slope %s permille, gauge elevation %s m.',
    "Кладёт скважины на чертежи разрезов из пары слоёв модели бурения: устья collar (hole_id, z, eoh, точки) и таблица интервалов interval (hole_id, from, to, code, глубины по стволу от устья). Такую пару выдают «Пример для разреза» и выгрузка из Геоконструктора. Поля обеих таблиц находятся сами по ожидаемым именам, выбор полей спрятан в дополнительные параметры.\n\nЛинии, вертикальный масштаб и раскладка берутся из определения разреза, которое выдаёт «Разрез по линии». Один прогон кладёт колонки сразу на все чертежи, каждая скважина попадает на все разрезы, к которым она ближе коридора. Глубины переводятся в отметки вычитанием из z.\n\nЧитатель терпимый: пустые глубины пропускаются, перепутанные from и to меняются местами, перехлёсты и интервалы за забоем рисуются как есть, всё пропущенное считается и выводится сводкой в журнал. Прочие колонки таблицы интервалов едут в атрибуты как есть.\n\nПодпись устья берётся из поля number (или name, label), а без него из hole_id. Поле можно указать в дополнительных параметрах.\n\nПо умолчанию колонки обрезаются рамкой чертежа zmin и zmax из определения: интервал на кромке подрезается, интервал целиком за рамкой пропускается, ствол и подпись зажимаются рамкой. Допуск в дополнительных параметрах расширяет рамку, галочка выключает обрезку совсем. В атрибутах ztop и zbot остаются настоящие отметки интервала, обрезается только геометрия.\n\nЧертёж разреза - необязательный вход с полигонами полос из 4.01: колонки режутся по верхней и нижней огибающей полос в своей позиции, скважины не выходят за чертёж. Колонка за краем полос этим входом не режется, там работает рамка.\n\nЦвет интервала берётся из справочника пластов (слоя проекта) по коду пласта. Тот же справочник подаётся в 4.01, поэтому колонки скважин и полосы пластов совпадают по цвету, а порядок категорий в легенде идёт по залеганию. Коды вне справочника сохраняют свой детерминированный цвет. Без справочника всё работает как раньше.\n\nПодписи содержаний вешаются на слой **Якоря подписей интервалов**: точка посередине каждого интервала со всеми его атрибутами. На тонких полосах интервалов движок подписей размещает текст плохо и на густой сети всё слипается, на точках размещение штатное. Составная подпись собирается обычным выражением по полям интервала.": 'Places boreholes onto section drawings from a drilling-model pair: collars (hole_id, z, end of hole) and the interval table (hole_id, from, to, code). Every borehole lands on every drawing of the definition, depths become elevations, the interval columns go into the attributes as is.\n\nThe collar label comes from the number field (or name, label), and without it from hole_id. The field can be set in the advanced parameters.\n\nBy default the columns are clipped by the drawing frame zmin and zmax from the definition: an interval on the edge is trimmed, an interval entirely beyond the frame is skipped, the trace and the label are clamped by the frame. The tolerance in the advanced parameters widens the frame, the checkbox turns clipping off. The ztop and zbot attributes keep the true interval elevations, only the geometry is clipped.\n\nThe section drawing is an optional input with the band polygons from 4.01: the columns are cut by the upper and lower envelope of the bands at their own position, so boreholes do not stick out of the drawing. A column beyond the bands is not cut by this input, the frame works there.\n\nThe interval colour comes from the bed reference (a project layer) by the bed code. The same reference goes into 4.01, so the borehole columns and the bed bands match in colour, and the order of the legend categories follows the bedding. Codes outside the reference keep their own deterministic colour. Without a reference everything works as before.\n\nLabels of grades are attached to the **Label anchors of intervals** layer: a point in the middle of every interval with all of its attributes. On thin interval bands the labelling engine places text poorly and on a dense network everything sticks together, on points the placement is regular. A composite label is assembled by an ordinary expression over the interval fields.',
    'Ни одна скважина не попала в коридор ни одного разреза.': 'No borehole fell within the corridor of any section.',
    'Размер ячейки (0 = авто, min(охват)/50)': 'Cell size (0 = auto, min(extent)/50)',
    'Грид и изолинии': 'Grid and isolines',
    'Дополнительные инструменты': 'Additional tools',
    'Тип кригинга': 'Kriging type',
    'Радиус поиска (0 = вся выборка)': 'Search radius (0 = whole sample)',
    'Мин. количество точек': 'Min. number of points',
    'Макс. количество точек': 'Max. number of points',
    'Охват растра (по умолчанию - по слою)': 'Raster extent (default - by layer)',
    'Обрезать по контуру скважин (выпуклая оболочка)': 'Clip to well hull (convex hull)',
    'Буфер оболочки, ед. карты': 'Hull buffer, map units',
    'Маска обрезки (полигон из проекта) - приоритетнее оболочки': 'Clip mask (polygon from project) - takes priority over the hull',
    'Структура %d': 'Structure %d',
    'порог/вклад C': 'sill/contribution C',
    'порог/вклад C (0 = выкл.)': 'sill/contribution C (0 = off)',
    'Шаг изолиний (0 = задать уровни ниже)': 'Isoline step (0 = set levels below)',
    'Начальный уровень (offset)': 'Base level (offset)',
    'Явные уровни (через пробел) - приоритетнее шага': 'Explicit levels (space-separated) - take priority over step',
    'Главная изолиния каждая N-я (0 = выкл.)': 'Index isoline every N-th (0 = off)',
    'Мин. длина линии, ед. карты (0 = без фильтра)': 'Min. line length, map units (0 = no filter)',
    'Бикубическое сглаживание изолиний (сгущение грида)': 'Bicubic isoline smoothing (grid densification)',
    'Скругление линий (Chaikin), итераций (0 = выкл.)': 'Line rounding (Chaikin), iterations (0 = off)',
    'Имя поля значения': 'Value field name',
    'Стандартная ошибка кригинга': 'Kriging standard error',
    "Мера неопределённости оценки: мала у скважин, растёт вдали от данных. Необязательный растр, корень из дисперсии ошибки.": 'Optional kriging standard-error raster (sqrt of error variance): a measure of estimate uncertainty. Small near wells, grows away from data.',
    'Скользящий контроль (leave-one-out): каждая скважина по очереди исключается, её значение предсказывается кригингом по остальным, и сравнивается с фактическим. Помогает подобрать вариограмму (наггет, радиус, модель) по ошибке, а не на глаз.\n\nВ Журнал выводятся метрики: ME (смещение, к 0), RMSE (меньше - лучше), MSDR (к 1 - вариограмма адекватна по масштабу), R. Перебирайте параметры и сравнивайте RMSE и MSDR.\n\nСлой остатков (опц.) - точки со следующими полями:\n  • <номер скважины> - если задано «Поле номера скважины»,\n  • <имя проверяемого поля> - фактическое значение (факт),\n  • z_est - оценка кригинга по остальным точкам (LOO),\n  • error - оценка минус факт (минус: занижено, плюс: завышено),\n  • abs_error - модуль ошибки,\n  • std_resid - стандартизованный остаток: error / стандартную ошибку кригинга, со знаком (это не дисперсия).\nПо нему видно, где модель промахивается.\n\nHTML-отчёт (по умолчанию) открывается в просмотрщике результатов: интерактивный график «оценка vs факт», гистограмма ошибок и таблица метрик.': 'Leave-one-out cross-validation: each well is removed in turn, its value is predicted by kriging from the rest, and compared with the actual value. Helps tune the variogram (nugget, range, model) by error rather than by eye.\n\nThe Log reports metrics: ME (bias, → 0), RMSE (lower is better), MSDR (→ 1 means the variogram is adequate in scale), R. Try different parameters and compare RMSE and MSDR.\n\nResiduals layer (opt.) - points with the following fields:\n  • <well number> - if "Well number field" is set;\n  • <validated field name> - the actual value;\n  • z_est - kriging estimate from the other points (LOO);\n  • error - estimate minus actual (minus: under, plus: over);\n  • abs_error - absolute error;\n  • std_resid - standardized residual: error / kriging standard error, signed (not a variance).\nIt shows where the model misses.\n\nThe HTML report (default) opens in the result viewer: an interactive "estimate vs actual" plot, an error histogram and a metrics table.',
    'Создаёт точечный слой «скважин» со случайными координатами в пределах области и значением абстрактного компонента (X, %), имеющим пространственную структуру. Предназначен для обучения и проверки инструментов без реальных данных.\n\nОбласть задаётся экстентом (можно по слою, по холсту карты, вручную координатами или рисованием). «Гладкость» задаёт радиус корреляции как долю охвата (больше - крупнее «пятна»). «Доля наггета» задаёт долю дисперсии, приходящуюся на короткомасштабный шум (чем больше, тем меньше предсказуемость). В Журнал выводится стартовая вариограмма - её уточняют кросс-валидацией.\n\nПоля результата: номер скважины, абсолютная отметка кровли (roof), мощность (thick) и содержание X. Диапазоны кровли и мощности по умолчанию близки к реальным калийным данным, их можно изменить в разделе «Дополнительно».\n\nНеобязательные галки добавляют поля для смежных инструментов: напор (head) для градиента потока и категориальный минтип для индикаторного кригинга. Галка K и T добавляет напор и лог-нормальные поля K (коэф. фильтрации) и T = K·мощность для «Удельного расхода (Дарси)». Включённый вывод «Поверхность дрейфа» даёт растр сторонней поверхности и поле dz, линейно с ней связанное, для кригинга с внешним дрейфом.': 'Creates a point "wells" layer with random coordinates within an area and a value of an abstract component (X, %), with a spatial structure. Intended for learning and testing the tools without real data.\n\nThe area is set by an extent (by layer, by map canvas, manually by coordinates or by drawing). "Smoothness" sets the correlation range as a fraction of the extent (larger - bigger "patches"). "Nugget fraction" sets the share of variance due to short-range noise (larger - less predictable). The Log prints the starting variogram - refine it with cross-validation.\n\nResult fields: well number, absolute roof elevation (roof), thickness (thick) and grade X. The default roof and thickness ranges are close to real potash data; you can change them under "Advanced".\n\nOptional checkboxes add fields for the neighbouring tools: head for the flow gradient and a categorical mineral type for indicator kriging. The K and T checkbox adds head and log-normal K (conductivity) and T = K·thickness fields for the \'Specific discharge (Darcy law)\' tool. Enabling the "Drift surface" output gives a raster of a secondary surface and a dz field linearly related to it, for external drift kriging.',
    'Доля наггета (от дисперсии)': 'Nugget fraction (of variance)',
    'Зерно ГСЧ (0 = случайно)': 'RNG seed (0 = random)',
    'Управление профилями обработки. Профиль - это именованный набор «вариограмма (Структура 1: наггет, тип, порог, радиус, азимут, оси) + отсев ураганных проб». Профили сохраняют «Вариограмма» и «Кросс-валидация», а подставляет «2D Kriging».\n\nДействие: Показать список (в Журнал), Сохранить вручную (по полям в «Дополнительно»), Удалить выбранный, Очистить все.\n\nСписки профилей в выпадающих полях обновляются при открытии окна: сохранили профиль - переоткройте инструмент, чтобы он появился.': 'Manage processing profiles. A profile is a named set of "variogram (Structure 1: nugget, type, sill, range, azimuth, axes) + outlier removal". Profiles are saved by "Variogram" and "Cross-validation", and applied by "2D Kriging".\n\nAction: Show list (to the Log), Save manually (from the fields under "Advanced"), Delete selected, Clear all.\n\nProfile drop-down lists refresh when the window opens: after saving a profile, reopen the tool so it appears.',
    'Среднее для простого кригинга': 'Mean for simple kriging',
    'Наггет C0': 'Nugget C0',
    'Ураганные пробы: перцентиль обрезки, % (0 = выкл.)': 'Outliers: clip percentile, % (0 = off)',
    'Нижняя граница значения (пусто = нет)': 'Lower value bound (empty = none)',
    'Верхняя граница значения (пусто = нет)': 'Upper value bound (empty = none)',
    'Срезать к границе (capping) вместо удаления': 'Cap to bound (capping) instead of removing',
    "**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт.\nПоверхность вдоль разлома рвётся, изолинии по такому гриду рвутся\nсами. Линия не обязана рассекать площадь: у затухающего разлома\nвлияние огибает его конец, и поверхность там смыкается.\n\nПриближение названо прямо: по видимости отбираются только соседи, а\nковариации между самими замерами остаются евклидовыми. Занулять их\nнельзя, система потеряет положительную определённость, и кригинг\nразвалится. Так устроены разломы во всех известных пакетах.\n\nОрдинарный/простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет + структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\nРадиус поиска 0 = по всей выборке; размер ячейки 0 = min(охват)/50; радиус корреляции 0 = max(охват)/3. Опция обрезки убирает экстраполяцию вне контура скважин.": '**Faults** are supplied as lines and work as barriers of influence: a measurement whose segment crosses the line does not enter the sample of the cell. The surface breaks along the fault, and isolines over such a grid break by themselves. The line need not cut across the area: for a dying fault the influence goes round its end, and the surface closes up there.\n\nThe approximation is named plainly: only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed, the system would lose positive definiteness and the kriging would fall apart. This is how faults are arranged in every known package.\n\nOrdinary/simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget + structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\nSearch radius 0 = whole sample; cell size 0 = min(extent)/50; correlation range 0 = max(extent)/3. The clip option removes extrapolation outside the well hull.',
    'Точечный слой': 'Point layer',
    'Поле значения (Z)': 'Value field (Z)',
    'Сгладить грид (Гаусс)': 'Smooth grid (Gaussian)',
    'Радиус сглаживания, ячеек': 'Smoothing radius, cells',
    'Снять полиномиальный тренд': 'Remove polynomial trend',
    'Степень тренда': 'Trend degree',
    '1 (плоскость)': '1 (plane)',
    '2 (квадратичная)': '2 (quadratic)',
    "Включайте для отметок пласта и мощностей с общим падением, а для химии без тренда толку почти нет. Тренд снимается МНК до кригинга, кригуются остатки, и тренд возвращается к оценке. Степени 1 обычно хватает. Степень 2 может вобрать в тренд часть настоящей структуры, и тогда смотрите вариограмму остатков.": 'The regional trend is removed by least squares before kriging, the residuals are kriged, and the trend is added back to the estimate. Useful for seam marks and thicknesses with a general dip. For chemistry without a trend the effect is negligible. Degree 1 is usually enough, degree 2 can absorb part of the real structure into the trend, so watch the residual variogram.',
    'Снятие тренда отключено: точек %d, для степени %d нужно больше %d.': 'Detrending off: %d points, degree %d needs more than %d.',
    'Снят тренд степени %d: убрано %.1f%% дисперсии (s данных %.4g, s остатка %.4g). Вариограмму задавайте по остаткам, стандартная ошибка - это ошибка кригинга остатков.': 'Trend of degree %d removed: %.1f%% of variance taken out (data s %.4g, residual s %.4g). Fit the variogram on the residuals, the standard error here is the kriging error of the residuals.',
    'Снят тренд степени %d: убрано %.1f%% дисперсии. Тренд переподбирается на каждом шаге LOO по остальным точкам, вариограмму задавайте по остаткам.': 'Trend of degree %d removed: %.1f%% of variance taken out. The trend is refit at each LOO step on the remaining points, fit the variogram on the residuals.',
    'Блочный кригинг': 'Block kriging',
    'Дискретизация блока, N×N на ячейку': 'Block discretization, N×N per cell',
    "Оценивает среднее по ячейке грида, а не значение в её центре. Ячейка разбивается на N×N точек, ковариации усредняются по блоку. Поверхность выходит глаже, стандартная ошибка ниже точечной, и это то, что нужно для запасов и содержаний по блоку. Пробы при этом не воспроизводятся точно, потому что среднее блока не равно значению в точке. Выключено - обычный точечный кригинг.": 'Estimates the AVERAGE over the grid cell rather than the value at its centre: each cell is split into N×N discretization points and the covariances are averaged over the block. The surface is smoother and the standard error is lower than for point kriging - suitable for estimating reserves and grades over a block. Samples are then not reproduced exactly (the block average ≠ the value at a point). Off - ordinary point kriging.',
    "Четыре на четыре хватает почти всегда, больше - точнее и медленнее. Это точек на сторону ячейки, всего N×N. Действует только при включённом блочном кригинге.": 'How many points per cell side are used to average over the block (N×N in total). 4×4 is almost always enough; more is more accurate but slower. Active only when block kriging is on.',
    'Блочный кригинг: дискретизация %d×%d на ячейку. Оценка - среднее по блоку, стандартная ошибка блочная (ниже точечной). Значения в узлах-пробах точно не воспроизводятся.': 'Block kriging: %d×%d discretization per cell. The estimate is the block average, the standard error is the block error (lower than point). Values at sample nodes are not reproduced exactly.',
    '3.03 Гидравлический градиент и направление потока': '3.03 Hydraulic gradient and flow direction',
    'Добавить поле напора (для градиента потока)': 'Add a head field (for flow gradient)',
    'Поле напора (head): региональный уклон + локальная вариация. Кригуйте head, затем подайте растр в «Гидравлический градиент и направление потока».': 'Head field (head): a regional slope plus local variation. Krige head, then feed the raster to "Hydraulic gradient and flow direction".',
    'Растр напора': 'Head raster',
    'Гидравлический градиент (модуль)': 'Hydraulic gradient (magnitude)',
    'Направление потока (азимут)': 'Flow direction (azimuth)',
    'Векторы потока (точки)': 'Flow vectors (points)',
    'Сглаживание напора перед расчётом, ячеек (0 = без)': 'Smooth head before computing, cells (0 = none)',
    'Векторы потока: шаг прореживания, ячеек': 'Flow vectors: thinning step, cells',
    'Не задан растр напора.': 'No head raster set.',
    'Не удалось открыть растр напора.': 'Could not open the head raster.',
    'В растре напора нет данных.': 'The head raster has no data.',
    'Растр напора %d x %d, ячейка %.4g x %.4g.': 'Head raster %d x %d, cell %.4g x %.4g.',
    'Сглаживание напора (σ=%g яч.)…': 'Smoothing the head (σ=%g cells)…',
    'Гидравлический градиент · %s': 'Hydraulic gradient · %s',
    'Направление потока · %s': 'Flow direction · %s',
    'Векторы потока · %s': 'Flow vectors · %s',
    'Векторов потока: %d (шаг %d яч.). Слой оформлен стрелками автоматически: поворот по полю «az», размер по «grad». Символику можно поменять в свойствах слоя.': 'Flow vectors: %d (step %d cells). The layer is styled as arrows automatically: rotation by the "az" field, size by "grad". You can change the symbology in the layer properties.',
    "По растру напора (пьезометрической поверхности) строит гидравлический градиент и направление потока. Вход - растр напора, например результат «2D Kriging» по уровням в скважинах.\n\nВыходы: растр модуля градиента |∇h| (безразмерный, м/м), растр азимута направления потока (компасный, 0 = север, вниз по градиенту) и точечный слой векторов потока для оформления стрелками (поля az - азимут, grad - градиент).\n\nЭто геометрия поля напора, без проницаемости. Скорость фильтрации по Дарси (v = -K·∇h) требует коэффициента фильтрации K и здесь не считается. Изолинии напора стройте инструментом «Изолинии из растра».\n\nГрадиент усиливает шум грида - при пятнистом результате включите сглаживание (радиус в ячейках) или сгладьте напор в «2D Kriging».": 'From a head raster (the piezometric surface) builds the hydraulic gradient and the flow direction. The input is a head raster, for example the result of "2D Kriging" on borehole water levels.\n\nOutputs: a gradient-magnitude raster |∇h| (dimensionless, m/m), a flow-direction azimuth raster (compass, 0 = north, down-gradient) and a point layer of flow vectors to style with arrows (fields az - azimuth, grad - gradient).\n\nThis is the geometry of the head field, without permeability: the Darcy flow velocity (v = -K·∇h) needs the hydraulic conductivity K and is not computed here. Build head isolines with the "Isolines from raster" tool.\n\nThe gradient amplifies grid noise - if the result is patchy, turn on smoothing (radius in cells) or smooth the head in "2D Kriging".',
    'Растр кригинга': 'Kriging raster',
    "Строит изолинии из растра: равномерный шаг или явные уровни (через пробел), главные (утолщённые) изолинии флагом is_index, фильтр коротких линий.\n\nСкругление линий (Chaikin) слегка сглаживает контуры и убирает «октагоны» от грубого грида. Сглаживание самого поля выполняется в инструменте 2D Kriging.\n\nБикубическое сглаживание (сгущение грида ×2…×4) даёт гладкие изолинии без «октагонов» от грубой сетки - это основной способ сглаживания, сильнее скругления линий (Chaikin). Работает и для линий, и для контурных полигонов. Границы поясов совпадают с изолиниями.\n\nПо умолчанию строит и контурные полигоны (пояса между изолиниями) во временный слой - их границы СОВПАДАЮТ с изолиниями, покрытие сплошное. Чтобы их не строить - очистите поле «Контурные полигоны».\n\nПоля: линии - значение уровня (по умолчанию ELEV) и is_index (1 у главных), полигоны - ELEV_MIN/ELEV_MAX (диапазон пояса).": 'Builds isolines from a raster: a uniform step or explicit levels (space-separated), index (thicker) isolines via the is_index flag, a short-line filter.\n\nLine rounding (Chaikin) lightly smooths the contours and removes "octagons" from a coarse grid. Smoothing of the field itself is done in the 2D Kriging tool.\n\nBicubic smoothing (grid densification ×2…×4) gives smooth isolines without "octagons" from a coarse grid - it is the main smoothing method, stronger than line rounding (Chaikin). It works for both lines and contour polygons: band boundaries coincide with the isolines.\n\nBy default it also builds contour polygons (bands between isolines) into a temporary layer - their boundaries COINCIDE with the isolines, coverage is continuous. To skip them - clear the "Contour polygons" field.\n\nFields: lines - the level value (default ELEV) and is_index (1 on index lines); polygons - ELEV_MIN/ELEV_MAX (band range).',
    'Растр': 'Raster',
    'Записать значение в Z геометрии (для DXF, АвтоКАД, Кредо)': 'Write the value into the geometry Z (for DXF, AutoCAD, Credo)',
    'Изолинии (линии)': 'Isolines (lines)',
    'Контурные полигоны': 'Contour polygons',
    'Не задан растр.': 'No raster specified.',
    'Точки со значениями': 'Points with values',
    'Поле значения Z': 'Z value field',
    'Поле номера скважины': 'Well number field',
    'Сохранить профиль под именем (пусто = не сохранять)': 'Save profile as (empty = do not save)',
    'Слой остатков (точки)': 'Residuals layer (points)',
    'Отчёт о кросс-валидации (HTML)': 'Cross-validation report (HTML)',
    'HTML files (*.html)': 'HTML files (*.html)',
    'Область (экстент)': 'Area (extent)',
    'Количество скважин': 'Number of wells',
    'Минимум значения X': 'Minimum of value X',
    'Максимум значения X': 'Maximum of value X',
    'Гладкость (доля охвата)': 'Smoothness (fraction of extent)',
    'Скважины (демо)': 'Wells (demo)',
    'Модель: наггет C0': 'Model: nugget C0',
    'Поле группировки (напр. вид разведки)': 'Grouping field (optional, e.g. survey type)',
    'Количество шагов': 'Number of lags',
    'Максимальное расстояние, в единицах слоя (0 = пол-диагонали)': 'Maximum distance, in layer units (0 = half-diagonal)',
    'Подобрать модель (рекомендация)': 'Fit model (recommendation)',
    'Таблица вариограммы (расстояние, γ, количество пар)': 'Variogram table (lag, γ, number of pairs)',
    'Отчёт (HTML)': 'Report (HTML)',
    'Действие': 'Action',
    'Имя профиля (для «Сохранить вручную»)': 'Profile name (for "Save manually")',
    'Бинов на полуось (детализация карты)': 'Bins per half-axis (map detail)',
    'Макс. расстояние, в единицах слоя (0 = пол-диагонали)': 'Max. lag, in layer units (0 = half-diagonal)',
    'Растр поверхности (опц., в координатах расстояния)': 'Surface raster (opt., in lag coordinates)',
    'Не задан точечный слой.': 'No point layer specified.',
    'Канал': 'Band',
    'Минимум точек в группе, % от выборки (пол 30 точек)': 'Minimum points per group, % of sample (floor 30 points)',
    'Модель для подбора': 'Model to fit',
    'Устойчивая оценка (Кресси-Хокинса)': 'Robust estimator (Cressie-Hawkins)',
    'Показать облако пар': 'Show pair cloud',
    'Наложить заданную модель вариограммы': 'Overlay a given variogram model',
    'Модель: тип': 'Model: type',
    'Модель: порог/вклад C': 'Model: sill/contribution C',
    'Модель: радиус корреляции a': 'Model: correlation range a',
    'Модель: азимут, °': 'Model: azimuth, °',
    'Модель: анизотропия (малая/главная)': 'Model: anisotropy (minor/major)',
    'Отсев: перцентиль обрезки, % (0 = выкл.)': 'Outliers: clip percentile, % (0 = off)',
    'Отсев: нижняя граница (пусто = нет)': 'Outliers: lower bound (empty = none)',
    'Отсев: верхняя граница (пусто = нет)': 'Outliers: upper bound (empty = none)',
    'Отсев: срезать к границе вместо удаления': 'Outliers: cap to bound instead of removing',
    'Мин. количество пар в ячейке': 'Min. number of pairs per cell',
    'модель': 'model',
    "радиус корреляции a (0 = авто)": 'correlation range a (0=auto)',
    'азимут, °': 'azimuth, °',
    'анизотропия (малая/главная)': 'anisotropy (minor/major)',
    '0 = авто: min(охват)/50': '0 = auto: min(extent)/50',
    'грид: -': 'grid: -',
    ' (авто)': ' (auto)',
    'Профиль «%s»: %s.': 'Profile "%s": %s.',
    ' Расчёт пойдёт по профилю - поля ниже игнорируются.': ' Computation will use the profile - the fields below are ignored.',
    'грид: %d × %d%s': 'grid: %d × %d%s',
    'Профиль не выбран - расчёт по полям диалога.': 'No profile selected - computing from dialog fields.',
    'Профиль не выбран.': 'No profile selected.',
    'Профиль «%s» не найден.': 'Profile "%s" not found.',
    'Сферическая': 'Spherical',
    'Экспоненциальная': 'Exponential',
    'Гауссова': 'Gaussian',
    'Степенная': 'Power',
    'Ординарный (OK)': 'Ordinary (OK)',
    'Простой (SK)': 'Simple (SK)',
    'Авто (лучшая по R²)': 'Auto (best by R²)',
    'Показать список': 'Show list',
    'Сохранить вручную (по полям ниже)': 'Save manually (from fields below)',
    'Удалить выбранный': 'Delete selected',
    'Очистить все': 'Clear all',
    '(не выбран)': '(none)',
    'Загрузить профиль обработки': 'Load processing profile',
    'Профиль (для удаления / просмотра)': 'Profile (for deletion / preview)',
    '\n\n- - -\nРазработано при поддержке ООО «Информ++» (www.informpp.ru).\nСтраница плагина: www.informpp.ru/главная-страница/qgis-isoliner': '\n\n- - -\nDeveloped with the support of Inform++ LLC (www.informpp.ru).\nPlugin page: www.informpp.ru/%D0%B3%D0%BB%D0%B0%D0%B2%D0%BD%D0%B0%D1%8F-%D1%81%D1%82%D1%80%D0%B0%D0%BD%D0%B8%D1%86%D0%B0/qgis-isoliner',
    '≥ %.4g (упёрся в макс. расстояние)': '≥ %.4g (capped at max lag)',
    '<p><i>Интерактивный график недоступен (нет plotly). Числовые оценки - в сводке выше.</i></p>': '<p><i>Interactive chart unavailable (no plotly). Numeric estimates are in the summary above.</i></p>',
    "<div style='background:#f3f7f4;border:1px solid #cde0d6;padding:8px 14px;border-radius:6px;max-width:900px;margin:12px 0'><b>Что дальше</b><ul style='margin:6px 0'>%s</ul></div>": "<div style='background:#f3f7f4;border:1px solid #cde0d6;padding:8px 14px;border-radius:6px;max-width:900px;margin:12px 0'><b>What's next</b><ul style='margin:6px 0'>%s</ul></div>",
    "<div style='background:#f5f5f7;border:1px solid #ddd;padding:8px 14px;border-radius:6px;display:inline-block'><b>Сводка</b><div style='margin-top:6px'><table cellpadding='4'>%s</table></div></div>": "<div style='background:#f5f5f7;border:1px solid #ddd;padding:8px 14px;border-radius:6px;display:inline-block'><b>Summary</b><div style='margin-top:6px'><table cellpadding='4'>%s</table></div></div>",
    'Точек': 'Points',
    'Поле Z': 'Z field',
    'Макс. расстояние': 'Max. lag',
    'не выражена': 'not expressed',
    'Ячейка карты': 'Lag cell',
    'главная ось': 'major axis',
    'Анизотропия': 'Anisotropy',
    'Вариокарта · %s': 'Variomap · %s',
    'Бинов на полуось': 'Bins per half-axis',
    'Дисперсия (силл)': 'Variance (sill)',
    'расстояние по северу h_y': 'north lag h_y',
    'Радиус главной оси': 'Major-axis range',
    '3.01 Категориальный индикаторный кригинг': '3.01 Categorical indicator kriging',
    'Вероятности минтипа': 'Mineral-type probabilities',
    'Вероятности по классам (многополосный)': 'Class probabilities (multiband)',
    'Добавить категориальное поле минтипа (демо замещения)': 'Add a categorical mineral-type field (replacement demo)',
    'Зоны минтипа': 'Mineral-type zones',
    'Карта зон (самый вероятный класс)': 'Zone map (most likely class)',
    'Категориальное поле (класс)': 'Categorical field (class)',
    'Класс «%s»: всего %d точек, индикаторная вариограмма будет шумной, вероятность по нему ненадёжна.': 'Class "%s": only %d points, the indicator variogram will be noisy and its probability unreliable.',
    'Классов: %d, точек: %d.': 'Classes: %d, points: %d.',
    'Коды зон: ': 'Zone codes: ',
    'Поле mintype (демо): ': 'Field mintype (demo): ',
    'Полосы растра вероятностей подписаны именами классов.': 'The probability raster bands are labelled with the class names.',
    'Сетка %d x %d, ячейка %.4g.': 'Grid %d x %d, cell %.4g.',
    'Слишком мало точек с заданным классом.': 'Too few points with a class value.',
    'Уверенность (макс. вероятность)': 'Confidence (max probability)',
    "Индикаторный кригинг по категориальному полю (минтип, литотип, класс). На каждый класс строится индикатор 0/1, кригуется отдельно (ядро GSLIB KB2D), оценка обрезается в 0-1, затем вероятности по классам нормируются к сумме 1. По коду класса кригинг не ведётся, у категорий нет порядка.\n\nВыход: многополосный растр вероятностей (полоса на класс, в описании полосы - имя класса), растр зон (код самого вероятного класса, соответствие кодов в Журнале) и растр уверенности (максимум вероятности). Пустые и NULL исключаются. Вариограмма каждого индикатора подбирается автоматически (сферическая).\n\n**Доля самородка** правит подобранную модель, когда карта расходится с фактами. При ненулевом самородке кригинг не проходит через данные. В узле со скважиной оценка тянется к соседям, и одиночная скважина среди чужого класса получает вероятность ниже своей. Ноль в этом поле делает оценку точной в точках замеров. Общая дисперсия при этом сохраняется, меняется только гладкость поверхности. Подобранные доли печатаются в журнал, так что сначала стоит просто посмотреть на них.\n\nТочность в точке зависит и от ячейки. Оценка считается в центре ячейки, и если в одну ячейку попало несколько скважин разных классов, ни один самородок этого не разведёт. Ячейку задавайте мельче расстояния между соседними скважинами.": 'Indicator kriging on a categorical field (mineral type, lithotype, class). For each class a 0/1 indicator is built and kriged separately (GSLIB KB2D core), the estimate is clipped to 0-1, then the class probabilities are normalised to sum to 1. The class code is not kriged: categories have no order.\n\nOutputs: a multiband probability raster (one band per class, the class name in the band description), a zone raster (code of the most likely class, the mapping is printed to the log) and a confidence raster (maximum probability). Empty and NULL values are excluded. Each indicator variogram is fitted automatically (spherical).\n\n**The nugget share** corrects the fitted model when the map contradicts the facts. With a non-zero nugget the kriging does not pass through the data: at a node holding a borehole the estimate is pulled towards the neighbours, and a lone borehole among another class gets a probability below its own. Zero in this field makes the estimate exact at the measured points. The total variance is preserved, only the smoothness of the surface changes. The fitted shares are printed to the log, so it is worth simply looking at them first.\n\nExactness at a point also depends on the cell: the estimate is computed at the cell centre, and if several boreholes of different classes fall into one cell, no nugget will separate them. Set the cell finer than the spacing between neighbouring boreholes.',
    'Стиль изолиний': 'Isoline style',
    'Без стиля': 'No style',
    'Структура / гипсометрия': 'Structure / hypsometry',
    'Мощности': 'Thickness',
    'Гидроизогипсы': 'Water-table contours',
    'Содержания': 'Grades',
    'Депрессия (штрихи вниз)': 'Depression (downhill hachures)',
    'Выбран депрессионный стиль, но «Сторона склона для бергштрихов» выключена - поля dn_sign нет, штрихи не определят сторону. Включите галку, чтобы штрихи смотрели вниз.': 'The depression style is selected but "Downhill side for hachures" is off, so there is no dn_sign field and the hachures cannot pick a side. Enable the checkbox so the hachures point downhill.',
    'Сторона склона для бергштрихов (поле dn_sign)': 'Downhill side for hachures (dn_sign field)',
    'Сторона склона (dn_sign) для бергштрихов…': 'Downhill side (dn_sign) for hachures…',
    'Не удалось вычислить сторону склона (dn_sign): %s': 'Could not compute the downhill side (dn_sign): %s',
    'Мало точек (%d): оценка кригинга и вариограммы неустойчива.': 'Few points (%d): the kriging and variogram estimates are unstable.',
    'Точек с совпадающими координатами: %d. Частая причина вырожденной матрицы и артефактов. Уберите дубли или усредните пробы в одной точке.': 'Points with coinciding coordinates: %d. A common cause of a singular matrix and artefacts. Remove duplicates or average the samples at one location.',
    "Все значения одинаковы. Кригинг вырождается, вариограмма нулевая. Проверьте выбранное поле.": 'All values are identical: kriging degenerates and the variogram is zero. Check the selected field.',
    'Азимут главной оси': 'Major-axis azimuth',
    'Записать анизотропию в профиль': 'Write anisotropy to a profile',
    'Анизотропия не выражена - в профиль писать нечего.': 'Anisotropy not resolved, nothing to write to the profile.',
    'Профиль «%s» не найден - анизотропия не сохранена. Сначала сохраните профиль в «Вариограмме» или «Кросс-валидации».': 'Profile "%s" not found, anisotropy not saved. First save a profile in Variogram or Cross-validation.',
    'В профиль «%s» записаны азимут=%.0f°, анизотропия=%.2f, радиус a=%.4g. При загрузке профиля они появятся в подписи.': 'Written to profile "%s": azimuth=%.0f°, anisotropy=%.2f, range a=%.4g. They will appear in the caption when the profile is loaded.',
    'расстояние по востоку h_x': 'east lag h_x',
    'эллипс анизотропии': 'anisotropy ellipse',
    'Анизотропия (малая/главная)': 'Anisotropy (minor/major)',
    'Вариограммная карта %s · %s': 'Variogram map %s · %s',
    'Вариограммная карта: %d точек…': 'Variogram map: %d points…',
    'Не удалось записать HTML-отчёт: %s': 'Could not write the HTML report: %s',
    'Точки прорежены до %d (для скорости).': 'Points subsampled to %d (for speed).',
    'Не удалось записать растр поверхности: %s': 'Could not write the surface raster: %s',
    'plotly недоступен (%s) - отчёт без графика.': 'plotly unavailable (%s) - report without a chart.',
    "Оценка индикативная - сверьте с формой карты (эллипса).": 'The estimate is indicative - check it against the heatmap (ellipse) shape.',
    'В «2D Kriging» задайте: азимут=%.0f, анизотропия=%.2f, радиус a=%.4g.': 'In "2D Kriging" set: azimuth=%.0f, anisotropy=%.2f, range a=%.4g.',
    'Главная ось непрерывности ~%.0f° (геогр.). Для складчатости это направление простирания.': 'Major continuity axis ~%.0f° (geographic). For folding this is the strike direction.',
    'Подставьте в структуру вариограммы «2D Kriging»: азимут=%.0f, анизотропия=%.2f, радиус a=%.4g.': 'Feed into the "2D Kriging" variogram structure: azimuth=%.0f, anisotropy=%.2f, range a=%.4g.',
    "Анизотропия не разрешается на этой сетке. Структура близка к изотропной либо радиус меньше ячейки.": 'Anisotropy is not resolved on this grid: the structure is near-isotropic or the range is smaller than a cell.',
    'Попробуйте уменьшить «Макс. расстояние» или увеличить «Бинов на полуось», чтобы разрешить ближнюю структуру.': 'Try reducing "Max. lag" or increasing "Bins per half-axis" to resolve the near structure.',
    'Анизотропия: азимут главной оси %.0f° (геогр.), коэффициент %.2f (малая/главная), радиус главной оси %.4g.': 'Anisotropy: major-axis azimuth %.0f° (geographic), ratio %.2f (minor/major), major-axis range %.4g.',
    'В «2D Kriging» подставьте азимут=%.0f и анизотропию≈%.2f (как ориентир), радиус a задайте больше %.4g по смыслу данных.': 'In "2D Kriging" use azimuth=%.0f and anisotropy≈%.2f (as a guide); set range a larger than %.4g per the data.',
    "Если γ не выходит на полку даже при широком окне - в данных тренд. Его убирают до интерполяции либо учитывают видом кригинга.": 'If γ does not reach a plateau even in a wide window - the data has a trend: remove it before interpolation or account for it with the kriging type.',
    'Анизотропия не выражена (структура близка к изотропной или радиус меньше ячейки). Можно уменьшить макс. расстояние или увеличить количество бинов.': 'Anisotropy not expressed (the structure is near-isotropic or the range is smaller than a cell). You can reduce the max lag or increase the number of bins.',
    'В «2D Kriging» задайте азимут=%.0f и анизотропию≈%.2f как ориентир, радиус a возьмите больше %.4g по смыслу данных. Чтобы измерить радиус - увеличьте «Макс. расстояние».': 'In "2D Kriging" set azimuth=%.0f and anisotropy≈%.2f as a guide, and take range a larger than %.4g per the data. To measure the range - increase "Max. lag".',
    'Радиус главной оси упёрся в макс. расстояние (%.4g): вдоль простирания вариограмма на полку не вышла - радиус считайте нижней оценкой, а анизотропию (%.2f) - заниженной по выраженности.': 'The major-axis range is capped at the max lag (%.4g): along the strike the variogram did not reach a plateau - treat the range as a lower bound and the anisotropy (%.2f) as understated.',
    'Радиус главной оси упёрся в макс. расстояние (%.4g): вдоль простирания вариограмма на полку не вышла. Радиус - нижняя оценка, анизотропия (%.2f) занижена по выраженности. Увеличьте «Макс. расстояние», либо это признак тренда / очень сильной непрерывности.': 'The major-axis range is capped at the max lag (%.4g): along the strike the variogram did not reach a plateau. The range is a lower bound and the anisotropy (%.2f) is understated. Increase "Max. lag", or this signals a trend / very strong continuity.',
    'Полигоны · %s': 'Polygons · %s',
    'Изолинии · %s': 'Isolines · %s',
    'Кригинг %s · %s': 'Kriging %s · %s',
    'Остатки CV %s · %s': 'CV residuals %s · %s',
    'Вариограмма %s · %s': 'Variogram %s · %s',
    'Стд. ошибка · %s · %s': 'Std. error · %s · %s',
    ' (показаны ~30000 точек)': ' (showing ~30000 points)',
    " Радиус подбора (%.4g) достигает края окна (%.4g), кривая ещё растёт.": ' The fitted range (%.4g) reaches the window edge (%.4g), confirming the curve is still rising.',
    ' Радиус подбора (%.4g) у края окна (%.4g) - считайте его нижней оценкой, при сомнении увеличьте окно и проверьте, стабилизируется ли радиус.': ' The fitted range (%.4g) is at the window edge (%.4g) - treat it as a lower bound; if in doubt, widen the window and check whether the range stabilizes.',
    ' и %d без геометрии': ' and %d without geometry',
    ', анизотропия %.3g по азимуту %.4g°': ', anisotropy %.3g at azimuth %.4g°',
    ', отсев %.4g%%': ', outlier clip %.4g%%',
    '<br>пар %{customdata}': '<br>pairs %{customdata}',
    "<div style='background:#f3f7f4;border:1px solid #cde0d6;padding:8px 14px;border-radius:6px;max-width:900px;margin:12px 0'><b>Рекомендации</b><ul style='margin:6px 0'>%s</ul></div>": "<div style='background:#f3f7f4;border:1px solid #cde0d6;padding:8px 14px;border-radius:6px;max-width:900px;margin:12px 0'><b>Recommendations</b><ul style='margin:6px 0'>%s</ul></div>",
    "<div style='background:#f5f5f7;border:1px solid #ddd;padding:8px 14px;border-radius:6px'><b>Параметры кригинга</b> <span style='color:#888;font-size:88%%'>(отличные от стандартных)</span><div style='margin-top:6px'>%s</div></div>": "<div style='background:#f5f5f7;border:1px solid #ddd;padding:8px 14px;border-radius:6px'><b>Kriging parameters</b> <span style='color:#888;font-size:88%%'>(differing from defaults)</span><div style='margin-top:6px'>%s</div></div>",
    "<div style='background:#f5f5f7;border:1px solid #ddd;padding:8px 14px;border-radius:6px;display:inline-block'><b>Сводка</b><div style='margin-top:6px'>%s</div></div>": "<div style='background:#f5f5f7;border:1px solid #ddd;padding:8px 14px;border-radius:6px;display:inline-block'><b>Summary</b><div style='margin-top:6px'>%s</div></div>",
    '<p><i>Интерактивный график недоступен (нет plotly). ': '<p><i>Interactive chart unavailable (no plotly). ',
    "<p><i>Интерактивный график недоступен (нет plotly). Значения экспериментальной вариограммы:</i></p><table border='1' cellpadding='4' style='border-collapse:collapse'>%s%s</table>": "<p><i>Interactive chart unavailable (no plotly). Experimental variogram values:</i></p><table border='1' cellpadding='4' style='border-collapse:collapse'>%s%s</table>",
    "<span style='color:#777'>все параметры - стандартные</span>": "<span style='color:#777'>all parameters are default</span>",
    "<table style='border-collapse:collapse' cellpadding='6'><tr><th align='left'>Метрика</th><th>Значение</th><th align='left'>Смысл</th></tr>%s</table>": "<table style='border-collapse:collapse' cellpadding='6'><tr><th align='left'>Metric</th><th>Value</th><th align='left'>Meaning</th></tr>%s</table>",
    "<tr><th align='left'>серия</th><th>h</th><th>γ(h)</th><th>пар</th></tr>": "<tr><th align='left'>series</th><th>h</th><th>γ(h)</th><th>pairs</th></tr>",
    '== Кросс-валидация (leave-one-out) ==': '== Cross-validation (leave-one-out) ==',
    'ME (смещение)': 'ME (bias)',
    'ME (смещение):   %+.4g   (ближе к 0 - лучше)': 'ME (bias):       %+.4g   (closer to 0 is better)',
    'ME близок к 0: систематического смещения нет.': 'ME close to 0: no systematic bias.',
    'ME заметно отличается от 0 (%+.3g): возможен систематический сдвиг - проверьте данные и тип кригинга (для простого - заданное среднее).': 'ME differs noticeably from 0 (%+.3g): possible systematic shift - check the data and the kriging type (for simple kriging, the specified mean).',
    'MSDR близок к 1 (%.3g, полоса от 0.7 до 1.3): масштаб вариограммы подобран адекватно.': 'MSDR close to 1 (%.3g, band from 0.7 to 1.3): the variogram scale is adequate.',
    'MSDR заметно больше 1 (%.3g): карта стандартной ошибки занижена. Умножьте наггет C0 и вклады C на MSDR (радиус и модель не трогайте) и пересчитайте - сами оценки не изменятся, поправится только дисперсия кригинга.': "MSDR noticeably above 1 (%.3g): the standard-error map is understated. Multiply nugget C0 and contributions C by MSDR (leave range and model) and recompute - the estimates won't change, only the kriging variance is corrected.",
    'MSDR меньше 1 (%.3g): неопределённость завышена. Разделите наггет C0 и вклады C на MSDR (радиус и модель не трогайте) и пересчитайте - оценки не изменятся.': "MSDR below 1 (%.3g): uncertainty is overstated. Divide nugget C0 and contributions C by MSDR (leave range and model) and recompute - the estimates won't change.",
    'MSDR:            %.3f   (ближе к 1 - лучше)': 'MSDR:            %.3f   (closer to 1 is better)',
    'QQ-график остатков': 'Residuals QQ-plot',
    'R (оценка/факт)': 'R (estimate/actual)',
    'R (оценка/факт): %.3f': 'R (estimate/actual): %.3f',
    'RMSE:            %.4g   (меньше - лучше)': 'RMSE:            %.4g   (lower is better)',
    '|Ошибка|': '|Error|',
    'В поле группировки меньше 2 значений - строю только общую кривую.': 'The grouping field has fewer than 2 values - building only the overall curve.',
    'В растре нет валидных значений.': 'The raster has no valid values.',
    'Верхняя граница': 'Upper bound',
    'Выберите профиль для удаления в поле «Профиль».': 'Select a profile to delete in the "Profile" field.',
    'Высокая корреляция (R=%.2f): оценки хорошо согласуются с фактом.': 'High correlation (R=%.2f): estimates agree well with the actual values.',
    'Гауссова модель с почти нулевым наггетом численно неустойчива (кригинг даёт «бычьи глаза», MSDR разваливается). Задайте небольшой наггет C0.': 'A Gaussian model with a near-zero nugget is numerically unstable (kriging gives "bull\'s eyes", MSDR falls apart). Set a small nugget C0.',
    'Гауссова модель: наггет повышен с %.4g до %.4g для устойчивости (минимум %g%% структурного силла).': 'Gaussian model: nugget raised from %.4g to %.4g for stability (minimum %g%% of the structural sill).',
    'Гистограмма ошибок': 'Error histogram',
    'Главные изолинии: каждая %d-я…': 'Index isolines: every %d-th…',
    'Групп больше 12 - группировка пропущена.': 'More than 12 groups - grouping skipped.',
    'Группы меньше %d точек пропущены: %s.': 'Groups smaller than %d points skipped: %s.',
    '(пусто)': '(empty)',
    'Записать значение в Z геометрии: изолинии и пояса (для DXF, АвтоКАД, Кредо, 3D)': 'Write the value into the Z of the geometry: contours and belts (for DXF, AutoCAD, Credo, 3D)',
    "Пояса записаны с отметками вершин. Внешнее кольцо по одному уровню, внутреннее по соседнему. В 3D пояса становятся наклонными гранями, а вся стопка - ступенчатой поверхностью.\nПояс это ПОВЕРХНОСТЬ, а не тело. Боковых граней между нижней и верхней отметкой нет. Для ступеней-призм выдавливайте пояс по полям ELEV_MIN и ELEV_MAX средствами просмотра.": 'The belts are written with elevations at their vertices: the outer ring at one level, the inner one at the neighbouring level. In 3D the belts become sloping faces and the whole stack a stepped surface.\nA belt is a SURFACE, not a solid: there are no side faces between the lower and the upper elevation. For prism steps extrude the belt by the ELEV_MIN and ELEV_MAX fields in the viewer.',
    "Строит по створу зависимость расхода от отметки - то, чем обосновывают затопление. Связь работает в обе стороны. По расходу видно, до какой отметки поднимается вода, по отметке в створе считается расход.\n\n**Профиль** берётся по вершинам створа, отметка из Z вершины. Промеренная отметка точнее любой модели рельефа, поэтому источником служит сама геометрия створа, а не срез ЦМР. Створы с промерами приходят из **6.10** и из демо **6.11**. Срез с ЦМР и слой промеров отдельными точками пока не поддерживаются.\n\n**Разбивка** на левый берег, русло и правый берег задаётся одним из двух способов. Либо створ приходит одной линией, а границы стоят в полях расстояниями по профилю. Либо тремя линиями с полем роли и общим именем, и тогда разбивка на участки живёт в геометрии, как гидрологи и рисуют профили. Считать раздельно обязательно. Шероховатость поймы и русла различается в разы, и единый счёт занижает русловую составляющую.\n\n**Поля створа.** sec имя, km километраж в км, div_l и div_r границы участков расстояниями по профилю в м, n_left, n_channel, n_right шероховатость по участкам, slope уклон в м/м, role роль линии при подаче тремя линиями. Полный перечень полей всех входов и выходов с единицами есть в руководстве.\n\nЕдиницы. **Уклон** безразмерен, метр на метр, то есть 0.0004, а не промилле. **Шероховатость** задаётся коэффициентом Маннинга, 0.030 для чистого русла и 0.070 для заросшей поймы. Формула метрическая, расход выходит в м³/с, и для футов она потребовала бы своего множителя.\n\nПоля с ожидаемыми именами (sec, km, div_l, div_r, n_left, n_channel, n_right, slope) подхватываются сами, и подхваченные печатаются в журнал. Явный выбор всегда старше найденного.\n\n**Шероховатость и уклон** берутся из полей створа, а не из параметров. Створов много, и у каждого свои значения, а калибровка сводится к правке таблицы. Параметры служат умолчанием для створов без полей, принятые значения идут в журнал. Уклон умеет считаться **по цепочке створов** от километража и отметок дна, как его и прописывают вручную.\n\nХарактеристики участка (ширина, средняя глубина, площадь, уклон, шероховатость, скорость, расход и доля от суммарного) считаются на отметке подвала и висят в атрибутах линии участка. Без заданной отметки берётся наивысший из расчётных уровней. Подвал считают на расчётном наивысшем уровне, а это самый редкий случай обеспеченности и самый большой расход. Отметка ниже дна створа даёт нули, о чём инструмент предупреждает.\n\n**Расход** считается по Маннингу отдельно на каждом участке и складывается. Смоченный периметр берётся по твёрдым границам, без вертикальных границ участков.\n\nНаблюдаемые уровни подаются своей таблицей с отметкой и подписью вида УВ 472.90 X/2021. Это замер, а не расчёт. На кривую он не опирается и наносится рядом с расчётными. В чертеже такие линии идут с kind=level_obs.\n\nРасходы обеспеченности (1%, 5%, 10%) подаются таблицей пар обеспеченность-расход. Из рядов наблюдений их считает гидрологическая статистика, а не этот инструмент. По кривой каждому расходу находится отметка, и уровни выходят линиями на чертёж, как их и наносят на гидростворе, плюс строками в отчёт.\n\nФормула описывает установившееся равномерное движение. Кривая это гидравлическая характеристика створа, а не расчёт волны попуска. Уклон входит в расход корнем, поэтому ошибка в нём сказывается прямо, и значение всегда печатается в журнал.\n\n**График кривой расходов** отдаёт кривую векторным чертежом. В нём линия, оси, шкалы с засечками и подписями и пунктирные засечки уровней обеспеченности. Тот самый график, который вставляют в отчёт, только его можно править как обычный слой.\n\nГрафик идёт отдельным слоем и в собственных осях. По вертикали отметка, по горизонтали расход Q, площадь живого сечения W или средняя скорость v. Скорость выходит из уже посчитанного делением Q на W, и на переломе видно, как включается пойма. Площадь растёт, расход почти нет, скорость падает. Совмещать его с профилем створа в одном слое нельзя, потому что метры расстояния и кубометры в секунду несопоставимы, общего масштаба у них не существует. На лист оба кладутся макетом.\n\n**Шаг шкалы отметок** ставится в метр для нормативного чертежа. **Шаг шкалы по горизонтали** ноль означает округлые числа, выбранные по размаху.\n\nУровни обеспеченности приходят расходом, а отметка для засечки берётся обратным ходом по той же кривой, поэтому засечка лежит на ней точно, а не рядом. Уровень вне диапазона кривой пропускается.\n\nВ слое графика поле kind различает части чертежа (curve, axis, tick, mark, label), и по нему настраивается оформление.\n\n**Чертёж створов одним слоем** отдаёт три типа объектов, из которых собирается лист гидроствора. Это профиль по участкам, линии уровней и вертикальная шкала отметок. Различаются они полем kind (profile, level, level_obs, scale_axis, scale_tick). Оформление вешается стилем на это поле.\n\nШкалу можно нарисовать и стилем, но правильно расставить деления трудно, поэтому она приходит готовой геометрией. Деления встают на округлых отметках, подпись лежит в поле text, сама отметка в value и в координате Z.\n\nОтметка земли лежит в координате Z вершин профиля, поэтому подписи отметок берутся стилем прямо из геометрии.\n\nХарактеристики участка на отметке подвала висят на самой линии участка, в полях level, width, depth_avg, area, perim, radius, n, v, q, q_pct, slope, part_no. Подвал по ним рисуется оформлением. Строка чертежа это правило стиля, а не выход инструмента. Поля soil и cover линия несёт пустыми, грунт и покрытие расчётом не берутся и заносятся вручную.\n\n**Отношение масштабов** растягивает чертёж по вертикали. При карте 1:1000 и отношении 10 вертикальный масштаб выходит 1:100. По горизонтали профиль остаётся в метрах, отсчёт растяжения идёт от низа створа, и профиль не уходит за лист. Растягиваются вместе профиль, линии уровней, отметки земли и шкала, иначе они разойдутся. Отношение единица даёт натуральные метры по обеим осям.\n\nГрафик кривой расходов живёт в своих осях, и отношение на него не действует. Размер задают ширина и высота графика.\n\nСтворы раскладываются в ряд по горизонтали, каждый в своём месте. Профиль, линии уровней и шкала одного створа смещаются вместе и остаются друг под другом.": "Builds, for a cross-section, the dependence of discharge on elevation - what flooding is justified by. The link works both ways. From a discharge one sees how high the water rises, from an elevation at the section the discharge is computed.\n\n**The profile** is taken along the vertices of the section, the elevation from the vertex Z. A surveyed elevation is more accurate than any terrain model, so the source is the geometry of the section itself rather than a DEM sample. Sections with survey data come from **6.10** and from the demo **6.11**. Sampling from a DEM and a separate layer of survey points are not supported yet.\n\n**The division** into the left bank, the channel and the right bank is set in one of two ways. Either the section arrives as a single line and the boundaries stand in fields as distances along the profile. Or it arrives as three lines with a role field and a common name, and then the division lives in the geometry, the way hydrologists draw profiles. Counting the parts separately is mandatory. The roughness of the floodplain and of the channel differ several times over, and a single count understates the channel part.\n\n**Fields of the section.** sec the name, km the chainage in km, div_l and div_r the part boundaries as distances along the profile in m, n_left, n_channel, n_right the roughness by part, slope the slope in m/m, role the role of the line when supplied as three lines. The full list of fields of every input and output with units is in the manual.\n\nUnits. **The slope** is dimensionless, metre per metre, that is 0.0004 rather than per mille. **The roughness** is set as the Manning coefficient, 0.030 for a clean channel and 0.070 for an overgrown floodplain. The formula is metric, the discharge comes out in m³/s, and for feet it would require its own factor.\n\nFields with the expected names (sec, km, div_l, div_r, n_left, n_channel, n_right, slope) are picked up on their own, and the picked ones are printed to the log. An explicit choice always takes precedence over what was found.\n\n**Roughness and slope** are taken from the fields of the section rather than from the parameters. There are many sections and each has its own values, so calibration comes down to editing a table. The parameters serve as a default for sections without fields, and the accepted values go to the log. The slope can also be computed **from the chain of sections** from the chainage and the bed elevations, the way it is written out manually.\n\nThe properties of a part (width, mean depth, area, slope, roughness, velocity, discharge and share of the total) are computed at the footer level and sit in the attributes of the part line. Without a given level the highest of the computed levels is taken. The footer is computed at the design highest level, which is the rarest probability and the largest discharge. A level below the bottom of the section gives zeros, and the tool warns about it.\n\n**The discharge** is computed by Manning separately on every part and summed. The wetted perimeter is taken along solid boundaries, without the vertical boundaries between parts.\n\nObserved levels are supplied in their own table with an elevation and a label such as UV 472.90 X/2021. This is a measurement rather than a computation. It does not rely on the curve and is drawn next to the computed levels. In the drawing such lines carry kind=level_obs.\n\nProbability discharges (1%, 5%, 10%) are supplied as a table of probability and discharge pairs. Computing them from observation series is a job for hydrological statistics, not for this tool. For every discharge a level is found along the curve, and the levels come out as lines on the drawing, the way they are put on a gauging section, plus rows in the report.\n\nThe formula describes steady uniform flow. The curve is a hydraulic characteristic of the section rather than a computation of a release wave. The slope enters the discharge under a square root, so an error in it tells directly, and the value is always printed to the log.\n\n**The rating curve plot** gives the curve as a vector drawing. It holds the line, the axes, the scales with ticks and labels and the dashed marks of the probability levels. It is the very plot that goes into a report, only this one can be edited like any other layer.\n\nThe plot is a separate layer in its own axes. Elevation runs vertically, and discharge Q, flow area W or mean velocity v horizontally. The velocity comes from what has already been computed as Q divided by W, and at the break one sees the floodplain joining in. The area grows, the discharge almost does not, the velocity drops. The plot cannot share a layer with the section profile, because metres of distance and cubic metres per second are not comparable and have no common scale. Both are put on a sheet through the layout.\n\n**The step of the elevation scale** is set to one metre for a normative drawing. **The step of the horizontal scale** at zero means round numbers chosen by the range.\n\nProbability levels arrive as discharges, and the elevation for a mark is obtained by the reverse pass over the same curve, so the mark lies exactly on it rather than beside it. A level outside the range of the curve is skipped.\n\nIn the plot layer the kind field tells the parts of the drawing apart (curve, axis, tick, mark, label), and the styling is set up by it.\n\n**Section drawing as one layer** gives three kinds of objects that the sheet of a gauging section is assembled from. These are the profile by parts, the level lines and the vertical elevation scale. They are told apart by the kind field (profile, level, level_obs, scale_axis, scale_tick). The styling is hung on this field.\n\nThe scale could be drawn by a style as well, but placing the divisions correctly is hard, so it comes as ready geometry. The divisions stand at round elevations, the label lies in the text field, and the elevation itself in value and in the Z coordinate.\n\nThe ground elevation lies in the Z coordinate of the profile vertices, so the elevation labels are taken by the style straight from the geometry.\n\nThe properties of a part at the footer level sit on the part line itself, in the fields level, width, depth_avg, area, perim, radius, n, v, q, q_pct, slope, part_no. The footer is drawn from them by styling. A row of the drawing is a style rule rather than an output of the tool. The soil and cover fields come empty, because soil and cover are not computed and are entered manually.\n\n**Ratio of the scales** stretches the drawing vertically. With a map at 1:1000 and a ratio of 10 the vertical scale comes out at 1:100. Horizontally the profile stays in metres, the stretching is counted from the bottom of the section, and the profile does not run off the sheet. The profile, the level lines, the ground elevations and the scale are stretched together, otherwise they would part. A ratio of one gives natural metres along both axes.\n\nThe rating curve plot lives in its own axes, and the ratio does not act on it. Its size is set by the width and the height of the plot.\n\nThe sections are laid out in a row horizontally, each in its own place. The profile, the level lines and the scale of one section move together and stay under one another.",
    'График: по горизонтали': 'Plot: horizontal axis',
    'расход Q': 'discharge Q',
    'площадь W': 'area W',
    'Ширина графика, ед. чертежа': 'Width of the plot, drawing units',
    'Высота графика, ед. чертежа': 'Height of the plot, drawing units',
    'Шаг шкалы отметок, м (0 = авто)': 'Step of the elevation scale, m (0 = automatic)',
    'Шаг шкалы расхода (0 = округлые)': 'Step of the discharge scale (0 = round numbers)',
    'График кривой расходов (чертёж)': 'Rating curve plot (drawing)',
    'График кривой расходов': 'Rating curve plot',
    'кривая': 'curve',
    'ось Q': 'Q axis',
    'Развёрнуто линий по склону: %d. Линия с отметками идёт сверху вниз, поэтому стрелку можно ставить стилем.': 'Lines turned along the slope: %d. A line with elevations runs downhill, so the arrow can be put by a style.',
    'Длина зоны зарождения, м': 'Length of the start zone, m',
    'Зона зарождения: уклон, градусы (0 = не проверять)': 'Start zone: slope, degrees (0 = do not check)',
    'Останавливаться на выполаживании: уклон, градусы (0 = нет)': 'Stop at a flattening: slope, degrees (0 = no)',
    'Отброшено трасс без зоны зарождения: %d. У них нет участка круче %.0f градусов длиной от %.0f м.': 'Traces dropped for having no start zone: %d. They have no stretch steeper than %.0f degrees and at least %.0f m long.',
    'Длина пологого участка, м (короче - пропускается)': 'Length of the flat stretch, m (a shorter one is skipped)',
    'Останавливаться на выполаживании: уклон, м/м (0 = нет)': 'Stop at a flattening: slope, m/m (0 = no)',
    'выполаживание': 'flattening',
    "Куда стечёт вода из заданного места. От каждой стартовой ячейки инструмент идёт вниз по склону по направлениям стока D8 и рисует пройденный путь линией.\n\nСтартом служит любая геометрия. Точка даёт одну ячейку, линия ячейки под собой, полигон все ячейки внутри контура. Канава в восемь ячеек даёт восемь линий, контур отвала - столько, сколько ячеек он накрывает. Ответ на вопрос «куда пойдёт загрязнённая вода с отвала» читается прямо с карты.\n\nТрасса обрывается в четырёх случаях, и каждый пишется в поле reason: **сток** - ниже некуда, **край листа** - рельеф кончился, **приёмник** - пришли в заданный водоём или водоток, **слияние** - трасса влилась в уже пройденную.\n\n**Обрывать трассу при слиянии** стоит включать на площадных источниках. Ниже по склону трассы сходятся в одно русло, и без обрыва по нему пройдёт каждая. Тысяча ячеек отвала даст тысячу копий одного русла. С обрывом выходит дерево, где каждая ячейка пройдена один раз, а связность сохраняется - трасса доводится до места слияния.\n\n**Зона зарождения: уклон** отбирает трассы по крутизне. Остаются только те, у которых есть участок круче заданного угла и не короче заданной длины. Так ищут место схода лавины. Она срывается там, где склон держит крутизну на протяжении, а не в одной ячейке. Обычные пороги 25 градусов и сотня метров. Длина найденного участка пишется в поле steep_m. Ноль отключает отбор.\n\nПороги задаются углом, а не отношением. Лавинные и геотехнические критерии пишут в градусах, и растр уклона у топографа тоже в градусах.\n\n**Останавливаться на выполаживании** обрывает трассу там, где поток теряет силу: у подножия склона, на террасе, на пойме. Уклон меряется осреднённо по последним метрам пути, и длина этого участка задаётся рядом. Короткая полка внутри крутого склона среднее не снизит и пропускается, настоящее выполаживание снизит. Режется по началу участка - это и есть место, где поток растекается. Ноль отключает.\n\nПриёмник задаётся с двух сторон, и заданное складывается. **Приёмники: водоёмы, реки, канавы** принимают слой полигонов или линий, то есть пруд, реку или канаву. Порог накопления ловит водоток по самому рельефу, и трасса останавливается, придя в ячейку, куда стекает больше заданного количества ячеек. Порог тот же, что в **6.02 Речная сеть**. Ноль отключает.\n\nТрасса D8 идёт по восьми направлениям и потому выглядит ступенями под 45 градусов. Это свойство метода, а не ошибка. **Сглаживание трассы** скругляет ломаную для чертежа, отметки при этом не меняются.\n\nПоля выхода: src_id номер исходного объекта, cells количество ячеек, length_m длина пути, drop_m перепад, slope средний уклон, z_start и z_end отметки концов, reason причина остановки. Поля исходного объекта переносятся по выбору.\n\nЕдиницы метрические: ЦМР в метрах в метровой системе координат. Линия стока показывает путь по топологии рельефа и не учитывает ни впитывание, ни подпор, ни трубы.": 'Where the water will run from a given place. From each starting cell the tool goes downhill along the D8 flow directions and draws the path it walked as a line.\n\nAny geometry serves as a start. A point gives one cell, a line the cells under it, a polygon all the cells inside the outline. A ditch of eight cells gives eight lines, the outline of a dump as many as the cells it covers. The answer to the question "where will the contaminated water go from the dump" is read straight off the map.\n\nA trace breaks off in four cases, and each is written into the reason field: a sink - there is nowhere lower, the edge of the sheet - the relief has ended, a receiver - it has come into the given water body or watercourse, a merge - the trace has joined one already walked.\n\n**The merging of traces** is worth turning on for areal sources. Lower down the slope the traces converge into one channel, and without the break every one of them will walk it: a thousand cells of a dump will give a thousand copies of one channel. With the break a tree comes out, where every cell is walked once and the connectivity is kept - a trace is led up to the place of the merge.\n\n**The start zone** selects the traces by steepness: only those are kept that have a stretch steeper than the given angle and not shorter than the given length. That is how the release of an avalanche is looked for: it breaks away where the slope holds its steepness over a distance rather than in a single cell. The usual thresholds are 25 degrees and a hundred metres. The length of the stretch found is written into the steep_m field. Zero switches the selection off.\n\nThe thresholds are set by an angle rather than by a ratio: the avalanche and geotechnical criteria are written in degrees, and a topographer\'s slope raster is in degrees too.\n\n**Flattening** breaks the trace where the flow loses its force: at the foot of a slope, on a terrace, on a floodplain. The slope is measured as an average over the last metres of the path, and the length of that stretch is set alongside: a short shelf inside a steep slope will not pull the average down and is skipped, a real flattening will. The cut goes by the start of the stretch - that is the place where the flow spreads out. Zero switches it off.\n\n**A receiver** is set in two ways and they add up. By a layer of polygons or lines: a pond, a river, a ditch. And by an accumulation threshold: the trace stops when it comes into a cell where more than the given number of cells drains, that is into a watercourse. The threshold is the same as in **2.10 Watercourses**. Zero switches it off.\n\nA D8 trace goes along eight directions and therefore looks like a staircase at 45 degrees. That is a property of the method rather than an error. **Smoothing** rounds the polyline for the drawing, the elevations do not change from it.\n\nFields of the output: src_id the number of the source object, cells the number of cells, length_m the length of the path, drop_m the drop, slope the mean slope, z_start and z_end the elevations of the ends, reason the cause of the stop. The fields of the source object are carried over by choice.\n\nThe units are metric: the DEM in metres in a metric coordinate system. A flow line shows the path by the topology of the relief and takes into account neither infiltration, nor backwater, nor pipes.',
    '6.07 Линии стока от точек, линий и контуров': '6.07 Flow lines from points, lines and outlines',
    "Впадины не заполняются, и трасса встанет в первой же яме. Это нужно, когда грид уже заполнен другим инструментом.": 'The depressions are not filled: the trace will stop in the very first pit. This is for when the grid has already been filled by another tool.',
    'Заполнение впадин…': 'Filling the depressions…',
    'Заполнить впадины (Планшон-Дарбу)': 'Fill the depressions (Planchon-Darboux)',
    'Линии стока': 'Flow lines',
    'Линий стока построено: %d.': 'Flow lines built: %d.',
    'Наклон заполнения, м на ячейку': 'Slope of the filling, m per cell',
    "Ни один объект не лёг на грид. Проверьте охват ЦМР и систему координат слоя стартов.": 'Not a single object landed on the grid: check the extent of the DEM and the coordinate system of the layer of starts.',
    "Ни одной трассы, все старты попали в сток или в приёмник.": 'Not a single trace: all the starts fell into a sink or into a receiver.',
    'Нужен слой стартов.': 'A layer of starts is needed.',
    'Обрывать трассу при слиянии': 'Break the trace at a merge',
    'Объектов принято: %d, стартовых ячеек: %d': 'Objects taken: %d, starting cells: %d',
    'Останавливаться на водотоке: порог, ячеек (0 = нет)': 'Stop at a watercourse: threshold, cells (0 = no)',
    'Откуда стекает: точки, линии или контуры': 'Where it drains from: points, lines or outlines',
    'Перенести поля исходного объекта': 'Carry over the fields of the source object',
    'Приёмник: ячеек %d.': 'Receiver: %d cells.',
    'Приёмник: ячеек водоёмов и водотоков %d, из них по порогу накопления %d.': 'Receiver: %d cells of water bodies and watercourses, of them %d by the accumulation threshold.',
    'Приёмники: водоёмы, реки, канавы (необяз.)': 'Receivers: water bodies, rivers, ditches (optional)',
    'Сглаживание трассы, итераций (0 = выкл.)': 'Smoothing of the trace, iterations (0 = off)',
    'сток': 'sink',
    'край листа': 'edge of the sheet',
    'приёмник': 'receiver',
    'слияние': 'merge',
    'обрыв': 'break',
    'пусто': 'empty',
    "Высотные отметки и горизонтали расходятся: сравнений %d, медиана %.2f м, наибольшее %.2f м. Оба источника лежат на одной линии, поэтому профиль будет прыгать от одного к другому. Обычно это либо обрезки изолиний, оставшиеся у контура, либо разные объекты. Точки описывают полотно, а горизонтали землю вокруг. Проверьте обрезку изолиний или подайте один источник.": 'The spot heights and the contours disagree: %d comparisons, a median of %.2f m, the largest %.2f m. Both sources lie on the same line, so the profile will jump from one to the other. Usually this is either scraps of contours left at the outline, or different objects: the points describe the roadbed and the contours the ground around it. Check the clipping of the contours or supply a single source.',
    'Выбраны только точки высот, но слой высотных отметок не задан или в нём нет высоты.': 'Only the spot heights are chosen, but the layer of spot heights is not set or has no height in it.',
    'Источник отметок': 'Source of the elevations',
    'Источник отметок: %s.': 'Source of the elevations: %s.',
    'горизонтали и точки': 'contours and points',
    'только горизонтали': 'contours only',
    'только точки высот': 'spot heights only',
    "Створ «%s»: уклон %.6g не положителен, и расход по Маннингу выйдет нулевым. При счёте по цепочке створов такое означает, что отметки дна вверх по течению ниже, чем вниз. Проверьте порядок створов по километражу или задайте уклон полем.": 'Section "%s": the slope of %.6g is not positive, and the discharge by Manning will come out as zero. With the count along a chain of sections this means that the bed elevations upstream are lower than downstream: check the order of the sections by chainage or set the slope by a field.',
    'Отметка подвала не задана, взят наивысший из расчётных уровней: %s, %.2f м. Это самый редкий случай обеспеченности и самый большой расход, на нём подвал и считают.': 'The footer level is not set, the highest of the computed levels is taken: %s, %.2f m. This is the rarest case of probability and the largest discharge, and the footer is computed on it.',
    'Незамкнутых оболочек: %d. Проверьте слой тел скриптом tools/check_solids.py.': 'Unclosed shells: %d. Check the layer of solids with the tools/check_solids.py script.',
    "Тел не построено, у поясов нулевая мощность или пустые кольца.": 'No solids were built: the belts have zero thickness or empty rings.',
    "Тел построено: %d. Каждое замкнуто: крышка снизу на ELEV_MIN, сверху на ELEV_MAX, стенки по всем кольцам, внутренним тоже.": 'Solids built: %d. Each one is closed: a cap at ELEV_MIN below, one at ELEV_MAX above, and walls along every ring, holes included.',
    'Тела · %s': 'Solids · %s',
    'Тела поясов (замкнутые оболочки)': 'Solids of the belts (closed shells)',
    'тела': 'solids',
    'Створ «%s»: на отметке %.2f воды нет, дно створа на %.2f. Ширина, глубина, площадь, скорость и расход выйдут нулями. Задайте отметку подвала выше дна или оставьте её пустой, тогда возьмётся первый уровень обеспеченности.': 'Section "%s": at the level of %.2f there is no water, the bottom of the section is at %.2f. The width, the depth, the area, the velocity and the discharge will come out as zeros. Set the footer level above the bottom or leave it empty, and then the first probability level is taken.',
    'Сохранять исходную геометрию (полигон - полигоном)': 'Keep the original geometry (a polygon as a polygon)',
    "Исходная геометрия сохраняется. Кольца профилируются порознь и собираются обратно в полигон с Z. Для 2.03 нужны линии, туда подают выход без этой галки.": 'The original geometry is kept: the rings are profiled separately and assembled back into a polygon with Z. 2.03 needs lines, and the output without this box is what goes there.',
    'с Z': 'with Z',
    'немые': 'mute',
    'Морфостворы': 'Morphological sections',
    'Морфостворы (профили, чертёж)': 'Morphological sections (profiles, drawing)',
    'Прореживание контуров (допуск %.4g)…': 'Thinning the contours (tolerance %.4g)…',
    '3.09 Пример для 3.01 и 3.02 (демо)': '3.09 Example for 3.01 and 3.02 (demo)',
    'В разрыве сети лежит складка маркирующего горизонта высотой около %.0f м. Обычный кригинг кровли её сгладит, кригинг с дрейфом воспроизведёт.': 'A fold of the marker horizon about %.0f m high lies in the gap of the well network. Ordinary kriging of the roof smooths it out, kriging with external drift reproduces it.',
    'Доли классов по площади: %s %.0f%%, %s %.0f%%, %s %.0f%%. В скважинах: %d, %d, %d.': 'Class shares by area: %s %.0f%%, %s %.0f%%, %s %.0f%%. In wells: %d, %d, %d.',
    'Истинная кровля': 'True roof',
    'Истинные зоны замещения': 'True replacement zones',
    'Маркирующий горизонт (дрейф)': 'Marker horizon (drift)',
    'Оставить разрыв в сети скважин': 'Leave a gap in the well network',
    'Охват задан в градусах. Демо строится в метрах, в системе UTM по центру охвата (EPSG:%d), участок %.1f × %.1f км. Все слои выходят в этой системе, 3.01 и 3.02 на них запускайте как есть.': 'The extent is in degrees. The demo is built in metres, in the UTM system at the extent centre (EPSG:%d), block %.1f × %.1f km. All layers come out in this system, run 3.01 and 3.02 on them as they are.',
    'Разрыв сети скважин': 'Gap in the well network',
    'Скважин: %d. Кровля от %.1f до %.1f м, связь кровли с маркирующим горизонтом по скважинам r = %.3f.': 'Wells: %d. Roof from %.1f to %.1f m, correlation of the roof with the marker horizon at the wells r = %.3f.',
    'Скважины (демо 3.09)': 'Wells (demo 3.09)',
    'сильвинит': 'sylvinite',
    'частичное замещение': 'partial replacement',
    'полное замещение': 'full replacement',
    'Синтетический участок калийного пласта для показа 3.01 и 3.02. Истинные поля известны заранее, поэтому ошибку каждого метода видно прямо на карте.\n\nСкважины несут отметку кровли пласта roof и минеральный тип mintype: сильвинит, частичное или полное замещение. Маркирующий горизонт дан растром, известным всюду, как его дают сейсмика или плотная старая сеть. Кровля повторяет его на расстоянии около 25 м плюс местные отклонения около метра. Рядом выходят истинная кровля растром и истинные зоны замещения полигонами.\n\n**Оставить разрыв в сети скважин** убирает скважины над складкой маркирующего горизонта. Контур разрыва выходит отдельным слоем.\n\nПорядок показа. Кровля по roof инструментом 1.01, затем 3.02 с маркирующим горизонтом как дрейфом. Обе оценки сравниваются с истинной кровлей, особенно в разрыве. Затем 3.01 по mintype, и карта зон сравнивается с истинными зонами.': 'A synthetic block of a potash seam for showing 3.01 and 3.02. The true fields are known in advance, so the error of each method is seen right on the map.\n\nThe wells carry the roof elevation of the seam roof and the mineral type mintype: sylvinite, partial or full replacement. The marker horizon is given as a raster known everywhere, as seismics or a dense old network give it. The roof follows it about 25 m below, plus local deviations of about a metre. The true roof as a raster and the true replacement zones as polygons come out alongside.\n\n**Leave a gap in the well network** removes the wells above a fold of the marker horizon. The outline of the gap comes out as a separate layer.\n\nOrder of the demonstration. The roof from roof with tool 1.01, then 3.02 with the marker horizon as the drift. Both estimates are compared with the true roof, especially in the gap. Then 3.01 on mintype, and the zone map is compared with the true zones.',
    '2.17 Снятие мостов с ЦМР': '2.17 Remove bridges from a DEM',
    'Запас вокруг моста, ячеек': 'Margin around the bridge, cells',
    'Контуров: %d, осей: %d.': 'Outlines: %d, axes: %d.',
    'Мост %d у %.1f, %.1f: вокруг нет ячеек с отметкой, оставлен как был.': 'Bridge %d at %.1f, %.1f: no cells with a height around it, left as it was.',
    'Мост %d у %.1f, %.1f: ячеек %d, опущено до %.2f м (в среднем %.2f м), окружение от %.2f до %.2f м.': 'Bridge %d at %.1f, %.1f: %d cells, lowered by up to %.2f m (%.2f m on average), surroundings from %.2f to %.2f m.',
    'Мостов снято: %d из %d.': 'Bridges removed: %d of %d.',
    'Мосты: контуры настила или оси': 'Bridges: deck outlines or axes',
    'Ни один мост не лёг на ЦМР. Проверьте охват ЦМР и систему координат слоя мостов.': 'No bridge fell on the DEM. Check the DEM extent and the CRS of the bridge layer.',
    'Нужен слой мостов.': 'A bridge layer is required.',
    'Под мостом %d ничего не опустилось. Скорее всего, контур лёг не на мост.': 'Nothing was lowered under bridge %d. Most likely the outline is not on the bridge.',
    'У моста %d ячеек без пролёта: %d, они оставлены как были.': 'Bridge %d has %d cells without a span, they are left as they were.',
    'ЦМР без мостов': 'DEM without bridges',
    'Ширина моста для осей нулевая, оси пропущены.': 'The bridge width for axes is zero, the axes are skipped.',
    'Ширина моста для осей, м': 'Bridge width for axes, m',
    'Убирает мосты с ЦМР и ставит на их место поверхность реки. Спутниковая модель поверхности снимает высоту по верху настила, и мост ложится поперёк реки плотиной. Сток по такой модели упирается в насыпь, выше моста разливается ложное озеро, а речная сеть рвётся.\n\nМост задаётся контуром настила или осью. Ось расширяется до полосы шириной **Ширина моста для осей**. Ячейки под мостом пересчитываются по ячейкам вокруг него, по пролётам. Из каждой ячейки берётся линейная интерполяция между ближайшими ячейками окружения по строке, столбцу и двум диагоналям. Из направлений с самыми короткими пролётами берётся самое низкое значение. Под настилом пролёт с воды выше по течению на воду ниже даёт уровень воды, а пролёт, задевший берег, даёт выше, поэтому поверхность встаёт на уровень воды, даже когда река идёт наискось к сетке. У опор все короткие пролёты идут по берегу, и поверхность выходит на берег.\n\nПоверхность только опускается. Ячейка, которая и так ниже интерполяции, остаётся как была. Ячейки за контуром не меняются.\n\n**Запас вокруг моста** расширяет контур на заданное количество ячеек. Край настила в модели поверхности размыт на ячейку, и без запаса окружение возьмёт отметку со склона настила, а не с воды. На ЦМР с ячейкой 30 м мост занимает одну-две ячейки, и запас в одну ячейку обычно нужен. Насыпи подходов искажают рельеф не меньше пролёта, их обводят вместе с мостом.\n\nВ журнал пишется по каждому мосту, сколько ячеек пересчитано, насколько опущена поверхность и какие отметки у окружения. Мост, под которым ничего не опустилось, отмечается предупреждением, обычно это контур не на своём месте. Заполнение понижений инструмент не делает, это следующий шаг, **2.04 Подготовка рельефа**.\n\nВыход: GeoTIFF float32, слой в группе Топография.': 'Removes bridges from a DEM and puts the river surface in their place. A satellite surface model takes the height from the top of the deck, and the bridge lies across the river like a dam. Flow over such a model stops at the embankment, a false lake spreads upstream of the bridge, and the river network breaks.\n\nA bridge is given by the outline of its deck or by its axis. An axis is widened into a strip **Bridge width for axes** wide. The cells under the bridge are recomputed from the cells around it, by spans. Each cell takes a linear interpolation between the nearest surrounding cells along the row, the column and the two diagonals. Among the directions with the shortest spans the lowest value is taken. Under the deck a span from the water upstream to the water downstream gives the water level, and a span that touches a bank gives a higher one, so the surface settles at the water level even when the river runs at an angle to the grid. At the abutments all short spans run along the bank, and the surface meets the bank.\n\nThe surface is only lowered. A cell that is already below the interpolation stays as it was. Cells outside the outline do not change.\n\n**Margin around the bridge** widens the outline by the given number of cells. The edge of the deck is blurred over a cell in a surface model, and without a margin the surroundings would take the height from the slope of the deck rather than from the water. On a DEM with a 30 m cell a bridge covers one or two cells, and a margin of one cell is usually needed. Approach embankments distort the terrain as much as the span itself, and they are outlined together with the bridge.\n\nFor each bridge the log reports how many cells were recomputed, how far the surface was lowered and the heights of the surroundings. A bridge under which nothing was lowered gets a warning, usually the outline is not where it belongs. The tool does not fill depressions, that is the next step, **2.04 Terrain preparation**.\n\nOutput: a float32 GeoTIFF, the layer in the Topography group.',
    'Концов доведено до контура области: %d.': 'Ends brought to the area outline: %d.',
    'Грид для проверки коридора не прочитан, прореживание и скругление пропущены.': 'The grid for the corridor check could not be read, thinning and rounding are skipped.',
    'Линии идут чаще допуска: спрямлений отменено %d, углов оставлено %d, чтобы соседние изолинии не пересекались.': 'The lines run closer than the tolerance: %d straightenings cancelled, %d corners kept, so that neighbouring isolines do not cross.',
    'Прореживание контуров, доля ячейки (0 = выкл.)': 'Thinning of the contours, share of a cell (0 = off)',
    'Строить подвал геометрией (иначе только стилем)': 'Build the footer as geometry (otherwise by style only)',
    'Уклон i': 'Slope i',
    'Расстояния, м': 'Distances, m',
    'Высота строки подвала, м отметки': 'Height of a footer row, m of elevation',
    'Отношение масштабов, вертикаль к горизонтали': 'Ratio of the scales, vertical to horizontal',
    'Подвал чертежа: строк %d, вертикалей по перегибам с допуском %.4g. Отметка для строк по участкам %s. Отношение масштабов %.4g.': 'Drawing footer: %d rows, verticals by breaks with a tolerance of %.4g. The level for the rows by part is %s. The ratio of the scales is %.4g.',
    'Чертёж створов одним слоем': 'Section drawing as one layer',
    'Чертёж створов': 'Section drawing',
    'Полосы характеристик (демо)': 'Bands of properties (demo)',
    'Растительность': 'Vegetation',
    'Грунт': 'Soil',
    'лес': 'forest',
    'выгон': 'pasture',
    'луг': 'meadow',
    'суглинок': 'loam',
    'песок с галечником': 'sand with gravel',
    '1/n': '1/n',
    'В таблице полос не найдены поля dist_from, dist_to и text: полосы пропущены.': 'The table of bands has no dist_from, dist_to and text fields: the bands are skipped.',
    'Высота строки подвала, ед. чертежа': 'Height of a footer row, drawing units',
    'Гидравлический радиус, м': 'Hydraulic radius, m',
    'Длина пикета, м': 'Length of a station, m',
    'Доля расхода, %': 'Share of the discharge, %',
    'Допуск перегиба для вертикалей (0 = все точки)': 'Break tolerance for the verticals (0 = every point)',
    'Начальный пикет створа, м': 'Starting station of the section, m',
    'Отметка земли, м': 'Ground elevation, m',
    'Отступ подвала от низа профиля, м': 'Gap between the footer and the profile, m',
    'Периметр, м': 'Perimeter, m',
    'Пикет': 'Station',
    'Подвал чертежа (чертёж)': 'Drawing footer (drawing)',
    'Полос характеристик прочитано: %d.': 'Bands of properties read: %d.',
    'Полоса': 'Band',
    'Полосы характеристик: поля sec, dist_from, dist_to, row, text (таблица)': 'Bands of properties: fields sec, dist_from, dist_to, row, text (table)',
    'Расстояние, м': 'Distance, m',
    'Расход, м³/с': 'Discharge, m3/s',
    'Средняя глубина, м': 'Mean depth, m',
    'Строки подвала пропущены, таких ключей нет: %s.': 'Footer rows are skipped, there are no such keys: %s.',
    'Строки подвала, ключи через запятую': 'Footer rows, keys separated by commas',
    'Участок': 'Part',
    'Шероховатость n': 'Roughness n',
    'Ширина, м': 'Width, m',
    'не задана': 'not set',
    'скорость v': 'velocity v',
    'скорость': 'velocity',
    'ось': 'axis',
    'м³/с': 'm3/s',
    'м²': 'm2',
    'м/с': 'm/s',
    'Скорость, м/с': 'Velocity, m/s',
    'Шаг шкалы по горизонтали (0 = округлые)': 'Horizontal scale step (0 = round numbers)',
    'ось H': 'H axis',
    'расход': 'discharge',
    'площадь': 'area',
    'шагом %.4g м': 'at a step of %.4g m',
    'округлыми числами': 'in round numbers',
    'Створ «%s»: кривая вырождена, график не построен.': 'Gauge line "%s": the curve is degenerate, no plot was built.',
    'График кривой расходов: по горизонтали %s, шкала отметок %s. Он идёт отдельным слоем в собственных осях - расход и расстояние по профилю несопоставимы, общего масштаба у них нет.': 'Rating curve plot: %s along the horizontal axis, the elevation scale %s. It goes as a separate layer in its own axes - discharge and distance along the profile are not comparable, there is no common scale for them.',
    "Морфометрия водосбора от створа - точки замыкания на водотоке. Каждая точка притягивается к ячейке наибольшей аккумуляции в радиусе (механика «Бассейнов»). От неё собирается полный водосбор и считается инженерный набор: площадь, средняя, минимальная и максимальная высота, средний уклон бассейна (Horn, градусы), отметка створа, длина главного водотока от створа до истока (вверх по наибольшей аккумуляции), падение и средний уклон водотока в промилле.\n\nВыход: полигоны водосборов с атрибутами и HTML-отчёт по каждому створу, ключевые цифры дублируются в журнал. Водосборы соседних створов на одном водотоке вкладываются друг в друга. Каждый створ получает свой полный бассейн, а не остаток.\n\nЕдиницы метрические: ЦМР в метрах в метровой СК. Расходы и модули стока сознательно не считаются, это морфометрия, а не расчётная гидрология.\n\nВодосборы строятся по топологии рельефа. На территориях без чётких границ стока - плоские поймы, гидравлические перетоки, подпоры - результат следует проверять гидродинамическим моделированием.\n\n**Перенести поля исходного объекта** дописывает в водосбор атрибуты точки створа: название реки, номер поста, что угодно ещё. Без этого в выходе остаётся только номер, и чтобы понять, чей это водосбор, приходится искать точку в исходном слое.\n\nПоля выбираются списком. Если имя совпадает с нашим, к пришедшему полю добавляется префикс src_.\n\n**Сечение горизонталей для расчёта по СП** включает две величины из СП 33-101-2003, нужные гидрологам для нормативных расчётов стока.\n\n**sp_slope_ppm** - средний уклон склонов Iск по формуле h·Σli/(2A): сечение горизонталей на их суммарную длину в водосборе, делённое на удвоенную площадь. Горизонтали ради этого не строятся, длина считается подсчётом переходов через уровень между соседними ячейками, а сама длина выводится в поле **sp_iso_km**.\n\nIск это НЕ физический уклон. На плоскости формула даёт половину тангенса. Двойка в знаменателе учитывает двусторонность склонов, вода стекает к водотоку с обоих бортов долины. Величина осмысленна только внутри методики СП, поэтому лежит отдельным полем рядом с физическим уклоном, а не вместо него.\n\n**sp_stream_ppm** - средневзвешенный уклон водотока: произведение частных уклонов участков между точками перегиба профиля в степени доли их длины. На ровном профиле совпадает с простым падением на длину, на ломаном даёт меньше - река с крутым верховьем и пологим низовьем одним отношением не описывается.\n\nНоль отключает расчёт по СП целиком.": 'Watershed morphometry from a gauge - a closure point on a stream. Each point is snapped to the cell of highest accumulation within a radius (the Basins mechanics), the full watershed is collected from it and the engineering set is computed: area, mean, minimum and maximum elevation, mean basin slope (Horn, degrees), gauge elevation, main stream length from the gauge to the source (upstream by highest accumulation), stream fall and mean stream slope in permille.\n\nOutput: watershed polygons with attributes and an HTML report per gauge, the key numbers are echoed to the log. Watersheds of neighbouring gauges on one stream properly nest into each other: every gauge gets its full basin, not a remainder.\n\nUnits are metric: a DEM in metres in a metric CRS. Discharges and runoff moduli are deliberately not computed, this is morphometry, not computational hydrology.\n\nCatchments are built from the topology of the relief. On terrain without clear flow boundaries - flat floodplains, hydraulic transfers, backwater - the result should be verified by hydrodynamic modelling.\n\n**Carry the fields of the outlet point** adds to the basin the attributes of the point it was built from: a name, a gauge number, anything else. Without them only an ordinal number remains in the output, and whose basin it is has to be found by eye.\n\nIt works when the points are given. Without them the basins are built from the mouths and there is nothing to carry.\n\n**The contour interval for the SP computation** switches on two quantities from SP 33-101-2003 that hydrologists need for normative runoff calculations.\n\n**sp_slope_ppm** is the mean slope of the hillsides Isk by the formula h·Σli/(2A): the contour interval times the total length of the contours within the catchment, divided by twice its area. No contours are actually built for this, the length is counted from the crossings of a level between neighbouring cells, and the length itself goes into the **sp_iso_km** field.\n\nIsk is NOT the physical slope. On a plane the formula gives half the tangent: the two in the denominator accounts for the two-sidedness of the hillsides, the water runs to the stream from both flanks of the valley. The quantity makes sense only within the SP method, so it sits in a separate field beside the physical slope rather than instead of it.\n\n**sp_stream_ppm** is the weighted mean slope of the stream: the product of the partial slopes of the reaches between the inflection points of the profile, each raised to the share of its length. On a straight profile it equals the plain fall over length, on a broken one it comes out lower - a river with a steep head and a gentle lower course is not described by a single ratio.\n\nZero switches the SP computation off entirely.',
    "Считает морфометрию по ГОТОВЫМ полигонам водосборов: площадь, среднюю и крайние отметки, средний уклон бассейна, длину главного водотока и падение.\n\nНужен там, где водосбор уже есть: нарисован вручную, взят из чужого проекта, посчитан другой программой. Границы не пересчитываются - считаем по тому полигону, который подали, иначе ответ был бы про другой водосбор.\n\n**Точки замыкания** необязательны. Длина водотока и падение отсчитываются от точки, куда стекает вода. При построении она известна из створа, а у готового полигона её нет. Если точки заданы, берутся они. Если нет, берётся ячейка с наибольшей аккумуляцией внутри полигона.\n\nИменно с наибольшей аккумуляцией, а не самая низкая. Низшая точка может оказаться в яме внутри площади или на краю, задевшем соседнюю долину, и водоток потянулся бы не туда. Инструмент говорит в журнале, какой способ сработал.\n\n**Длина водотока** считается отдельной галочкой. Она требует трассировки по ЦМР и считается заметно дольше остального. Если нужны только площадь и отметки, снимите её.\n\nВодоток обрезается границей полигона. Длина считается внутри заданного водосбора, а не по всей трассе, которая может уйти за его пределы.\n\nПоля исходных полигонов сохраняются, к ним дописываются расчётные.\n\n**Радиус притяжки точек** двигает точку замыкания к ячейке с наибольшей аккумуляцией поблизости. Створ на карте редко попадает точно в русло по растру, и без притяжки водоток может начаться со склона.\n\n**Заполнить понижения** и **Epsilon уклона** относятся к подготовке решётки стока и работают как в остальных инструментах группы. Без заполнения вода останавливается в локальных ямах ЦМР, а epsilon задаёт наименьший уклон, которым понижение проливается дальше.\n\n**Сечение горизонталей для расчёта по СП** включает две величины из СП 33-101-2003, нужные гидрологам для нормативных расчётов стока.\n\n**sp_slope_ppm** - средний уклон склонов Iск по формуле h·Σli/(2A): сечение горизонталей на их суммарную длину в водосборе, делённое на удвоенную площадь. Горизонтали ради этого не строятся, длина считается подсчётом переходов через уровень между соседними ячейками, а сама длина выводится в поле **sp_iso_km**.\n\nIск это НЕ физический уклон. На плоскости формула даёт половину тангенса. Двойка в знаменателе учитывает двусторонность склонов, вода стекает к водотоку с обоих бортов долины. Величина осмысленна только внутри методики СП, поэтому лежит отдельным полем рядом с физическим уклоном, а не вместо него.\n\n**sp_stream_ppm** - средневзвешенный уклон водотока: произведение частных уклонов участков между точками перегиба профиля в степени доли их длины. На ровном профиле совпадает с простым падением на длину, на ломаном даёт меньше - река с крутым верховьем и пологим низовьем одним отношением не описывается.\n\nНоль отключает расчёт по СП целиком.": "Computes the morphometry over EXISTING catchment polygons: the area, the mean and extreme elevations, the mean slope of the basin, the length of the main stream and the fall.\n\nIt is needed where a catchment already exists: drawn by hand, taken from somebody else's project, computed by another program. The boundaries are not recomputed - the figures are for the polygon that was supplied, otherwise the answer would be about a different catchment.\n\n**Outlet points** are optional. The stream length and the fall are measured from the point the water flows to: when a catchment is built that point is known from the gauge, an existing polygon has none. If points are given they are used. If not, the cell with the highest accumulation inside the polygon is taken.\n\nThe highest accumulation rather than the lowest elevation: the lowest point may lie in a pit inside the area or on an edge that caught a neighbouring valley, and the stream would then run the wrong way. The log says which way it went.\n\n**The stream length** is a separate checkbox. It requires tracing over the DEM and costs noticeably more than the rest: if only the area and the elevations are needed, switch it off.\n\nThe stream is cut by the boundary of the polygon: the length is measured inside the given catchment rather than along the whole trace, which may run beyond it.\n\nThe fields of the source polygons are kept, the computed ones are appended.\n\n**The snapping radius** moves an outlet point to the cell with the highest accumulation nearby. A gauge on the map rarely falls exactly into the channel of the raster, and without snapping the stream may start on a slope.\n\n**Fill the depressions** and **the slope epsilon** concern the preparation of the flow grid and work as in the other tools of the group: without filling the water stops in the local pits of the DEM, while the epsilon sets the smallest slope by which a depression is drained onward.\n\n**The contour interval for the SP computation** switches on two quantities from SP 33-101-2003 that hydrologists need for normative runoff calculations.\n\n**sp_slope_ppm** is the mean slope of the hillsides Isk by the formula h·Σli/(2A): the contour interval times the total length of the contours within the catchment, divided by twice its area. No contours are actually built for this, the length is counted from the crossings of a level between neighbouring cells, and the length itself goes into the **sp_iso_km** field.\n\nIsk is NOT the physical slope. On a plane the formula gives half the tangent: the two in the denominator accounts for the two-sidedness of the hillsides, the water runs to the stream from both flanks of the valley. The quantity makes sense only within the SP method, so it sits in a separate field beside the physical slope rather than instead of it.\n\n**sp_stream_ppm** is the weighted mean slope of the stream: the product of the partial slopes of the reaches between the inflection points of the profile, each raised to the share of its length. On a straight profile it equals the plain fall over length, on a broken one it comes out lower - a river with a steep head and a gentle lower course is not described by a single ratio.\n\nZero switches the SP computation off entirely.",
    'Сечение горизонталей для расчёта по СП, м (0 = не считать)': 'Contour interval for the SP computation, m (0 = do not compute)',
    'Расчёт по СП 33-101 при сечении %.4g м: средний уклон склонов Iск и средневзвешенный уклон водотока. Эти величины отличаются от физических и осмысленны только внутри нормативной методики.': 'Computation to SP 33-101 at a contour interval of %.4g m: the mean slope of the hillsides Isk and the weighted mean slope of the stream. These differ from the physical values and make sense only within the normative method.',
    "Морфометрия водосбора от створа - точки замыкания на водотоке. Каждая точка притягивается к ячейке наибольшей аккумуляции в радиусе (механика «Бассейнов»). От неё собирается полный водосбор и считается инженерный набор: площадь, средняя, минимальная и максимальная высота, средний уклон бассейна (Horn, градусы), отметка створа, длина главного водотока от створа до истока (вверх по наибольшей аккумуляции), падение и средний уклон водотока в промилле.\n\nВыход: полигоны водосборов с атрибутами и HTML-отчёт по каждому створу, ключевые цифры дублируются в журнал. Водосборы соседних створов на одном водотоке вкладываются друг в друга. Каждый створ получает свой полный бассейн, а не остаток.\n\nЕдиницы метрические: ЦМР в метрах в метровой СК. Расходы и модули стока сознательно не считаются, это морфометрия, а не расчётная гидрология.\n\nВодосборы строятся по топологии рельефа. На территориях без чётких границ стока - плоские поймы, гидравлические перетоки, подпоры - результат следует проверять гидродинамическим моделированием.\n\n**Перенести поля исходного объекта** дописывает в водосбор атрибуты точки створа: название реки, номер поста, что угодно ещё. Без этого в выходе остаётся только номер, и чтобы понять, чей это водосбор, приходится искать точку в исходном слое.\n\nПоля выбираются списком. Если имя совпадает с нашим, к пришедшему полю добавляется префикс src_.": 'Watershed morphometry from a gauge - a closure point on a stream. Each point is snapped to the cell of highest accumulation within a radius (the Basins mechanics), the full watershed is collected from it and the engineering set is computed: area, mean, minimum and maximum elevation, mean basin slope (Horn, degrees), gauge elevation, main stream length from the gauge to the source (upstream by highest accumulation), stream fall and mean stream slope in permille.\n\nOutput: watershed polygons with attributes and an HTML report per gauge, the key numbers are echoed to the log. Watersheds of neighbouring gauges on one stream properly nest into each other: every gauge gets its full basin, not a remainder.\n\nUnits are metric: a DEM in metres in a metric CRS. Discharges and runoff moduli are deliberately not computed, this is morphometry, not computational hydrology.\n\nCatchments are built from the topology of the relief. On terrain without clear flow boundaries - flat floodplains, hydraulic transfers, backwater - the result should be verified by hydrodynamic modelling.\n\n**Carry the fields of the outlet point** adds to the basin the attributes of the point it was built from: a name, a gauge number, anything else. Without them only an ordinal number remains in the output, and whose basin it is has to be found by eye.\n\nIt works when the points are given. Without them the basins are built from the mouths and there is nothing to carry.',
    "Делит территорию на бассейны. С точками замыкания каждая точка притягивается к ячейке с наибольшей аккумуляцией в радиусе притяжки и собирает весь свой водосбор. Без точек бассейны строятся от устьев: ячеек, откуда поток покидает грид, с аккумуляцией не ниже порога. Границы полигонов - водоразделы. Ячейки, не попавшие ни в один бассейн, получают метку 0 и в полигоны не выводятся. Выход: полигоны в группе Топография с полями basin и area_m2, опционально растр меток GeoTIFF int32 (nodata 0).\n\n**Перенести поля точки замыкания** дописывает в бассейн атрибуты той точки, по которой он построен: название, номер створа, что угодно ещё. Без этого в выходе остаётся только порядковый номер, и чей это бассейн, приходится искать по карте.\n\nРаботает, когда точки заданы. Без них бассейны строятся по устьям, и переносить нечего.": 'Divides the area into basins. With pour points every point snaps to the cell with the highest accumulation within the snap radius and collects its whole catchment. Without points basins are built from mouths: cells where flow leaves the grid with accumulation at or above the threshold. Polygon boundaries are the watersheds. Cells outside every basin get label 0 and are not exported to polygons. Output: polygons in the Topography group with fields basin and area_m2, optionally a label raster as an int32 GeoTIFF (nodata 0).\n\n**Carry the fields of the outlet point** adds to the basin the attributes of the point it was built from: a name, a gauge number, anything else. Without them only an ordinal number remains in the output, and whose basin it is has to be found by eye.\n\nIt works when the points are given. Without them the basins are built from the mouths and there is nothing to carry.',
    'Перенести поля точки замыкания в бассейн': 'Carry the fields of the outlet point into the basin',
    "Считает морфометрию по ГОТОВЫМ полигонам водосборов: площадь, среднюю и крайние отметки, средний уклон бассейна, длину главного водотока и падение.\n\nНужен там, где водосбор уже есть: нарисован вручную, взят из чужого проекта, посчитан другой программой. Границы не пересчитываются - считаем по тому полигону, который подали, иначе ответ был бы про другой водосбор.\n\n**Точки замыкания** необязательны. Длина водотока и падение отсчитываются от точки, куда стекает вода. При построении она известна из створа, а у готового полигона её нет. Если точки заданы, берутся они. Если нет, берётся ячейка с наибольшей аккумуляцией внутри полигона.\n\nИменно с наибольшей аккумуляцией, а не самая низкая. Низшая точка может оказаться в яме внутри площади или на краю, задевшем соседнюю долину, и водоток потянулся бы не туда. Инструмент говорит в журнале, какой способ сработал.\n\n**Длина водотока** считается отдельной галочкой. Она требует трассировки по ЦМР и считается заметно дольше остального. Если нужны только площадь и отметки, снимите её.\n\nВодоток обрезается границей полигона. Длина считается внутри заданного водосбора, а не по всей трассе, которая может уйти за его пределы.\n\nПоля исходных полигонов сохраняются, к ним дописываются расчётные.\n\n**Радиус притяжки точек** двигает точку замыкания к ячейке с наибольшей аккумуляцией поблизости. Створ на карте редко попадает точно в русло по растру, и без притяжки водоток может начаться со склона.\n\n**Заполнить понижения** и **Epsilon уклона** относятся к подготовке решётки стока и работают как в остальных инструментах группы. Без заполнения вода останавливается в локальных ямах ЦМР, а epsilon задаёт наименьший уклон, которым понижение проливается дальше.": "Computes the morphometry over EXISTING catchment polygons: the area, the mean and extreme elevations, the mean slope of the basin, the length of the main stream and the fall.\n\nIt is needed where a catchment already exists: drawn by hand, taken from somebody else's project, computed by another program. The boundaries are not recomputed - the figures are for the polygon that was supplied, otherwise the answer would be about a different catchment.\n\n**Outlet points** are optional. The stream length and the fall are measured from the point the water flows to: when a catchment is built that point is known from the gauge, an existing polygon has none. If points are given they are used. If not, the cell with the highest accumulation inside the polygon is taken.\n\nThe highest accumulation rather than the lowest elevation: the lowest point may lie in a pit inside the area or on an edge that caught a neighbouring valley, and the stream would then run the wrong way. The log says which way it went.\n\n**The stream length** is a separate checkbox. It requires tracing over the DEM and costs noticeably more than the rest: if only the area and the elevations are needed, switch it off.\n\nThe stream is cut by the boundary of the polygon: the length is measured inside the given catchment rather than along the whole trace, which may run beyond it.\n\nThe fields of the source polygons are kept, the computed ones are appended.\n\n**The snapping radius** moves an outlet point to the cell with the highest accumulation nearby. A gauge on the map rarely falls exactly into the channel of the raster, and without snapping the stream may start on a slope.\n\n**Fill the depressions** and **the slope epsilon** concern the preparation of the flow grid and work as in the other tools of the group: without filling the water stops in the local pits of the DEM, while the epsilon sets the smallest slope by which a depression is drained onward.",
    "Считает морфометрию по ГОТОВЫМ полигонам водосборов: площадь, среднюю и крайние отметки, средний уклон бассейна, длину главного водотока и падение.\n\nНужен там, где водосбор уже есть: нарисован вручную, взят из чужого проекта, посчитан другой программой. Границы не пересчитываются - считаем по тому полигону, который подали, иначе ответ был бы про другой водосбор.\n\n**Точки замыкания** необязательны. Длина водотока и падение отсчитываются от точки, куда стекает вода. При построении она известна из створа, а у готового полигона её нет. Если точки заданы, берутся они. Если нет, берётся ячейка с наибольшей аккумуляцией внутри полигона.\n\nИменно с наибольшей аккумуляцией, а не самая низкая. Низшая точка может оказаться в яме внутри площади или на краю, задевшем соседнюю долину, и водоток потянулся бы не туда. Инструмент говорит в журнале, какой способ сработал.\n\n**Длина водотока** считается отдельной галочкой. Она требует трассировки по ЦМР и считается заметно дольше остального. Если нужны только площадь и отметки, снимите её.\n\nВодоток обрезается границей полигона. Длина считается внутри заданного водосбора, а не по всей трассе, которая может уйти за его пределы.\n\nПоля исходных полигонов сохраняются, к ним дописываются расчётные.": "Computes the morphometry over EXISTING catchment polygons: the area, the mean and extreme elevations, the mean slope of the basin, the length of the main stream and the fall.\n\nIt is needed where a catchment already exists: drawn by hand, taken from somebody else's project, computed by another program. The boundaries are not recomputed - the figures are for the polygon that was supplied, otherwise the answer would be about a different catchment.\n\n**Outlet points** are optional. The stream length and the fall are measured from the point the water flows to: when a catchment is built that point is known from the gauge, an existing polygon has none. If points are given they are used. If not, the cell with the highest accumulation inside the polygon is taken.\n\nThe highest accumulation rather than the lowest elevation: the lowest point may lie in a pit inside the area or on an edge that caught a neighbouring valley, and the stream would then run the wrong way. The log says which way it went.\n\n**The stream length** is a separate checkbox. It requires tracing over the DEM and costs noticeably more than the rest: if only the area and the elevations are needed, switch it off.\n\nThe stream is cut by the boundary of the polygon: the length is measured inside the given catchment rather than along the whole trace, which may run beyond it.\n\nThe fields of the source polygons are kept, the computed ones are appended.",
    '6.06 Отчёт по готовому водосбору': '6.06 Report on an existing catchment',
    'Полигоны водосборов': 'Catchment polygons',
    "Точки замыкания (пусто = по аккумуляции)": 'Outlet points (empty = by accumulation)',
    'Считать длину водотока и падение': 'Compute the stream length and the fall',
    'Водосборы с характеристиками': 'Catchments with characteristics',
    'Водосборы с расчётом': 'Catchments with the computation',
    'Нужны ЦМР и полигоны водосборов.': 'A DEM and catchment polygons are required.',
    'Точек замыкания принято: %d.': 'Outlet points accepted: %d.',
    'створ': 'gauge',
    'аккумуляция': 'accumulation',
    'Посчитано водосборов: %d. Замыкание по створу у %d, у остальных по наибольшей аккумуляции внутри полигона.': 'Catchments computed: %d. The outlet came from a gauge for %d, for the rest from the highest accumulation inside the polygon.',
    'Полигонов без единой ячейки ЦМР: %d. Проверьте охват растра и систему координат.': 'Polygons without a single DEM cell: %d. Check the extent of the raster and the coordinate system.',
    'Длина водотока не считалась: галочка снята. Площадь и отметки посчитаны.': 'The stream length was not computed: the checkbox is off. The area and the elevations are.',
    "Площадь водосбора приёмника: нагорной канавы, лотка, кювета дороги или контура карьера. Отвечает на вопрос, какую площадь приёмник перехватывает, когда самого приёмника на ЦМР нет.\n\nВходом служат линии или полигоны. Линия растеризуется в ячейки, все они берутся приёмниками, и водосбор это множество ячеек, чей путь стока приходит в любую ячейку трассы. Полигон считается приёмником целиком, и контур, и вся площадь внутри. Внутри залитой депрессии (карьера) направления стока условны, и опора на всю внутренность снимает от них зависимость. Внутренние кольца полигона входят в приёмник тоже. Трасса может быть ломаной, может пересекать водораздел и может выходить за рамку ЦМР: наружная часть просто не участвует.\n\nВрезка трассы - отдельная галочка и другой вопрос. Удержит ли канава поток, если она мельче местных форм рельефа. Врезка опускает рельеф вдоль трассы на заданную глубину и тем самым меняет гидрологию, поэтому результат зависит от глубины и по умолчанию она выключена.\n\nВыход: полигоны водосборов с атрибутами (площадь, высоты, средний уклон, длина трассы или контура, площадь приёмника) и HTML-отчёт. Единицы метрические: ЦМР в метрах в метровой системе координат.\n\nВодосборы строятся по топологии рельефа. На территориях без чётких границ стока - плоские поймы, гидравлические перетоки, подпоры - результат следует проверять гидродинамическим моделированием.\n\n**Профиль врезки** задаёт форму канавы, которую инструмент вдавливает в рельеф. Постоянная глубина подходит для нагорной канавы с ровным дном. Жёлоб с уклоном к стоку задаёт дну падение, и вода в канаве не встаёт на плоских участках, а идёт к устью.\n\n**Перенести поля исходного объекта** дописывает в водосбор атрибуты той линии или полигона, по которым он построен. Без этого в выходе остаётся только номер src_id, и чтобы понять, чей это водосбор, приходится искать объект в исходном слое.\n\nПоля выбираются списком. У слоя рек их бывает много, и половина служебная. Если имя совпадает с нашим, к пришедшему полю добавляется префикс src_ - переименовывать своё нельзя, иначе поехали бы стили и выражения, настроенные на выход.\n\nПлощадь считать отдельно не нужно. Поле **area_km2** есть в выходе всегда, вместе со средней и крайними отметками, уклоном бассейна, длиной водотока и падением.\n\n**Глубина врезки** ноль означает, что рельеф берётся как есть и водосбор определяется только исходной ЦМР. Это обычный и часто правильный выбор. Врезка нужна там, где канава или карьер уже отрыты, но в ЦМР их ещё нет. Тогда гидрология меняется намеренно, и площадь водосбора зависит от заданной глубины. Инструмент говорит в журнале, какой из двух случаев сработал.": 'The catchment area of an intake: a hillside ditch, a chute, a road gutter or an open pit outline. It answers the question of how much area the intake intercepts when the intake itself is not present on the DEM.\n\nThe input is lines or polygons. A line is rasterised into cells, all of them are taken as seeds, and the catchment is the set of cells whose flow path arrives at any cell of the trace. A polygon is seeded by its whole interior together with the outline: inside a filled depression (an open pit) the flow directions are arbitrary, and seeding by the interior removes the dependence on them, the polygon holes are included in the seed as well. The trace may be a polyline, may cross a divide and may run outside the DEM frame: the outside part simply does not take part.\n\nBurning the trace is a separate checkbox and a different question: will the ditch hold the flow if it is shallower than the local landforms. Burning lowers the relief along the trace by a given depth and thereby changes the hydrology, so the result depends on the depth and it is off by default.\n\nOutput: catchment polygons with attributes (area, elevations, mean slope, trace or outline length, seed area) and an HTML report. Units are metric: a DEM in metres in a metric coordinate system.\n\nCatchments are built from the topology of the relief. On terrain without clear flow boundaries - flat floodplains, hydraulic transfers, backwater - the result should be verified by hydrodynamic modelling.\n\n**Burn profile** sets the shape of the ditch the tool presses into the relief. A constant depth suits a catch ditch with a level bottom. A trough sloping to the outlet gives the bottom a fall, so the water in the ditch does not stand still on flat stretches but moves towards the mouth.\n\n**Carry the fields of the source feature** adds to the catchment the attributes of the line or polygon it was built from. Without them only the src_id number remains in the output, and to tell whose catchment it is one has to look the feature up in the source layer.\n\nThe fields are picked from a list: a river layer often has many, half of them internal. If a name clashes with ours, the incoming field gets the src_ prefix - renaming ours is not an option, it would break the styles and expressions set up on the output.\n\nThere is no need to compute the area separately: the **area_km2** field is always in the output, together with the mean and extreme elevations, the basin slope, the stream length and the fall.\n\nA **burn depth** of zero means the terrain is taken as it is and the catchment is determined by the original DEM alone. This is the usual and often the right choice. Burning is needed where a ditch or a pit has already been dug but is not yet in the DEM: the hydrology is then changed deliberately, and the catchment area depends on the depth given. The log says which of the two cases applied.',
    'Перенести поля исходного объекта в водосбор': 'Carry the fields of the source feature into the catchment',
    'Перенесено полей исходного слоя: %d.': 'Fields carried over from the source layer: %d.',
    "Врезка выключена. Рельеф не изменяется, водосбор определяется только исходной ЦМР. Врезка нужна там, где канава или карьер уже отрыты, но в ЦМР их ещё нет.": 'Burning is off: the terrain is not modified and the catchment is determined by the original DEM alone. Burning is needed where a ditch or a pit has already been dug but is not yet in the DEM.',
    "Строит изолинии из растра: равномерный шаг или явные уровни (через "
    "пробел), главные (утолщённые) изолинии флагом is_index, фильтр коротких "
    "линий.\n\nСкругление линий (Chaikin) слегка сглаживает контуры и убирает "
    "«октагоны» от грубого грида. Сглаживание самого поля выполняется в "
    "инструменте 2D Kriging.\n\nБикубическое сглаживание (сгущение грида ×2…×4) "
    "даёт гладкие изолинии без «октагонов» от грубой сетки - это основной "
    "способ сглаживания, сильнее скругления линий (Chaikin). Работает и для "
    "линий, и для контурных полигонов. Границы поясов совпадают с "
    "изолиниями.\n\n**Прореживание контуров** задаётся долей ячейки исходного "
    "грида, по умолчанию четверть. Контур из грида несёт вершину почти на "
    "каждом пересечении ячейки, и кольцо в двадцать тысяч вершин это не "
    "геология, а неупрощённый растр. При допуске в четверть ячейки разница не "
    "видна, а вес слоя и время дальнейшего разбора падают заметно. Ноль "
    "возвращает прежнее поведение, вершина на каждом "
    "пересечении.\n\nПрореживание идёт по линиям, до сборки поясов, поэтому "
    "общая граница соседних поясов остаётся общей. Прореживать готовые "
    "полигоны по отдельности нельзя. У соседей разошлись бы стыки, и между "
    "поясами появились бы щели.\n\nПо умолчанию строит и контурные полигоны "
    "(пояса между изолиниями) во временный слой - их границы СОВПАДАЮТ с "
    "изолиниями, покрытие сплошное. Чтобы их не строить - очистите поле "
    "«Контурные полигоны».\n\n**Тела поясов** это второй выход и он "
    "необязателен. Пояс сам по себе поверхность, контур есть, объёма нет. Тело "
    "замкнуто полностью - крышка снизу на ELEV_MIN, сверху на ELEV_MAX, стенки "
    "по всем кольцам, внутренним тоже. Нужно оно объёму, обрезке сцены с "
    "закрытым срезом и обмену с программами, которые понимают только замкнутые "
    "оболочки. Тип геометрии MULTIPOLYGON Z, поле shell равно единице. По нему "
    "тело отличают от пояса, не разбирая состав колец. Замкнутость проверяется "
    "скриптом tools/check_solids.py: в замкнутой оболочке каждое ребро "
    "принадлежит ровно двум граням.\n\nНа карте слой тел ничего не показывает. "
    "Стенки вертикальные и в плане вырождаются в полоски нулевой ширины, а "
    "крышки ложатся друг на друга. Его место в сцене и в расчёте.\n\nПоля: линии "
    "- значение уровня (по умолчанию ELEV) и is_index (1 у главных), полигоны "
    "- ELEV_MIN/ELEV_MAX (диапазон пояса).\n\nФлажок **Топографические подписи** "
    "задаёт линиям одно направление относительно склона, и тогда верх цифры "
    "всегда смотрит вверх по склону, как на топокарте. QGIS отсчитывает верх "
    "подписи от направления линии, поэтому поворот текста задавать не нужно. В "
    "слое остаётся поле up_side: 1 означает, что линия оставлена как была, 0 "
    "что развёрнута.\n\nВажно: в настройках подписей слоя должно быть разрешено "
    "показывать перевёрнутые подписи. Иначе QGIS доворачивает текст ради "
    "читаемости и сводит разворот линий на нет. В стилях **Структура** и "
    "**Депрессия** это уже настроено. Если подписываете своим стилем, включите "
    "в разделе отрисовки подписей показ перевёрнутых. Топографическая подпись "
    "по определению бывает перевёрнутой. На склоне, обращённом на юг, цифра "
    "читается вверх ногами.\n\n**Разломы** подаются линиями и режут изолинии "
    "точно по линии, а не по ячейкам. Линия входит и в сеть построения поясов, "
    "поэтому граница пояса идёт ровно по разлому. Разрыв живёт в векторной "
    "части. Грид при этом сплошной, дыр в нём нет.\n\n**Ширина коридора у "
    "разлома** задаётся в ячейках, умолчание одна. Зачем она нужна: значения "
    "по разные стороны разлома отличаются на всю амплитуду, а скачок "
    "приходится на пару соседних ячеек. Контурер рисует в этом промежутке все "
    "промежуточные уровни разом, и вдоль линии получается полоса частых "
    "изолиний. Геологического смысла у неё нет, это интерполяция поперёк "
    "разрыва, которого пласт не знает. Полоса вырезается, а концы "
    "освободившихся изолиний притягиваются к самой линии.\n\nНоль отключает "
    "вырезание. Меньше ячейки брать незачем, скачок занимает ровно ячейку. "
    "Заметно больше - начнут пропадать изолинии, идущие вдоль разлома по "
    "делу.\n\nУ затухающего конца разлома остаётся короткий участок частых "
    "изолиний длиной около ширины коридора. Это верно по смыслу. Разрыв там "
    "сошёл на нет, поверхность смыкается, и рвать её нечем. Изолинии, "
    "огибающие конец, сходятся в узкий пучок - так затухающий разлом и "
    "выглядит на структурной карте.\n\n**Наименьшая толщина полигона** задаётся "
    "в ячейках и отсекает узкие полосы поясов. Толщина считается как удвоенная "
    "площадь на периметр. Порог задуман против обрывков у разрыва там, где "
    "линии разломов не поданы: у карьеров, обрывов и края области. "
    "Пользоваться им надо осторожно. На крутой поверхности с частым сечением "
    "нормальный пояс между соседними уровнями сам по себе уже ячейки, и порог "
    "в ячейку уберёт с карты почти всё. Инструмент предупреждает в журнале, "
    "если отсеял больше половины поясов. Умолчание ноль, то есть отсева "
    "нет.\n\n**Уверенность горизонталей** размечает участки, где линия проведена "
    "по слабым данным. Разбор приёма и полей drop_min и drop_mean ниже, в "
    "разделе про подозрительные участки.\n\n**Прямые грани на чертеже поясов.** "
    "Не всякая линия на выходе это изолиния. Полигоны поясов собираются из "
    "трёх источников сразу: самих изолиний, контура области с данными и линий "
    "разломов. Первые плавные, вторые и третьи прямые.\n\nКонтур области идёт по "
    "рёбрам ячеек растра, поэтому даёт ступенчатую или строго прямую границу. "
    "Она появляется на краю площади и вокруг участков без данных - там, где "
    "узел не набрал нужного количества соседей.\n\nЛиния разлома режет пояса по "
    "себе. У затухающего конца разлома разрыв не исчезает мгновенно. С одной "
    "стороны от последнего звена барьер ещё действует, с другой уже нет, и "
    "наборы соседей у соседних ячеек расходятся. Поэтому у конца разлома "
    "нормальны и сгущение изолиний, и небольшой пояс с прямой гранью по самой "
    "линии.\n\nЭто свойство модели, а не сбой расчёта. Если такой обрыв мешает, "
    "продлите линию разлома за пределы площади. Чаще всего разлом на карте "
    "нарисован короче, чем он есть.": 'Builds isolines from a raster: a uniform step or explicit levels (space-separated), index (thicker) isolines via the is_index flag, a short-line filter.\n\nLine rounding (Chaikin) lightly smooths the contours and removes "octagons" from a coarse grid. Smoothing of the field itself is done in the 2D Kriging tool.\n\nBicubic smoothing (grid densification ×2…×4) gives smooth isolines without "octagons" from a coarse grid - it is the main smoothing method, stronger than line rounding (Chaikin). It works for both lines and contour polygons: band boundaries coincide with the isolines.\n\n**Thinning of the contours** is set as a share of a cell of the source grid, a quarter by default. A contour from a grid carries a vertex at nearly every crossing of a cell, and a ring of twenty thousand vertices is not geology but an unsimplified raster. At a tolerance of a quarter of a cell the difference is invisible to the eye, while the weight of the layer and the time of the further parsing drop noticeably. Zero returns the previous behaviour, a vertex at every crossing.\n\nThe thinning goes over the lines, before the belts are assembled, so the common boundary of neighbouring belts stays common. Thinning ready polygons separately is not allowed: the joints of the neighbours would part and gaps would appear between the belts.\n\nBy default it also builds contour polygons (bands between isolines) into a temporary layer - their boundaries COINCIDE with the isolines, coverage is continuous. To skip them - clear the "Contour polygons" field.\n\n**The solids of the belts** are the second output and it is optional. A belt is a surface in itself: it has a contour but no volume. A solid is closed all round - a cap at ELEV_MIN below, one at ELEV_MAX above, and walls along every ring, holes included. It is needed for volume, for clipping the scene with a closed cut and for exchange with programs that understand only closed shells. The geometry type is MULTIPOLYGON Z and the shell field equals one: by it a solid is told from a belt without guessing by the composition of the rings. The closure is checked by the tools/check_solids.py script: in a closed shell every edge belongs to exactly two faces.\n\nOn the map the layer of solids is of no use: the walls are vertical and in plan degenerate into strips of zero width, and the caps lie on top of one another. Its place is in the scene and in the calculation.\n\nFields: lines - the level value (default ELEV) and is_index (1 on index lines); polygons - ELEV_MIN/ELEV_MAX (band range). The **Topographic labels** tick gives the lines a single direction relative to the slope, so that the top of the figure always faces up the slope, as on a topographic map. QGIS measures the top of a label from the direction of the line, so no text rotation needs to be set. The layer keeps an up_side field: 1 means the line was left as it was, 0 that it was reversed.\n\nImportant: the layer labelling must be allowed to show upside-down labels. Otherwise QGIS turns the text around for readability and cancels the effect of reversing the lines. In the **Structure** and **Depression** styles this is already set. If you label with a style of your own, enable showing upside-down labels in the label rendering section. A topographic label is upside down by definition on a slope facing south.\n\n**Faults** are supplied as lines and cut the isolines exactly along the line, not along cell edges. The line also enters the network used to build the belts, so the boundary of a belt runs exactly along the fault. The break lives in the vector part: the grid itself stays solid, with no holes in it.\n\n**Corridor width at a fault** is given in cells, the default is one. Why it is needed: the values on the two sides of a fault differ by the whole throw, while the jump falls on a pair of neighbouring cells. The contourer draws every intermediate level at once in that gap, and a strip of crowded isolines appears along the line. It carries no geological meaning, it is interpolation across a break the bed does not know about. The strip is cut out, and the ends of the freed isolines are snapped to the line itself.\n\nZero switches the cutting off. There is no point taking less than a cell: the jump occupies exactly one cell. Noticeably more and isolines that run along the fault for a reason will start to disappear.\n\nAt the dying end of a fault a short stretch of crowded isolines remains, about the width of the corridor, and that is right in meaning: the break has come to nothing there, the surface closes up and there is nothing to tear. Isolines going round the end converge into a narrow bundle, which is exactly how a dying fault looks on a structural map.\n\n**Smallest polygon thickness** is given in cells and filters out narrow strips of belts. The thickness is taken as twice the area over the perimeter. The threshold is meant against fragments at a break where fault lines have not been supplied: at open pits, cliffs and the edge of the area. It must be used with care. On a steep surface with a fine interval a normal belt between neighbouring levels is itself narrower than a cell, and a threshold of one cell will mow the map down. The tool warns in the log if it has filtered out more than half of the belts. The default is zero, that is, no filtering.\n\n**Contour confidence** marks the stretches where a line was drawn over weak data. The device itself and the drop_min and drop_mean fields are covered below, in the section on suspicious stretches.\n\n**Straight edges on the belt drawing.** Not every line of the output is a contour. The belt polygons are assembled from three sources at once: the contours themselves, the outline of the area with data, and the fault lines. The first are smooth, the other two are straight.\n\nThe outline of the area follows the edges of the raster cells and therefore gives a stepped or strictly straight border. It appears at the edge of the area and around patches without data, where a node did not gather the required number of neighbours.\n\nA fault line cuts the belts along itself. At a dying end of a fault the break does not vanish at once: on one side of the last segment the barrier still acts, on the other it no longer does, and the sets of neighbours of adjacent cells diverge. Hence both a crowding of contours and a small belt with a straight edge along the line are normal near the end of a fault.\n\nThis is a property of the model rather than a failure of the computation. If such a stub gets in the way, extend the fault line beyond the area: more often than not a fault is drawn shorter on the map than it really is, and extending it is more honest than smoothing.',
    'Структура %d: у степенной модели поле «радиус a» это показатель ω (0 < ω < 2), а не расстояние. Задано %.4g, взято %.3f. При показателе в метрах ковариация переполняется, и оценка выходит мусором.': 'Structure %d: in the power model the "range a" field is the exponent ω (0 < ω < 2), not a distance. %.4g was given, %.3f is used. With an exponent in metres the covariance overflows and the estimate comes out as rubbish.',
    ', предел исчерпан': ', the budget is spent',
    'Кэш систем: попаданий %.0f%%, память %.0f МБ%s. Матрица зависит только от набора соседей, и у соседних ячеек он часто тот же самый.': 'System cache: %.0f%% hits, %.0f MB%s. The matrix depends only on the set of neighbours, and neighbouring cells often share the same one.',
    'Z геометрии': 'the Z of the geometry',
    "Поле значения Z (пусто = из геометрии)": 'Value field Z (empty = from the geometry)',
    'Поле значения не задано, а геометрия слоя без Z. Укажите поле или подайте слой с отметкой в геометрии.': 'No value field is given and the geometry of the layer carries no Z. Point at a field or supply a layer with the elevation in its geometry.',
    "Возвращает объекты, нарисованные на чертеже разреза, в реальные координаты. Горизонтальная координата вершины читается как расстояние вдоль линии (даёт план X, Y), высота - как отметка Z = высота / vex.\n\nЛиния и vex берутся из определения разреза - того же, по которому строился чертёж. Геометрия выходит с отметкой Z в реальной системе координат.\n\nТак нарисованный на разрезе объект (контур залежи, нарушение, граница) попадает обратно в план и в 3D.\n\nИнструмент работает по ВСЕМ разрезам определения. Чертежи лежат на одном холсте, разнесённые смещением, и объект возвращается на линию того разреза, в чьей полосе он нарисован. Расстояние вдоль оси отсчитано от начала своего разреза, и на чужой линии оно указало бы не туда.\n\nТак замыкается работа с раскопом или карьером. По каждой стенке строится свой разрез, на нём геолог рисует слои по ортофото, и всё возвращается в план каждое на свою стенку.\n\nТип геометрии сохраняется. Полигон возвращается вертикальной площадью. В 3D это площадь, а в плане полоса на линии разреза с нулевой площадью, поэтому для расчётов по нему берите вершины.\n\n**Отдавать вершинами** превращает возвращённые линии и полигоны в точки с отметкой. Это нужно, когда контакт, поправленный на чертеже, идёт обратно в построение поверхности. И кригинг, и Topo2Raster принимают наблюдения точками. В кригинге такая точка закрепляет поверхность точно при нулевом наггете, в Topo2Raster становится жёстким узлом.\n\n**Пометить источник** дописывает поле src с заданным значением. Контакт, снятый с разреза, это интерпретация, а не замер, и в общей выборке со скважинами его надо отличать. По этому полю ему задают меньший вес полем весов декластеризации.": 'Returns objects drawn on the section drawing to real coordinates. The horizontal coordinate of a vertex is read as the distance along the line (giving the plan X, Y), the height as the elevation Z = height / vex.\n\nThe line and vex come from the section definition - the same one the drawing was built with. The geometry comes out with a Z elevation in the real coordinate system.\n\nThis is how an object drawn on the section (an ore outline, a fault, a boundary) gets back into the plan and into 3D.\n\nThe tool works over ALL sections of the definition. The drawings lie on one canvas, spread apart by the offset, and an object returns to the line of the section in whose band it was drawn. The distance along the axis is measured from the start of its own section, and on another line it would point to the wrong place.\n\nThis closes the work with a pit or a quarry: a section is built along every wall, the geologist draws the layers on it from the orthophoto, and everything returns to plan onto its own wall.\n\nThe geometry type is preserved. A polygon returns as a vertical face: in 3D this is an area, while in plan it is a band on the section line with zero area, so for computations over it take the vertices.\n\n**Return as vertices** turns the returned lines and polygons into points carrying an elevation. This is needed when a contact corrected on the drawing goes back into the building of a surface: both kriging and Topo2Raster take observations as points. In kriging such a point pins the surface exactly at a zero nugget, in Topo2Raster it becomes a hard node.\n\n**Tag the source** adds an src field with the given value. A contact taken off a section is an interpretation rather than a measurement, and in a common sample with boreholes it has to be told apart: by this field it is given a smaller weight through the declustering weight field.',
    '  разрез «%s»: %d': '  section "%s": %d',
    'Разрезов в определении: %d. Объект возвращается на линию того разреза, в чьей полосе чертежа он нарисован.': 'Sections in the definition: %d. An object returns to the line of the section in whose band of the drawing it was drawn.',
    "Полигоны вернулись вертикальными площадями. В 3D это площадь, а в плане полоса на линии разреза с нулевой площадью. Для расчётов по ним берите вершины.": 'The polygons came back as vertical faces: in 3D this is an area, while in plan it is a band on the section line with zero area. For computations over them take the vertices.',
    "Геологический разрез по линии из набора поверхностей. Поверхности задаются списком и упорядочиваются сверху вниз (кровля, подошва, следующая кровля и так далее). Пласты строятся как полосы между соседними поверхностями, поэтому N поверхностей дают N-1 пластов.\n\nОдна поверхность это законный случай. Пластов не будет, а линия \nрельефа, рамка, оси и определение разреза построятся. С этого \nгеологический разрез обычно и начинается: профиль по ЦМР, поверх \nнего пересечения инструментом **4.05**, геология вниз рисуется \nвручную. Низ рамки в таком разрезе задавайте отметкой в \nдополнительных параметрах, иначе рамка обожмёт рельеф и рисовать \nпод ним будет негде.\n\nПо умолчанию порядок поверхностей берётся из дерева слоёв проекта (сверху вниз), совпадая с панелью слоёв. Снимите галочку **Порядок поверхностей из дерева слоёв проекта**, чтобы задать порядок вручную отметками в списке.\n\nПо умолчанию разрез строится по каждой линии слоя. Все разрезы попадают в один комплект слоёв и различаются полями **sec** (имя) и **sec_id**, поэтому подписи и фильтры делаются выражением по полю, а стили не назначаются заново. Имя берётся из поля линии, если оно задано, иначе нумеруется по порядку.\n\nНа чертеже разрезы разводятся раскладкой в общей чертёжной системе координат. Стопкой - у всех общий ноль расстояний, в ряд - общая отметка высоты, сеткой - и то и другое по строкам и столбцам. Шаг решётки берётся от самого крупного габарита плюс зазор, поэтому чертежи не пересекаются по построению. Вертикальный масштаб на весь прогон один, иначе разрезы были бы несопоставимы.\n\nВертикальный масштаб задаётся тремя способами. Отношение масштабов Г:В (1:N) - привычная для чертежа запись, вертикальный масштаб крупнее горизонтального в N раз. Множитель - то же число напрямую. Отношение габаритов чертежа - множитель подбирается так, чтобы ширина относилась к высоте как задано.\n\nДва выхода. Чертёж разреза - полигоны в осях расстояние вдоль линии и высота, с вертикальным преувеличением для макета и печати. Забор 3D - те же полосы как вертикальные стенки PolygonZ в реальных координатах, для просмотра в 3D Map View рядом с поверхностями. Забор раскладкой не смещается, он стоит в реальных координатах.\n\nПоверхности обычно получают кригингом (кровля, подошва пласта), а линию рисуют как обычный линейный слой. Расстояние и высота берутся в единицах карты. Свой кригинг инструмент не выполняет.\n\nСправочник пластов (слой проекта) - главный источник, когда задан. Имя и цвет каждого тела берутся из него по порядку залегания, а не из имён слоёв. Между кровлей и подошвой плагин находит тело в порядке справочника, поэтому межпластья названы верно, а там, где на разрезе показаны не все пласты, полоса помечается серой с перечнем пропущенного. Догадки по именам при этом отключаются.\n\nБез справочника полосы красятся по имени кровли своим детерминированным цветом, а межпластья остаются серыми. Тот же справочник подаётся в 4.02, и тогда полосы пластов и колонки скважин совпадают по цвету. Готовый стиль можно сохранить в .qml и дальше править штатными средствами QGIS.\n\n**Низ и верх рамки** задают её отметками, а не по данным. Чертёж часто продолжают вверх, чтобы вошли устья скважин, отметки уровня воды или подписи, которых нет среди самих поверхностей, и вниз - чтобы рамка была одинаковой на серии разрезов. Указанный верх ниже низа отвергается, иначе рамка вывернулась бы наизнанку.\n\n**Шаг отметок на осях** переводит подписи в ручной режим. По умолчанию отметки выбираются округлёнными числами по их количеству, и это удобно, пока рамка сама по данным. Когда рамка задана числами, подписи задают теми же числами. Шаг два от ста пятидесяти до ста семидесяти даёт ровно те отметки, которые нужны. Ноль возвращает автоматический выбор.": 'A geological cross-section along a line from a set of surfaces. The surfaces are given as a list and ordered top to bottom (roof, floor, next roof, and so on). Beds are built as bands between adjacent surfaces, so N surfaces give N-1 beds.\n\nBy default the surface order is taken from the project layer tree (top to bottom), matching the Layers panel. Uncheck **Surface order from the project layer tree** to set the order by hand with the marks in the list.\n\nThe bed reference (a project layer) is the primary source when set: the name and colour of each body come from it by the order of bedding, not from the layer names. Between a roof and a floor the plugin finds the body in the reference order, so interbeds are named correctly, and where not all beds are shown on the section the band is honestly marked grey with the list of what is missing. The name guessing is turned off then.\n\nWithout a reference the bands are coloured by the roof name with their own deterministic colour, and interbeds stay grey. The same reference goes into 4.02, and then the bed bands and the borehole columns match in colour. A ready style can be saved as .qml and edited further with the standard QGIS means.\n\nA single surface is a legitimate case: there will be no beds, but the terrain line, the frame, the axes and the section definition are built. A geological section usually starts exactly there: a profile over the DEM, intersections plotted on top of it with tool 4.05, and the geology drawn downwards by hand. In such a section set the frame bottom by elevation in the advanced parameters, otherwise the frame hugs the terrain and there is no room to draw below it.\n\n**The bottom and the top of the frame** set it by elevations rather than from the data. A drawing is often extended upwards so that collars, water levels or labels fit in, things that are not among the surfaces themselves, and downwards so that the frame is the same across a series of sections. A top below the bottom is rejected: the frame would be inside out.\n\n**Step of the elevation ticks** switches the labels to manual. By default the ticks are chosen as rounded numbers by their count, which is convenient while the frame follows the data. Once the frame is set in numbers, the labels are wanted in the same numbers: a step of two from a hundred and fifty to a hundred and seventy gives exactly the ticks one expects. Zero returns the automatic choice.',
    "Верх рамки, отметка (пусто = по данным)": 'Top of the frame, elevation (empty = from the data)',
    'Шаг отметок на осях (0 = по количеству выше)': 'Step of the elevation ticks (0 = by the count above)',
    'Верх рамки %.4g не выше низа %.4g: рамка вывернулась бы наизнанку.': 'The top of the frame %.4g is not above the bottom %.4g: the frame would be inside out.',
    "Отметки на осях с шагом %.4g, а не по количеству. Подписи выйдут теми же числами, какими задана рамка.": 'Elevation ticks with a step of %.4g rather than by count: the labels will come out in the same numbers the frame is set in.',
    "Проецирует объекты (точки, линии, полигоны) на разрез. Для каждой вершины горизонталь - расстояние вдоль линии до её проекции, высота - отметка из 3D-геометрии или из выбранного поля.\n\nЛиния и вертикальный масштаб берутся из определения разреза. Дальние объекты отсекаются коридором. Результат в тех же осях, что и чертёж разреза, кладётся поверх него.\n\nТак на разрез наносят аномалии, точки опробования, трассы, контуры - всё, что нужно увидеть в плоскости разреза.\n\nИнструмент работает по ВСЕМ разрезам определения, а не по первому. Каждый объект выносится на тот чертёж, к линии которого он попал в коридор, и в атрибутах остаются имя разреза и его номер - по ним результат делится на чертежи.\n\n**Выносить на все разрезы** снимает отбор по коридору. Объект ложится на каждый чертёж. Это нужно для линий самих створов и для объектов, общих на всю площадь, - по расстоянию они попадали бы только на свой разрез.\n\n**Сохранять имя и стиль исходного слоя** - две галочки для тех, кто уже настроил оформление в плане. Имя выхода строится от имени источника, а оформление берётся у самого слоя, а не из штатного стиля инструмента. Категорийный стиль ложится на разрез как есть, и легенда остаётся прежней.\n\nСтиль переносится, когда тип геометрии выхода совпадает с типом источника. Линия с отметкой Z даёт на разрезе точку, и линейное оформление на неё не встанет. Тогда остаётся штатный стиль, о чём сказано в журнале.": 'Projects objects (points, lines, polygons) onto the section. For each vertex the horizontal coordinate is the distance along the line to its projection, the height is the elevation from the 3D geometry or from a chosen field.\n\nThe line and the vertical scale come from the section definition. Distant objects are cut off by a corridor. The result is in the same axes as the section drawing and is placed on top of it.\n\nThis is how anomalies, sampling points, traces and outlines are placed on the section - anything to be seen in the section plane.\n\nThe tool works over ALL sections of the definition rather than the first one. Every object is projected onto the drawing whose line it fell within the corridor of, and the name of the section and its number stay in the attributes - the result is split into drawings by them.\n\n**Project onto every section** removes the corridor selection: an object lands on every drawing. This is needed for the section lines themselves and for objects common to the whole area - by distance they would reach only their own section.\n\n**Keep the name and the style of the source layer** are two checkboxes for those who have already set up the presentation in plan. The name of the output is built from the name of the source, and the presentation is taken from the layer itself rather than from the standard style of the tool. A categorised style lands on the section as it is, and the legend stays the same.\n\nThe style is carried over when the geometry type of the output matches that of the source. A line carrying a Z elevation gives a point on the section, and a line style will not fit it: in that case the standard style remains, which is reported in the log.',
    'Выносить на все разрезы (без отбора по коридору)': 'Project onto every section (no corridor selection)',
    "Коридор не применяется, объект выносится на каждый разрез. Так удобно для линий створов и общих для площади объектов.": 'The corridor is not applied: an object is projected onto every section. This suits the section lines themselves and objects common to the whole area.',
    'Разрез «%s»: вынесено %d, вне коридора %d.': 'Section "%s": projected %d, outside the corridor %d.',
    'Разрезов в определении: %d. Множитель vex первого: %.4g.': 'Sections in the definition: %d. The vex factor of the first one: %.4g.',
    'Сетка: %d на %d, всего %s ячеек при размере ячейки %.4g.': 'Grid: %d by %d, %s cells in all at a cell size of %.4g.',
    "Ячеек больше четырёх миллионов, а метод итерационный, поэтому счёт будет долгим. Увеличьте размер ячейки или ограничьте охват. Вдвое более крупная ячейка это вчетверо меньше работы.": 'More than four million cells. The method is iterative and the run will be long: raise the cell size or limit the extent. A cell twice as large means four times less work.',
    "Ординарный или простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет плюс структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\n**Модели вариограмм** и **Профиль из таблицы** позволяют взять подобранную вариограмму из обычного табличного слоя вместо полей окна. Вариограмма это знание о пласте, а не настройка программы. В таблице она сохраняется с проектом, попадает в репозиторий, переносится между машинами и правится в атрибутивной таблице QGIS.\n\nСтрока на структуру: profile, field, struct, model, sill, range, azimuth, anis, а также nugget, val_pct и val_cap, общие на весь профиль. Имя профиля можно не указывать, если в таблице он один. Негодная строка не прерывает расчёт. Она пропускается, а причина называется в журнале.\n\nКогда таблица подана, поля вариограммы в окне не читаются вовсе. Два источника одного и того же неизбежно разъезжаются, поэтому таблица главнее, и об этом сказано в журнал.\n\n**Ураганные пробы (отброшенные точки)** отдаёт выброшенное отдельным слоем: координаты, значение и причина - ниже или выше какой границы. Выход по умолчанию выключен, слой на каждый прогон не нужен.\n\nСмотреть их стоит. Отсев по перцентилю не отличает ошибку замера от настоящей аномалии, а решение это геологическое. Скопление отброшенных точек в одном месте обычно означает не брак, а неучтённое тело.\n\n**Поле простирания в точках** включает локальную анизотропию. У каждой пробы своё направление вытянутости, и карта следует структуре, а не одному азимуту на весь участок. Это нужно там, где рудные зоны или ореолы изгибаются.\n\nПростирание задаётся в градусах от севера и понимается как ось: 170 и 10 отличаются на двадцать градусов, а не на сто шестьдесят. Усреднение по соседям идёт осевым способом, через удвоенный угол. Обычное среднее дало бы здесь перпендикуляр к истине, и ошибка была бы незаметной. Карта вытянулась бы поперёк структуры и выглядела бы закономерной.\n\nВ каждой ячейке направление усредняется по тем же замерам, которые идут в расчёт, и вся система решается по одной модели. Разные модели для разных пар замеров сделали бы матрицу не положительно определённой, и решение развалилось бы.\n\nКоэффициент сжатия остаётся общим для участка, меняется только направление. Второй меняющийся параметр дал бы возможность подогнать карту под ожидание, а кросс-валидация этого не покажет.\n\nТам, где направления соседей расходятся, локальный поворот не применяется и работает общая модель. Направление, которого нет в данных, инструмент не придумывает.\n\nРезультат обязательно проверяйте кросс-валидацией на удержанной выборке. При неверном простирании кригинг вытянет аномалии вдоль ошибки.\n\n**Радиус поиска** 0 означает всю выборку, **размер ячейки** 0 - одну пятидесятую меньшей стороны охвата, **радиус корреляции** 0 - треть большей стороны. **Обрезать по контуру скважин** убирает экстраполяцию за пределы данных.\n\n**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Поверхность вдоль разлома рвётся, и изолинии по такому гриду рвутся сами.\n\nЛиния не обязана рассекать площадь насквозь. У затухающего разлома влияние огибает его конец, и поверхность выше конца смыкается. Сгущение изолиний у самого конца при этом нормально. Амплитуда там падает до нуля, и все промежуточные уровни укладываются в узкую полосу.\n\nБарьер проверяется точной геометрией, в сетку разлом не переводится. Поэтому косая линия не даёт ступенек по ячейкам, пустых ячеек вдоль разлома не возникает, а крыло у ячейки определяется само стороной, с которой лежит её центр. Отдельно делить площадь на блоки не нужно. Замер, стоящий точно на разломе, виден с обоих крыльев. Скважина на линии принадлежит обеим сторонам.\n\n**Приближение названо прямо.** По видимости отбираются только соседи, а ковариации между самими замерами остаются евклидовыми. Занулять их нельзя. Система кригинга потеряет положительную определённость и станет вырожденной. Именно из-за этого кригинг с разломами встречается редко, а часть пакетов от него отказалась в пользу минимальной кривизны. Ценой приближения служит то, что вблизи линии веса соседей рассчитаны без учёта разрыва между ними самими. На расстояниях порядка радиуса корреляции это заметно мало, на очень частой сети у самой линии может слегка занижать контраст.\n\nРазломы принимает и 1.02, и 1.04. В 1.02 барьер разрывает связи между узлами сетки, в 1.04 - режет готовые изолинии по линии.\n\n**Преобразование значения** логарифмирует данные перед кригингом. Нужно для величин с разбросом на порядки: коэффициент фильтрации, водопроводимость, содержания с длинным хвостом. Кригуется ln(Z), оценка возвращается через exp и является медианной. Вариограмму, наггет и среднее простого кригинга при этом задавайте в единицах ln. Стандартная ошибка пересчитывается в исходные единицы. Точки со значением ноль и ниже отбрасываются с предупреждением. Логарифм для них не определён.\n\n**Снять полиномиальный тренд** превращает расчёт в регрессию-кригинг. Тренд заданной степени снимается методом наименьших квадратов, кригуются остатки, после построения грида тренд добавляется к оценке обратно. Нужно там, где данные имеют явный уклон по площади и вариограмма из-за него не выходит на плато. Степень 1 это наклонная плоскость, 2 - квадратичная поверхность.\n\n**Дискретизация блока** работает только при включённом блочном кригинге. Ячейка мысленно разбивается на сетку точек N на N, и ковариации усредняются по ним, то есть оценивается среднее по блоку, а не значение в его центре. Четыре хватает почти всегда, большее N считается дольше, а точность растёт мало.\n\nЯчейка, запертая в складке разлома, не видит ни одного замера, и оценивать там не из чего. Такая ячейка берёт среднее по рассчитанным соседям. Сдвиг геометрии ограничен размером самого кармана, а карман мельче складки. Пропуск в гриде обошёлся бы дороже, потому что по нему рвутся изолинии, разваливаются пояса и искажаются объёмы. Количество запертых ячеек и ширина наибольшего кармана пишутся в журнал. Карманы шире двух ячеек означают, что линия проведена слишком извилисто для выбранного размера ячейки.\n\n**Сгладить грид (Гаусс)** применяется к готовому гриду и не меняет самой оценки. Радиус задаётся в ячейках. Это оформление карты, а не уточнение модели. Пробы после сглаживания воспроизводятся неточно. При блочном кригинге обычно не нужно, там усреднение по блоку уже сгладило поверхность.": 'Ordinary or simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget plus structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\n**Variogram models** and **Profile from the table** let a fitted variogram be taken from an ordinary table layer instead of the fields of the dialog. A variogram is knowledge about the bed rather than a setting of the program: in a table it travels with the project, goes into the repository, moves between machines and is edited in the QGIS attribute table.\n\nOne row per structure: profile, field, struct, model, sill, range, azimuth, anis, plus nugget, val_pct and val_cap which are common to the whole profile. The profile name may be omitted when the table holds only one. A bad row does not take the run down: it is skipped and the reason is named in the log.\n\nWhen a table is supplied, the variogram fields in the dialog are not read at all. Two sources of the same thing inevitably drift apart, so the table outranks them and the log says so.\n\n**Outliers (the discarded points)** gives what was thrown away as a separate layer: the coordinates, the value and the reason - below or above which bound. The output is off by default.\n\nThey are worth looking at: percentile trimming does not tell a measurement error from a genuine anomaly, and that decision is a geological one. A cluster of discarded points in one place usually means an unaccounted body rather than bad data.\n\n**Strike field in the points** switches on local anisotropy: every sample carries its own direction of elongation, and the map follows the structure rather than a single azimuth over the whole area.\n\nThe strike is given in degrees from north and is understood as an axis: 170 and 10 differ by twenty degrees, not by a hundred and sixty. Averaging over the neighbours is axial, through the doubled angle. A plain mean would give the perpendicular to the truth, and the error would be a quiet one: the map would stretch across the structure and look perfectly regular.\n\nIn every cell the direction is averaged over the same measurements that go into the computation, and the whole system is solved with one model. Different models for different pairs would make the matrix not positive definite.\n\nThe anisotropy ratio stays common to the area: only the direction varies. A second varying parameter would make it possible to fit the map to expectation, and cross-validation would not show it.\n\nWhere the directions of the neighbours disagree, no local rotation is applied and the global model works. Always check the result by cross-validation on a held-out sample: with a wrong strike the kriging will obediently stretch the anomalies along the error.\n\n**Search radius** 0 means the whole sample, **cell size** 0 means one fiftieth of the shorter side of the extent, **correlation range** 0 means a third of the longer side. **Clipping to the well hull** removes extrapolation beyond the data.\n\n**Faults** are supplied as lines and act as barriers of influence: a measurement whose segment to the cell crosses the line does not enter the sample. The surface breaks along the fault, and isolines over such a grid break by themselves.\n\nThe line need not cut across the area. For a dying fault the influence goes round its end, and above the end the surface closes up. A crowding of isolines right at the end is normal: the throw falls to zero there, and all intermediate levels fit into a narrow strip.\n\nThe barrier is tested by exact geometry and the fault is never turned into cells. So a slanted line produces no steps along cell edges, no empty cells appear along the fault, and the wing of a cell follows by itself from the side its centre lies on. There is no need to split the area into blocks. A measurement standing exactly on the fault is visible from both wings: a borehole on the line belongs to both sides.\n\n**The approximation is named plainly.** Only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed: the kriging system would lose positive definiteness and become singular. That is exactly why kriging with faults is rare, and part of the packages dropped it in favour of minimum curvature. The price of the approximation is that near the line the weights of the neighbours are computed without regard for the break between the neighbours themselves. At distances of the order of the correlation range this matters little, on a very dense network right at the line it can slightly lower the contrast.\n\nFaults are accepted by 1.02 and 1.04 as well. In 1.02 the barrier cuts the links between grid nodes, in 1.04 it cuts ready isolines along the line.\n\n**Value transform** takes the logarithm of the data before kriging. It is needed for quantities spread over orders of magnitude: hydraulic conductivity, transmissivity, grades with a long tail. ln(Z) is kriged and the estimate is returned through exp, which makes it a median estimate. The variogram, the nugget and the simple-kriging mean must then be given in ln units. The standard error is converted back to the original units. Points with a value of zero or below are dropped with a warning: the logarithm is not defined for them.\n\n**Remove a polynomial trend** turns the run into regression kriging. A trend of the given degree is removed by least squares, the residuals are kriged, and after the grid is built the trend is added back to the estimate. It is needed where the data have a clear slope across the area and the variogram does not reach a sill because of it. Degree 1 is a tilted plane, degree 2 a quadratic surface.\n\n**Block discretisation** works only with block kriging switched on. The cell is mentally split into an N by N set of points and the covariances are averaged over them, so what is estimated is the mean over the block rather than the value at its centre. Four is almost always enough, a larger N takes longer while the accuracy grows little.\n\nA cell locked in a fold of a fault sees not a single measurement, and there is nothing to estimate from there. Such a cell takes the mean over the computed neighbours: the shift of the geometry is bounded by the size of the pocket itself, and the pocket is finer than the fold. A hole in the grid would cost more, isolines break over it, belts fall apart and volumes come out wrong. The number of locked cells and the width of the largest pocket are written to the log: pockets wider than two cells mean the line has been drawn too sinuously for the chosen cell size.\n\n**Smooth the grid (Gaussian)** is applied to the finished grid and does not change the estimate itself. The radius is given in cells. It is cosmetics for the map rather than an improvement of the model: after smoothing the samples are no longer honoured exactly. With block kriging it is usually not needed, the averaging over the block has already smoothed the surface.',
    'Поле простирания в точках, градусы от севера (локальная анизотропия)': 'Strike field in the points, degrees from north (local anisotropy)',
    'Поле простирания «%s» в слое не найдено.': 'The strike field "%s" is not in the layer.',
    'Простирание прочитано по %d объектам, а замеров %d: поле не применяется. Так бывает после отсева ураганных проб.': 'The strike was read over %d features while there are %d measurements: the field is not applied. This happens after outlier trimming.',
    'Локальная анизотропия по полю «%s»: значений %d из %d. Простирание усредняется осевым способом по соседям ячейки, коэффициент сжатия остаётся общим для участка.': 'Local anisotropy from the field "%s": %d values out of %d. The strike is averaged axially over the neighbours of a cell, while the anisotropy ratio stays common to the area.',
    'Граней выпало из покрытия: %d без репрезентативной точки (площадь %.4g), %d с выборкой на nodata (площадь %.4g). В покрытии останутся дыры этой площади. Чаще всего это мелкая грань в тройном узле у края маски или у разлома.': 'Faces dropped from the coverage: %d without a representative point (area %.4g), %d sampling nodata (area %.4g). Holes of that area will remain in the coverage. Most often this is a small face at a triple junction near the edge of the mask or a fault.',
    'Ураганные пробы (отброшенные точки)': 'Outliers (the discarded points)',
    'Ураганные пробы · %s': 'Outliers · %s',
    "Отброшенные пробы отданы слоем: %d точек с причиной. Посмотрите их на карте. Отсев по перцентилю не отличает ошибку замера от настоящей аномалии.": 'The discarded samples are given as a layer: %d points with a reason. Look at them on the map: percentile trimming does not tell a measurement error from a genuine anomaly.',
    "Возвращает объекты, нарисованные на чертеже разреза, в реальные координаты. Горизонтальная координата вершины читается как расстояние вдоль линии (даёт план X, Y), высота - как отметка Z = высота / vex.\n\nЛиния и vex берутся из определения разреза - того же, по которому строился чертёж. Геометрия выходит с отметкой Z в реальной системе координат.\n\nТак нарисованный на разрезе объект (контур залежи, нарушение, граница) попадает обратно в план и в 3D.\n\n**Отдавать вершинами** превращает возвращённые линии и полигоны в точки с отметкой. Это нужно, когда контакт, поправленный на чертеже, идёт обратно в построение поверхности. И кригинг, и Topo2Raster принимают наблюдения точками. В кригинге такая точка закрепляет поверхность точно при нулевом наггете, в Topo2Raster становится жёстким узлом.\n\n**Пометить источник** дописывает поле src с заданным значением. Контакт, снятый с разреза, это интерпретация, а не замер, и в общей выборке со скважинами его надо отличать. По этому полю ему задают меньший вес полем весов декластеризации.": 'Returns objects drawn on the section drawing to real coordinates. The horizontal coordinate of a vertex is read as the distance along the line (giving the plan X, Y), the height as the elevation Z = height / vex.\n\nThe line and vex come from the section definition - the same one the drawing was built with. The geometry comes out with a Z elevation in the real coordinate system.\n\nThis is how an object drawn on the section (an ore outline, a fault, a boundary) gets back into the plan and into 3D.\n\n**Return as vertices** turns the returned lines and polygons into points carrying an elevation. This is needed when a contact corrected on the drawing goes back into the building of a surface: both kriging and Topo2Raster take observations as points. In kriging such a point pins the surface exactly at a zero nugget, in Topo2Raster it becomes a hard node.\n\n**Tag the source** adds an src field with the given value. A contact taken off a section is an interpretation rather than a measurement, and in a common sample with boreholes it has to be told apart: by this field it is given a smaller weight through the declustering weight field.',
    '%s не задан, взят из манифеста модели: «%s».': '%s is not given, taken from the model manifest: "%s".',
    'Слой устий': 'The collar layer',
    'Слой интервалов': 'The interval layer',
    'Слой инклинометрии': 'The inclinometry layer',
    'Поверхности не заданы, взяты из манифеста модели по роли «контакт тела»: %d слоёв, порядок из дерева слоёв.': 'No surfaces are given, they are taken from the model manifest by the role of a body contact: %d layers, the order comes from the layer tree.',
    'Нужна хотя бы одна поверхность. Задайте их списком или разметьте проект инструментом 5.05 «Манифест модели».': 'At least one surface is required. Give them as a list or mark up the project with 5.05 Model manifest.',
    'Отдавать вершинами (точки с отметкой)': 'Return as vertices (points carrying an elevation)',
    "Пометить источник в поле src (пусто = не помечать)": 'Tag the source in the src field (empty = do not tag)',
    "Отданы вершинами. Полученные точки с отметкой годятся как наблюдения контакта. В кригинге они закрепляют поверхность точно при нулевом наггете, в Topo2Raster идут жёсткими узлами.": 'Returned as vertices: the resulting points with elevations serve as observations of a contact. In kriging they pin the surface exactly at a zero nugget, in Topo2Raster they go in as hard nodes.',
    "Источник помечен в поле src значением «%s». Контакт с разреза это интерпретация, а не замер. В общей выборке ему задают меньший вес полем весов.": 'The source is tagged in the src field with "%s". A contact taken off a section is an interpretation rather than a measurement: in a common sample it is reasonable to give it a smaller weight through the weight field.',
    'Расчёт только внутри маски: %.0f%% ячеек из рамки, остальные сразу nodata.': 'Computed inside the mask only: %.0f%% of the cells of the extent, the rest go straight to nodata.',
    "Скользящий контроль (leave-one-out) для метода гридирования, кригинга или минимальной кривизны. Точка по очереди исключается. Её значение предсказывается методом по остальным и сравнивается с фактом, а по накопленным ошибкам считаются ME (смещение), MAE, RMSE и R. Это объективная оценка метода и способ сравнить методы между собой.\n\nКак в Surfer, проверку можно сузить. Случайная выборка из N точек считается быстрее на больших данных, подобласть отсекается фильтром по охвату и по значению. Буфер исключения убирает из оценки соседей в прямоугольнике вокруг проверяемой точки. Без него в сгущённом кластере оценка просто повторяет ближайшего соседа.\n\nВыходы: слой точек с ошибками и HTML-отчёт (график оценка/факт, гистограмма, метрики). Для минимальной кривизны переоценка идёт с тёплого старта от полного решения, поэтому каждая точка считается быстро. На очень больших выборках всё же уменьшайте N.\n\n**Модели вариограмм** и **Профиль из таблицы** задают вариограмму для кригинга в сравнении. Без таблицы кригинг считается с умолчаниями, а они выбраны безопасными, а не подобранными. Сравнивать с ними другие методы можно, но выводы о самом кригинге по такому прогону делать рано.": 'Leave-one-out cross-validation for a gridding method - kriging or minimum curvature. Each validation point is removed in turn, its value is predicted by the method from the rest and compared with the fact. From the errors it computes ME (bias), MAE, RMSE and R - an objective quality measure for the method and a way to compare methods.\n\nLike in Surfer: you can validate a random subset of N points (faster on large data), restrict validation to a subarea (extent and value filters) and set an exclusion buffer - neighbouring points in a rectangle around the validation point are left out of its estimate (needed for dense clusters, otherwise the estimate just repeats a neighbour).\n\nOutputs: an error point layer and an HTML report (estimate-vs-fact plot, histogram, metrics). For minimum curvature each re-estimate warm-starts from the full solution, so a point is fast to compute, but reduce N on very large samples.\n\n**Variogram models** and **Profile from the table** set the variogram for the kriging in the comparison. Without a table the kriging runs on defaults, and those are chosen to be safe rather than fitted: other methods can be compared against them, but conclusions about kriging itself would be premature on such a run.',
    "Профиль из таблицы (пусто = умолчания)": 'Profile from the table (empty = defaults)',
    "Проецирует объекты (точки, линии, полигоны) на разрез. Для каждой вершины горизонталь - расстояние вдоль линии до её проекции, высота - отметка из 3D-геометрии или из выбранного поля.\n\nЛиния и вертикальный масштаб берутся из определения разреза. Дальние объекты отсекаются коридором. Результат в тех же осях, что и чертёж разреза, кладётся поверх него.\n\nТак на разрез наносят аномалии, точки опробования, трассы, контуры - всё, что нужно увидеть в плоскости разреза.\n\n**Сохранять имя и стиль исходного слоя** - две галочки для тех, кто уже настроил оформление в плане. Имя выхода строится от имени источника, а оформление берётся у самого слоя, а не из штатного стиля инструмента. Категорийный стиль ложится на разрез как есть, и легенда остаётся прежней.\n\nСтиль переносится, когда тип геометрии выхода совпадает с типом источника. Линия с отметкой Z даёт на разрезе точку, и линейное оформление на неё не встанет. Тогда остаётся штатный стиль, о чём сказано в журнале.": 'Projects objects (points, lines, polygons) onto the section. For each vertex the horizontal coordinate is the distance along the line to its projection, the height is the elevation from the 3D geometry or from a chosen field.\n\nThe line and the vertical scale come from the section definition. Distant objects are cut off by a corridor. The result is in the same axes as the section drawing and is placed on top of it.\n\nThis is how anomalies, sampling points, traces and outlines are placed on the section - anything to be seen in the section plane.\n\n**Keep the name and the style of the source layer** are two checkboxes for those who have already set up the presentation in plan. The name of the output is built from the name of the source, and the presentation is taken from the layer itself rather than from the standard style of the tool. A categorised style lands on the section as it is, and the legend stays the same.\n\nThe style is carried over when the geometry type of the output matches that of the source. A line carrying a Z elevation gives a point on the section, and a line style will not fit it: in that case the standard style remains, which is reported in the log.',
    "Стиль исходного слоя не подходит выходу, другой тип геометрии. Остаётся штатный стиль.": 'The style of the source layer does not fit the output: a different geometry type. The standard style remains.',
    "Стиль переносится только со слоя проекта. Источник им не является, остаётся штатный стиль.": 'The style is carried over only from a project layer: the source is not one, the standard style remains.',
    'Нужны устья collar.': 'Collars are required.',
    "Интервалы не заданы. На чертёж идут стволы и подписи, скважин %d.": 'No intervals are given: the drawing receives the holes and the labels, %d holes.',
    'Без интервалов длину ствола задаёт только забой eoh. Скважин без забоя: %d, они пропущены.': 'Without intervals the length of a hole is set by the end of hole depth alone. Holes without it: %d, they are skipped.',
    "Наклонных стволов %d, наибольшее смещение забоя по горизонтали %.1f ед. карты. На чертеже отметки растянуты в %.4g раз, а расстояние вдоль линии нет, поэтому наклон визуально сжимается во столько же. Смотрите числа, а не рисунок.": 'Inclined holes %d, the largest horizontal displacement of the bottom is %.1f map units. On the drawing the elevations are stretched %.4g times while the distance along the line is not, so the inclination is visually compressed by the same factor: read the numbers rather than trust the eye.',
    "Кладёт скважины на чертежи разрезов из пары слоёв модели бурения: устья collar (hole_id, z, eoh, точки) и таблица интервалов interval (hole_id, from, to, code, глубины по стволу от устья). Третья таблица, **инклинометрия**, необязательна. Без неё скважина считается вертикальной.\n\nИнклинометрия задаёт ось замерами: скважина, глубина по стволу, азимут от севера, зенитный угол от вертикали. Ось строится методом минимальной кривизны - между соседними замерами ствол считается дугой окружности, а не ломаной. Касательный метод при редких замерах уводит забой на десятки метров.\n\nС инклинометрией меняются три вещи. Интервалы выносятся вдоль оси, поэтому кровля и подошва пласта стоят на разных расстояниях по разрезу. Ствол выходит ломаной, а не отрезком. Отбор по коридору идёт по всей оси, а не по устью. Скважина с далёким устьем, но забоем у самой линии, иначе потерялась бы. Демонстрационный набор с наклонными скважинами выдаёт 4.10.\n\nТакую пару выдают «Пример для разреза» и выгрузка из Геоконструктора. Поля обеих таблиц находятся сами по ожидаемым именам, выбор полей спрятан в дополнительные параметры.\n\nЛинии, вертикальный масштаб и раскладка берутся из определения разреза, которое выдаёт «Разрез по линии». Один прогон кладёт колонки сразу на все чертежи, каждая скважина попадает на все разрезы, к которым она ближе коридора. Глубины переводятся в отметки вычитанием из z.\n\nЧитатель терпимый: пустые глубины пропускаются, перепутанные from и to меняются местами, перехлёсты и интервалы за забоем рисуются как есть, всё пропущенное считается и выводится сводкой в журнал. Прочие колонки таблицы интервалов едут в атрибуты как есть.\n\nПодпись устья берётся из поля number (или name, label), а без него из hole_id. Поле можно указать в дополнительных параметрах.\n\nПо умолчанию колонки обрезаются рамкой чертежа zmin и zmax из определения: интервал на кромке подрезается, интервал целиком за рамкой пропускается, ствол и подпись зажимаются рамкой. Допуск в дополнительных параметрах расширяет рамку, галочка выключает обрезку совсем. В атрибутах ztop и zbot остаются настоящие отметки интервала, обрезается только геометрия.\n\nЧертёж разреза - необязательный вход с полигонами полос из 4.01: колонки режутся по верхней и нижней огибающей полос в своей позиции, скважины не выходят за чертёж. Колонка за краем полос этим входом не режется, там работает рамка.\n\nЦвет интервала берётся из справочника пластов (слоя проекта) по коду пласта. Тот же справочник подаётся в 4.01, поэтому колонки скважин и полосы пластов совпадают по цвету, а порядок категорий в легенде идёт по залеганию. Коды вне справочника сохраняют свой детерминированный цвет. Без справочника всё работает как раньше.\n\nПодписи содержаний вешаются на слой **Якоря подписей интервалов**: точка посередине каждого интервала со всеми его атрибутами. На тонких полосах интервалов движок подписей размещает текст плохо и на густой сети всё слипается, на точках размещение штатное. Составная подпись собирается обычным выражением по полям интервала.": 'Places boreholes onto section drawings from a drilling-model pair: collars (hole_id, z, end of hole) and the interval table (hole_id, from, to, code). Every borehole lands on every drawing of the definition, depths become elevations, the interval columns go into the attributes as is.\n\nThe collar label comes from the number field (or name, label), and without it from hole_id. The field can be set in the advanced parameters.\n\nBy default the columns are clipped by the drawing frame zmin and zmax from the definition: an interval on the edge is trimmed, an interval entirely beyond the frame is skipped, the trace and the label are clamped by the frame. The tolerance in the advanced parameters widens the frame, the checkbox turns clipping off. The ztop and zbot attributes keep the true interval elevations, only the geometry is clipped.\n\nThe section drawing is an optional input with the band polygons from 4.01: the columns are cut by the upper and lower envelope of the bands at their own position, so boreholes do not stick out of the drawing. A column beyond the bands is not cut by this input, the frame works there.\n\nThe interval colour comes from the bed reference (a project layer) by the bed code. The same reference goes into 4.01, so the borehole columns and the bed bands match in colour, and the order of the legend categories follows the bedding. Codes outside the reference keep their own deterministic colour. Without a reference everything works as before.\n\nLabels of grades are attached to the **Label anchors of intervals** layer: a point in the middle of every interval with all of its attributes. On thin interval bands the labelling engine places text poorly and on a dense network everything sticks together, on points the placement is regular. A composite label is assembled by an ordinary expression over the interval fields.\n\nA third table, **inclinometry**, is optional: without it a hole is treated as vertical, as before.\n\nInclinometry defines the axis by survey stations: hole, measured depth along the hole, azimuth from north, zenith angle from the vertical. The axis is built by the minimum curvature method - between two stations the hole is taken as an arc of a circle rather than a straight leg: with sparse stations the tangential method carries the bottom tens of metres away.\n\nInclinometry changes three things. The intervals are carried along the axis, so the roof and the floor of a bed stand at different distances along the section. The hole comes out as a polyline rather than a segment. The corridor selection runs over the whole axis rather than over the collar: a hole with a distant collar but a bottom close to the line would otherwise be lost. A demonstration set with inclined holes is produced by 4.10.\n\n',
    'Инклинометрия (survey, таблица)': 'Inclinometry (survey, table)',
    'Инклинометрия survey (таблица)': 'Inclinometry survey (table)',
    'Инклинометрия survey (демо)': 'Inclinometry survey (demo)',
    'Поле идентификатора скважины, инклинометрия': 'Hole identifier field, inclinometry',
    'Поле глубины замера по стволу (обычно md)': 'Field of the measured depth along the hole (usually md)',
    'Поле азимута ствола, градусы от севера': 'Field of the hole azimuth, degrees from north',
    'Поле зенитного угла, 0 = вертикаль': 'Field of the zenith angle, 0 = vertical',
    'В таблице инклинометрии не найдены поля: %s. Укажите их явно.': 'The inclinometry table lacks the fields: %s. Point at them explicitly.',
    'Инклинометрия: скважин с замерами %d, замеров принято %d. Ось строится методом минимальной кривизны, интервалы выносятся вдоль неё, отбор по коридору идёт по всей оси.': 'Inclinometry: holes with survey data %d, stations accepted %d. The axis is built by the minimum curvature method, the intervals are carried along it, and the corridor selection runs over the whole axis.',
    'Инклинометрия: каждая третья скважина наклонная, зенит от 15 до 40 градусов с набором по стволу. Подайте таблицу в 4.02, и интервалы лягут вдоль оси, а ствол выйдет ломаной.': 'Inclinometry: every third hole is inclined, the zenith angle runs from 15 to 40 degrees with a build-up along the hole. Feed the table into 4.02 and the intervals will lie along the axis while the hole comes out as a polyline.',
    'Таблица моделей не открылась как слой - записать не удалось.': 'The table of models did not open as a layer, writing failed.',
    'Модель записана новой таблицей: профиль «%s», структур %d. Дальше указывайте её в поле «Дописать в таблицу моделей», и новых слоёв не появится.': 'The model is written as a new table: profile "%s", structures %d. From now on point at it in "Append to the table of models" and no new layers will appear.',
    "Дописать в таблицу моделей (пусто = новая таблица)": 'Append to the table of models (empty = a new table)',
    'Модель вариограммы (новая таблица)': 'Variogram model (new table)',
    'Модель никуда не записана. Укажите существующую таблицу в поле «Дописать в таблицу моделей» либо включите выход «Модель вариограммы», чтобы создать её впервые.': 'The model has not been written anywhere. Point at an existing table in "Append to the table of models", or switch on the "Variogram model" output to create one for the first time.',
    "Даёт немым линиям профиль по горизонталям, которые к ним примыкают. У бровки в топографическом чертеже своей отметки нет, но горизонтали по нормативу доводятся до линии описания объекта с формированием узловых точек. Каждая такая точка несёт отметку своей горизонтали, и по ним восстанавливается профиль всей линии - переменная отметка из самих данных, а не одна на весь объект.\n\nБерутся два вида встреч: пересечение с горизонталью насквозь и конец горизонтали в допуске от линии (узловая точка примыкания). Между точками отметка интерполируется по дуге линии, за крайними держится постоянной. Экстраполировать уклон вдоль бровки опасно, он часто меняется.\n\nЛиния на выходе идёт **сверху вниз по склону**: первая вершина выше последней. Направление одно на весь слой, поэтому стрелку падения ставят стилем, маркером по линии, и рисовать её отдельным слоем не нужно. У линии с равными концами решает общее падение по ходу, а у кольца полигона порядок не меняется. Там он различает внешнее и внутреннее.\n\nЕсли высотные отметки и горизонтали лежат на одной линии и спорят между собой, инструмент пишет об этом в журнал: сколько проб сравнил, медиану и наибольшее расхождение. Причина обычно одна из двух. Либо в исходных данных остались обрезки изолиний у самого контура, и отметка приходит не от того места - устраняется чисткой топологии. Либо это разные объекты на одной линии. У врезанной дороги точки описывают полотно, а горизонтали землю вокруг, и подавать надо что-то одно.\n\n**Сохранять исходную геометрию** возвращает полигон полигоном. Кольца профилируются порознь и собираются обратно, внешнее остаётся внешним, внутренние внутренними. Без галки полигон выходит своими кольцами в виде линий - именно линии принимает 2.03 как структурные, поэтому по умолчанию она снята.\n\nИмя выходного слоя берётся от исходного: «Бровки» дают «Бровки с Z», немые линии «Бровки: немые». В дереве проекта видно, откуда слой взялся.\n\nЗачем: выход подаётся стороной формы в **Верх форм** или **Низ форм** инструмента 2.03 Topo2Raster. Вместе с 2.14 это закрывает площадные карьеры, выемки, насыпи и отвалы в топопланах. Горизонтали внутри них по нормативу не описываются, и бровки с подошвами - единственный источник рельефа там.\n\nМетод работает ровно настолько, насколько комплект топологически согласован. Если горизонтали до линии не доведены, линия остаётся немой и уходит в отдельный слой с причиной. Количество опорных точек пишется в атрибут n_samples и в журнал - по нему сразу видно, годится ли комплект.\n\n**Полигоны** профилируются по своим кольцам. Контур площадки или дороги это та же ломаная, только замкнутая. Внутренние кольца обрабатываются наравне с внешним.\n\nУ кольца дуговая координата циклическая, и отметка между последней и первой пробой идёт через замыкание. Держать за крайними пробами постоянную отметку, как у открытой линии, значило бы оставить ступень ровно там, где контур смыкается сам с собой.\n\nВыходят кольца линиями с отметками. Именно их принимает 2.03 как структурные, и собирать их обратно в полигон незачем.\n\nИнструмент предупреждает, если у контура отметка почти постоянна. Разброс меньше половины сечения горизонталей похож на спланированную площадку, у которой контур задуман горизонтальным. Расчёт при этом не меняется, решает человек.\n\n**Высотные отметки** подаются вторым источником, рядом с горизонталями. Топоплан из Автокада часто приходит без Z у бровок и откосов, а отметки на нём есть отдельными точками. Точка линию не пересекает, поэтому встречей считается близость. Точка не дальше допуска примыкания даёт опорную отметку на своей дуговой координате.\n\n**Привязка к существующей вершине** решает, добавлять ли вершину. Если вершина уже стоит рядом со встречей, новая не добавляется, а сама встреча переносится на неё. Отметка встанет в вершину точно, а лишних узлов на линии не прибавится. Если ближайшая вершина дальше, вершина вставляется. Ноль означает тот же допуск, что и для примыкания.\n\n**Наименьший шаг вставки вершин** прореживает добавленные узлы. Две вставки подряд не ближе заданного расстояния. На густых горизонталях без этого линия обрастает узлами гуще, чем нужно рельефу. Проба, которой не досталось вершины, не пропадает. Профиль считается по всему ряду проб, и соседние вершины к ней тянутся. Ноль отключает прореживание.": 'Gives mute lines a profile from the contours that adjoin them. A crest in a topographic drawing carries no elevation of its own, but the standard requires contours to be brought up to the object line with node points formed. Every such point carries the elevation of its contour, and from them the profile of the whole line is recovered - a varying elevation out of the data itself rather than one value per object.\n\nTwo kinds of meetings are taken: a through intersection with a contour, and a contour end within the tolerance of the line (an adjoining node point). Between the points the elevation is interpolated along the arc of the line, beyond the extreme points it is held constant: extrapolating the gradient along a crest is unsafe, it often breaks.\n\nThe line in the output runs **downhill**: the first vertex is higher than the last. The direction is the same over the whole layer, so the arrow of the fall is put by a style, with a marker along the line, and there is no need to draw it as a separate layer. For a line with equal ends the overall drop along the way decides, and the order of a polygon ring is not touched: there it tells the exterior from the interior.\n\nIf the spot heights and the contours lie on the same line and disagree with each other, the tool writes about it in the log: how many samples it compared, the median and the largest discrepancy. The cause is usually one of two. Either scraps of contours are left at the very outline in the source data and the elevation comes from the wrong place - that is cured by cleaning the topology. Or these are different objects on one line: on a road cut into a slope the points describe the roadbed and the contours the ground around it, and one of them has to be supplied.\n\n**Keeping the original geometry** returns a polygon as a polygon: the rings are profiled separately and assembled back, the exterior stays exterior and the interior ones interior. Without the box a polygon comes out as its rings in the form of lines - it is lines that 2.03 takes as structural, and that is why the box is off by default.\n\nThe name of the output layer is taken from the source one: Breaklines gives Breaklines with Z, and the mute lines Breaklines: mute. In the tree of the project it is visible where the layer came from.\n\nWhy: the output goes as a form side into the **Top of forms** or **Bottom of forms** of 2.03 Topo2Raster. Together with 2.14 this closes areal quarries, cuts, fills and dumps in topographic plans: contours inside them are not described by the standard, and crests with toes are the only source of terrain there.\n\nThe method works exactly as far as the deliverable is topologically consistent: if the contours are not brought up to the line, the line stays mute and goes into a separate layer with the reason. The number of support points is written into the n_samples attribute and into the log - it shows at once whether the deliverable is fit.\n\n**Polygons** are profiled by their rings: the outline of a site or a road is the same polyline, only closed. Inner rings are handled on a par with the outer one.\n\nOn a ring the arc coordinate is cyclic, and the elevation runs from the last control point to the first across the closure. Holding a constant elevation beyond the outermost points, as on an open line, would leave a step exactly where the outline closes on itself.\n\nThe rings come out as lines with elevations: that is what 2.03 takes as breaklines, and there is no point in assembling them back into a polygon.\n\nThe tool warns when the elevation along an outline is almost constant: a spread of less than half the contour interval looks like a levelled site whose outline is meant to be horizontal. The computation is not changed by this, the decision stays with a human.\n\n**Spot heights** come in as a second source alongside the contours. A plan out of AutoCAD often carries no Z on the breaks and slopes, while the elevations are there as separate points. A point does not cross the line, so a meeting is a matter of proximity: a point no farther than the abutment tolerance gives a control elevation at its arc position.\n\n**Snap to an existing vertex** decides whether to add a vertex. If a vertex already stands near a meeting, no new one is added and the meeting itself moves onto it: the elevation lands in the vertex exactly and the line does not swell with extra nodes. If the nearest vertex is farther away, a vertex is inserted. Zero means the same tolerance as for abutment.\n\n**Smallest step for inserting vertices** thins the added nodes: two insertions in a row are no closer than the given distance. On dense contours the line would otherwise grow more nodes than the relief needs. A control point that gets no vertex is not lost: the profile is computed over the whole series and the neighbouring vertices are drawn towards it. Zero switches the thinning off.',
    'Линии и полигоны без отметок (бровки, подошвы, контуры)': 'Lines and polygons without elevations (breaks, toes, outlines)',
    "Замкнутых контуров: %d. У кольца отметка идёт по кругу, между последней и первой пробой через замыкание, поэтому ступени на стыке не возникает. Кольца выходят линиями с отметками. Именно их принимает 2.03 как структурные.": 'Closed outlines: %d. On a ring the elevation runs round the loop, from the last control point to the first across the closure, so no step appears at the seam. The rings come out as lines with elevations: that is what 2.03 takes as breaklines.',
    'Контуров с почти постоянной отметкой: %d (разброс меньше половины сечения %.4g). Похоже на спланированную площадку, у которой контур задуман горизонтальным. Проверьте, нужен ли ей переменный профиль.': 'Outlines with an almost constant elevation: %d (the spread is less than half the interval %.4g). This looks like a levelled site whose outline is meant to be horizontal. Check whether it needs a varying profile at all.',
    "Строит изотропную экспериментальную полувариограмму по точкам. Облако пар усредняется по шагам расстояния. По ней видна структура данных, и наггет с радиусом берутся с графика, а не угадываются.\n\n**Поле группировки** необязательно. Для каждого значения поля строится своя кривая, и тогда видно, одна ли структура у совокупностей разной плотности, у поверхностной и подземной разведки.\n\nПодбор модели идёт по умолчанию и даёт наггет C0, вклад C, радиус a и саму модель. Сохраните их в профиль полем «Сохранить профиль под именем» и подставьте в «2D Kriging». Уже заданную модель можно наложить поверх облака и сравнить с ним.\n\nHTML-отчёт открывается в просмотрщике результатов: точки по шагам, модель и подобранная кривая, линия дисперсии данных. Необязательный слой-таблица несёт расстояние, γ(h) и количество пар, чтобы строить в самом QGIS.\n\n**Устойчивая оценка (Кресси-Хокинса)** гасит выбросы. Обычная оценка Матерона возводит разность пары в квадрат, поэтому одна ураганная проба задирает весь шаг, в который она попала. Включайте, когда точки по шагам скачут без видимой причины, а в данных есть отдельные резко выделяющиеся значения.\n\n**Ураганные пробы: перцентиль обрезки** отсекает хвосты распределения до расчёта. Единица означает по одному проценту с каждого края, ноль выключает. Флажок **Срезать к границе** меняет способ. Вместо удаления точки её значение приравнивается к границе интервала. Удаляют там, где выброс это ошибка замера, срезают там, где значение реально, но его влияние надо ограничить.\n\n**Минимум точек в группе** работает вместе с полем группировки. Задаётся в процентах от выборки, но не ниже тридцати точек, потому что вариограмма по десятку пар это шум, а не структура. Группы меньше порога пропускаются, их список уходит в журнал.\n\n**Дописать в таблицу моделей** указывает таблицу, куда лечь результату. Строки этого профиля заменяются новыми, чужие не трогаются, и повторный подбор именно заменяет строки, а не добавляет вторые. Иначе в таблице копились бы дубликаты, и какая из них свежая, было бы не видно. Без указанной таблицы результат уходит новым слоем **Модель вариограммы**, строка на структуру, поля те же, что читает 2D Kriging.": 'Builds an isotropic experimental semivariogram from points: the pair cloud is averaged over distance intervals (lags). Helps reveal the structure of the data and set the variogram by eye, instead of guessing the nugget/range.\n\nGrouping field (optional): a separate curve is built for each field value - handy to compare populations of different density (surface vs underground survey) and check whether they share a structure.\n\nModel fitting (default) gives nugget C0, contribution C, range a and the model. Save them to a profile (the "Save profile as" field) and apply them in "2D Kriging". You can overlay an already-set model to compare it with the cloud.\n\nThe HTML report opens in the result viewer: points by lag, the model and the fitted curve, the data-variance line. The table layer (opt.) holds lag, γ(h) and the number of pairs for plotting in QGIS.\n\n**Append to the table of models** points at an existing table for the result to go into. The rows of this profile are replaced by the new ones, the rows of other profiles are not touched. Fitting the same profile again REPLACES its rows rather than adding second ones: otherwise duplicates would pile up and it would not be visible which row is the fresh one.\n\nThe table of models is not somebody else\'s data but a registry the tool is meant to keep, so editing it here is declared work rather than a side effect.\n\nIf no table is given, the result goes out as a new layer **Variogram model**: one row per structure, the same fields that 2D Kriging reads. That is how it is done the first time, when there is nothing to append to yet.\n\nThe profile name is taken from the corresponding field.\n\n**Robust estimator (Cressie-Hawkins)** computes the semivariance by a formula that damps outliers. The usual Matheron estimator squares the difference of a pair, so a single wild sample lifts the whole lag it fell into. Switch it on when the lag points jump about without a visible reason while the data hold a few sharply standing values.\n\n**Outliers: clipping percentile** cuts the tails of the distribution before the computation. A value of 1 means one percent is dropped from each end. Zero switches it off. The **Cap to the boundary** checkbox changes the method: instead of removing a point, its value is set to the boundary of the interval. Removal fits where an outlier is a measurement error, capping fits where the value is real but its influence has to be limited.\n\n**Minimum points in a group** works together with the grouping field. It is given as a percent of the sample but never below thirty points: a variogram over a dozen pairs is noise rather than structure. Groups below the threshold are skipped and listed in the log.',
    "Строит вариограммную карту - поверхность γ(h_x, h_y): для всех пар берётся вектор разноса (dx, dy) и полудисперсия 0.5·(Δz)², значения усредняются по двумерной сетке расстояний. Анизотропия видна как эллипс. Направление, вдоль которого γ растёт медленнее (длиннее радиус), это ось максимальной непрерывности (для складчатости - простирание).\n\nВ Журнал и в HTML-отчёт выводятся оценки: азимут главной оси (геогр., 0=С, по часовой), коэффициент анизотропии (малая/главная) и радиус. Их можно подставить в структуру вариограммы «2D Kriging» (азимут, анизотропия, радиус a), и это и есть учёт анизотропии в кригинге. Числа снимаются с карты автоматически, поэтому проверяйте их по самой карте, прежде чем ставить в расчёт.\n\nЕсли структура близка к изотропной или радиус меньше ячейки - анизотропия не оценивается (помечается «не выражена»).\n\nНеобязательный растр поверхности (в координатах расстояния, начало в 0,0) кладёт карту на холст рядом с данными.\n\n**Модели вариограмм** и **Профиль из таблицы** принимают таблицу, подобранную в 1.06, и дописывают в неё анизотропию. Строки выбранного профиля получают азимут и коэффициент, а при возможности и радиус главной оси. Модель, наггет и вклад остаются как были - их даёт омнинаправленная вариограмма, а карта знает только геометрию.\n\nПравится та же таблица, а не её копия. Копия на каждый прогон оставляла бы вопрос, какая из них свежая. Строки других профилей не трогаются.\n\nВ примечание строки записывается, что азимут и коэффициент сняты с карты. Через полгода будет видно, откуда они взялись. Если анизотропия не выражена, таблица остаётся без изменений.\n\n**Бинов на полуось** задаёт подробность карты. Больше бинов - мельче ячейка карты и виднее направление, но в каждую ячейку попадает меньше пар, и картина рассыпается на шум. На редкой сети берите ближе к нижней границе.\n\n**Мин. количество пар в ячейке** отсекает ячейки, где пар слишком мало для оценки. Такие ячейки остаются пустыми, а не показывают случайное число. Если карта вышла дырявой, уменьшайте количество бинов, а не этот порог.": 'Builds a variogram map - the γ(h_x, h_y) surface: for every pair, the separation vector (dx, dy) and the semivariance 0.5·(Δz)² are taken, and values are averaged over a 2D grid of lags. Anisotropy shows as an ellipse: the direction along which γ grows more slowly (longer range) is the axis of maximum continuity (for folding - the strike).\n\nThe Log and the HTML report give estimates: the major-axis azimuth (geographic, 0=N, clockwise), the anisotropy ratio (minor/major) and the range. They can be fed into the "2D Kriging" variogram structure (azimuth, anisotropy, range a) - this is how anisotropy enters kriging. The estimate is indicative: refine it against the heatmap itself.\n\nIf the structure is near-isotropic or the range is smaller than a cell - anisotropy is not estimated (marked "not expressed").\n\nOpt. surface raster (in lag coordinates, origin at 0,0) - for those who want to see the map on the canvas.\n\n**Variogram models** and **Profile from the table** take the table fitted in 1.06 and write the anisotropy into it: the rows of the chosen profile receive the azimuth and the ratio, and where possible the range of the major axis. The model, the nugget and the sill stay as they were, they come from the omnidirectional variogram while the map knows only the geometry.\n\nThe same table is edited rather than a copy of it: making a copy on every run would leave you guessing which one is the fresh one. The rows of other profiles are not touched.\n\nThe estimate off the map is indicative, and that is written into the note of the row: half a year later there will be no guessing where the azimuth and the ratio came from. When the anisotropy is not pronounced, the table is left unchanged.\n\n**Bins per half-axis** sets the detail of the map. More bins mean a finer map cell and a clearer direction, but fewer pairs fall into each cell and the picture breaks up into noise. On a sparse network take a value closer to the lower bound.\n\n**Minimum pairs in a cell** rejects cells where there are too few pairs for an estimate. Such cells stay empty rather than showing a random number. If the map has come out full of holes, reduce the number of bins rather than this threshold.',
    'Таблица моделей не подана - анизотропия только в отчёте.': 'No table of models was supplied, the anisotropy is only in the report.',
    'Анизотропия не выражена - таблица оставлена без изменений.': 'The anisotropy is not pronounced, the table is left unchanged.',
    'Не удалось записать в таблицу моделей: %s': 'Could not write to the table of models: %s',
    'В таблице моделей нет полей: %s. Постройте её выходом 1.06 или добавьте недостающие колонки.': 'The table of models lacks the fields: %s. Build it with the output of 1.06 or add the missing columns.',
    'Таблица моделей обновлена: профиль «%s», строк заменено %d, добавлено %d. Строки других профилей не тронуты.': 'The table of models is updated: profile "%s", rows replaced %d, added %d. The rows of other profiles are untouched.',
    "Записаны азимут=%.0f° и анизотропия=%.2f для профиля «%s». Модель, наггет и вклад оставлены как были. Их даёт омнинаправленная вариограмма, а карта знает только геометрию.": 'Azimuth=%.0f° and anisotropy=%.2f written for profile "%s". The model, the nugget and the sill are left as they were: they come from the omnidirectional variogram, while the map knows only the geometry.',
    'Модели с анизотропией (таблица)': 'Models with anisotropy (table)',
    'Модели с анизотропией · %s': 'Models with anisotropy · %s',
    "Профиль из таблицы (пусто = единственный)": 'Profile from the table (empty = the only one)',
    "Имя профиля для таблицы (пусто = по полю значения)": 'Profile name for the table (empty = after the value field)',
    'Таблица моделей не подана - анизотропию записать некуда.': 'No table of models was supplied, there is nowhere to write the anisotropy.',
    'В таблице нет годных моделей - анизотропию записать некуда.': 'The table holds no usable model, there is nowhere to write the anisotropy.',
    'Анизотропия не выражена - в таблицу записаны прежние значения.': 'The anisotropy is not pronounced, the previous values are written to the table.',
    'анизотропия из 1.07 по вариограммной карте, оценка индикативная': 'anisotropy from 1.07 off the variogram map, an indicative estimate',
    'автоподбор 1.06, изотропная. Анизотропию проставляет 1.07 по вариограммной карте': 'automatic fit in 1.06, isotropic; the anisotropy is filled in by 1.07 off the variogram map',
    "В таблицу записаны азимут=%.0f° и анизотропия=%.2f для профиля «%s», строк %d. Модель, наггет и вклад оставлены как были. Их даёт омнинаправленная вариограмма, а карта знает только геометрию.": 'Azimuth=%.0f° and anisotropy=%.2f written for profile "%s", rows %d. The model, the nugget and the sill are left as they were: they come from the omnidirectional variogram, while the map knows only the geometry.',
    'Модель вариограммы · %s': 'Variogram model · %s',
    'Модель вариограммы (таблица)': 'Variogram model (table)',
    'без имени': 'unnamed',
    'Профиль «%s» сохранён: изотропная модель из автоподбора + текущий отсев. Анизотропию можно задать в кросс-валидации.': 'Profile "%s" saved: the isotropic model from the automatic fit plus the current trimming. The anisotropy can be set in the cross-validation.',
    'Модель записана таблицей: профиль «%s», структур %d. Дописать её в общую таблицу моделей можно копированием строк в QGIS.': 'The model is written as a table: profile "%s", structures %d. It can be appended to the master table of models by copying the rows in QGIS.',
    "Ординарный или простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет плюс структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\n**Модели вариограмм** и **Профиль из таблицы** позволяют взять подобранную вариограмму из обычного табличного слоя вместо полей окна. Вариограмма это знание о пласте, а не настройка программы. В таблице она сохраняется с проектом, попадает в репозиторий, переносится между машинами и правится в атрибутивной таблице QGIS.\n\nСтрока на структуру: profile, field, struct, model, sill, range, azimuth, anis, а также nugget, val_pct и val_cap, общие на весь профиль. Имя профиля можно не указывать, если в таблице он один. Негодная строка не прерывает расчёт. Она пропускается, а причина называется в журнале.\n\nКогда таблица подана, поля вариограммы в окне не читаются вовсе. Два источника одного и того же неизбежно разъезжаются, поэтому таблица главнее, и об этом сказано в журнал.\n\n**Радиус поиска** 0 означает всю выборку, **размер ячейки** 0 - одну пятидесятую меньшей стороны охвата, **радиус корреляции** 0 - треть большей стороны. **Обрезка по контуру скважин** убирает экстраполяцию за пределы данных.\n\n**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Поверхность вдоль разлома рвётся, и изолинии по такому гриду рвутся сами.\n\nЛиния не обязана рассекать площадь насквозь. У затухающего разлома влияние огибает его конец, и поверхность выше конца смыкается. Сгущение изолиний у самого конца при этом нормально. Амплитуда там падает до нуля, и все промежуточные уровни укладываются в узкую полосу.\n\nБарьер проверяется точной геометрией, в сетку разлом не переводится. Поэтому косая линия не даёт ступенек по ячейкам, пустых ячеек вдоль разлома не возникает, а крыло у ячейки определяется само стороной, с которой лежит её центр. Отдельно делить площадь на блоки не нужно. Замер, стоящий точно на разломе, виден с обоих крыльев. Скважина на линии принадлежит обеим сторонам.\n\n**Приближение названо прямо.** По видимости отбираются только соседи, а ковариации между самими замерами остаются евклидовыми. Занулять их нельзя. Система кригинга потеряет положительную определённость и станет вырожденной. Именно из-за этого кригинг с разломами встречается редко, а часть пакетов от него отказалась в пользу минимальной кривизны. Ценой приближения служит то, что вблизи линии веса соседей рассчитаны без учёта разрыва между ними самими. На расстояниях порядка радиуса корреляции это заметно мало, на очень частой сети у самой линии может слегка занижать контраст.\n\nРазломы принимает и 1.02, и 1.04. В 1.02 барьер разрывает связи между узлами сетки, в 1.04 - режет готовые изолинии по линии.\n\n**Преобразование значения** логарифмирует данные перед кригингом. Нужно для величин с разбросом на порядки: коэффициент фильтрации, водопроводимость, содержания с длинным хвостом. Кригуется ln(Z), оценка возвращается через exp и является медианной. Вариограмму, наггет и среднее простого кригинга при этом задавайте в единицах ln. Стандартная ошибка пересчитывается в исходные единицы. Точки со значением ноль и ниже отбрасываются с предупреждением. Логарифм для них не определён.\n\n**Снять полиномиальный тренд** превращает расчёт в регрессию-кригинг. Тренд заданной степени снимается методом наименьших квадратов, кригуются остатки, после построения грида тренд добавляется к оценке обратно. Нужно там, где данные имеют явный уклон по площади и вариограмма из-за него не выходит на плато. Степень 1 это наклонная плоскость, 2 - квадратичная поверхность.\n\n**Дискретизация блока** работает только при включённом блочном кригинге. Ячейка мысленно разбивается на сетку точек N на N, и ковариации усредняются по ним, то есть оценивается среднее по блоку, а не значение в его центре. Четыре хватает почти всегда, большее N считается дольше, а точность растёт мало.\n\nЯчейка, запертая в складке разлома, не видит ни одного замера, и оценивать там не из чего. Такая ячейка берёт среднее по рассчитанным соседям. Сдвиг геометрии ограничен размером самого кармана, а карман мельче складки. Дырка в гриде обошлась бы дороже - по ней рвутся изолинии, разваливаются пояса и искажаются объёмы. Количество запертых ячеек и ширина наибольшего кармана пишутся в журнал. Карманы шире двух ячеек означают, что линия проведена слишком извилисто для выбранного размера ячейки.\n\n**Сгладить грид (Гаусс)** применяется к готовому гриду и не меняет самой оценки. Радиус задаётся в ячейках. Это оформление карты, а не уточнение модели. Пробы после сглаживания воспроизводятся неточно. При блочном кригинге обычно не нужно, там усреднение по блоку уже сгладило поверхность.": 'Ordinary or simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget plus structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\n**Variogram models** and **Profile from the table** let a fitted variogram be taken from an ordinary table layer instead of the fields of the dialog. A variogram is knowledge about the bed rather than a setting of the program: in a table it travels with the project, goes into the repository, moves between machines and is edited in the QGIS attribute table.\n\nOne row per structure: profile, field, struct, model, sill, range, azimuth, anis, plus nugget, val_pct and val_cap which are common to the whole profile. The profile name may be omitted when the table holds only one. A bad row does not take the run down: it is skipped and the reason is named in the log.\n\nWhen a table is supplied, the variogram fields in the dialog are not read at all. Two sources of the same thing inevitably drift apart, so the table outranks them and the log says so.\n\n**Search radius** 0 means the whole sample, **cell size** 0 means one fiftieth of the shorter side of the extent, **correlation range** 0 means a third of the longer side. **Clipping to the well hull** removes extrapolation beyond the data.\n\n**Faults** are supplied as lines and act as barriers of influence: a measurement whose segment to the cell crosses the line does not enter the sample. The surface breaks along the fault, and isolines over such a grid break by themselves.\n\nThe line need not cut across the area. For a dying fault the influence goes round its end, and above the end the surface closes up. A crowding of isolines right at the end is normal: the throw falls to zero there, and all intermediate levels fit into a narrow strip.\n\nThe barrier is tested by exact geometry and the fault is never turned into cells. So a slanted line produces no steps along cell edges, no empty cells appear along the fault, and the wing of a cell follows by itself from the side its centre lies on. There is no need to split the area into blocks. A measurement standing exactly on the fault is visible from both wings: a borehole on the line belongs to both sides.\n\n**The approximation is named plainly.** Only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed: the kriging system would lose positive definiteness and become singular. That is exactly why kriging with faults is rare, and part of the packages dropped it in favour of minimum curvature. The price of the approximation is that near the line the weights of the neighbours are computed without regard for the break between the neighbours themselves. At distances of the order of the correlation range this matters little, on a very dense network right at the line it can slightly lower the contrast.\n\nFaults are accepted by 1.02 and 1.04 as well. In 1.02 the barrier cuts the links between grid nodes, in 1.04 it cuts ready isolines along the line.\n\n**Value transform** takes the logarithm of the data before kriging. It is needed for quantities spread over orders of magnitude: hydraulic conductivity, transmissivity, grades with a long tail. ln(Z) is kriged and the estimate is returned through exp, which makes it a median estimate. The variogram, the nugget and the simple-kriging mean must then be given in ln units. The standard error is converted back to the original units. Points with a value of zero or below are dropped with a warning: the logarithm is not defined for them.\n\n**Remove a polynomial trend** turns the run into regression kriging. A trend of the given degree is removed by least squares, the residuals are kriged, and after the grid is built the trend is added back to the estimate. It is needed where the data have a clear slope across the area and the variogram does not reach a sill because of it. Degree 1 is a tilted plane, degree 2 a quadratic surface.\n\n**Block discretisation** works only with block kriging switched on. The cell is mentally split into an N by N set of points and the covariances are averaged over them, so what is estimated is the mean over the block rather than the value at its centre. Four is almost always enough, a larger N takes longer while the accuracy grows little.\n\nA cell locked in a fold of a fault sees not a single measurement, and there is nothing to estimate from there. Such a cell takes the mean over the computed neighbours: the shift of the geometry is bounded by the size of the pocket itself, and the pocket is finer than the fold. A hole in the grid would cost more, isolines break over it, belts fall apart and volumes come out wrong. The number of locked cells and the width of the largest pocket are written to the log: pockets wider than two cells mean the line has been drawn too sinuously for the chosen cell size.\n\n**Smooth the grid (Gaussian)** is applied to the finished grid and does not change the estimate itself. The radius is given in cells. It is cosmetics for the map rather than an improvement of the model: after smoothing the samples are no longer honoured exactly. With block kriging it is usually not needed, the averaging over the block has already smoothed the surface.',
    'Модели вариограмм (таблица)': 'Variogram models (table)',
    "Профиль из таблицы (пусто = поля ниже)": 'Profile from the table (empty = the fields below)',
    'Таблица вариограмм: %s': 'Variogram table: %s',
    'В таблице вариограмм нет ни одной годной модели.': 'The variogram table holds no usable model.',
    'В таблице несколько профилей (%s). Укажите, какой брать.': 'The table holds several profiles (%s). Say which one to take.',
    'Профиль «%s» в таблице не найден. Есть: %s.': 'Profile "%s" is not in the table. Available: %s.',
    'Вариограмма из таблицы, профиль «%s»: наггет %.4g, структур %d. Поля вариограммы в окне при этом не читаются.': 'Variogram from the table, profile "%s": nugget %.4g, structures %d. The variogram fields in the dialog are not read in this case.',
    "Даёт немым линиям профиль по горизонталям, которые к ним примыкают. У бровки в топографическом чертеже своей отметки нет, но горизонтали по нормативу доводятся до линии описания объекта с формированием узловых точек. Каждая такая точка несёт отметку своей горизонтали, и по ним восстанавливается профиль всей линии - переменная отметка из самих данных, а не одна на весь объект.\n\nБерутся два вида встреч: пересечение с горизонталью насквозь и конец горизонтали в допуске от линии (узловая точка примыкания). Между точками отметка интерполируется по дуге линии, за крайними держится постоянной. Экстраполировать уклон вдоль бровки опасно, он часто меняется.\n\nЗачем: выход подаётся стороной формы в **Верх форм** или **Низ форм** инструмента 2.03 Topo2Raster. Вместе с 2.14 это закрывает площадные карьеры, выемки, насыпи и отвалы в топопланах. Горизонтали внутри них по нормативу не описываются, и бровки с подошвами - единственный источник рельефа там.\n\nМетод работает ровно настолько, насколько комплект топологически согласован. Если горизонтали до линии не доведены, линия остаётся немой и уходит в отдельный слой с причиной. Количество опорных точек пишется в атрибут n_samples и в журнал - по нему сразу видно, годится ли комплект.\n\n**Высотные отметки** подаются вторым источником, рядом с горизонталями. Топоплан из Автокада часто приходит без Z у бровок и откосов, а отметки на нём есть отдельными точками. Точка линию не пересекает, поэтому встречей считается близость. Точка не дальше допуска примыкания даёт опорную отметку на своей дуговой координате.\n\n**Привязка к существующей вершине** решает, добавлять ли вершину. Если вершина уже стоит рядом со встречей, новая не добавляется, а сама встреча переносится на неё. Отметка встанет в вершину точно, а лишних узлов на линии не прибавится. Если ближайшая вершина дальше, вершина вставляется. Ноль означает тот же допуск, что и для примыкания.\n\n**Наименьший шаг вставки вершин** прореживает добавленные узлы. Две вставки подряд не ближе заданного расстояния. На густых горизонталях без этого линия обрастает узлами гуще, чем нужно рельефу. Проба, которой не досталось вершины, не пропадает. Профиль считается по всему ряду проб, и соседние вершины к ней тянутся. Ноль отключает прореживание.": 'Gives mute lines a profile from the contours that adjoin them. A crest in a topographic drawing carries no elevation of its own, but the standard requires contours to be brought up to the object line with node points formed. Every such point carries the elevation of its contour, and from them the profile of the whole line is recovered - a varying elevation out of the data itself rather than one value per object.\n\nTwo kinds of meetings are taken: a through intersection with a contour, and a contour end within the tolerance of the line (an adjoining node point). Between the points the elevation is interpolated along the arc of the line, beyond the extreme points it is held constant: extrapolating the gradient along a crest is unsafe, it often breaks.\n\nWhy: the output goes as a form side into the **Top of forms** or **Bottom of forms** of 2.03 Topo2Raster. Together with 2.14 this closes areal quarries, cuts, fills and dumps in topographic plans: contours inside them are not described by the standard, and crests with toes are the only source of terrain there.\n\nThe method works exactly as far as the deliverable is topologically consistent: if the contours are not brought up to the line, the line stays mute and goes into a separate layer with the reason. The number of support points is written into the n_samples attribute and into the log - it shows at once whether the deliverable is fit.\n\n**Spot heights** come in as a second source alongside the contours. A plan out of AutoCAD often carries no Z on the breaks and slopes, while the elevations are there as separate points. A point does not cross the line, so a meeting is a matter of proximity: a point no farther than the abutment tolerance gives a control elevation at its arc position.\n\n**Snap to an existing vertex** decides whether to add a vertex. If a vertex already stands near a meeting, no new one is added and the meeting itself moves onto it: the elevation lands in the vertex exactly and the line does not swell with extra nodes. If the nearest vertex is farther away, a vertex is inserted. Zero means the same tolerance as for abutment.\n\n**Smallest step for inserting vertices** thins the added nodes: two insertions in a row are no closer than the given distance. On dense contours the line would otherwise grow more nodes than the relief needs. A control point that gets no vertex is not lost: the profile is computed over the whole series and the neighbouring vertices are drawn towards it. Zero switches the thinning off.',
    '2.16 Профилирование откосов': '2.16 Profiling of slopes',
    'Высотные отметки (точки)': 'Spot heights (points)',
    "Поле высоты точек (пусто = Z)": 'Point elevation field (empty = Z)',
    "Привязка к существующей вершине, м (0 = как допуск)": 'Snap to an existing vertex, m (0 = same as the tolerance)',
    "Наименьший шаг вставки вершин, м (0 = без прореживания)": 'Smallest step for inserting vertices, m (0 = no thinning)',
    "Высотных отметок с высотой: %d. Точка не пересекает линию, поэтому встречей считается близость, не дальше допуска примыкания.": 'Spot heights carrying an elevation: %d. A point does not cross the line, so a meeting is a matter of proximity: no farther than the abutment tolerance.',
    "Строит рельеф из векторных данных мультисеточной интерполяцией от грубой "
    "сетки к тонкой, по мотивам ANUDEM. Каждый тип входа работает своим "
    "ограничением: точки высот и изолинии - жёсткие узлы, тальвеги - "
    "принудительное падение вниз по течению (вершины линий должны идти вниз по "
    "течению, водотоки OSM и выход инструмента 6.02 подходят как есть), обрывы "
    "- барьер **Урез** работает в двух режимах. Плоскость заливает всю площадь "
    "внутри\nровной отметкой - это зеркало озера или пруда. Изолиния "
    "закрепляет\nтолько линию берега, а поверхность внутри остаётся за точками "
    "и\nструктурными линиями. Так строится русло с дном по промерам и\nтальвегу. "
    "Переключается галочкой **Урез как плоскость**.\n\nУрез-изолиния и "
    "**Заполнить понижения в итоге** работают навстречу друг другу. Первое "
    "строит русло, второе его заравнивает, потому что для заполнения русло это "
    "обычная яма. Заполнение нужно рельефу суши, чтобы вода стекала, и вредно "
    "ЦМР с дном. При таком сочетании инструмент предупреждает в "
    "журнале.\n\nсглаживания, поверхности по сторонам независимы, урез воды - по "
    "трём приоритетам на каждый объект: у полигона с трёхмерными вершинами "
    "урез интерполируется по их высотам и наклоняется вдоль русла, у полигона "
    "с отметкой в поле держится плоскостью, без того и другого уровень берётся "
    "по минимуму берега. Разнотипные объекты в одном слое разбираются каждый "
    "своей веткой. Нужен хотя бы один слой с высотами: точки или изолинии. Все "
    "слои приводятся к СК первого заданного слоя, она должна быть метрической. "
    "Финальное заполнение понижений флажком. Выход: GeoTIFF float32, высоты в "
    "метрах, nodata -9999, слой в группе Топография.\n\n**Трёхмерные тальвеги.** "
    "Если у линии тальвега есть отметки вершин, они становятся жёсткими "
    "узлами, а не только условием падения. Промер по руслу перестаёт быть "
    "подсказкой и начинает задавать дно. Отметки при этом один раз приводятся "
    "к падающим вниз по течению, потому что измерения шумят, и вершина, "
    "ушедшая вверх, спорила бы с принуждением падения каждую итерацию. Правка "
    "идёт только вниз, наибольшая её величина печатается в журнал. Линия без "
    "отметок ведёт себя как прежде, разнотипный слой разбирается по "
    "объектам.\n\n**Вес измеренных отметок** решает спор в общей ячейке. Точки "
    "высот и вершины уплотнённых изолиний идут одним потоком жёстких узлов, и "
    "при совпадении в ячейке простое среднее уравнивает их в правах. "
    "Измеренная отметка снята прибором, а вершина горизонтали нарисована по "
    "линии сечения и уклоняется на пределах половины сечения, поэтому вес "
    "больше единицы отдаёт ячейку измерению. Единица (по умолчанию) сохраняет "
    "прежнее поведение, старые прогоны воспроизводятся.\n\n**Граница области "
    "построения** ограничивает поверхность полигоном, как outer boundary в "
    "САПР. Маска накладывается после интерполяции, а не отсечением входа. "
    "Данные снаружи продолжают формировать поверхность у самой границы, и края "
    "не заворачиваются. Слой границы можно подавать в любой системе координат, "
    "геометрия переводится сама.\n\n**Размер ячейки** задаётся в метрах. Он "
    "определяет, какие формы рельефа сохранятся. Ячейка должна быть заметно "
    "мельче расстояния между соседними горизонталями, иначе склон между ними "
    "ляжет в одну-две ячейки и станет ступенькой. Для топоплана масштаба "
    "1:2000 с сечением 1 м разумный старт от двух до пяти метров.\n\n**Промеры "
    "дна ближе к тальвегу** учитывает в продольном профиле все замеры глубин, "
    "а не только попавшие ровно в ячейку оси. Промеры снимают створами поперёк "
    "русла, и в ячейку самой оси попадают не все. Такой замер держал только "
    "свою ячейку, а профиль не задавал, и между створами тальвег снова срезал "
    "дно по минимальному падению.\n\nОтметкой оси в створе берётся минимум из "
    "спроецированных промеров. Тальвег это линия наибольших глубин, значит его "
    "касается самый низкий замер створа. Береговые промеры при этом никуда не "
    "деваются, они остаются жёсткими узлами в своих ячейках и формируют "
    "поперечник.\n\nЗамеры главнее правила о падении. Русло меняется год от "
    "года, плёсы и перекаты нормальны. Монотонное падение держится только там, "
    "где промеров нет, а участки против общего падения считаются и выводятся "
    "одной строкой в журнал. По ней видно опечатку в отметке, и она не "
    "превращается в постоянный шум.\n\nНоль отключает проекцию. Допуск "
    "подсказывает практика съёмки. Ставьте промеры на линию тальвега или в "
    "паре метров от неё и берите допуск того же порядка.\n\n**Профилировать урез "
    "по точкам** решает старую ручную работу. Отметки уреза геодезист ставит "
    "обычными точками высот рядом с линией берега, а сам контур отрисован без "
    "Z. Инструмент берёт точки не дальше заданного расстояния от контура и "
    "даёт каждой вершине кольца отметку по ближайшим из них. Урез получает "
    "продольный уклон из замеров, а не из значения, поставленного "
    "оцифровщиком.\n\nОси реки для этого не нужно, поэтому приём работает и на "
    "пруду, и на старице, и на реке с островом. Точка, попавшая в допуск сразу "
    "от двух водоёмов, достаётся ближайшему. Отдать обоим значило бы поднять "
    "один урез отметкой другого.\n\nНоль отключает профилирование, и урез "
    "берётся как раньше - из поля отметки, из Z узлов или по минимуму берега. "
    "Допуск это пара размеров ячейки. Слишком малый не найдёт ничего, слишком "
    "большой затянет отметки с берега. Сколько точек подобрано и сколько "
    "водоёмов осталось без профиля, пишется в журнал.\n\n**Функция формы "
    "поперёк** задаёт, как поверхность идёт между верхней и нижней линией "
    "формы. Линейная даёт прямой откос постоянного уклона, это проектная "
    "геометрия отвала или уступа. Плавная скругляет переход у кромок, что "
    "ближе к естественному виду отработанного откоса.": 'The **water edge** works in two modes. A plane fills the whole area inside with a flat elevation - that is the mirror of a lake or a pond. A contour fixes only the shore line, while the surface inside stays with the points and the structural lines: this is how a channel with a bed is built from soundings and a thalweg. Switched by the **Water edge as a plane** checkbox.\n\nA contour water edge and **Fill depressions at the end** work against each other: the first builds a channel, the second levels it out, because for the filling a channel is an ordinary pit. The filling is needed for the relief of the land so that water runs off, and it is harmful to a DEM with a bed. With such a combination the tool warns in the log.\n\nBuilds terrain from vector data by multigrid interpolation from a coarse grid to a fine one, in the spirit of ANUDEM. Every input type works as its own constraint: elevation points and contours are hard nodes, streamlines force a downstream drop (line vertices must run downstream, OSM watercourses and the output of tool 6.02 fit as is), cliffs are smoothing barriers with independent surfaces on both sides, the water edge follows three priorities per feature: a polygon with three-dimensional vertices gets its edge interpolated from their heights and sloped along the channel, a polygon with an elevation field is held as a plane, and without either the level is taken from the shore minimum. Mixed feature types in one layer are handled each by its own branch. At least one layer with elevations is required: points or contours. All layers are brought to the CRS of the first given layer, which must be metric. Final depression filling by checkbox. Output: a float32 GeoTIFF, elevations in meters, nodata -9999, the layer in the Topography group.\n\n**Three-dimensional thalwegs.** When a thalweg line carries vertex elevations, they become hard nodes rather than merely a fall condition: a survey along the channel stops being a hint and starts setting the bed. The elevations are brought once to a downstream fall, because measurements are noisy and a vertex that goes uphill would fight the fall enforcement on every iteration. The correction only goes downwards and its largest value is printed to the log. A line without elevations behaves as before, and a mixed layer is handled object by object.\n\nThe **The weight of measured elevations** settles the dispute inside a shared cell. Spot heights and the vertices of densified contours go as one stream of hard nodes, and when they land in the same cell a plain average puts them on an equal footing. A measured elevation was taken with an instrument, while a contour vertex was drawn along a section line and errs within half a contour interval, so a weight above one gives the cell to the measurement. One (the default) keeps the previous behaviour and old runs reproduce.\n\n**Boundary of the build area** limits the surface to a polygon, like the outer boundary in a CAD system. The mask is applied after the interpolation rather than by clipping the input: data outside keep shaping the surface right at the boundary, so the edges do not curl. The boundary layer may be supplied in any coordinate system, the geometry is transformed automatically.\n\n**Cell size** is given in metres and matters more here than in the loaders: it decides which landforms survive at all. The cell has to be noticeably finer than the spacing between neighbouring contours, otherwise the slope between them falls into one or two cells and turns into a step. For a 1:2000 plan with a 1 m interval a reasonable start is two to five metres.\n\n**Bed soundings closer to the thalweg** brings every depth measurement into the longitudinal profile, not only those that land exactly in the cell of the axis. Soundings are taken along cross-sections, and far from all of them fall into the cell of the axis itself: such a measurement held only its own cell without setting the profile, and between cross-sections the thalweg again cut the bed down by the minimum fall.\n\nAt a cross-section the axis takes the minimum of the projected soundings: the thalweg is the line of greatest depth, so it is touched by the lowest measurement of the section. The bank soundings do not go anywhere, they stay hard nodes in their own cells and shape the cross-section.\n\nThe measurements outrank the rule about the fall. A channel changes from year to year, pools and riffles are normal, so the monotone fall is held only where there are no soundings, while the reaches running against the general fall are counted and reported in one line in the log: it shows a typo in an elevation and does not turn into constant noise.\n\nZero switches the projection off. A reasonable tolerance follows from survey practice: put the soundings on the thalweg line or within a couple of metres of it, and take a tolerance of the same order.\n\n**Profile the water edge by points** takes over a piece of manual work. A surveyor sets the elevations of the water edge as ordinary spot heights beside the bank line, while the outline itself is drawn without Z. The tool takes the points no farther than the given distance from the outline and gives every vertex of the ring an elevation from the nearest of them. The water edge gets its longitudinal fall from measurements rather than from a value entered by the draughtsman.\n\nNo river axis is needed for this, so the device works on a pond, on an oxbow and on a river with an island. A point that falls within the tolerance of two water bodies at once goes to the nearer one: giving it to both would raise one water edge by the elevation of the other.\n\nZero switches profiling off and the water edge is taken as before: from the elevation field, from the Z of the vertices or from the minimum of the bank. A reasonable tolerance is a couple of cell sizes: too small finds nothing, too large drags in elevations from the bank. How many points were taken and how many water bodies were left without a profile goes to the log.\n\n**Cross-section shape function** sets how the surface runs between the upper and the lower form line. Linear gives a straight slope of constant gradient, the design geometry of a dump or a bench. Smooth rounds the transition at the edges, which is closer to the natural look of a worked slope.',
    "Промеры дна ближе к тальвегу, м (0 = только в ячейке оси)": 'Bed soundings closer to the thalweg than, m (0 = only those in the axis cell)',
    "Промеры дна спроецированы на тальвег: учтено %d замеров не дальше %.4g м от оси. Отметкой оси в створе берётся минимум. Тальвег это линия наибольших глубин. Береговые промеры остаются жёсткими узлами и формируют поперечник.": 'Bed soundings projected onto the thalweg: %d measurements taken, no farther than %.4g m from the axis. At a cross-section the axis takes the minimum: the thalweg is the line of greatest depth. Bank soundings stay hard nodes and shape the cross-section.',
    'Участков против общего падения: %d, наибольший подъём %.3g м. Русло меняется год от года, плёсы и перекаты нормальны, поэтому замеры взяты как есть. Проверьте эти места, если подъём выглядит опечаткой.': 'Reaches running against the general fall: %d, the largest rise is %.3g m. A channel changes from year to year, pools and riffles are normal, so the measurements are taken as they are. Check these places if a rise looks like a typo.',
    "Строит рельеф из векторных данных мультисеточной интерполяцией от грубой сетки к тонкой, по мотивам ANUDEM. Каждый тип входа работает своим ограничением: точки высот и изолинии - жёсткие узлы, тальвеги - принудительное падение вниз по течению (вершины линий должны идти вниз по течению, водотоки OSM и выход инструмента 6.02 подходят как есть), обрывы - барьер **Урез** работает в двух режимах. Плоскость заливает всю площадь внутри\nровной отметкой - это зеркало озера или пруда. Изолиния закрепляет\nтолько линию берега, а поверхность внутри остаётся за точками и\nструктурными линиями. Так строится русло с дном по промерам и\nтальвегу. Переключается галочкой **Урез как плоскость**.\n\nУрез-изолиния и **Заполнить понижения в итоге** работают навстречу друг другу. Первое строит русло, второе его заравнивает, потому что для заполнения русло это обычная яма. Заполнение нужно рельефу суши, чтобы вода стекала, и вредно ЦМР с дном. При таком сочетании инструмент предупреждает в журнале.\n\nсглаживания, поверхности по сторонам независимы, урез воды - по трём приоритетам на каждый объект: у полигона с трёхмерными вершинами урез интерполируется по их высотам и наклоняется вдоль русла, у полигона с отметкой в поле держится плоскостью, без того и другого уровень берётся по минимуму берега. Разнотипные объекты в одном слое разбираются каждый своей веткой. Нужен хотя бы один слой с высотами: точки или изолинии. Все слои приводятся к СК первого заданного слоя, она должна быть метрической. Финальное заполнение понижений флажком. Выход: GeoTIFF float32, высоты в метрах, nodata -9999, слой в группе Топография.\n\n**Трёхмерные тальвеги.** Если у линии тальвега есть отметки вершин, они становятся жёсткими узлами, а не только условием падения. Промер по руслу перестаёт быть подсказкой и начинает задавать дно. Отметки при этом один раз приводятся к падающим вниз по течению, потому что измерения шумят, и вершина, ушедшая вверх, спорила бы с принуждением падения каждую итерацию. Правка идёт только вниз, наибольшая её величина печатается в журнал. Линия без отметок ведёт себя как прежде, разнотипный слой разбирается по объектам.\n\n**Вес измеренных отметок** решает спор в общей ячейке. Точки высот и вершины уплотнённых изолиний идут одним потоком жёстких узлов, и при совпадении в ячейке простое среднее уравнивает их в правах. Измеренная отметка снята прибором, а вершина горизонтали нарисована по линии сечения и уклоняется на пределах половины сечения, поэтому вес больше единицы отдаёт ячейку измерению. Единица (по умолчанию) сохраняет прежнее поведение, старые прогоны воспроизводятся.\n\n**Граница области построения** ограничивает поверхность полигоном, как outer boundary в САПР. Маска накладывается после интерполяции, а не отсечением входа. Данные снаружи продолжают формировать поверхность у самой границы, и края не заворачиваются. Слой границы можно подавать в любой системе координат, геометрия переводится сама.\n\n**Размер ячейки** задаётся в метрах. Он определяет, какие формы рельефа сохранятся. Ячейка должна быть заметно мельче расстояния между соседними горизонталями, иначе склон между ними ляжет в одну-две ячейки и станет ступенькой. Для топоплана масштаба 1:2000 с сечением 1 м разумный старт от двух до пяти метров.\n\n**Профилировать урез по точкам** решает старую ручную работу. Отметки уреза геодезист ставит обычными точками высот рядом с линией берега, а сам контур отрисован без Z. Инструмент берёт точки не дальше заданного расстояния от контура и даёт каждой вершине кольца отметку по ближайшим из них. Урез получает продольный уклон из замеров, а не из значения, поставленного оцифровщиком.\n\nОси реки для этого не нужно, поэтому приём работает и на пруду, и на старице, и на реке с островом. Точка, попавшая в допуск сразу от двух водоёмов, достаётся ближайшему. Отдать обоим значило бы поднять один урез отметкой другого.\n\nНоль отключает профилирование, и урез берётся как раньше - из поля отметки, из Z узлов или по минимуму берега. Допуск это пара размеров ячейки. Слишком малый не найдёт ничего, слишком большой затянет отметки с берега. Сколько точек подобрано и сколько водоёмов осталось без профиля, пишется в журнал.\n\n**Функция формы поперёк** задаёт, как поверхность идёт между верхней и нижней линией формы. Линейная даёт прямой откос постоянного уклона, это проектная геометрия отвала или уступа. Плавная скругляет переход у кромок, что ближе к естественному виду отработанного откоса.": 'The **water edge** works in two modes. A plane fills the whole area inside with a flat elevation - that is the mirror of a lake or a pond. A contour fixes only the shore line, while the surface inside stays with the points and the structural lines: this is how a channel with a bed is built from soundings and a thalweg. Switched by the **Water edge as a plane** checkbox.\n\nA contour water edge and **Fill depressions at the end** work against each other: the first builds a channel, the second levels it out, because for the filling a channel is an ordinary pit. The filling is needed for the relief of the land so that water runs off, and it is harmful to a DEM with a bed. With such a combination the tool warns in the log.\n\nBuilds terrain from vector data by multigrid interpolation from a coarse grid to a fine one, in the spirit of ANUDEM. Every input type works as its own constraint: elevation points and contours are hard nodes, streamlines force a downstream drop (line vertices must run downstream, OSM watercourses and the output of tool 6.02 fit as is), cliffs are smoothing barriers with independent surfaces on both sides, the water edge follows three priorities per feature: a polygon with three-dimensional vertices gets its edge interpolated from their heights and sloped along the channel, a polygon with an elevation field is held as a plane, and without either the level is taken from the shore minimum. Mixed feature types in one layer are handled each by its own branch. At least one layer with elevations is required: points or contours. All layers are brought to the CRS of the first given layer, which must be metric. Final depression filling by checkbox. Output: a float32 GeoTIFF, elevations in meters, nodata -9999, the layer in the Topography group.\n\n**Three-dimensional thalwegs.** When a thalweg line carries vertex elevations, they become hard nodes rather than merely a fall condition: a survey along the channel stops being a hint and starts setting the bed. The elevations are brought once to a downstream fall, because measurements are noisy and a vertex that goes uphill would fight the fall enforcement on every iteration. The correction only goes downwards and its largest value is printed to the log. A line without elevations behaves as before, and a mixed layer is handled object by object.\n\nThe **The weight of measured elevations** settles the dispute inside a shared cell. Spot heights and the vertices of densified contours go as one stream of hard nodes, and when they land in the same cell a plain average puts them on an equal footing. A measured elevation was taken with an instrument, while a contour vertex was drawn along a section line and errs within half a contour interval, so a weight above one gives the cell to the measurement. One (the default) keeps the previous behaviour and old runs reproduce.\n\n**Boundary of the build area** limits the surface to a polygon, like the outer boundary in a CAD system. The mask is applied after the interpolation rather than by clipping the input: data outside keep shaping the surface right at the boundary, so the edges do not curl. The boundary layer may be supplied in any coordinate system, the geometry is transformed automatically.\n\n**Cell size** is given in metres and matters more here than in the loaders: it decides which landforms survive at all. The cell has to be noticeably finer than the spacing between neighbouring contours, otherwise the slope between them falls into one or two cells and turns into a step. For a 1:2000 plan with a 1 m interval a reasonable start is two to five metres.\n\n**Profile the water edge by points** takes over a piece of manual work. A surveyor sets the elevations of the water edge as ordinary spot heights beside the bank line, while the outline itself is drawn without Z. The tool takes the points no farther than the given distance from the outline and gives every vertex of the ring an elevation from the nearest of them. The water edge gets its longitudinal fall from measurements rather than from a value entered by the draughtsman.\n\nNo river axis is needed for this, so the device works on a pond, on an oxbow and on a river with an island. A point that falls within the tolerance of two water bodies at once goes to the nearer one: giving it to both would raise one water edge by the elevation of the other.\n\nZero switches profiling off and the water edge is taken as before: from the elevation field, from the Z of the vertices or from the minimum of the bank. A reasonable tolerance is a couple of cell sizes: too small finds nothing, too large drags in elevations from the bank. How many points were taken and how many water bodies were left without a profile goes to the log.\n\n**Cross-section shape function** sets how the surface runs between the upper and the lower form line. Linear gives a straight slope of constant gradient, the design geometry of a dump or a bench. Smooth rounds the transition at the edges, which is closer to the natural look of a worked slope.',
    "Профилировать урез по точкам ближе, м (0 = не профилировать)": 'Profile the water edge by points closer than, m (0 = do not profile)',
    'Урез профилирован по точкам высот: водоёмов %d, точек подобрано %d, оставлено как было %d. Отметка вершины берётся по ближайшим точкам не дальше %.4g м от контура. Точка, попавшая в допуск сразу от двух водоёмов, достаётся ближайшему.': 'The water edge is profiled by spot heights: water bodies %d, points taken %d, left as they were %d. The elevation of a vertex is taken from the nearest points no farther than %.4g m from the outline. A point within the tolerance of two water bodies at once goes to the nearer one.',
    'У %d водоёмов точек рядом с контуром не нашлось, их урез остался прежним. Увеличьте допуск или проверьте, что отметки уреза попали в слой точек высот.': 'For %d water bodies no points were found near the outline, their water edge is unchanged. Raise the tolerance or check that the water edge elevations went into the spot height layer.',
    "Индикаторный кригинг по категориальному полю (минтип, литотип, класс). На каждый класс строится индикатор 0/1, кригуется отдельно (ядро GSLIB KB2D), оценка обрезается в 0-1, затем вероятности по классам нормируются к сумме 1. По коду класса кригинг не ведётся, у категорий нет порядка.\n\nВыход: многополосный растр вероятностей (полоса на класс, в описании полосы - имя класса), растр зон (код самого вероятного класса, соответствие кодов в Журнале) и растр уверенности (максимум вероятности). Пустые и NULL исключаются. Вариограмма каждого индикатора подбирается автоматически (сферическая).\n\n**Доля самородка** правит подобранную модель, когда карта расходится с фактами. При ненулевом самородке кригинг не проходит через данные. В узле со скважиной оценка тянется к соседям, и одиночная скважина среди чужого класса получает вероятность ниже своей. Ноль в этом поле делает оценку точной в точках замеров. Общая дисперсия при этом сохраняется, меняется только гладкость поверхности. Подобранные доли печатаются в журнал, так что сначала стоит просто посмотреть на них.\n\nТочность в точке зависит и от ячейки. Оценка считается в центре ячейки, и если в одну ячейку попало несколько скважин разных классов, ни один самородок этого не разведёт. Ячейку задавайте мельче расстояния между соседними скважинами.\n\n**Разломы** подаются линиями и работают барьером влияния, как в 1.01: замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Индикатор каждого класса кригуется со своим барьером, поэтому граница категории рвётся на разломе так же, как поверхность. Без этого класс перетекал бы через разрыв, которого пласт не знает.\n\nЯчейка, запертая в складке разлома, заполняется по соседям. У индикатора это сказывается сильнее. Зона требует оценки по всем классам сразу, и пустая полоса хотя бы одного из них выбивает ячейку из зоны целиком.\n\n**Радиус поиска** ограничивает окрестность узла, ноль означает всю выборку. **Мин. и макс. количество точек** задают, сколько соседей берётся в систему. Ниже минимума ячейка остаётся пустой, выше максимума лишние отбрасываются по удалённости. Минимум защищает от оценки по одной-двум точкам на краю сети, максимум держит время счёта. Разумные значения: минимум 2-4, максимум 16-24.\n\n**Бикубическое сглаживание границ** сгущает грид вдвое или вчетверо перед выделением классов. Это убирает лестницу из прямых углов на границе класса, идущую от размера ячейки. Сглаживается поле вероятностей, а не сама граница, поэтому принадлежность класса не меняется, меняется её разрешение.\n\n**Скругление границ (Chaikin)** работает уже по готовым линиям границ и просто убирает углы. Действует слабее сгущения и применяется поверх него. Ноль итераций отключает.": 'Indicator kriging\n\n**Faults** are supplied as lines and act as a barrier of influence, as in 1.01: a measurement whose segment to the cell crosses the line does not enter the sample. The indicator of every class is kriged with its own barrier, so a class boundary breaks at a fault just as a surface does. Without that a class would flow across a break the bed does not know about.\n\nA cell locked in a fold of a fault is filled from the neighbours. For an indicator this matters more than for a surface: a zone needs an estimate for every class at once, and an empty patch in even one of them knocks the cell out of the zone entirely.\n\n**Search radius** limits the neighbourhood of a node, zero means the whole sample. **Minimum and maximum number of points** set how many neighbours enter the system: below the minimum the cell is left empty, above the maximum the extra ones are dropped by distance. The minimum guards against an estimate made from one or two points at the edge of the network, the maximum keeps the run time down. Reasonable values: minimum 2 to 4, maximum 16 to 24.\n\n**Bicubic smoothing of the boundaries** refines the grid two- or fourfold before the classes are extracted. This removes the staircase of right angles on a class boundary that comes from the cell size. What is smoothed is the field of probabilities rather than the boundary itself, so class membership does not change, only its resolution does.\n\n**Boundary rounding (Chaikin)** works on the finished boundary lines and simply removes corners. It acts more weakly than refinement and is applied on top of it. Zero iterations switches it off.',
    'Разломов подано %d, звеньев %d. Индикатор каждого класса кригуется со своим барьером, поэтому граница категории рвётся на разломе так же, как поверхность. Замер за разломом в выборку ячейки не идёт.': 'Faults supplied %d, segments %d. The indicator of every class is kriged with its own barrier, so a class boundary breaks at a fault just as a surface does. A measurement behind a fault does not enter the sample of a cell.',
    'Сомкнутых стыков разломов: %d.': 'Closed fault junctions: %d.',
    "Недоведённых концов разломов: %d, наибольший зазор %.4g ед. карты. Через такую щель барьер протекает. Замеры с чужого крыла попадают в выборку, и разрыв слабеет. На карте это не видно, линии выглядят сомкнутыми. Доведите концы до соседней линии, привязка по узлу в QGIS делает это за секунду.": 'Fault ends left short: %d, the largest gap is %.4g map units. The barrier leaks through such a gap: measurements from the other wing enter the sample and the break weakens. Nothing shows on the map, the lines look joined. Bring the ends up to the neighbouring line, snapping to a vertex in QGIS does it in a second.',
    'Недоведённых концов разломов: %d, наибольший зазор %.4g ед. карты. У такого конца коридор считает разлом затухающим и оставляет просвет, хотя разрыв там продолжается в соседнее нарушение. Доведите концы до соседней линии.': 'Fault ends left short: %d, the largest gap is %.4g map units. At such an end the corridor treats the fault as dying and leaves a clearance, although the break continues into the neighbouring fault. Bring the ends up to the neighbouring line.',
    "Ординарный или простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет плюс структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\n**Радиус поиска** 0 означает всю выборку, **размер ячейки** 0 - одну пятидесятую меньшей стороны охвата, **радиус корреляции** 0 - треть большей стороны. **Обрезка по контуру скважин** убирает экстраполяцию за пределы данных.\n\n**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Поверхность вдоль разлома рвётся, и изолинии по такому гриду рвутся сами.\n\nЛиния не обязана рассекать площадь насквозь. У затухающего разлома влияние огибает его конец, и поверхность выше конца смыкается. Сгущение изолиний у самого конца при этом нормально. Амплитуда там падает до нуля, и все промежуточные уровни укладываются в узкую полосу.\n\nБарьер проверяется точной геометрией, в сетку разлом не переводится. Поэтому косая линия не даёт ступенек по ячейкам, пустых ячеек вдоль разлома не возникает, а крыло у ячейки определяется само стороной, с которой лежит её центр. Отдельно делить площадь на блоки не нужно. Замер, стоящий точно на разломе, виден с обоих крыльев. Скважина на линии принадлежит обеим сторонам.\n\n**Приближение названо прямо.** По видимости отбираются только соседи, а ковариации между самими замерами остаются евклидовыми. Занулять их нельзя. Система кригинга потеряет положительную определённость и станет вырожденной. Именно из-за этого кригинг с разломами встречается редко, а часть пакетов от него отказалась в пользу минимальной кривизны. Ценой приближения служит то, что вблизи линии веса соседей рассчитаны без учёта разрыва между ними самими. На расстояниях порядка радиуса корреляции это заметно мало, на очень частой сети у самой линии может слегка занижать контраст.\n\nРазломы принимает и 1.02, и 1.04. В 1.02 барьер разрывает связи между узлами сетки, в 1.04 - режет готовые изолинии по линии.\n\n**Преобразование значения** логарифмирует данные перед кригингом. Нужно для величин с разбросом на порядки: коэффициент фильтрации, водопроводимость, содержания с длинным хвостом. Кригуется ln(Z), оценка возвращается через exp и является медианной. Вариограмму, наггет и среднее простого кригинга при этом задавайте в единицах ln. Стандартная ошибка пересчитывается в исходные единицы. Точки со значением ноль и ниже отбрасываются с предупреждением. Логарифм для них не определён.\n\n**Снять полиномиальный тренд** превращает расчёт в регрессию-кригинг. Тренд заданной степени снимается методом наименьших квадратов, кригуются остатки, после построения грида тренд добавляется к оценке обратно. Нужно там, где данные имеют явный уклон по площади и вариограмма из-за него не выходит на плато. Степень 1 это наклонная плоскость, 2 - квадратичная поверхность.\n\n**Дискретизация блока** работает только при включённом блочном кригинге. Ячейка мысленно разбивается на сетку точек N на N, и ковариации усредняются по ним, то есть оценивается среднее по блоку, а не значение в его центре. Четыре хватает почти всегда, большее N считается дольше, а точность растёт мало.\n\nЯчейка, запертая в складке разлома, не видит ни одного замера, и оценивать там не из чего. Такая ячейка берёт среднее по рассчитанным соседям. Сдвиг геометрии ограничен размером самого кармана, а карман мельче складки. Дырка в гриде обошлась бы дороже - по ней рвутся изолинии, разваливаются пояса и искажаются объёмы. Количество запертых ячеек и ширина наибольшего кармана пишутся в журнал. Карманы шире двух ячеек означают, что линия проведена слишком извилисто для выбранного размера ячейки.\n\n**Сгладить грид (Гаусс)** применяется к готовому гриду и не меняет самой оценки. Радиус задаётся в ячейках. Это оформление карты, а не уточнение модели. Пробы после сглаживания воспроизводятся неточно. При блочном кригинге обычно не нужно, там усреднение по блоку уже сгладило поверхность.": 'Ordinary or simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget plus structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\n**Search radius** 0 means the whole sample, **cell size** 0 means one fiftieth of the shorter side of the extent, **correlation range** 0 means a third of the longer side. **Clipping to the well hull** removes extrapolation beyond the data.\n\n**Faults** are supplied as lines and act as barriers of influence: a measurement whose segment to the cell crosses the line does not enter the sample. The surface breaks along the fault, and isolines over such a grid break by themselves.\n\nThe line need not cut across the area. For a dying fault the influence goes round its end, and above the end the surface closes up. A crowding of isolines right at the end is normal: the throw falls to zero there, and all intermediate levels fit into a narrow strip.\n\nThe barrier is tested by exact geometry and the fault is never turned into cells. So a slanted line produces no steps along cell edges, no empty cells appear along the fault, and the wing of a cell follows by itself from the side its centre lies on. There is no need to split the area into blocks. A measurement standing exactly on the fault is visible from both wings: a borehole on the line belongs to both sides.\n\n**The approximation is named plainly.** Only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed: the kriging system would lose positive definiteness and become singular. That is exactly why kriging with faults is rare, and part of the packages dropped it in favour of minimum curvature. The price of the approximation is that near the line the weights of the neighbours are computed without regard for the break between the neighbours themselves. At distances of the order of the correlation range this matters little, on a very dense network right at the line it can slightly lower the contrast.\n\nFaults are accepted by 1.02 and 1.04 as well. In 1.02 the barrier cuts the links between grid nodes, in 1.04 it cuts ready isolines along the line.\n\n**Value transform** takes the logarithm of the data before kriging. It is needed for quantities spread over orders of magnitude: hydraulic conductivity, transmissivity, grades with a long tail. ln(Z) is kriged and the estimate is returned through exp, which makes it a median estimate. The variogram, the nugget and the simple-kriging mean must then be given in ln units. The standard error is converted back to the original units. Points with a value of zero or below are dropped with a warning: the logarithm is not defined for them.\n\n**Remove a polynomial trend** turns the run into regression kriging. A trend of the given degree is removed by least squares, the residuals are kriged, and after the grid is built the trend is added back to the estimate. It is needed where the data have a clear slope across the area and the variogram does not reach a sill because of it. Degree 1 is a tilted plane, degree 2 a quadratic surface.\n\n**Block discretisation** works only with block kriging switched on. The cell is mentally split into an N by N set of points and the covariances are averaged over them, so what is estimated is the mean over the block rather than the value at its centre. Four is almost always enough, a larger N takes longer while the accuracy grows little.\n\nA cell locked in a fold of a fault sees not a single measurement, and there is nothing to estimate from there. Such a cell takes the mean over the computed neighbours: the shift of the geometry is bounded by the size of the pocket itself, and the pocket is finer than the fold. A hole in the grid would cost more, isolines break over it, belts fall apart and volumes come out wrong. The number of locked cells and the width of the largest pocket are written to the log: pockets wider than two cells mean the line has been drawn too sinuously for the chosen cell size.\n\n**Smooth the grid (Gaussian)** is applied to the finished grid and does not change the estimate itself. The radius is given in cells. It is cosmetics for the map rather than an improvement of the model: after smoothing the samples are no longer honoured exactly. With block kriging it is usually not needed, the averaging over the block has already smoothed the surface.',
    "Ординарный или простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет плюс структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\n**Радиус поиска** 0 означает всю выборку, **размер ячейки** 0 - одну пятидесятую меньшей стороны охвата, **радиус корреляции** 0 - треть большей стороны. **Обрезка по контуру скважин** убирает экстраполяцию за пределы данных.\n\n**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Поверхность вдоль разлома рвётся, и изолинии по такому гриду рвутся сами.\n\nЛиния не обязана рассекать площадь насквозь. У затухающего разлома влияние огибает его конец, и поверхность выше конца смыкается. Сгущение изолиний у самого конца при этом нормально. Амплитуда там падает до нуля, и все промежуточные уровни укладываются в узкую полосу.\n\nБарьер проверяется точной геометрией, в сетку разлом не переводится. Поэтому косая линия не даёт ступенек по ячейкам, пустых ячеек вдоль разлома не возникает, а крыло у ячейки определяется само стороной, с которой лежит её центр. Отдельно делить площадь на блоки не нужно. Замер, стоящий точно на разломе, виден с обоих крыльев. Скважина на линии принадлежит обеим сторонам.\n\n**Приближение названо прямо.** По видимости отбираются только соседи, а ковариации между самими замерами остаются евклидовыми. Занулять их нельзя. Система кригинга потеряет положительную определённость и станет вырожденной. Именно из-за этого кригинг с разломами встречается редко, а часть пакетов от него отказалась в пользу минимальной кривизны. Ценой приближения служит то, что вблизи линии веса соседей рассчитаны без учёта разрыва между ними самими. На расстояниях порядка радиуса корреляции это заметно мало, на очень частой сети у самой линии может слегка занижать контраст.\n\nРазломы принимает и 1.02, и 1.04. В 1.02 барьер разрывает связи между узлами сетки, в 1.04 - режет готовые изолинии по линии.\n\n**Преобразование значения** логарифмирует данные перед кригингом. Нужно для величин с разбросом на порядки: коэффициент фильтрации, водопроводимость, содержания с длинным хвостом. Кригуется ln(Z), оценка возвращается через exp и является медианной. Вариограмму, наггет и среднее простого кригинга при этом задавайте в единицах ln. Стандартная ошибка пересчитывается в исходные единицы. Точки со значением ноль и ниже отбрасываются с предупреждением. Логарифм для них не определён.\n\n**Снять полиномиальный тренд** превращает расчёт в регрессию-кригинг. Тренд заданной степени снимается методом наименьших квадратов, кригуются остатки, после построения грида тренд добавляется к оценке обратно. Нужно там, где данные имеют явный уклон по площади и вариограмма из-за него не выходит на плато. Степень 1 это наклонная плоскость, 2 - квадратичная поверхность.\n\n**Дискретизация блока** работает только при включённом блочном кригинге. Ячейка мысленно разбивается на сетку точек N на N, и ковариации усредняются по ним, то есть оценивается среднее по блоку, а не значение в его центре. Четыре хватает почти всегда, большее N считается дольше, а точность растёт мало.\n\n**Заполнять запертые ячейки у разломов** решает, что делать с ячейкой, запертой в складке разлома, откуда не видно ни одного замера. Оценивать там не из чего. По умолчанию ячейка берёт среднее по рассчитанным соседям. Сдвиг геометрии ограничен размером самого кармана, а карман мельче складки. Дырка в гриде обошлась бы дороже - по ней рвутся изолинии, разваливаются пояса и искажаются объёмы. Снимайте флажок, когда пустые ячейки нужны как признак того, что линия проведена слишком извилисто.\n\n**Сгладить грид (Гаусс)** применяется к готовому гриду и не меняет самой оценки. Радиус задаётся в ячейках. Это оформление карты, а не уточнение модели. Пробы после сглаживания воспроизводятся неточно. При блочном кригинге обычно не нужно, там усреднение по блоку уже сгладило поверхность.": 'Ordinary or simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget plus structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\n**Search radius** 0 means the whole sample, **cell size** 0 means one fiftieth of the shorter side of the extent, **correlation range** 0 means a third of the longer side. **Clipping to the well hull** removes extrapolation beyond the data.\n\n**Faults** are supplied as lines and act as barriers of influence: a measurement whose segment to the cell crosses the line does not enter the sample. The surface breaks along the fault, and isolines over such a grid break by themselves.\n\nThe line need not cut across the area. For a dying fault the influence goes round its end, and above the end the surface closes up. A crowding of isolines right at the end is normal: the throw falls to zero there, and all intermediate levels fit into a narrow strip.\n\nThe barrier is tested by exact geometry and the fault is never turned into cells. So a slanted line produces no steps along cell edges, no empty cells appear along the fault, and the wing of a cell follows by itself from the side its centre lies on. There is no need to split the area into blocks. A measurement standing exactly on the fault is visible from both wings: a borehole on the line belongs to both sides.\n\n**The approximation is named plainly.** Only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed: the kriging system would lose positive definiteness and become singular. That is exactly why kriging with faults is rare, and part of the packages dropped it in favour of minimum curvature. The price of the approximation is that near the line the weights of the neighbours are computed without regard for the break between the neighbours themselves. At distances of the order of the correlation range this matters little, on a very dense network right at the line it can slightly lower the contrast.\n\nFaults are accepted by 1.02 and 1.04 as well. In 1.02 the barrier cuts the links between grid nodes, in 1.04 it cuts ready isolines along the line.\n\n**Value transform** takes the logarithm of the data before kriging. It is needed for quantities spread over orders of magnitude: hydraulic conductivity, transmissivity, grades with a long tail. ln(Z) is kriged and the estimate is returned through exp, which makes it a median estimate. The variogram, the nugget and the simple-kriging mean must then be given in ln units. The standard error is converted back to the original units. Points with a value of zero or below are dropped with a warning: the logarithm is not defined for them.\n\n**Remove a polynomial trend** turns the run into regression kriging. A trend of the given degree is removed by least squares, the residuals are kriged, and after the grid is built the trend is added back to the estimate. It is needed where the data have a clear slope across the area and the variogram does not reach a sill because of it. Degree 1 is a tilted plane, degree 2 a quadratic surface.\n\n**Block discretisation** works only with block kriging switched on. The cell is mentally split into an N by N set of points and the covariances are averaged over them, so what is estimated is the mean over the block rather than the value at its centre. Four is almost always enough, a larger N takes longer while the accuracy grows little.\n\n**Fill locked cells at faults** decides what to do with a cell locked in a fold of a fault, from which not a single measurement is visible. There is nothing to estimate from there. By default the cell takes the mean over the computed neighbours: the shift of the geometry is bounded by the size of the pocket itself, and the pocket is finer than the fold. A hole in the grid would cost more, isolines break over it, belts fall apart and volumes come out wrong. Clear the checkbox when empty cells are wanted as a sign that the line has been drawn too sinuously.\n\n**Smooth the grid (Gaussian)** is applied to the finished grid and does not change the estimate itself. The radius is given in cells. It is cosmetics for the map rather than an improvement of the model: after smoothing the samples are no longer honoured exactly. With block kriging it is usually not needed, the averaging over the block has already smoothed the surface.',
    "Запертых ячеек у разломов: %d из %d, заполнено %d по соседям. Такая ячейка попала в карман, откуда не видно ни одного замера. Линия складывается мельче ячейки либо замыкает участок без скважин. Оценивать там не из чего, а пропуск в гриде обошёлся бы дороже, потому что по нему рвутся изолинии и искажаются объёмы. Наибольший карман %d ячеек, настолько же ограничен и сдвиг геометрии.": 'Locked cells at faults: %d of %d, %d filled from the neighbours. Such a cell fell into a pocket from which not a single measurement is visible: the line folds finer than the cell or encloses a patch without boreholes. There is nothing to estimate from there, and a hole in the grid would cost more: isolines break over it and volumes come out wrong. The largest pocket is %d cells, and the shift of the geometry is bounded by the same figure.',
    "Карманы шире двух ячеек, значения в них взяты издалека. Уменьшите ячейку или упростите линию разлома.": 'Pockets wider than two cells: the values in them are taken from far away. Reduce the cell size or simplify the fault line.',
    "Пустых ячеек у разломов: %d из %d. Такая ячейка попала в карман, откуда не видно ни одного замера. Линия складывается мельче ячейки либо замыкает участок без скважин. Оценивать там не из чего. Уменьшите ячейку, упростите линию разлома или снимите лишние изгибы.": 'Empty cells at faults: %d of %d. Such a cell fell into a pocket from which not a single measurement is visible: the line folds finer than the cell or encloses a patch without boreholes. There is nothing to estimate from there. Reduce the cell size, simplify the fault line or remove the extra bends.',
    "\n\n**Зерно ГСЧ** делает прогон воспроизводимым. При одном и том же зерне и тех же параметрах результат получается ровно тем же самым. Это нужно для отчёта, для сравнения вариантов и для того, чтобы коллега увидел ту же картину. Ноль означает случайное зерно, и каждый запуск даёт свой результат.": '\n\n**RNG seed** makes a run reproducible. With the same seed and the same parameters the result comes out exactly the same, which is what a report needs, what comparing variants needs, and what showing a colleague the same picture needs. Zero means a random seed: every run gives its own result.',
    "\n\n**Выборка растра** задаёт способ снятия значения в точке, не совпадающей с центром ячейки. Билинейно усредняет четыре соседние ячейки и даёт гладкий профиль, это умолчание и обычный выбор для отметок и мощностей. Ближайший берёт значение ячейки как есть, без смешивания. Так надо для кодов, меток и любых категориальных величин, где среднее между двумя классами бессмысленно.": '\n\n**Raster sampling** sets how a value is taken at a point that does not coincide with a cell centre. Bilinear averages the four neighbouring cells and gives a smooth profile, this is the default and the usual choice for elevations and thicknesses. Nearest takes the value of the cell as it is, without mixing: that is what codes, labels and any categorical quantities need, where an average between two classes is meaningless.',
    '\n\n**Ширина, высота и размер ячейки** задают учебную сетку. Умолчания подобраны так, чтобы прогон занимал секунды и при этом на карте было что разглядывать. Увеличивать стоит, когда нужен более крупный пример или проверка скорости на большом гриде.': '\n\n**Width, height and cell size** set the teaching grid. The defaults are chosen so that a run takes seconds while there is still something to look at on the map. Raising them makes sense when a larger example is needed or when the speed on a big grid is being tested.',
    "Создаёт синтетический рельеф: наклонная равнина, холмы, извилистая долина с постоянным падением. Рельеф детерминирован по зерну. Между холмами осознанно остаются локальные понижения, чтобы инструменту заполнения было что показывать. Служебный инструмент для примеров руководства и работы без сети, живые данные даёт инструмент 2.01. Выход: GeoTIFF float32 (или int16 флажком) в группе Топография.\n\nФлажок **Овражно-балочная сеть** врезает в рельеф тальвеги с крутыми бортами и отвершками под острым углом. Это самая трудная проверка для построения рельефа по горизонталям. Узкий врез между соседними горизонталями срезается, и на профиле поперёк оврага это видно сразу. Такой рельеф нужен как проверочный набор для инструментов 2.08 и 2.09.\n\nЗаодно выдаются три демо-точки створов возле тальвегов, нарочно сдвинутые в сторону от водотока. Это готовый вход для инструмента 6.04 «Отчёт по створу» и наглядная проверка притяжки. Рядом идут две демо-трассы канав поперёк тальвегов для инструмента 6.05 «Водосбор линии».\n\nДва необязательных выхода дают готовую пару для инструмента 2.12 «Насыпи и выемки»: проектную поверхность и полигоны участков работ. Площадка горизонтальная, её отметка берётся медианой рельефа внутри области. Это не произвольный выбор. Объём есть сумма разностей, и нетто обращается в ноль ровно при отметке, равной среднему, поэтому демо сразу даёт сошедшийся баланс. Сдвиг отметки в дополнительных параметрах уводит его в привозной или вывозной грунт. По умолчанию оба выхода выключены.\n\n**Компактный int16** пишет высоты целыми числами вместо вещественных. Файл выходит вдвое меньше, а высоты округляются до метра. Нужен для поставки демо-данных в комплекте, для работы берите обычный вещественный выход.": 'Creates a synthetic relief: a tilted plain, hills, a winding valley with a steady fall. The relief is deterministic by seed. Local depressions are deliberately left between the hills so the filling tool has something to show. A service tool for the manual examples and for work without a network, live data come from tool 2.01. Output: a float32 GeoTIFF (or int16 by a tick) in the Topography group.\n\nThe **Gully and ravine network** tick cuts thalwegs with steep sides and tributaries at an acute angle into the relief. This is the hardest test for building a relief from contours: a narrow cut between adjacent contours is shaved off, and on a profile across the gully this shows at once. Such a relief is needed as a validation set for tools 2.08 and 2.09.\n\nThree demo gauge points near the thalwegs are also produced, deliberately shifted aside from the stream - ready food for the 6.04 Gauge point report tool and a visual check of the snapping, plus two demo ditch traces across the thalwegs for the 6.05 Catchment of a line tool.\n\nTwo optional outputs give a ready pair for tool 2.12 Cut and fill: a design surface and work area polygons. The pad is horizontal and its elevation is the mean of the relief inside the area. That is not a matter of taste: volume is a sum of differences, and the net turns to zero exactly at the mean, so the demo comes out with a balance that closes. The elevation offset in the advanced parameters moves it into imported or exported soil. Both outputs are off by default.\n\n**Compact int16** writes the elevations as integers instead of floating point. The file comes out half the size and the elevations are rounded to a metre. It is meant for shipping demo data with the plugin, for real work take the ordinary floating point output.',
    "Цилиндрический разрез - развёртка стенки шахтного ствола. Вокруг оси ствола на заданном радиусе берётся окружность с угловым шагом (по умолчанию 1 градус), и поверхности-гриды выбираются вдоль неё.\n\nРазвёртка ложится в оси длина дуги по окружности - высота. Каждая маркирующая поверхность даёт линию своего пересечения со стенкой ствола. При падении пластов линии наклонены и волнисты.\n\nОсь задаётся точечным слоем (устье), радиус - в единицах карты. Вертикальный масштаб как у разреза.\n\n**Угловой шаг** задаёт подробность развёртки по окружности ствола. Один градус даёт 360 столбцов на оборот, этого хватает для большинства задач. Мельче стоит брать только под тонкие наклонные структуры, счёт и объём выхода растут пропорционально.": 'A cylindrical section - the unwrapped wall of a mine shaft. Around the shaft axis at a given radius a circle is taken with an angular step (1 degree by default), and the surface grids are sampled along it.\n\nThe unwrap lies in axes of arc length along the circle and elevation. Each marker surface gives the line of its intersection with the shaft wall: where the beds dip the lines are tilted and wavy.\n\nThe axis is set by a point layer (the collar), the radius is in map units. The vertical scale is as in the section.\n\n**Angular step** sets the detail of the unrolling around the circumference of the hole. One degree gives 360 columns per turn, which is enough for most tasks. Going finer makes sense only for thin inclined structures, the run time and the size of the output grow in proportion.',
    "Создаёт точечный слой скважин со случайными координатами в пределах области. Значение абстрактного компонента (X, %) раскладывается по площади не случайно, а с пространственной структурой, поэтому набор годится для обучения и для проверки инструментов без реальных данных.\n\nОбласть задаётся экстентом (можно по слою, по холсту карты, вручную координатами или рисованием). «Гладкость» задаёт радиус корреляции как долю охвата (больше - крупнее «пятна»). «Доля наггета» задаёт долю дисперсии, приходящуюся на короткомасштабный шум (чем больше, тем меньше предсказуемость). В Журнал выводится стартовая вариограмма - её уточняют кросс-валидацией.\n\nПоля результата: номер скважины, абсолютная отметка кровли (roof), мощность (thick) и содержание X. Диапазоны кровли и мощности по умолчанию близки к реальным калийным данным, их можно изменить в разделе «Дополнительно».\n\nНеобязательные галки добавляют поля для смежных инструментов: напор (head) для градиента потока и категориальный минтип для индикаторного кригинга. Галка K и T добавляет напор и лог-нормальные поля K (коэф. фильтрации) и T = K·мощность для «Удельного расхода (Дарси)». Включённый вывод «Поверхность дрейфа» даёт растр сторонней поверхности и поле dz, линейно с ней связанное, для кригинга с внешним дрейфом.\n\n**Амплитуда разлома** задаёт учебный разрыв. Генератор проводит линию поперёк площади, не доводя её до краёв, и прибавляет амплитуду к значению у всех скважин по одну сторону. Прибавка действует только в пределах длины линии, поэтому выше её конца обе стороны одинаковы и поверхность там обязана смыкаться. Линия выдаётся отдельным выходом **Разлом (демо)** и подаётся дальше в 1.01, 1.02 и 1.04.\n\nПри нуле линия всё равно выдаётся, но сдвига нет. Разлом есть геометрически и отсутствует по значениям. Это удобный контрольный прогон - барьер работает, а рвать нечего.\n\nДля проверки барьера берите амплитуду заметно больше радиуса корреляции, тогда скачок очевиден. Для проверки коридора в 1.04 хватит амплитуды порядка сечения изолиний.\n\nЗначение амплитуды пишется в атрибут throw выходного слоя разлома. Атрибут справочный. Инструменты его не читают, барьер у них геометрический и о величине смещения не знает.\n\n**Добавить поле напора** дописывает к скважинам поле head с напором подземных вод, связанным с рельефом кровли. Оно нужно инструменту 3.04, который считает гидравлический градиент и направление потока. Без этого поля проверить его не на чем.": 'Creates a point "wells" layer with random coordinates within an area and a value of an abstract component (X, %), with a spatial structure. Intended for learning and testing the tools without real data.\n\nThe area is set by an extent (by layer, by map canvas, manually by coordinates or by drawing). "Smoothness" sets the correlation range as a fraction of the extent (larger - bigger "patches"). "Nugget fraction" sets the share of variance due to short-range noise (larger - less predictable). The Log prints the starting variogram - refine it with cross-validation.\n\nResult fields: well number, absolute roof elevation (roof), thickness (thick) and grade X. The default roof and thickness ranges are close to real potash data; you can change them under "Advanced".\n\nOptional checkboxes add fields for the neighbouring tools: head for the flow gradient and a categorical mineral type for indicator kriging. The K and T checkbox adds head and log-normal K (conductivity) and T = K·thickness fields for the \'Specific discharge (Darcy law)\' tool. Enabling the "Drift surface" output gives a raster of a secondary surface and a dz field linearly related to it, for external drift kriging.\n\n**Fault throw** sets a teaching break. The generator draws a line across the area without bringing it to the edges and adds the throw to the value at every well on one side. The addition acts only within the length of the line, so above its end both sides are equal and the surface must close up there. The line is produced as a separate output **Fault (demo)** and is fed further into 1.01, 1.02 and 1.04.\n\nAt zero the line is still produced but there is no shift: the fault exists geometrically and is absent in the values. That is a convenient control run - the barrier works and there is nothing to tear.\n\nTo check the barrier take a throw noticeably larger than the correlation range, then the jump is obvious. To check the corridor in 1.04 a throw of the order of the contour interval is enough.\n\nThe value of the throw is written into the throw attribute of the output fault layer. The attribute is for reference: the tools do not read it, their barrier is purely geometric and knows nothing of the size of the displacement.\n\n**Add a head field** appends a head field to the wells with a groundwater head tied to the relief of the roof. It is needed by tool 3.04, which computes the hydraulic gradient and the direction of flow: without this field there is nothing to test it on.',
    "Когда одни блоки разбурены плотнее других, среднее и гистограмма по всем пробам смещаются в сторону переразведанных участков. Если гуще бурили богатые зоны, статистика завышена. Инструмент даёт каждой пробе вес, обратный локальной плотности, и считает представительное декластеризованное среднее. В скоплении вес меньше, на разрежённых участках больше. Это ячеистая декластеризация, порт GSLIB declus.\n\nРазмер ячейки подбирается перебором размеров либо задаётся вручную. На регулярной сети декластеризация ничего не меняет, веса выходят равными.\n\nВыход: слой точек с полем весов wt и HTML-отчёт. В отчёте сводка, две гистограммы значений, исходная и взвешенная, и кривая среднего от размера ячейки. Декластеризованное среднее идёт в подсчёт запасов и в поле «Среднее для простого кригинга» инструмента 1.01. Поле wt подаётся в гауссову симуляцию 3.06 для взвешенной гистограммы.\n\n**Цель перебора** задаёт, что считать правильным при переборе размера ячейки. Минимум среднего берут, когда сгущение сети попало в богатую зону. Без весов среднее тогда завышено, и правильным считается тот размер, при котором оно минимально. Максимум среднего это зеркальный случай, когда разбурена бедная зона. Выбирают не наугад, а по карте сети, глядя, где скважины стоят гуще.\n\n**Смещений начала сетки** сглаживает произвол в положении сетки. Веса зависят от того, где именно легла её граница, поэтому расчёт повторяется несколько раз со сдвинутым началом, а веса усредняются. Четыре смещения дают устойчивый результат, больше восьми почти ничего не добавляют.": 'Cell declustering (a port of GSLIB declus). When samples are clustered unevenly - some blocks drilled denser - the naive global statistics shift toward the over-sampled areas: if rich zones were drilled denser, the mean and histogram are overstated. The tool gives each sample a weight inversely proportional to the local density (less in a cluster, more on its own) and computes a representative declustered mean.\n\nThe cell size is chosen automatically (a sweep over sizes, picking the minimum declustered mean) or set manually. On a regular grid declustering changes nothing - the weights are equal.\n\nOutput: a point layer with a wt weight field and an HTML report (summary, a histogram of the values, original and weighted, and the curve of the mean against cell size). The declustered mean is a ready estimate for reserve calculation and for the Mean of simple kriging (1.1). The wt field feeds the Gaussian simulation (3.06) for a weighted histogram.\n\n**Sweep objective** sets what counts as right while the cell size is swept. The minimum of the mean is taken when the clustering of the network fell into a rich zone: without weights the mean is overstated, and the right size is the one at which it is lowest. The maximum of the mean is the mirror case, where a poor zone was drilled densely. The choice is not made blindly: look at the map of the network and at where the holes stand closer together.\n\n**Grid origin offsets** smooth out the arbitrariness in the position of the grid. The weights depend on where its boundary happened to fall, so the computation is repeated several times with a shifted origin and the weights are averaged. Four offsets give a stable result, beyond eight there is almost nothing to gain.',
    "Делит горизонтали на два набора: по одному строят рельеф, по второму проверяют результат.\n\nДелится не по объектам, а по **отметкам**. Убрать из построения отдельные звенья одной горизонтали бессмысленно. Соседние звенья того же уровня подскажут ответ, и проверка окажется завышенной. Отложенный уровень исчезает целиком, и восстановить его интерполятор может только по соседним уровням, а это и есть предсказание.\n\nКрайние отметки набора всегда остаются в построении. За пределами набора интерполятор экстраполирует, и невязка там измеряла бы не то, ради чего проверка затевалась.\n\nОба выхода получают поле **hold**: 0 для построения, 1 для проверки. Инструмент **Невязка горизонталей против ЦМР** это поле узнаёт сам и печатает две цифры отдельно.\n\nРабочий порядок: разделить, построить рельеф по набору для построения (например **Topo2Raster**), затем измерить невязку по проверочному набору.\n\n**Сдвиг выбора** меняет, какие именно линии уйдут в проверку при том же шаге. При шаге 5 и сдвиге 0 отложится каждая пятая начиная с первой, при сдвиге 2 - начиная с третьей. Это нужно для повторной проверки на другом наборе. Одна выборка может случайно попасть на удачные или неудачные горизонтали, и совпадение двух прогонов с разным сдвигом даёт куда больше уверенности.": 'Splits the contours into two sets: one is used to build the relief, the other to check the result.\n\nThe split is by **elevation**, not by feature. Holding out individual pieces of a single contour is pointless: the neighbouring pieces of the same level give the answer away and the check comes out flattering. A held-out level disappears entirely, and the interpolator can only restore it from the neighbouring levels, which is what prediction means.\n\nThe extreme levels of the set always stay in the building set: beyond the range the interpolator extrapolates, and a residual there would measure something other than what the check is for.\n\nBoth outputs get a **hold** field: 0 for building, 1 for validation. The **Contour residuals against the DEM** tool recognises this field by itself and prints the two figures separately.\n\nWorking order: split, build the relief from the building set (with **Topo2Raster** for instance), then measure the residual on the validation set.\n\n**Selection offset** changes which lines go into the check at the same step. With a step of 5 and an offset of 0 every fifth line is set aside starting from the first, with an offset of 2 starting from the third. This is needed for a repeat check on another set: one sample may happen to fall on lucky or unlucky contours, and an agreement between two runs with different offsets carries far more weight.',
    "Строит рельеф из векторных данных мультисеточной интерполяцией от грубой сетки к тонкой, по мотивам ANUDEM. Каждый тип входа работает своим ограничением: точки высот и изолинии - жёсткие узлы, тальвеги - принудительное падение вниз по течению (вершины линий должны идти вниз по течению, водотоки OSM и выход инструмента 6.02 подходят как есть), обрывы - барьер **Урез** работает в двух режимах. Плоскость заливает всю площадь внутри\nровной отметкой - это зеркало озера или пруда. Изолиния закрепляет\nтолько линию берега, а поверхность внутри остаётся за точками и\nструктурными линиями. Так строится русло с дном по промерам и\nтальвегу. Переключается галочкой **Урез как плоскость**.\n\nУрез-изолиния и **Заполнить понижения в итоге** работают навстречу друг другу. Первое строит русло, второе его заравнивает, потому что для заполнения русло это обычная яма. Заполнение нужно рельефу суши, чтобы вода стекала, и вредно ЦМР с дном. При таком сочетании инструмент предупреждает в журнале.\n\nсглаживания, поверхности по сторонам независимы, урез воды - по трём приоритетам на каждый объект: у полигона с трёхмерными вершинами урез интерполируется по их высотам и наклоняется вдоль русла, у полигона с отметкой в поле держится плоскостью, без того и другого уровень берётся по минимуму берега. Разнотипные объекты в одном слое разбираются каждый своей веткой. Нужен хотя бы один слой с высотами: точки или изолинии. Все слои приводятся к СК первого заданного слоя, она должна быть метрической. Финальное заполнение понижений флажком. Выход: GeoTIFF float32, высоты в метрах, nodata -9999, слой в группе Топография.\n\n**Трёхмерные тальвеги.** Если у линии тальвега есть отметки вершин, они становятся жёсткими узлами, а не только условием падения. Промер по руслу перестаёт быть подсказкой и начинает задавать дно. Отметки при этом один раз приводятся к падающим вниз по течению, потому что измерения шумят, и вершина, ушедшая вверх, спорила бы с принуждением падения каждую итерацию. Правка идёт только вниз, наибольшая её величина печатается в журнал. Линия без отметок ведёт себя как прежде, разнотипный слой разбирается по объектам.\n\n**Вес измеренных отметок** решает спор в общей ячейке. Точки высот и вершины уплотнённых изолиний идут одним потоком жёстких узлов, и при совпадении в ячейке простое среднее уравнивает их в правах. Измеренная отметка снята прибором, а вершина горизонтали нарисована по линии сечения и уклоняется на пределах половины сечения, поэтому вес больше единицы отдаёт ячейку измерению. Единица (по умолчанию) сохраняет прежнее поведение, старые прогоны воспроизводятся.\n\n**Граница области построения** ограничивает поверхность полигоном, как outer boundary в САПР. Маска накладывается после интерполяции, а не отсечением входа. Данные снаружи продолжают формировать поверхность у самой границы, и края не заворачиваются. Слой границы можно подавать в любой системе координат, геометрия переводится сама.\n\n**Размер ячейки** задаётся в метрах. Он определяет, какие формы рельефа сохранятся. Ячейка должна быть заметно мельче расстояния между соседними горизонталями, иначе склон между ними ляжет в одну-две ячейки и станет ступенькой. Для топоплана масштаба 1:2000 с сечением 1 м разумный старт от двух до пяти метров.\n\n**Функция формы поперёк** задаёт, как поверхность идёт между верхней и нижней линией формы. Линейная даёт прямой откос постоянного уклона, это проектная геометрия отвала или уступа. Плавная скругляет переход у кромок, что ближе к естественному виду отработанного откоса.": 'The **water edge** works in two modes. A plane fills the whole area inside with a flat elevation - that is the mirror of a lake or a pond. A contour fixes only the shore line, while the surface inside stays with the points and the structural lines: this is how a channel with a bed is built from soundings and a thalweg. Switched by the **Water edge as a plane** checkbox.\n\nA contour water edge and **Fill depressions at the end** work against each other: the first builds a channel, the second levels it out, because for the filling a channel is an ordinary pit. The filling is needed for the relief of the land so that water runs off, and it is harmful to a DEM with a bed. With such a combination the tool warns in the log.\n\nBuilds terrain from vector data by multigrid interpolation from a coarse grid to a fine one, in the spirit of ANUDEM. Every input type works as its own constraint: elevation points and contours are hard nodes, streamlines force a downstream drop (line vertices must run downstream, OSM watercourses and the output of tool 6.02 fit as is), cliffs are smoothing barriers with independent surfaces on both sides, the water edge follows three priorities per feature: a polygon with three-dimensional vertices gets its edge interpolated from their heights and sloped along the channel, a polygon with an elevation field is held as a plane, and without either the level is taken from the shore minimum. Mixed feature types in one layer are handled each by its own branch. At least one layer with elevations is required: points or contours. All layers are brought to the CRS of the first given layer, which must be metric. Final depression filling by checkbox. Output: a float32 GeoTIFF, elevations in meters, nodata -9999, the layer in the Topography group.\n\n**Three-dimensional thalwegs.** When a thalweg line carries vertex elevations, they become hard nodes rather than merely a fall condition: a survey along the channel stops being a hint and starts setting the bed. The elevations are brought once to a downstream fall, because measurements are noisy and a vertex that goes uphill would fight the fall enforcement on every iteration. The correction only goes downwards and its largest value is printed to the log. A line without elevations behaves as before, and a mixed layer is handled object by object.\n\nThe **The weight of measured elevations** settles the dispute inside a shared cell. Spot heights and the vertices of densified contours go as one stream of hard nodes, and when they land in the same cell a plain average puts them on an equal footing. A measured elevation was taken with an instrument, while a contour vertex was drawn along a section line and errs within half a contour interval, so a weight above one gives the cell to the measurement. One (the default) keeps the previous behaviour and old runs reproduce.\n\n**Boundary of the build area** limits the surface to a polygon, like the outer boundary in a CAD system. The mask is applied after the interpolation rather than by clipping the input: data outside keep shaping the surface right at the boundary, so the edges do not curl. The boundary layer may be supplied in any coordinate system, the geometry is transformed automatically.\n\n**Cell size** is given in metres and matters more here than in the loaders: it decides which landforms survive at all. The cell has to be noticeably finer than the spacing between neighbouring contours, otherwise the slope between them falls into one or two cells and turns into a step. For a 1:2000 plan with a 1 m interval a reasonable start is two to five metres.\n\n**Cross-section shape function** sets how the surface runs between the upper and the lower form line. Linear gives a straight slope of constant gradient, the design geometry of a dump or a bench. Smooth rounds the transition at the edges, which is closer to the natural look of a worked slope.',
    "Строит изолинии из растра: равномерный шаг или явные уровни (через пробел), главные (утолщённые) изолинии флагом is_index, фильтр коротких линий.\n\nСкругление линий (Chaikin) слегка сглаживает контуры и убирает «октагоны» от грубого грида. Сглаживание самого поля выполняется в инструменте 2D Kriging.\n\nБикубическое сглаживание (сгущение грида ×2…×4) даёт гладкие изолинии без «октагонов» от грубой сетки - это основной способ сглаживания, сильнее скругления линий (Chaikin). Работает и для линий, и для контурных полигонов. Границы поясов совпадают с изолиниями.\n\nПо умолчанию строит и контурные полигоны (пояса между изолиниями) во временный слой - их границы СОВПАДАЮТ с изолиниями, покрытие сплошное. Чтобы их не строить - очистите поле «Контурные полигоны».\n\nПоля: линии - значение уровня (по умолчанию ELEV) и is_index (1 у главных), полигоны - ELEV_MIN/ELEV_MAX (диапазон пояса).\n\nФлажок **Топографические подписи** задаёт линиям одно направление относительно склона, и тогда верх цифры всегда смотрит вверх по склону, как на топокарте. QGIS отсчитывает верх подписи от направления линии, поэтому поворот текста задавать не нужно. В слое остаётся поле up_side: 1 означает, что линия оставлена как была, 0 что развёрнута.\n\nВажно: в настройках подписей слоя должно быть разрешено показывать перевёрнутые подписи. Иначе QGIS доворачивает текст ради читаемости и сводит разворот линий на нет. В стилях **Структура** и **Депрессия** это уже настроено. Если подписываете своим стилем, включите в разделе отрисовки подписей показ перевёрнутых. Топографическая подпись по определению бывает перевёрнутой. На склоне, обращённом на юг, цифра читается вверх ногами.\n\n**Разломы** подаются линиями и режут изолинии точно по линии, а не по ячейкам. Линия входит и в сеть построения поясов, поэтому граница пояса идёт ровно по разлому. Разрыв живёт в векторной части. Грид при этом сплошной, дыр в нём нет.\n\n**Ширина коридора у разлома** задаётся в ячейках, умолчание одна. Зачем она нужна: значения по разные стороны разлома отличаются на всю амплитуду, а скачок приходится на пару соседних ячеек. Контурер рисует в этом промежутке все промежуточные уровни разом, и вдоль линии получается полоса частых изолиний. Геологического смысла у неё нет, это интерполяция поперёк разрыва, которого пласт не знает. Полоса вырезается, а концы освободившихся изолиний притягиваются к самой линии.\n\nНоль отключает вырезание. Меньше ячейки брать незачем, скачок занимает ровно ячейку. Заметно больше - начнут пропадать изолинии, идущие вдоль разлома по делу.\n\nУ затухающего конца разлома остаётся короткий участок частых изолиний длиной около ширины коридора. Это верно по смыслу. Разрыв там сошёл на нет, поверхность смыкается, и рвать её нечем. Изолинии, огибающие конец, сходятся в узкий пучок - так затухающий разлом и выглядит на структурной карте.\n\n**Наименьшая толщина полигона** задаётся в ячейках и отсекает узкие полосы поясов. Толщина считается как удвоенная площадь на периметр. Порог задуман против обрывков у разрыва там, где линии разломов не поданы: у карьеров, обрывов и края области. Пользоваться им надо осторожно. На крутой поверхности с частым сечением нормальный пояс между соседними уровнями сам по себе уже ячейки, и порог в ячейку уберёт с карты почти всё. Инструмент предупреждает в журнале, если отсеял больше половины поясов. Умолчание ноль, то есть отсева нет.\n\n**Уверенность горизонталей** размечает участки, где линия проведена по слабым данным. Разбор приёма и полей drop_min и drop_mean ниже, в разделе про подозрительные участки.": 'Builds isolines from a raster: a uniform step or explicit levels (space-separated), index (thicker) isolines via the is_index flag, a short-line filter.\n\nLine rounding (Chaikin) lightly smooths the contours and removes "octagons" from a coarse grid. Smoothing of the field itself is done in the 2D Kriging tool.\n\nBicubic smoothing (grid densification ×2…×4) gives smooth isolines without "octagons" from a coarse grid - it is the main smoothing method, stronger than line rounding (Chaikin). It works for both lines and contour polygons: band boundaries coincide with the isolines.\n\nBy default it also builds contour polygons (bands between isolines) into a temporary layer - their boundaries COINCIDE with the isolines, coverage is continuous. To skip them - clear the "Contour polygons" field.\n\nFields: lines - the level value (default ELEV) and is_index (1 on index lines); polygons - ELEV_MIN/ELEV_MAX (band range). The **Topographic labels** tick gives the lines a single direction relative to the slope, so that the top of the figure always faces up the slope, as on a topographic map. QGIS measures the top of a label from the direction of the line, so no text rotation needs to be set. The layer keeps an up_side field: 1 means the line was left as it was, 0 that it was reversed.\n\nImportant: the layer labelling must be allowed to show upside-down labels. Otherwise QGIS turns the text around for readability and cancels the effect of reversing the lines. In the **Structure** and **Depression** styles this is already set. If you label with a style of your own, enable showing upside-down labels in the label rendering section. A topographic label is upside down by definition on a slope facing south.\n\n**Faults** are supplied as lines and cut the isolines exactly along the line, not along cell edges. The line also enters the network used to build the belts, so the boundary of a belt runs exactly along the fault. The break lives in the vector part: the grid itself stays solid, with no holes in it.\n\n**Corridor width at a fault** is given in cells, the default is one. Why it is needed: the values on the two sides of a fault differ by the whole throw, while the jump falls on a pair of neighbouring cells. The contourer draws every intermediate level at once in that gap, and a strip of crowded isolines appears along the line. It carries no geological meaning, it is interpolation across a break the bed does not know about. The strip is cut out, and the ends of the freed isolines are snapped to the line itself.\n\nZero switches the cutting off. There is no point taking less than a cell: the jump occupies exactly one cell. Noticeably more and isolines that run along the fault for a reason will start to disappear.\n\nAt the dying end of a fault a short stretch of crowded isolines remains, about the width of the corridor, and that is right in meaning: the break has come to nothing there, the surface closes up and there is nothing to tear. Isolines going round the end converge into a narrow bundle, which is exactly how a dying fault looks on a structural map.\n\n**Smallest polygon thickness** is given in cells and filters out narrow strips of belts. The thickness is taken as twice the area over the perimeter. The threshold is meant against fragments at a break where fault lines have not been supplied: at open pits, cliffs and the edge of the area. It must be used with care. On a steep surface with a fine interval a normal belt between neighbouring levels is itself narrower than a cell, and a threshold of one cell will mow the map down. The tool warns in the log if it has filtered out more than half of the belts. The default is zero, that is, no filtering.\n\n**Contour confidence** marks the stretches where a line was drawn over weak data. The device itself and the drop_min and drop_mean fields are covered below, in the section on suspicious stretches.',
    'Управление профилями обработки. Профиль - это именованный набор «вариограмма (Структура 1: наггет, тип, порог, радиус, азимут, оси) + отсев ураганных проб». Профили сохраняют «Вариограмма» и «Кросс-валидация», а подставляет «2D Kriging».\n\nДействие: Показать список (в Журнал), Сохранить вручную (по полям в «Дополнительно»), Удалить выбранный, Очистить все.\n\nСписки профилей в выпадающих полях обновляются при открытии окна: сохранили профиль - переоткройте инструмент, чтобы он появился.\n\nПоля в разделе «Дополнительно» нужны только для действия «Сохранить вручную». Они повторяют структуру вариограммы, и смысл у них тот же, что в 1.06.\n\n**Модель: тип** задаёт форму кривой. Сферическая выходит на плато на радиусе корреляции и подходит почти везде. Экспоненциальная подходит к плато асимптотически, годится для величин с резкими локальными изменениями. Гауссова даёт гладкое начало кривой и берётся для плавных полей вроде отметок кровли. Степенная плато не имеет вовсе и описывает поле без предела изменчивости.\n\n**Модель: анизотропия** это отношение малой оси к главной. Единица означает изотропию, круг. Значение 0.5 означает, что поперёк главного направления корреляция обрывается вдвое быстрее. Главное направление задаётся азимутом. Обе величины берутся с вариограммной карты 1.07, на глаз их не подобрать.\n\nПрофиль удобен тем, что одна подобранная вариограмма переиспользуется во всех расчётах по одному пласту, и в отчёте видно, каким набором параметров построена каждая карта.': 'Manage processing profiles. A profile is a named set of "variogram (Structure 1: nugget, type, sill, range, azimuth, axes) + outlier removal". Profiles are saved by "Variogram" and "Cross-validation", and applied by "2D Kriging".\n\nAction: Show list (to the Log), Save manually (from the fields under "Advanced"), Delete selected, Clear all.\n\nProfile drop-down lists refresh when the window opens: after saving a profile, reopen the tool so it appears.\n\nThe fields in the Advanced section are needed only for the Save manually action. They repeat the structure of a variogram and mean the same as in 1.06.\n\n**Model: type** sets the shape of the curve. Spherical reaches a sill at the correlation range and suits almost everywhere. Exponential approaches the sill asymptotically and suits quantities with sharp local changes. Gaussian gives a smooth start of the curve and is taken for smooth fields such as roof elevations. Power has no sill at all and describes a field without a limit of variability.\n\n**Model: anisotropy** is the ratio of the minor axis to the major one. One means isotropy, a circle. A value of 0.5 means that across the main direction the correlation dies out twice as fast. The main direction is set by the azimuth. Both values are read off the variogram map of 1.07, they cannot be guessed by eye.\n\nA profile is convenient because one fitted variogram is reused in every computation over the same bed, and the report then shows which set of parameters each map was built with.',
    "Считает карту фрактальной размерности поверхности вариограммным методом. В скользящем окне строится лог-лог вариограмма по шагам от одной до N ячеек (шаг один это соседние ячейки, шаг четыре это ячейки через три). Её наклон даёт показатель Хёрста H, размерность D = 3 - H. Гладкие дифференцируемые участки дают D около 2, изрезанные и шумные - ближе к 3. перепады D подчёркивают зоны тектонических нарушений, границы блоков и смену характера рельефа кровли.\n\nВыход - грид D, готовый для «1.2 Изолинии из растра» (галка в дополнительных добавит H вторым каналом), глобальные D и H по всей поверхности печатаются в журнал. Малое окно (5-8 ячеек) показывает микроструктуру, большое (12-20) - региональные зоны. Растр должен быть в метрической системе координат.\n\n**Полурадиус окна** задаёт половину стороны скользящего окна в ячейках, то есть окно выходит размером в два полурадиуса плюс одна ячейка. Меньше окно - подробнее карта размерности, но оценка в каждом окне менее устойчива, потому что строится по меньшему количеству пар. Восемь ячеек это разумный старт, ниже четырёх результат становится шумом.": 'Computes a fractal-dimension map of a surface by the variogram method: a log-log variogram over lags of 1..N cells is built in a sliding window, its slope gives the Hurst exponent H, the dimension D = 3 - H. Smooth differentiable areas give D near 2, rugged and noisy ones tend to 3; the steps of D highlight zones of tectonic disturbance, block boundaries and changes of the roof relief character.\n\nThe output is a D grid ready for "1.2 Isolines from a raster" (an advanced checkbox adds H as band 2); the global D and H over the whole surface are printed to the log. A small window (5-8 cells) shows the microstructure, a large one (12-20) - regional zones. The raster must be in a metric CRS.\n\n**Window half-radius** sets half the side of the moving window in cells, so the window comes out two half-radii plus one cell across. A smaller window gives a more detailed map of the dimension, but the estimate in each window is less stable because it rests on fewer pairs. Eight cells is a reasonable start, below four the result turns into noise.',
    "Площадь водосбора приёмника: нагорной канавы, лотка, кювета дороги или контура карьера. Отвечает на вопрос, какую площадь приёмник перехватывает, когда самого приёмника на ЦМР нет.\n\nВходом служат линии или полигоны. Линия растеризуется в ячейки, все они берутся приёмниками, и водосбор это множество ячеек, чей путь стока приходит в любую ячейку трассы. Полигон считается приёмником целиком, и контур, и вся площадь внутри. Внутри залитой депрессии (карьера) направления стока условны, и опора на всю внутренность снимает от них зависимость. Дырки полигона входят в приёмник тоже. Трасса может быть ломаной, может пересекать водораздел и может выходить за рамку ЦМР: наружная часть просто не участвует.\n\nВрезка трассы - отдельная галочка и другой вопрос. Удержит ли канава поток, если она мельче местных форм рельефа. Врезка опускает рельеф вдоль трассы на заданную глубину и тем самым меняет гидрологию, поэтому результат зависит от глубины и по умолчанию она выключена.\n\nВыход: полигоны водосборов с атрибутами (площадь, высоты, средний уклон, длина трассы или контура, площадь приёмника) и HTML-отчёт. Единицы метрические: ЦМР в метрах в метровой системе координат.\n\nВодосборы строятся по топологии рельефа. На территориях без чётких границ стока - плоские поймы, гидравлические перетоки, подпоры - результат следует проверять гидродинамическим моделированием.\n\n**Профиль врезки** задаёт форму канавы, которую инструмент вдавливает в рельеф. Постоянная глубина подходит для нагорной канавы с ровным дном. Жёлоб с уклоном к стоку задаёт дну падение, и вода в канаве не встаёт на плоских участках, а идёт к устью.": 'The catchment area of an intake: a hillside ditch, a chute, a road gutter or an open pit outline. It answers the question of how much area the intake intercepts when the intake itself is not present on the DEM.\n\nThe input is lines or polygons. A line is rasterised into cells, all of them are taken as seeds, and the catchment is the set of cells whose flow path arrives at any cell of the trace. A polygon is seeded by its whole interior together with the outline: inside a filled depression (an open pit) the flow directions are arbitrary, and seeding by the interior removes the dependence on them, the polygon holes are included in the seed as well. The trace may be a polyline, may cross a divide and may run outside the DEM frame: the outside part simply does not take part.\n\nBurning the trace is a separate checkbox and a different question: will the ditch hold the flow if it is shallower than the local landforms. Burning lowers the relief along the trace by a given depth and thereby changes the hydrology, so the result depends on the depth and it is off by default.\n\nOutput: catchment polygons with attributes (area, elevations, mean slope, trace or outline length, seed area) and an HTML report. Units are metric: a DEM in metres in a metric coordinate system.\n\nCatchments are built from the topology of the relief. On terrain without clear flow boundaries - flat floodplains, hydraulic transfers, backwater - the result should be verified by hydrodynamic modelling.\n\n**Burn profile** sets the shape of the ditch the tool presses into the relief. A constant depth suits a catch ditch with a level bottom. A trough sloping to the outlet gives the bottom a fall, so the water in the ditch does not stand still on flat stretches but moves towards the mouth.',
    "Создаёт точечный слой геофизических профилей для обучения и проверки инструментов без реальных данных. Профили идут параллельно, точки стоят по пикетам. Режима два, электроразведка и оседания.\n\nЭлектроразведка: кажущееся сопротивление ρк (Ом·м), потенциал естественного поля ЕП (мВ) и вызванная поляризация ВП (мВ/В). Аномалия заложена компактным низкоомным пятном (обводнение или замещение), а не полосой вдоль профилей. Поэтому на каждом профиле она приходится на свой пикет, и по одному профилю её границы не построить. ρк проваливается с фоновых десятков Ом·м до единиц, ЕП даёт отрицательный минимум. Поле rho_k интерполируется 2D Kriging или минимальной кривизной, аномалия оконтуривается изолиниями.\n\nОседания (мульда): оседание (мм) в виде мульды сдвижения над отработанной площадью, по нескольким турам. По одним пикетам можно посчитать разность между турами.\n\nВо всех режимах добавлены отметка z (м) и истинное значение без шума для проверки точности интерполяции против эталона. Диапазоны и количество туров меняются в разделе «Дополнительно».\n\nПоля электроразведки: profile, picket_m, pk, z, rho_k, rho_true, sp, vp. Поля оседаний: profile, picket_m, pk, tour, z, settle, settle_true.\n\n**Шаг пикетов** задаёт расстояние между точками вдоль профиля в метрах. Он же задаёт подробность учебных данных. Двадцать метров это обычная съёмочная сеть. Мельче берите тогда, когда надо посмотреть, как инструменты ведут себя на плотных наблюдениях.": 'Creates a point layer of geophysical profiles for learning and testing the tools without real data. Parallel profiles with pickets. Two modes.\n\nElectrical prospecting: apparent resistivity rho_k (Ohm*m), self-potential SP (mV) and induced polarisation IP (mV/V). A low-resistivity anomaly is embedded as a compact spot (water saturation or replacement), not a stripe, so the profiles are not synchronous. rho_k drops from a background of tens of Ohm*m to units, SP shows a negative minimum. The rho_k field is interpolated with 2D Kriging or minimum curvature, the anomaly is outlined by isolines.\n\nSubsidence (trough): settlement (mm) as a subsidence trough over a mined area, across several tours. The difference between tours at the same pickets gives the settlement rate.\n\nIn all modes a surface elevation z (m) and a noise-free true value are added, to check interpolation accuracy against a reference. Ranges and the number of tours are changed under Advanced.\n\nElectrical fields: profile, picket_m, pk, z, rho_k, rho_true, sp, vp. Subsidence fields: profile, picket_m, pk, tour, z, settle, settle_true.\n\n**Picket step** sets the distance between points along a profile in metres. It also sets the detail of the teaching data: twenty metres is an ordinary survey network, going finer makes sense to watch how the tools behave on dense observations.',
    "Загружает по рамке из OpenStreetMap слои для работы с рельефом. Это водотоки, водоёмы, вершины с отметками, обрывы с насыпями и береговая линия.\n\nКаждый слой приходит в том виде, в каком его ждут инструменты группы. Водотоки в OSM нарисованы вниз по течению, то есть это готовые тальвеги. Водоёмы берутся плоскостями постоянной высоты, а обрывы и насыпи линиями разрыва. Водоёмы собираются из замкнутых контуров way, составные мультиполигоны пока пропускаются.\n\nВыход: до пяти слоёв в группе Топография, в системе координат проекта. Общие поля name и osm_id, у водотоков дополнительно waterway, у водоёмов water, у вершин ele (высота, м), у обрывов kind. Публичные серверы Overpass ограничивают размер запроса, поэтому для больших территорий уменьшайте рамку. Данные: © участники OpenStreetMap, ODbL.\n\n**Предел площади рамки** страхует от запроса на пол-страны. Сервер такой запрос отклонит, а ожидание займёт минуты. При превышении инструмент останавливается и просит уменьшить рамку.\n\n**Таймаут запроса** задаёт, сколько ждать ответа. Публичный сервер бывает загружен, и при отказе запрос уходит на зеркало. Увеличивать стоит для больших рамок, а не для медленного канала.": 'Downloads terrain-related layers from OpenStreetMap by extent: watercourses (drawn downstream in OSM, ready-made streamlines), water bodies as constant-elevation planes, peaks with ele marks, cliffs and embankments as breaklines, the coastline. Output is in the project CRS. Public Overpass servers have limits, shrink the extent for large areas. Water bodies come from closed ways, compound multipolygons are skipped for now. Output: up to five layers in the Topography group. Common fields name and osm_id, watercourses also carry waterway, water bodies water, peaks ele (elevation, m), cliffs kind. Data: © OpenStreetMap contributors, ODbL.\n\n**Extent area limit** guards against a request covering half a country: the server will reject it and the wait will take minutes. On exceeding the limit the tool stops and asks for a smaller extent.\n\n**Request timeout** sets how long to wait for an answer. The public server is sometimes busy, and on a refusal the request goes to a mirror. Raising it makes sense for large extents rather than for a slow connection.',
    "Кригинг с внешним дрейфом (External Drift) оценивает поле по точкам там, где оно закономерно связано со сторонней величиной, известной всюду в виде растра. Такой величиной бывает структурная поверхность соседнего пласта, грубая региональная модель или сейсмический атрибут.\n\nДрейф снимается регрессией значения на растр, кригуются остатки, дрейф возвращается к оценке из того же растра. Это та же схема регрессия-кригинг, что и флажок «Снять полиномиальный тренд» у «2D Kriging», только дрейф здесь не функция координат, а функция внешнего значения. Степень дрейфа 1 (линейный) почти всегда достаточна.\n\nВариограмму задавайте по ОСТАТКАМ. Растр дрейфа и точки должны быть в одной системе координат. Ячейки вне покрытия растра дрейфа остаются пустыми. Поиск, анизотропия, обрезка и стандартная ошибка - как у «2D Kriging».\n\n**Сгладить грид (Гаусс)** и **радиус сглаживания** в ячейках применяются к готовому гриду и оценку не меняют. Это оформление карты. После сглаживания пробы воспроизводятся неточно. С внешним дрейфом сглаживать обычно не нужно, поверхность и так следует за формой дрейфа.": 'External Drift Kriging: estimation from points when the field is systematically related to a secondary variable known everywhere as a raster (the structural surface of an adjacent seam, a coarse regional model, a seismic attribute).\n\nThe drift is removed by regressing the value on the raster, the residuals are kriged, and the drift is added back from the same raster. This is the same regression-kriging scheme as the "Remove polynomial trend" option of "2D Kriging", only here the drift is a function of the external value, not of the coordinates. Drift degree 1 (linear) is almost always enough.\n\nFit the variogram on the RESIDUALS. The drift raster and the points must share the CRS. Cells outside the drift raster coverage are left empty. Search, anisotropy, clipping and the standard error are as in "2D Kriging".\n\n**Smooth the grid (Gaussian)** and the **smoothing radius** in cells are applied to the finished grid and do not change the estimate. This is cosmetics for the map: after smoothing the samples are no longer honoured exactly. With an external drift smoothing is usually not needed, the surface already follows the shape of the drift.',
    "Скользящий контроль (leave-one-out): каждая скважина по очереди исключается, её значение предсказывается кригингом по остальным, и сравнивается с фактическим. Помогает подобрать вариограмму (наггет, радиус, модель) по величине ошибки, а не на глаз.\n\nВ Журнал выводятся метрики: ME (смещение, к 0), RMSE (меньше - лучше), MSDR (к 1 - вариограмма адекватна по масштабу), R. Перебирайте параметры и сравнивайте RMSE и MSDR.\n\nНеобязательный слой остатков - точки со следующими полями:\n  • <номер скважины> - если задано «Поле номера скважины»,\n  • <имя проверяемого поля> - фактическое значение (факт),\n  • z_est - оценка кригинга по остальным точкам (LOO),\n  • error - оценка минус факт (минус: занижено, плюс: завышено),\n  • abs_error - модуль ошибки,\n  • std_resid - стандартизованный остаток: error / стандартную ошибку кригинга, со знаком (это не дисперсия).\nПо нему видно, где модель промахивается.\n\nHTML-отчёт (по умолчанию) открывается в просмотрщике результатов: интерактивный график «оценка vs факт», гистограмма ошибок и таблица метрик.\n\n**Снять полиномиальный тренд** и **степень тренда** повторяют одноимённые параметры 2D Kriging и нужны, чтобы проверка шла в тех же условиях, что и будущий расчёт. Проверять вариограмму без тренда, а строить грид с ним, значит мерить не то.\n\n**Сохранить профиль под именем** записывает проверенный набор параметров под указанным именем, и дальше он подставляется в 2D Kriging одним выбором. Пустое поле означает, что профиль не сохраняется, и результат проверки остаётся только в отчёте.": 'Leave-one-out cross-validation: each well is removed in turn, its value is predicted by kriging from the rest, and compared with the actual value. Helps tune the variogram (nugget, range, model) by error rather than by eye.\n\nThe Log reports metrics: ME (bias, → 0), RMSE (lower is better), MSDR (→ 1 means the variogram is adequate in scale), R. Try different parameters and compare RMSE and MSDR.\n\nResiduals layer (opt.) - points with the following fields:\n  • <well number> - if "Well number field" is set;\n  • <validated field name> - the actual value;\n  • z_est - kriging estimate from the other points (LOO);\n  • error - estimate minus actual (minus: under, plus: over);\n  • abs_error - absolute error;\n  • std_resid - standardized residual: error / kriging standard error, signed (not a variance).\nIt shows where the model misses.\n\nThe HTML report (default) opens in the result viewer: an interactive "estimate vs actual" plot, an error histogram and a metrics table.\n\n**Remove a polynomial trend** and **trend degree** repeat the parameters of the same name in 2D Kriging and are needed so that the check runs under the same conditions as the future computation. Checking a variogram without a trend and then building the grid with one means measuring the wrong thing.\n\n**Save the profile under a name** records the checked set of parameters under the given name, and from then on it is applied in 2D Kriging by a single choice. An empty field means the profile is not saved and the result of the check stays in the report only.',
    "Создаёт учебный карьер: волнистое основание, эллиптический карьер с уступами и бермами, съезд, прорезающий уступы, отвал с плоским верхом и сходящуюся нагорную канаву. Всё детерминировано зерном, поэтому один и тот же набор повторяется от прогона к прогону.\n\n**Что построить** предлагает три готовых набора: карьер с бермами, простой уступ или отвал. Для первого знакомства берите как есть. Параметры ниже действуют только при выборе «по своему», а что поставил готовый набор, печатается в журнал.\n\nГлавная ценность - второй выход, истинные структурные линии с трёхмерными вершинами: бровки, подошвы и тальвег канавы с полем связи пары. На дуге съезда линии уступов разорваны, у канавы три линии сходятся в точку. Пара растр-линии служит эталоном для 2.13 (полнота и точность детектора меряются числом), готовым входом для построения поверхности и учебным примером - и всё это без закрытых данных.\n\n**Охват** только кладёт демо на место и не меняет его размер. Формы карьера физичны, уступ 10 м при откосе 7 м, и растягивать их до километров бессмысленно. Размер задают «Ширина» и «Высота» в ячейках. Если у проекта система координат местная или неизвестная, выберите её же в «СК выхода». Пересчёт охвата из неизвестной системы в UTM даёт бессмыслицу, и демо уедет неизвестно куда.\n\nВыходы: GeoTIFF float32 и линейный слой LineStringZ с полями kind (brow, toe, thalweg) и link, в группе Топография.\n\n**Шум съёмки** добавляет к учебному рельефу случайную составляющую заданной величины в метрах. Нужен затем, что на идеально гладком карьере детектор бровок работает слишком хорошо и ничего не проверяет. Умолчание близко к точности реальной съёмки. Ноль даёт чистый эталон, десятые доли метра - условия, близкие к рабочим.": '**What to build** - a choice of three ready sets: a pit with berms, a simple bench or a dump. For a first acquaintance take it as it is, nothing needs changing. The parameters below take effect only with "my own" chosen, and what the preset set is printed to the log.\n\nCreates a demo open pit: an undulating base, an elliptical pit with benches and berms, a ramp cutting through the benches, a flat-top dump and a converging perimeter ditch. Everything is deterministic by the seed.\n\nThe main value is the second output, the true structural lines with 3D vertices: crests, toes and the ditch thalweg with a pair link field. On the ramp arc the bench lines are honestly broken, and the three ditch lines converge into a point. The raster-lines pair serves as a reference for 2.13 (the completeness and the precision of the detector are measured as numbers), as a ready input for surface building and as a teaching example - all without closed data.\n\n**The extent** only places the demo and does not change its size: the shapes of the pit are physical, a 10 m bench on a 7 m face, and stretching them to kilometres makes no sense. The size is set by the width and the height in cells. If the project uses a local or an unknown coordinate system, choose the same one in the output CRS: reprojecting an extent out of an unknown system into UTM gives nonsense and the demo lands nowhere.\n\nOutputs: a float32 GeoTIFF and a LineStringZ layer with the kind (brow, toe, thalweg) and link fields, in the Topography group.\n\n**Survey noise** adds a random component of the given size in metres to the teaching relief. It is needed because on a perfectly smooth open pit the detector of breaks works too well and tests nothing. The default is close to the accuracy of a real survey. Zero gives a clean reference, tenths of a metre give conditions close to the working ones.',
    "Превращает линии бровок и подошв в рабочие структурные линии: снимает отметки с ЦМР, собирает формы бровка-подошва и раскладывает их по двум слоям, Верх и Низ, с общим полем связи. Выход подаётся дальше как есть, править вручную нечего.\n\n**Два сценария.** Первый - линии пришли из 2.13 по плотной съёмке. Второй - линии уже есть в топографическом комплекте, потому что бровки там описываются обязательно и своими кодами классификатора. Детектор в этом случае не нужен вовсе, а нужно ровно то, что делает этот инструмент. Вид линии в комплекте закодирован, а какая бровка с какой подошвой образуют форму - нет, и связь приходится собирать. Таких комплектов много, а плотных съёмок мало.\n\n**ЦМР необязательна.** Спуск по склону отвечает на один вопрос: где низ. Когда у линий есть собственные отметки (выход 2.16), ответ уже в данных, и рельеф не нужен - подошвой считается ближайшая линия, лежащая ниже бровки. Это разрывает круг топографического сценария, где рельеф как раз и строится, и подать его в спуск нечего. С ЦМР работает прежний спуск, он точнее на кривом борту с узкими бермами.\n\nПары собираются спуском по склону, а не по близости. От каждой пробной вершины бровки идёт спуск по направлениям стока, пока не встретится подошва, и подошвы голосуют. Так работает физика уступа. Вода с бровки скатывается по откосу к его подошве. На кривом борту с узкими бермами ближайшая по расстоянию подошва часто принадлежит соседнему уступу, и выбор по близости ошибается там, где спуск прав.\n\nОдна подошва может собрать несколько бровок, и это норма. Трассировка режет длинную бровку на куски, и все куски спускаются к той же подошве. Результат группируется по подошве. Форма в выходе это одна подошва и множество бровок при ней, связанных общим полем. Подошва пишется один раз, а не по разу на каждую бровку.\n\nНепарные линии не пропадают молча, а уходят в третий слой с причиной в атрибуте. Спуск не дошёл до подошвы (обычно предел пути мал или бровка ложная) либо разошёлся по разным подошвам (обычно линия склеила два уступа).\n\n**Поле вида читается терпимо.** 2.13 пишет brow и toe, а в сдаточном комплекте будет «Бровка откоса, насыпи, выемки укреплённая» или код 62350400. Понимаются значения из 2.13, коды бровок из классификаторов и названия со словами «бровка» или «подошва». Как прочитано каждое значение, печатается в журнал таблицей, а неузнанные значения перечисляются отдельно и пропускаются. Значение, которое не удалось прочитать, не угадывается.\n\nОтсечка по перепаду повторяет фильтр 2.13: сюда можно подать весь слой кандидатов и отобрать значимые прямо здесь, не заводя отдельный отфильтрованный слой. Выходы: два линейных слоя LineStringZ с полями kind и link, готовые входы для построения поверхности, и слой непарных.\n\n**Доля согласных проб** задаёт порог, при котором пара бровки и подошвы считается состоявшейся. Согласной считается проба вдоль линии, где встречный ход подтверждает пару. Значение 0.4 означает, что подтвердить должны хотя бы четыре пробы из десяти. Поднимать стоит на чистой съёмке, где ложных пар быть не должно, опускать - на шумной, где иначе слишком много линий уйдёт в непарные.": 'Turns crest and toe lines into working structural lines: takes the elevations off the DEM, assembles crest-toe pairs and lays them into two layers, Top and Bottom, with a shared link field. The output goes on as it is, with nothing to fix by hand.\n\n**Two scenarios, and the second matters more.** The first is obvious: the lines came from 2.13 over a dense survey. In the second the lines are already in a topographic deliverable, where crests are described as a matter of course and carry their own classifier codes. No detector is needed there, and what is needed is exactly what this tool does: the kind of a line is coded in the deliverable, but which crest goes with which toe is not, and the link has to be assembled. There are many such deliverables and few dense surveys.\n\nThe pairs are assembled by descending the slope rather than by proximity. From every probe vertex of a crest a descent follows the flow directions until a toe is met, and the toes vote. This is how a bench works physically: water from the crest runs down the face exactly to its toe. On a curved wall with narrow berms the nearest toe by distance often belongs to the neighbouring bench, and the choice by proximity errs where the descent is right.\n\nOne toe may gather several crests, and that is normal: the tracing cuts a long crest into pieces, and every piece descends to the same toe. The result is grouped by the toe, so in the output a form is one toe with a set of crests at it sharing a link field, and the toe is written once rather than once per crest.\n\nUnpaired lines do not vanish silently, they go into a third layer with the reason in an attribute: the descent did not reach a toe (usually the path limit is too small or the crest is false) or the descent scattered over different toes (usually the line has glued two benches together).\n\n**The DEM is optional.** The descent answers a single question: which way is down. When the lines carry elevations of their own (the output of 2.16) the answer is already in the data and no terrain is needed - the toe is the nearest line lying below the crest. This breaks the circle of the topographic scenario, where the terrain is being built in the first place and there is nothing to feed the descent. With a DEM the former descent is used, it is more accurate on a curved wall with narrow berms.\n\n**The kind field is read tolerantly.** 2.13 writes brow and toe, while a deliverable will carry something like a reinforced crest of a slope, a fill or a cut, or the code 62350400. The values of 2.13, the crest codes of the classifiers and names containing the words for a crest or a toe are all understood. How every value was read is printed to the log as a table, and unrecognised values are listed separately and skipped: guessing blindly is worse than saying it did not understand.\n\nThe drop cut-off repeats the filter of 2.13: the whole candidate layer can be supplied here and the significant ones selected right away, with no separate filtered layer. Outputs: two LineStringZ layers with the kind and link fields, ready inputs for surface building, and a layer of the unpaired.\n\n**Share of agreeing samples** sets the threshold at which a pair of a break and a toe counts as established. A sample along the line counts as agreeing when the reverse pass confirms the pair. A value of 0.4 means at least four samples out of ten have to confirm it. Raise it on a clean survey where there should be no false pairs, lower it on a noisy one where too many lines would otherwise go to the unpaired layer.',
    '\n\n**Заполнить понижения** готовит рельеф к расчёту стока. В спутниковой ЦМР полно ложных ям в одну-две ячейки: шум съёмки, тени под кронами, мосты, принятые за плотины. Поток в такой яме останавливается, и вниз по течению сеть распадается. Заполнение поднимает дно ям до уровня перелива по Planchon-Darboux.\n\n**Epsilon уклона** задаёт минимальный уклон в метрах на ячейку, который остаётся после заполнения. Без него залитое понижение становится идеально плоским, а на плоскости у потока нет направления, и он снова встаёт. Значение по умолчанию 0.001 м пренебрежимо мало для отметок и достаточно для однозначного направления. Ноль оставляет плоскость.\n\nФлажок стоит снимать осознанно. Карст, мульды оседания и бессточные котловины это НАСТОЯЩИЕ понижения, и заполнение их сотрёт. На Верхнекамском месторождении это прямо касается участков оседания над отработанными панелями.': '\n\n**Fill depressions** prepares the relief for a flow computation. A satellite DEM is full of false pits one or two cells across: survey noise, shadows under canopy, bridges taken for dams. The flow stops in such a pit and downstream the network falls apart. Filling raises the bottom of the pits to the level of the spill following Planchon-Darboux.\n\n**Slope epsilon** sets the minimum slope in metres per cell that is left after filling. Without it a filled depression becomes perfectly flat, and on a flat surface the flow has no direction and stops again. The default of 0.001 m is negligible for the elevations and enough for an unambiguous direction. Zero leaves the surface flat.\n\nThe checkbox should be cleared deliberately. Karst, subsidence troughs and closed basins are REAL depressions, and filling will wipe them out. At the Verkhnekamskoye deposit this applies directly to the areas of subsidence above mined-out panels.',
    "Ординарный или простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет плюс структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\n**Радиус поиска** 0 означает всю выборку, **размер ячейки** 0 - одну пятидесятую меньшей стороны охвата, **радиус корреляции** 0 - треть большей стороны. **Обрезка по контуру скважин** убирает экстраполяцию за пределы данных.\n\n**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Поверхность вдоль разлома рвётся, и изолинии по такому гриду рвутся сами.\n\nЛиния не обязана рассекать площадь насквозь. У затухающего разлома влияние огибает его конец, и поверхность выше конца смыкается. Сгущение изолиний у самого конца при этом нормально. Амплитуда там падает до нуля, и все промежуточные уровни укладываются в узкую полосу.\n\nБарьер проверяется точной геометрией, в сетку разлом не переводится. Поэтому косая линия не даёт ступенек по ячейкам, пустых ячеек вдоль разлома не возникает, а крыло у ячейки определяется само стороной, с которой лежит её центр. Отдельно делить площадь на блоки не нужно. Замер, стоящий точно на разломе, виден с обоих крыльев. Скважина на линии принадлежит обеим сторонам.\n\n**Приближение названо прямо.** По видимости отбираются только соседи, а ковариации между самими замерами остаются евклидовыми. Занулять их нельзя. Система кригинга потеряет положительную определённость и станет вырожденной. Именно из-за этого кригинг с разломами встречается редко, а часть пакетов от него отказалась в пользу минимальной кривизны. Ценой приближения служит то, что вблизи линии веса соседей рассчитаны без учёта разрыва между ними самими. На расстояниях порядка радиуса корреляции это заметно мало, на очень частой сети у самой линии может слегка занижать контраст.\n\nРазломы принимает и 1.02, и 1.04. В 1.02 барьер разрывает связи между узлами сетки, в 1.04 - режет готовые изолинии по линии.\n\n**Преобразование значения** логарифмирует данные перед кригингом. Нужно для величин с разбросом на порядки: коэффициент фильтрации, водопроводимость, содержания с длинным хвостом. Кригуется ln(Z), оценка возвращается через exp и является медианной. Вариограмму, наггет и среднее простого кригинга при этом задавайте в единицах ln. Стандартная ошибка пересчитывается в исходные единицы. Точки со значением ноль и ниже отбрасываются с предупреждением. Логарифм для них не определён.\n\n**Снять полиномиальный тренд** превращает расчёт в регрессию-кригинг. Тренд заданной степени снимается методом наименьших квадратов, кригуются остатки, после построения грида тренд добавляется к оценке обратно. Нужно там, где данные имеют явный уклон по площади и вариограмма из-за него не выходит на плато. Степень 1 это наклонная плоскость, 2 - квадратичная поверхность.\n\n**Дискретизация блока** работает только при включённом блочном кригинге. Ячейка мысленно разбивается на сетку точек N на N, и ковариации усредняются по ним, то есть оценивается среднее по блоку, а не значение в его центре. Четыре хватает почти всегда, большее N считается дольше, а точность растёт мало.\n\n**Сгладить грид (Гаусс)** применяется к готовому гриду и не меняет самой оценки. Радиус задаётся в ячейках. Это оформление карты, а не уточнение модели. Пробы после сглаживания воспроизводятся неточно. При блочном кригинге обычно не нужно, там усреднение по блоку уже сгладило поверхность.": 'Ordinary or simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget plus structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\n**Search radius** 0 means the whole sample, **cell size** 0 means one fiftieth of the shorter side of the extent, **correlation range** 0 means a third of the longer side. **Clipping to the well hull** removes extrapolation beyond the data.\n\n**Faults** are supplied as lines and act as barriers of influence: a measurement whose segment to the cell crosses the line does not enter the sample. The surface breaks along the fault, and isolines over such a grid break by themselves.\n\nThe line need not cut across the area. For a dying fault the influence goes round its end, and above the end the surface closes up. A crowding of isolines right at the end is normal: the throw falls to zero there, and all intermediate levels fit into a narrow strip.\n\nThe barrier is tested by exact geometry and the fault is never turned into cells. So a slanted line produces no steps along cell edges, no empty cells appear along the fault, and the wing of a cell follows by itself from the side its centre lies on. There is no need to split the area into blocks. A measurement standing exactly on the fault is visible from both wings: a borehole on the line belongs to both sides.\n\n**The approximation is named plainly.** Only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed: the kriging system would lose positive definiteness and become singular. That is exactly why kriging with faults is rare, and part of the packages dropped it in favour of minimum curvature. The price of the approximation is that near the line the weights of the neighbours are computed without regard for the break between the neighbours themselves. At distances of the order of the correlation range this matters little, on a very dense network right at the line it can slightly lower the contrast.\n\nFaults are accepted by 1.02 and 1.04 as well. In 1.02 the barrier cuts the links between grid nodes, in 1.04 it cuts ready isolines along the line.\n\n**Value transform** takes the logarithm of the data before kriging. It is needed for quantities spread over orders of magnitude: hydraulic conductivity, transmissivity, grades with a long tail. ln(Z) is kriged and the estimate is returned through exp, which makes it a median estimate. The variogram, the nugget and the simple-kriging mean must then be given in ln units. The standard error is converted back to the original units. Points with a value of zero or below are dropped with a warning: the logarithm is not defined for them.\n\n**Remove a polynomial trend** turns the run into regression kriging. A trend of the given degree is removed by least squares, the residuals are kriged, and after the grid is built the trend is added back to the estimate. It is needed where the data have a clear slope across the area and the variogram does not reach a sill because of it. Degree 1 is a tilted plane, degree 2 a quadratic surface.\n\n**Block discretisation** works only with block kriging switched on. The cell is mentally split into an N by N set of points and the covariances are averaged over them, so what is estimated is the mean over the block rather than the value at its centre. Four is almost always enough, a larger N takes longer while the accuracy grows little.\n\n**Smooth the grid (Gaussian)** is applied to the finished grid and does not change the estimate itself. The radius is given in cells. It is cosmetics for the map rather than an improvement of the model: after smoothing the samples are no longer honoured exactly. With block kriging it is usually not needed, the averaging over the block has already smoothed the surface.',
    "Последовательная гауссова симуляция: ансамбль равновероятных реализаций вместо одной сглаженной оценки кригинга. Каждая реализация воспроизводит гистограмму и вариограмму данных и проходит через скважины, поэтому по набору реализаций видна НЕОПРЕДЕЛЁННОСТЬ - разброс, квантили P10/P50/P90, вероятность превышения отсечки. Там, где реализации расходятся, оценка слабая.\n\nВариограмма нормальных баллов подбирается автоматически. Выходы - растры: среднее по ансамблю (E-type), стандартное отклонение (неопределённость), квантили P10/P50/P90 и при заданном пороге карта вероятности превышения. Время растёт с размером грида и количеством реализаций - начинайте с грубой ячейки и 50-100 реализаций.\n\n**Медиана P50** это отдельный выход, а не просто одна из реализаций. По каждой ячейке берётся медиана значений по всему ансамблю. В отличие от среднего она устойчива к отдельным выбросам и, в отличие от кригинга, не сглаживает поле. Карта P50 сохраняет изменчивость, потому что собрана из реализаций, каждая из которых воспроизводит вариограмму. Вместе с P10 и P90 даёт интервал, в котором значение лежит с вероятностью восемьдесят процентов.\n\n**Радиус поиска** ограничивает окрестность, из которой узел берёт соседей. Ноль означает автоматический выбор, три радиуса вариограммы. Дальше корреляция всё равно исчерпана. Уменьшать имеет смысл ради скорости на большой сети.\n\n**Макс. количество соседей на узел** ограничивает размер системы, решаемой в каждом узле. Это главный параметр скорости. Время растёт примерно как куб этого числа. Двадцати обычно достаточно, больше сорока смысла не имеет - дальние соседи получают почти нулевые веса.\n\n**Зерно ГСЧ** делает прогон воспроизводимым. При одном и том же зерне и тех же параметрах ансамбль получается тем же самым, что важно для отчёта и для сравнения вариантов. Ноль означает случайное зерно, то есть каждый запуск даёт свой ансамбль.": 'Sequential Gaussian simulation: an ensemble of equally probable realizations instead of a single smoothed kriging estimate. Each realization reproduces the data histogram and variogram and passes through the boreholes, so the set of realizations shows the UNCERTAINTY - spread, P10/P50/P90 quantiles, exceedance probability. Where the realizations diverge, the estimate is weak.\n\nThe normal-score variogram is fitted automatically. Outputs are rasters: the ensemble mean (E-type), the standard deviation (uncertainty), the P10/P50/P90 quantiles and, when a threshold is set, an exceedance-probability map. Runtime grows with grid size and the number of realizations - start with a coarse cell and 50-100 realizations.\n\n**Median P50** is a separate output rather than one of the realisations. For each cell the median over the whole ensemble is taken. Unlike the mean it is robust to single outliers, and unlike kriging it does not smooth the field: the P50 map keeps the variability, because it is assembled from realisations each of which honours the variogram. Together with P10 and P90 it gives the interval holding the value with a probability of eighty percent.\n\n**Search radius** limits the neighbourhood a node draws its neighbours from. Zero means an automatic choice: three variogram ranges, beyond which the correlation is exhausted anyway. Reducing it makes sense for speed on a large network.\n\n**Maximum neighbours per node** limits the size of the system solved at each node. This is the main speed control: the time grows roughly as the cube of this number. Twenty is usually enough, beyond forty there is no point, distant neighbours get almost zero weights.\n\n**RNG seed** makes a run reproducible. With the same seed and the same parameters the ensemble comes out identical, which matters for a report and for comparing variants. Zero means a random seed, so every run gives its own ensemble.',
    "Индикаторный кригинг по категориальному полю (минтип, литотип, класс). На каждый класс строится индикатор 0/1, кригуется отдельно (ядро GSLIB KB2D), оценка обрезается в 0-1, затем вероятности по классам нормируются к сумме 1. По коду класса кригинг не ведётся, у категорий нет порядка.\n\nВыход: многополосный растр вероятностей (полоса на класс, в описании полосы - имя класса), растр зон (код самого вероятного класса, соответствие кодов в Журнале) и растр уверенности (максимум вероятности). Пустые и NULL исключаются. Вариограмма каждого индикатора подбирается автоматически (сферическая).\n\n**Доля самородка** правит подобранную модель, когда карта расходится с фактами. При ненулевом самородке кригинг не проходит через данные. В узле со скважиной оценка тянется к соседям, и одиночная скважина среди чужого класса получает вероятность ниже своей. Ноль в этом поле делает оценку точной в точках замеров. Общая дисперсия при этом сохраняется, меняется только гладкость поверхности. Подобранные доли печатаются в журнал, так что сначала стоит просто посмотреть на них.\n\nТочность в точке зависит и от ячейки. Оценка считается в центре ячейки, и если в одну ячейку попало несколько скважин разных классов, ни один самородок этого не разведёт. Ячейку задавайте мельче расстояния между соседними скважинами.\n\n**Радиус поиска** ограничивает окрестность узла, ноль означает всю выборку. **Мин. и макс. количество точек** задают, сколько соседей берётся в систему. Ниже минимума ячейка остаётся пустой, выше максимума лишние отбрасываются по удалённости. Минимум защищает от оценки по одной-двум точкам на краю сети, максимум держит время счёта. Разумные значения: минимум 2-4, максимум 16-24.\n\n**Бикубическое сглаживание границ** сгущает грид вдвое или вчетверо перед выделением классов. Это убирает лестницу из прямых углов на границе класса, идущую от размера ячейки. Сглаживается поле вероятностей, а не сама граница, поэтому принадлежность класса не меняется, меняется её разрешение.\n\n**Скругление границ (Chaikin)** работает уже по готовым линиям границ и просто убирает углы. Действует слабее сгущения и применяется поверх него. Ноль итераций отключает.": 'Indicator kriging\n\n**Search radius** limits the neighbourhood of a node, zero means the whole sample. **Minimum and maximum number of points** set how many neighbours enter the system: below the minimum the cell is left empty, above the maximum the extra ones are dropped by distance. The minimum guards against an estimate made from one or two points at the edge of the network, the maximum keeps the run time down. Reasonable values: minimum 2 to 4, maximum 16 to 24.\n\n**Bicubic smoothing of the boundaries** refines the grid two- or fourfold before the classes are extracted. This removes the staircase of right angles on a class boundary that comes from the cell size. What is smoothed is the field of probabilities rather than the boundary itself, so class membership does not change, only its resolution does.\n\n**Boundary rounding (Chaikin)** works on the finished boundary lines and simply removes corners. It acts more weakly than refinement and is applied on top of it. Zero iterations switches it off.',
    "Загружает ЦМР по рамке из открытого хранилища, без регистрации и ключей. Источника два.\n\nCopernicus GLO-30 это модель поверхности (DSM), то есть высоты по кронам и кровлям, плиточной мозаикой без швов. GEDTM30 это модель рельефа (DTM, CC BY 4.0), где лес и постройки сняты машинным обучением по ICESat-2 и GEDI. Под пологом леса GEDTM30 точнее, и лежит он единым глобальным COG.\n\nДанные перепроецируются в метрическую систему координат с кубической интерполяцией. Флажок гидрокоррекции заполняет ложные понижения, чтобы вода текла вниз.\n\nВыход: GeoTIFF float32, высоты в метрах, слой попадает в группу Топография дерева слоёв и готов для изолиний (1.04) и всей группы. Данные: GLO-30 - Copernicus DEM © ESA, GEDTM30 - © OpenGeoHub, CC BY 4.0.\n\n**Размер ячейки** задаётся в метрах целевой системы координат. Исходные данные тридцатиметровые, поэтому мельче тридцати брать незачем. Подробности от этого не появится, вырастет только объём файла.\n\n**Сгладить рельеф (FPDEMS)** убирает избыточную шероховатость спутниковой ЦМР, не заваливая бровки. Работает оно не с высотами, а с полем нормалей поверхности. Вес соседа тем больше, чем ближе его нормаль к нормали центра. На бровке нормали по сторонам разные, поэтому сглаживание через неё подавлено, и грань сохраняется. Обычные фильтры вроде среднего или Гаусса размывают всё подряд.\n\nПоведение настраивают три параметра. **Сглаживание: окно нормалей** задаёт размер площадки в ячейках, по которой ищутся соседи. Больше окно - сильнее сглаживание и дольше счёт. **Сглаживание: порог различия нормалей** в градусах решает, что считать бровкой. Сосед с нормалью, отличающейся сильнее порога, в сглаживание не идёт. Меньше порог - больше граней сохраняется, но и шум держится дольше. **Сглаживание: количество проходов** повторяет подгонку высот под сглаженное поле нормалей. Обычно хватает значения по умолчанию, увеличивать стоит, если поверхность осталась ступенчатой.\n\n**Предел количества плиток** страхует от случайно огромной рамки. Плитка это квадрат один на один градус, и запрос на пол-страны означает часы загрузки и гигабайты. При превышении инструмент останавливается и просит уменьшить рамку. Поднимайте предел осознанно.": 'Downloads a DEM by extent from an open store, no registration or keys. Two sources to choose from. Copernicus GLO-30 is a surface model (DSM): heights over canopy and rooftops, a seamless tiled mosaic. GEDTM30 is a terrain model (DTM, CC BY 4.0): forest and buildings removed by machine learning from ICESat-2 and GEDI, more accurate than GLO-30 under forest canopy, a single global COG. The data is reprojected into a metric coordinate system with cubic resampling. The hydrological correction checkbox fills spurious depressions so water flows downhill. The output is ready for isolines (1.04) and the whole Topography group. Output: a float32 GeoTIFF, elevations in meters, the layer lands in the Topography group of the layer tree. Data: GLO-30 - Copernicus DEM © ESA, GEDTM30 - © OpenGeoHub, CC BY 4.0.\n\n**Cell size** is given in metres of the target coordinate system. The source data are thirty metres, so there is no point taking anything finer: no detail will appear, only the file size will grow.\n\n**Smoothing (FPDEMS)** removes the excess roughness of a satellite DEM without flattening the breaks of slope. It works not on the elevations but on the field of surface normals: the weight of a neighbour is the larger the closer its normal is to the normal of the centre. On a break of slope the normals on the two sides differ, so smoothing across it is suppressed and the edge survives. Ordinary filters such as a mean or a Gaussian blur everything alike.\n\nThree controls tune its behaviour. **Normals window** sets the size of the patch in cells over which the neighbours are looked up: a larger window means stronger smoothing and a longer run. **Normal difference threshold** in degrees decides what counts as a break of slope: a neighbour whose normal differs by more than the threshold does not enter the smoothing. A smaller threshold keeps more edges but also keeps the noise longer. **Number of passes** repeats the fitting of the elevations to the smoothed field of normals: the default is usually enough, raise it if the surface has stayed stepped.\n\n**Tile limit** guards against an accidentally huge extent. A tile is a one-by-one degree square, and a request covering half a country means hours of downloading and gigabytes of data. On exceeding the limit the tool stops and asks for a smaller extent. Raise the limit deliberately.',
    "Ординарный или простой кригинг 2D по точечному слою (ядро GSLIB KB2D). Вариограмма: наггет плюс структура (сферическая, экспоненциальная, гауссова или степенная) с азимутом и анизотропией. Подходит для отметок пласта, мощностей, ФМС, химии и любых числовых атрибутов.\n\n**Радиус поиска** 0 означает всю выборку, **размер ячейки** 0 - одну пятидесятую меньшей стороны охвата, **радиус корреляции** 0 - треть большей стороны. **Обрезка по контуру скважин** убирает экстраполяцию за пределы данных.\n\n**Разломы** подаются линиями и работают барьерами влияния. Замер, отрезок до которого пересекает линию, в выборку ячейки не идёт. Поверхность вдоль разлома рвётся, и изолинии по такому гриду рвутся сами.\n\nЛиния не обязана рассекать площадь насквозь. У затухающего разлома влияние огибает его конец, и поверхность выше конца смыкается. Сгущение изолиний у самого конца при этом нормально. Амплитуда там падает до нуля, и все промежуточные уровни укладываются в узкую полосу.\n\nБарьер проверяется точной геометрией, в сетку разлом не переводится. Поэтому косая линия не даёт ступенек по ячейкам, пустых ячеек вдоль разлома не возникает, а крыло у ячейки определяется само стороной, с которой лежит её центр. Отдельно делить площадь на блоки не нужно. Замер, стоящий точно на разломе, виден с обоих крыльев. Скважина на линии принадлежит обеим сторонам.\n\n**Приближение названо прямо.** По видимости отбираются только соседи, а ковариации между самими замерами остаются евклидовыми. Занулять их нельзя. Система кригинга потеряет положительную определённость и станет вырожденной. Именно из-за этого кригинг с разломами встречается редко, а часть пакетов от него отказалась в пользу минимальной кривизны. Ценой приближения служит то, что вблизи линии веса соседей рассчитаны без учёта разрыва между ними самими. На расстояниях порядка радиуса корреляции это заметно мало, на очень частой сети у самой линии может слегка занижать контраст.\n\nРазломы принимает и 1.02, и 1.04. В 1.02 барьер разрывает связи между узлами сетки, в 1.04 - режет готовые изолинии по линии.": 'Ordinary or simple 2D kriging over a point layer (GSLIB KB2D core). Variogram: nugget plus structure (spherical, exponential, Gaussian or power) with azimuth and anisotropy. Suitable for roof elevations, thicknesses, geomechanical properties, chemistry and any numeric attribute.\n\n**Search radius** 0 means the whole sample, **cell size** 0 means one fiftieth of the shorter side of the extent, **correlation range** 0 means a third of the longer side. **Clipping to the well hull** removes extrapolation beyond the data.\n\n**Faults** are supplied as lines and act as barriers of influence: a measurement whose segment to the cell crosses the line does not enter the sample. The surface breaks along the fault, and isolines over such a grid break by themselves.\n\nThe line need not cut across the area. For a dying fault the influence goes round its end, and above the end the surface closes up. A crowding of isolines right at the end is normal: the throw falls to zero there, and all intermediate levels fit into a narrow strip.\n\nThe barrier is tested by exact geometry and the fault is never turned into cells. So a slanted line produces no steps along cell edges, no empty cells appear along the fault, and the wing of a cell follows by itself from the side its centre lies on. There is no need to split the area into blocks. A measurement standing exactly on the fault is visible from both wings: a borehole on the line belongs to both sides.\n\n**The approximation is named plainly.** Only the neighbours are selected by visibility, while the covariances between the measurements themselves stay Euclidean. Zeroing them is not allowed: the kriging system would lose positive definiteness and become singular. That is exactly why kriging with faults is rare, and part of the packages dropped it in favour of minimum curvature. The price of the approximation is that near the line the weights of the neighbours are computed without regard for the break between the neighbours themselves. At distances of the order of the correlation range this matters little, on a very dense network right at the line it can slightly lower the contrast.\n\nFaults are accepted by 1.02 and 1.04 as well. In 1.02 the barrier cuts the links between grid nodes, in 1.04 it cuts ready isolines along the line.',
    "Поверхность ведёт себя как тонкая упругая пластина, натянутая на данные. Она проходит через пробы и гнётся при этом как можно меньше, а формально это решение бигармонического уравнения. Через пробы метод проходит приближённо, а не точно, и в обмен даёт самую гладкую поверхность, какую вообще можно натянуть на такой набор. За это его и берут для карт геофизических полей и любых плавных величин.\n\n**Натяжение** подмешивает к пластине мембрану. Ноль это чистая минимальная кривизна, единица натянутая мембрана, а между ними тем меньше выбросов между пробами, чем ближе к единице. Натяжение на границе задаётся отдельно.\n\nРешение итеративное, методом SOR обходом девятью цветами. Сетка сходится, пока изменение узла не станет меньше порога невязки или пока не кончатся итерации.\n\nРазмер ячейки ноль означает одну пятидесятую меньшей стороны охвата. **Порог невязки** ноль означает сотую долю процента от размаха данных. **Коэффициент релаксации** ускоряет сходимость, около 1.85 обычно оптимально, а единица даёт чистый Гаусса-Зейделя. **Анизотропия** растягивает натяжение по осям, и значение больше единицы делает поверхность глаже вдоль Y.\n\nВыход это грид, готовый для 1.04. Метод детерминированный и вариограммы не требует, но и оценки погрешности не даёт, а кригинг даёт.\n\n**Разломы** подаются линиями и рвут поверхность. Барьер живёт не в узлах, а на рёбрах между ними. Ребро, пересечённое линией, выпадает из шаблона, и связь между крыльями обрывается. Сам разлом остаётся линией и в сетку не переводится, поэтому косая линия не ложится ступеньками, а крыло у каждого узла определяется тем, с какой стороны он лежит.\n\nВ полосе шириной два узла вдоль линии решение переходит на мембрану по неперекрытым соседям. Шаблон минимальной кривизны дотягивается на две ячейки и перешагнул бы разрыв, а выбрасывать из него отдельные точки нельзя, иначе он перестанет приближать бигармонию. Следствие одно, и оно практическое. У самой линии поверхность чуть менее гладкая, чем вдали от неё.\n\nУзел, попавший ровно на линию, приписывается к одной стороне. Это важно для разлома, проведённого по оси шахтной сетки, иначе он не перекрыл бы ни одного ребра.\n\nЛиния не обязана рассекать площадь насквозь. Выше конца разлома рёбра не перекрыты, и поверхность там смыкается. Те же разломы принимают 1.01 и 1.04.": 'Builds a grid by minimum curvature: the surface behaves like a thin elastic plate passing through the data with the least bending (a solution of the biharmonic equation). The method is not exact, the data are honoured approximately, but the surface is as smooth as possible, which is why it is favoured for maps of geophysical fields and any smooth quantity.\n\nTension mixes in a membrane term: 0 is pure minimum curvature, 1 is a taut membrane (fewer overshoots between samples). Boundary tension is set separately. The solution is iterative (SOR over nine colours): the grid converges until the change of a node falls below the residual threshold or the iterations run out.\n\n**Cell size** 0 means one fiftieth of the shorter side of the extent. **Residual threshold** 0 means one hundredth of a percent of the data range. **Relaxation factor** speeds up convergence, values around 1.85 are usually best, one gives plain Gauss-Seidel. **Anisotropy** stretches the tension along the axes: a value above one makes the surface smoother along Y.\n\nThe output is a grid ready for 1.04. This is a deterministic alternative to kriging without fitting a variogram, whereas kriging also gives an estimate of the error.\n\n**Faults** are supplied as lines and break the surface. The barrier lives on the edges between neighbouring grid nodes: an edge crossed by the line drops out of the stencil, and the link between the wings is cut. The fault stays a line and is never turned into cells, so a slanted line does not fall into steps, and the wing of a node follows by itself from the side it lies on.\n\nWithin a band two nodes wide along the line the solution switches to a membrane over the unblocked neighbours. The minimum-curvature stencil reaches two cells out and would step over the break, and single points cannot be dropped from it: it would stop approximating the biharmonic. There is one practical consequence - right at the line the surface is slightly less smooth than away from it.\n\nA node that falls exactly on the line is assigned to one side. That matters for a fault drawn along an axis of a mine grid: otherwise it would block no edge at all.\n\nThe line need not cut across the area: above the end of the fault the edges are not blocked and the surface closes up there. The same faults are accepted by 1.01 and 1.04.',
    "Строит изолинии из растра: равномерный шаг или явные уровни (через пробел), главные (утолщённые) изолинии флагом is_index, фильтр коротких линий.\n\nСкругление линий (Chaikin) слегка сглаживает контуры и убирает «октагоны» от грубого грида. Сглаживание самого поля выполняется в инструменте 2D Kriging.\n\nБикубическое сглаживание (сгущение грида ×2…×4) даёт гладкие изолинии без «октагонов» от грубой сетки - это основной способ сглаживания, сильнее скругления линий (Chaikin). Работает и для линий, и для контурных полигонов. Границы поясов совпадают с изолиниями.\n\nПо умолчанию строит и контурные полигоны (пояса между изолиниями) во временный слой - их границы СОВПАДАЮТ с изолиниями, покрытие сплошное. Чтобы их не строить - очистите поле «Контурные полигоны».\n\nПоля: линии - значение уровня (по умолчанию ELEV) и is_index (1 у главных), полигоны - ELEV_MIN/ELEV_MAX (диапазон пояса).\n\nФлажок **Топографические подписи** задаёт линиям одно направление относительно склона, и тогда верх цифры всегда смотрит вверх по склону, как на топокарте. QGIS отсчитывает верх подписи от направления линии, поэтому поворот текста задавать не нужно. В слое остаётся поле up_side: 1 означает, что линия оставлена как была, 0 что развёрнута.\n\nВажно: в настройках подписей слоя должно быть разрешено показывать перевёрнутые подписи. Иначе QGIS доворачивает текст ради читаемости и сводит разворот линий на нет. В стилях **Структура** и **Депрессия** это уже настроено. Если подписываете своим стилем, включите в разделе отрисовки подписей показ перевёрнутых. Топографическая подпись по определению бывает перевёрнутой. На склоне, обращённом на юг, цифра читается вверх ногами.\n\n**Разломы** подаются линиями и режут изолинии точно по линии, а не по ячейкам. Линия входит и в сеть построения поясов, поэтому граница пояса идёт ровно по разлому. Разрыв живёт в векторной части. Грид при этом сплошной, дыр в нём нет.\n\n**Ширина коридора у разлома** задаётся в ячейках, умолчание одна. Зачем она нужна: значения по разные стороны разлома отличаются на всю амплитуду, а скачок приходится на пару соседних ячеек. Контурер рисует в этом промежутке все промежуточные уровни разом, и вдоль линии получается полоса частых изолиний. Геологического смысла у неё нет, это интерполяция поперёк разрыва, которого пласт не знает. Полоса вырезается, а концы освободившихся изолиний притягиваются к самой линии.\n\nНоль отключает вырезание. Меньше ячейки брать незачем, скачок занимает ровно ячейку. Заметно больше - начнут пропадать изолинии, идущие вдоль разлома по делу.\n\nУ затухающего конца разлома остаётся короткий участок частых изолиний длиной около ширины коридора. Это верно по смыслу. Разрыв там сошёл на нет, поверхность смыкается, и рвать её нечем. Изолинии, огибающие конец, сходятся в узкий пучок - так затухающий разлом и выглядит на структурной карте.\n\n**Наименьшая толщина полигона** задаётся в ячейках и отсекает узкие полосы поясов. Толщина считается как удвоенная площадь на периметр. Порог задуман против обрывков у разрыва там, где линии разломов не поданы: у карьеров, обрывов и края области. Пользоваться им надо осторожно. На крутой поверхности с частым сечением нормальный пояс между соседними уровнями сам по себе уже ячейки, и порог в ячейку уберёт с карты почти всё. Инструмент предупреждает в журнале, если отсеял больше половины поясов. Умолчание ноль, то есть отсева нет.": 'Builds isolines from a raster: a uniform step or explicit levels (space-separated), index (thicker) isolines via the is_index flag, a short-line filter.\n\nLine rounding (Chaikin) lightly smooths the contours and removes "octagons" from a coarse grid. Smoothing of the field itself is done in the 2D Kriging tool.\n\nBicubic smoothing (grid densification ×2…×4) gives smooth isolines without "octagons" from a coarse grid - it is the main smoothing method, stronger than line rounding (Chaikin). It works for both lines and contour polygons: band boundaries coincide with the isolines.\n\nBy default it also builds contour polygons (bands between isolines) into a temporary layer - their boundaries COINCIDE with the isolines, coverage is continuous. To skip them - clear the "Contour polygons" field.\n\nFields: lines - the level value (default ELEV) and is_index (1 on index lines); polygons - ELEV_MIN/ELEV_MAX (band range). The **Topographic labels** tick gives the lines a single direction relative to the slope, so that the top of the figure always faces up the slope, as on a topographic map. QGIS measures the top of a label from the direction of the line, so no text rotation needs to be set. The layer keeps an up_side field: 1 means the line was left as it was, 0 that it was reversed.\n\nImportant: the layer labelling must be allowed to show upside-down labels. Otherwise QGIS turns the text around for readability and cancels the effect of reversing the lines. In the **Structure** and **Depression** styles this is already set. If you label with a style of your own, enable showing upside-down labels in the label rendering section. A topographic label is upside down by definition on a slope facing south.\n\n**Faults** are supplied as lines and cut the isolines exactly along the line, not along cell edges. The line also enters the network used to build the belts, so the boundary of a belt runs exactly along the fault. The break lives in the vector part: the grid itself stays solid, with no holes in it.\n\n**Corridor width at a fault** is given in cells, the default is one. Why it is needed: the values on the two sides of a fault differ by the whole throw, while the jump falls on a pair of neighbouring cells. The contourer draws every intermediate level at once in that gap, and a strip of crowded isolines appears along the line. It carries no geological meaning, it is interpolation across a break the bed does not know about. The strip is cut out, and the ends of the freed isolines are snapped to the line itself.\n\nZero switches the cutting off. There is no point taking less than a cell: the jump occupies exactly one cell. Noticeably more and isolines that run along the fault for a reason will start to disappear.\n\nAt the dying end of a fault a short stretch of crowded isolines remains, about the width of the corridor, and that is right in meaning: the break has come to nothing there, the surface closes up and there is nothing to tear. Isolines going round the end converge into a narrow bundle, which is exactly how a dying fault looks on a structural map.\n\n**Smallest polygon thickness** is given in cells and filters out narrow strips of belts. The thickness is taken as twice the area over the perimeter. The threshold is meant against fragments at a break where fault lines have not been supplied: at open pits, cliffs and the edge of the area. It must be used with care. On a steep surface with a fine interval a normal belt between neighbouring levels is itself narrower than a cell, and a threshold of one cell will mow the map down. The tool warns in the log if it has filtered out more than half of the belts. The default is zero, that is, no filtering.',
    "Создаёт точечный слой «скважин» со случайными координатами в пределах области и значением абстрактного компонента (X, %), имеющим пространственную структуру. Предназначен для обучения и проверки инструментов без реальных данных.\n\nОбласть задаётся экстентом (можно по слою, по холсту карты, вручную координатами или рисованием). «Гладкость» задаёт радиус корреляции как долю охвата (больше - крупнее «пятна»). «Доля наггета» задаёт долю дисперсии, приходящуюся на короткомасштабный шум (чем больше, тем меньше предсказуемость). В Журнал выводится стартовая вариограмма - её уточняют кросс-валидацией.\n\nПоля результата: номер скважины, абсолютная отметка кровли (roof), мощность (thick) и содержание X. Диапазоны кровли и мощности по умолчанию близки к реальным калийным данным, их можно изменить в разделе «Дополнительно».\n\nНеобязательные галки добавляют поля для смежных инструментов: напор (head) для градиента потока и категориальный минтип для индикаторного кригинга. Галка K и T добавляет напор и лог-нормальные поля K (коэф. фильтрации) и T = K·мощность для «Удельного расхода (Дарси)». Включённый вывод «Поверхность дрейфа» даёт растр сторонней поверхности и поле dz, линейно с ней связанное, для кригинга с внешним дрейфом.\n\n**Амплитуда разлома** задаёт учебный разрыв. Генератор проводит линию поперёк площади, не доводя её до краёв, и прибавляет амплитуду к значению у всех скважин по одну сторону. Прибавка действует только в пределах длины линии, поэтому выше её конца обе стороны одинаковы и поверхность там обязана смыкаться. Линия выдаётся отдельным выходом **Разлом (демо)** и подаётся дальше в 1.01, 1.02 и 1.04.\n\nПри нуле линия всё равно выдаётся, но сдвига нет. Разлом есть геометрически и отсутствует по значениям. Это удобный контрольный прогон - барьер работает, а рвать нечего.\n\nДля проверки барьера берите амплитуду заметно больше радиуса корреляции, тогда скачок очевиден. Для проверки коридора в 1.04 хватит амплитуды порядка сечения изолиний.\n\nЗначение амплитуды пишется в атрибут throw выходного слоя разлома. Атрибут справочный. Инструменты его не читают, барьер у них геометрический и о величине смещения не знает.": 'Creates a point "wells" layer with random coordinates within an area and a value of an abstract component (X, %), with a spatial structure. Intended for learning and testing the tools without real data.\n\nThe area is set by an extent (by layer, by map canvas, manually by coordinates or by drawing). "Smoothness" sets the correlation range as a fraction of the extent (larger - bigger "patches"). "Nugget fraction" sets the share of variance due to short-range noise (larger - less predictable). The Log prints the starting variogram - refine it with cross-validation.\n\nResult fields: well number, absolute roof elevation (roof), thickness (thick) and grade X. The default roof and thickness ranges are close to real potash data; you can change them under "Advanced".\n\nOptional checkboxes add fields for the neighbouring tools: head for the flow gradient and a categorical mineral type for indicator kriging. The K and T checkbox adds head and log-normal K (conductivity) and T = K·thickness fields for the \'Specific discharge (Darcy law)\' tool. Enabling the "Drift surface" output gives a raster of a secondary surface and a dz field linearly related to it, for external drift kriging.\n\n**Fault throw** sets a teaching break. The generator draws a line across the area without bringing it to the edges and adds the throw to the value at every well on one side. The addition acts only within the length of the line, so above its end both sides are equal and the surface must close up there. The line is produced as a separate output **Fault (demo)** and is fed further into 1.01, 1.02 and 1.04.\n\nAt zero the line is still produced but there is no shift: the fault exists geometrically and is absent in the values. That is a convenient control run - the barrier works and there is nothing to tear.\n\nTo check the barrier take a throw noticeably larger than the correlation range, then the jump is obvious. To check the corridor in 1.04 a throw of the order of the contour interval is enough.\n\nThe value of the throw is written into the throw attribute of the output fault layer. The attribute is for reference: the tools do not read it, their barrier is purely geometric and knows nothing of the size of the displacement.',
    'Вырожденных обрывков отброшено: %d%s.': 'Degenerate fragments dropped: %d%s.',
    'разрез разломами': 'split by faults',
    'разбор мультичастей': 'multipart to single parts',
    'вырезание коридора': 'cutting the corridor',
    'Концов притянуто к разлому: %d.': 'Ends snapped to the fault: %d.',
    'Концов продлено: %d.': 'Ends extended: %d.',
    'Отсеяно больше половины поясов (%d из %d). Порог толщины задуман против обрывков у разрыва. На крутой поверхности с частым сечением нормальный пояс сам по себе уже ячейки, и порог выкашивает карту. Уменьшите порог или поставьте ноль.': 'More than half of the belts were filtered out (%d of %d). The thickness threshold is meant against fragments at a break. On a steep surface with a fine interval a normal belt is itself narrower than a cell, and the threshold mows the map down. Lower the threshold or set it to zero.',
    "Ширина коридора у разлома, ячеек (0 = не вырезать)": 'Corridor width at a fault, cells (0 = do not cut)',
    'Коридор у разлома: полоса %.4g ед. карты…': 'Corridor at the fault: a strip of %.4g map units…',
    'Коридор у разлома %.4g ед. карты. Скачок значений приходится на пару соседних ячеек, и контурер рисует в этом промежутке все промежуточные уровни разом. Полоса вырезается, концы притягиваются к линии.': 'Corridor at the fault %.4g map units. The jump of values falls on a pair of neighbouring cells, and the contourer draws every intermediate level at once in that gap. The strip is cut out and the ends are snapped to the line.',
    "Коридор у разлома выключен. Вдоль линии останется полоса частых изолиний шириной в ячейку. Это интерполяция поперёк разрыва.": 'The corridor at the fault is off. A strip of crowded isolines one cell wide will stay along the line: that is interpolation across the break.',
    'Диаграмму можно построить по слою остатков.</i></p>': 'You can build a chart from the residuals layer.</i></p>',
    'Дисперсия данных': 'Data variance',
    'Дисперсия данных: %.4g. Ориентир: суммарный силл (C0 + вклады C) задавайте близким к ней. Наггет и силл - в абсолютных единицах дисперсии, не 0-1.': 'Data variance: %.4g. Guide: set the total sill (C0 + contributions C) close to it. Nugget and sill are in absolute variance units, not 0-1.',
    'Для сохранения укажите «Имя профиля».': 'To save, specify a "Profile name".',
    'Загружено алгоритмов: %d': 'Algorithms loaded: %d',
    'Задайте шаг изолиний или уровни.': 'Specify an isoline step or levels.',
    'Задан только наггет (структурный вклад C = 0): кригинг выродится в локальное среднее, поверхность будет почти плоской.': 'Only the nugget is set (structural contribution C = 0): kriging degenerates into a local mean and the surface will be almost flat.',
    'Итог: параметры можно утверждать - перенесите ту же вариограмму и настройки поиска в «2D Kriging».': 'Verdict: the parameters can be accepted - carry the same variogram and search settings into "2D Kriging".',
    'Итог: параметры стоит подправить (см. ниже) и повторить кросс-валидацию перед финальным кригингом.': 'Verdict: the parameters should be adjusted (see below) and cross-validation repeated before the final kriging.',
    'Контур валидной области…': 'Valid-area outline…',
    'Контур скважин: выпуклая оболочка…': 'Well outline: convex hull…',
    'Кресси-Хокинса': 'Cressie-Hawkins',
    'Кровля: максимум, м (абс.)': 'Roof: maximum, m (abs.)',
    'Кровля: минимум, м (абс.)': 'Roof: minimum, m (abs.)',
    'Кросс-валидация %s · %s': 'Cross-validation %s · %s',
    'Кросс-валидация по %d точкам…': 'Cross-validation over %d points…',
    'Макс. точек': 'Max. points',
    'Максимальное расстояние': 'Maximum distance',
    'Максимальное расстояние (%.4g) меньше типичного шага между точками (~%.4g) - пар почти нет. Значение задаётся в единицах слоя (обычно метры).': 'The maximum distance (%.4g) is smaller than the typical point spacing (~%.4g) - almost no pairs. The value is in layer units (usually metres).',
    'Максимум значения должен быть больше минимума.': 'The maximum value must be greater than the minimum.',
    'Матерона': 'Matheron',
    'Мин. точек': 'Min. points',
    'Мощность: максимум, м': 'Thickness: maximum, m',
    'Мощность: минимум, м': 'Thickness: minimum, m',
    'Назначение диапазонов поясам…': 'Assigning ranges to bands…',
    'Не задана корректная область (экстент).': 'No valid area (extent) specified.',
    'Не удалось добавить %s: %s': 'Could not add %s: %s',
    'Не удалось открыть растр для сглаживания.': 'Could not open the raster for smoothing.',
    'Не удалось открыть растр для сгущения.': 'Could not open the raster for densification.',
    'Не удалось открыть растр.': 'Could not open the raster.',
    'Не удалось перечислить группы: %s': 'Could not enumerate groups: %s',
    'Не удалось разобрать уровень: %r': 'Could not parse level: %r',
    'Недостаточно валидных точек с числовым значением.': 'Not enough valid points with a numeric value.',
    'Недостаточно уровней для полигонов.': 'Not enough levels for polygons.',
    'Ни один пояс не получил значения.': 'No band received a value.',
    'Нижняя граница': 'Lower bound',
    'Низкая корреляция (R=%.2f): модель слабо предсказывает - попробуйте другой радиус, модель или анизотропию. Либо это предел данных (короткомасштабная изменчивость, зоны замещения).': "Low correlation (R=%.2f): the model predicts poorly - try a different range, model or anisotropy; or it is the data's limit (short-range variability, replacement zones).",
    'Нодирование сети линий (GEOS)…': 'Noding the line network (GEOS)…',
    'Номер скважины': 'Well number',
    'Обрезка по маске…': 'Clipping by mask…',
    'Осталось профилей: %d%s': 'Profiles remaining: %d%s',
    'Отсев: перцентиль, %': 'Outliers: percentile, %',
    'Оценка': 'Estimator',
    'Оценка vs факт': 'Estimate vs actual',
    'Оценка кригинга (LOO)': 'Kriging estimate (LOO)',
    'Ошибка (оценка - факт)': 'Error (estimate - actual)',
    'Подбор: модель %s, C0=%.4g, C=%.4g, a=%.4g, R²=%.3f': 'Fit: model %s, C0=%.4g, C=%.4g, a=%.4g, R²=%.3f',
    'Подвыборка точек': 'Point subsampling',
    'Подставлен профиль «%s»: %s.': 'Applied profile "%s": %s.',
    'Полигонизация не дала результата (проверьте изолинии/контур).': 'Polygonization produced nothing (check the isolines/outline).',
    'Полигонизация поясов (GEOS)…': 'Polygonizing bands (GEOS)…',
    'После отсева ураганных проб осталось < 2 точек.': 'After outlier removal fewer than 2 points remain.',
    'После усреднения совпадающих точек осталось < 2 узлов.': 'After averaging coincident points fewer than 2 nodes remain.',
    'Поясов получено (GEOS): %d': 'Bands produced (GEOS): %d',
    'Отброшено граней без изолинии по сторонам: %d (площадь %.4g). Пояс граничит хотя бы с одной изолинией, она и задаёт его верх или низ. Грань без них замкнута хвостиками у контура области и поясом не является.':
        'Faces discarded for having no isoline on any side: %d (area %.4g). A band borders at least one isoline, and that isoline sets its top or bottom. A face without one is closed by the overshoot tails at the area outline and is not a band.',
    'Диапазоны: по уровням изолиний %d, выборкой растра %d.':
        'Ranges: from isoline levels %d, by raster sampling %d.',
    "Поясов, где выборка растра дала бы соседний диапазон: %d. Диапазон взят из уровней ограничивающих изолиний. Так бывает на поясе тоньше ячейки. Изолиния проведена интерполяцией между центрами ячеек, а выборка отдаёт значение самой ячейки.":
        'Bands where raster sampling would have given the neighbouring range: %d. The range is taken from the levels of the bounding isolines. This happens on a band thinner than a cell: the isoline is drawn by interpolation between cell centres, while sampling returns the value of the cell itself.',
    'Прервано пользователем.': 'Cancelled by the user.',
    'Продление открытых концов за контур…': 'Extending open ends past the outline…',
    'Пропущено точек: %d без значения «%s»%s. Прочитано: %d.': 'Points skipped: %d without a value for "%s"%s. Read: %d.',
    'Слой, по охвату которого строить': 'Layer whose extent to build in',
    'Мин. кривизна: слой, по охвату которого строить сетку (пусто = по точкам)': 'Min. curvature: layer whose extent the grid covers (empty = by the points)',
    'Сетка минимальной кривизны ложится в охват объектов этого слоя.': 'The minimum curvature grid covers the extent of the features of this layer.',
    'Проверять только в охвате слоя (пусто = везде)': 'Validate only within the extent of a layer (empty = everywhere)',
    'Проверяются только точки внутри охвата объектов этого слоя.': 'Only points within the extent of the features of this layer are validated.',
    'Демо-объекты ложатся в охват объектов этого слоя.': 'The demo features are laid out within the extent of the features of this layer.',
    'Скважины ложатся в охват объектов этого слоя.':'The wells are placed within the extent of the features of this layer.',
    'Профили ложатся в охват объектов этого слоя.':'The profiles are laid out within the extent of the features of this layer.',
    'Пропущено точек: %d без значения «%s». Прочитано: %d.':'Points skipped: %d without a value for "%s". Read: %d.',
    'Пропущено точек: %d без значения «%s» и %d без геометрии. Прочитано: %d.': 'Points skipped: %d without a value for "%s" and %d without geometry. Read: %d.',
    'Профиль «%s» сохранён: %s': 'Profile "%s" saved: %s',
    'Профиль «%s» сохранён: проверенная модель Структуры 1 (с анизотропией, если задана) + отсев.': 'Profile "%s" saved: validated Structure 1 model (with anisotropy, if set) + outlier removal.',
    'Профиль «%s» удалён.': 'Profile "%s" deleted.',
    'Профиль не найден - использую значения из диалога. Список профилей обновляется при открытии окна инструмента.': 'Profile not found - using the dialog values. The profile list refreshes when the tool window opens.',
    'Радиус подбора (%.4g) достигает края окна (%.4g) - вариограмма не вышла на плато, радиус считайте нижней оценкой.': 'The fitted range (%.4g) reaches the window edge (%.4g) - the variogram did not reach a plateau; treat the range as a lower bound.',
    'Радиус поиска': 'Search radius',
    'Рекомендация: модель %s, наггет C0=%.4g, вклад C=%.4g (сумма %.4g), радиус a=%.4g. Качество подгонки R²=%.3f.': 'Recommendation: model %s, nugget C0=%.4g, contribution C=%.4g (total %.4g), range a=%.4g. Fit quality R²=%.3f.',
    'Сгенерировано скважин: %d. Поля: кровля (roof), мощность (thick), содержание X. Дисперсия X ≈ %.4g.': 'Wells generated: %d. Fields: roof, thickness (thick), grade X. Variance of X ≈ %.4g.',
    'Сглаживание грида (σ=%g яч.)…': 'Smoothing the grid (σ=%g cells)…',
    'Сглаживание поля (σ=%g яч.)…': 'Smoothing the field (σ=%g cells)…',
    'Сгущение грида ×%d (бикубика)…': 'Densifying the grid ×%d (bicubic)…',
    'Сетка %d x %d, ячейка %.4g, точек %d, структур %d': 'Grid %d x %d, cell %.4g, points %d, structures %d',
    'Скругление линий (Chaikin, %d итер.)…': 'Line rounding (Chaikin, %d iter.)…',
    'Слишком мало оценённых точек.': 'Too few estimated points.',
    'Совпадающих точек усреднено: %d (осталось %d)': 'Coincident points averaged: %d (%d remaining)',
    'Согласование концов изолиний с контуром…': 'Snapping isoline ends to the outline…',
    'Сохраните модель в профиль (поле «Сохранить профиль под именем»), проверьте «Кросс-валидацией» и подставьте профиль в «2D Kriging».': 'Save the model to a profile (the "Save profile as" field), check it with "Cross-validation" and apply the profile in "2D Kriging".',
    'Сохранённые профили (%d):': 'Saved profiles (%d):',
    'Сохранённых профилей нет.': 'No saved profiles.',
    'Среднее (SK)': 'Mean (SK)',
    'Срезка (capping)': 'Capping',
    'Станд. остаток (со знаком)': 'Std. residual (signed)',
    'Стартовая вариограмма для X (кригинг/кросс-валидация): суммарный силл ≈ %.4g, наггет C0 ≈ %.4g, радиус ≈ %.4g (в единицах координат). Уточните наггет по кросс-валидации до MSDR ≈ 1.': 'Starting variogram for X (kriging/cross-validation): total sill ≈ %.4g, nugget C0 ≈ %.4g, range ≈ %.4g (in coordinate units). Refine the nugget via cross-validation until MSDR ≈ 1.',
    'Структура %d: показатель степенной модели ω=%.3g вне (0; 2) - приведён к диапазону.': 'Structure %d: power-model exponent ω=%.3g outside (0; 2) - clamped to range.',
    'Структура %d: степенная модель - поле «радиус a» это показатель ω (0<ω<2), а не радиус. Задан 0, взят ω=1.': 'Structure %d: power model - the "range a" field is the exponent ω (0<ω<2), not a range; 0 given, ω=1 used.',
    'Суммарный порог близок к дисперсии данных (%.4g) - масштаб правдоподобен.': 'The total sill is close to the data variance (%.4g) - the scale is plausible.',
    'Суммарный порог заметно выше дисперсии данных (%.4g) - окно, вероятно, перешагивает тренд или безрудную зону. Уменьшите максимальное расстояние до локального масштаба и проверьте выбросы.': 'The total sill is noticeably above the data variance (%.4g) - the window likely crosses a trend or a barren zone. Reduce the maximum distance to a local scale and check for outliers.',
    'Суммарный порог заметно ниже дисперсии данных (%.4g): вариограмма не вышла на плато - увеличьте максимальное расстояние, возможен тренд или вторая структура.': 'The total sill is noticeably below the data variance (%.4g): the variogram did not reach a plateau - increase the maximum distance; a trend or a second structure is possible.',
    'Точек много - для расчёта пар использована случайная подвыборка %d точек.': 'Many points - a random subsample of %d points was used for pair computation.',
    'Точек оценено': 'Points estimated',
    'Точек оценено: %d из %d': 'Points estimated: %d of %d',
    'Точек экспериментальной вариограммы мало для подбора. Увеличьте количество шагов или максимальное расстояние.': 'Too few experimental variogram points to fit. Increase the number of lags or the maximum distance.',
    'Точек: %d. Дисперсия данных: %.4g (ориентир для суммарного порога).': 'Points: %d. Data variance: %.4g (a guide for the total sill).',
    'Удалены все профили (%d).': 'All profiles deleted (%d).',
    'Ураганные пробы: срезано %d значений к [%.4g; %.4g].': 'Outliers: %d values capped to [%.4g; %.4g].',
    'Ураганные пробы: удалено %d точек вне [%.4g; %.4g], осталось %d.': 'Outliers: %d points removed outside [%.4g; %.4g]; %d remaining.',
    'Факт (%s)': 'Actual (%s)',
    'Фильтр коротких линий (< %g)…': 'Short-line filter (< %g)…',
    'азимут=%g°': 'azimuth=%g°',
    'анис=%g': 'anis=%g',
    'ближе к 0 - лучше': 'closer to 0 is better',
    'ближе к 1 - лучше': 'closer to 1 is better',
    'все точки': 'all points',
    'выкл.': 'off',
    'да': 'yes',
    'дисперсия данных': 'data variance',
    'заданная модель': 'given model',
    'из %d': 'of %d',
    'корреляция': 'correlation',
    'меньше - лучше': 'lower is better',
    'модель (малая ось)': 'model (minor axis)',
    'наггет C0=%.4g, %s, порог C=%.4g, радиус a=%.4g': 'nugget C0=%.4g, %s, sill C=%.4g, range a=%.4g',
    'недостаточно точек для QQ': 'too few points for QQ',
    'облако пар': 'pair cloud',
    'оценка (LOO)': 'estimate (LOO)',
    'оценка - факт': 'estimate - actual',
    'ошибка (z-оценка)': 'error (z-score)',
    'подобранная модель': 'fitted model',
    'полудисперсия γ(h)': 'semivariance γ(h)',
    'пояса': 'bands',
    'простой (SK)': 'simple (SK)',
    'профиль': 'profile',
    'расстояние h': 'distance h',
    'скв. %{customdata}<br>факт %{x:.3g}<br>оценка %{y:.3g}<extra></extra>': 'well %{customdata}<br>actual %{x:.3g}<br>estimate %{y:.3g}<extra></extra>',
    'скв. %{text}<br>факт %{x:.3g}<br>оценка %{y:.3g}<extra>худшие</extra>': 'well %{text}<br>actual %{x:.3g}<br>estimate %{y:.3g}<extra>worst</extra>',
    'средняя |ошибка|': 'mean |error|',
    'суммарный силл (C0 + вклады C) ≈ дисперсии данных': 'total sill (C0 + contributions C) ≈ data variance',
    'теор. %{x:.2f}<br>ошибка (z) %{y:.2f}<extra></extra>': 'theor. %{x:.2f}<br>error (z) %{y:.2f}<extra></extra>',
    'теор. квантили (норм.)': 'theor. quantiles (norm.)',
    'факт': 'actual',

    # --- Кригинг с внешним дрейфом (External Drift) ---
    '3.02 Кригинг с внешним дрейфом (External Drift)':
        '3.02 External Drift Kriging',
    'Растр внешнего дрейфа (известен всюду)':
        'External drift raster (known everywhere)',
    'Канал растра дрейфа': 'Drift raster band',
    'Степень дрейфа': 'Drift degree',
    '1 (линейный)': '1 (linear)',
    '2 (квадратичный)': '2 (quadratic)',
    'Растр кригинга с дрейфом': 'Drift kriging raster',
    'Кригинг+дрейф %s · %s': 'Kriging+drift %s · %s',
    "Растр, известный всюду, за которым тянется оценка: соседний пласт, "
    "структурная поверхность, грубая модель, сейсмический атрибут. Значение "
    "поля Z регрессируется на него, кригуются остатки, а дрейф возвращается из "
    "растра. Растр должен покрывать область оценки и лежать в той же системе "
    "координат, что и точки.":
        'A secondary variable s given as a raster across the whole area: an '
        'adjacent seam, a structural surface, a coarse model, a seismic '
        'attribute. The Z field is regressed on s, the residuals are kriged, '
        'and the drift is added back from the raster. The raster must cover '
        'the estimation area and share the CRS of the points.',
    "Степень 1 задаёт линейную связь значения с внешней величиной, m = a0 + "
    "a1·s, и это обычный выбор для External Drift. Степень 2 описывает "
    "изогнутую связь m = a0 + a1·s + a2·s², но может вобрать в дрейф часть "
    "настоящей структуры. После неё посмотрите на вариограмму остатков.":
        'The relation between the value and the external variable s. Degree 1 '
        'is the linear drift m = a0 + a1·s, the usual choice for external '
        'drift. Degree 2 describes a curved relation m = a0 + a1·s + a2·s², '
        'but may absorb part of the real structure into the drift - check the '
        'residual variogram after using it.',
    "Мера неопределённости оценки по остаткам. Дрейф детерминирован и своей "
    "погрешности к ней не добавляет. Необязательный растр, корень из дисперсии.":
        'An optional raster of the residual kriging standard error (sqrt of '
        'variance): a measure of uncertainty. The drift is deterministic and '
        'adds no error of its own.',
    'Кригинг с внешним дрейфом (External Drift): оценка по точкам, когда поле '
    'закономерно связано со сторонней величиной, известной всюду в виде '
    'растра (структурная поверхность соседнего пласта, грубая региональная '
    'модель, сейсмический атрибут).\n\nДрейф снимается регрессией значения на '
    'растр, кригуются остатки, дрейф возвращается к оценке из того же растра. '
    'Это та же схема регрессия-кригинг, что и флажок «Снять полиномиальный '
    'тренд» у «2D Kriging», только дрейф здесь не функция координат, а функция '
    'внешнего значения. Степень дрейфа 1 (линейный) почти всегда '
    'достаточна.\n\nВариограмму задавайте по ОСТАТКАМ. Растр дрейфа и точки '
    'должны быть в одной системе координат. Ячейки вне покрытия растра дрейфа '
    'остаются пустыми. Поиск, анизотропия, обрезка и стандартная ошибка - как '
    'у «2D Kriging».':
        'External Drift Kriging: estimation from points when the field is '
        'systematically related to a secondary variable known everywhere as a '
        'raster (the structural surface of an adjacent seam, a coarse regional '
        'model, a seismic attribute).\n\nThe drift is removed by regressing '
        'the value on the raster, the residuals are kriged, and the drift is '
        'added back from the same raster. This is the same regression-kriging '
        'scheme as the "Remove polynomial trend" option of "2D Kriging", only '
        'here the drift is a function of the external value, not of the '
        'coordinates. Drift degree 1 (linear) is almost always '
        'enough.\n\nFit the variogram on the RESIDUALS. The drift raster and '
        'the points must share the CRS. Cells outside the drift raster '
        'coverage are left empty. Search, anisotropy, clipping and the '
        'standard error are as in "2D Kriging".',
    'Не удалось открыть растр дрейфа.': 'Could not open the drift raster.',
    'Не удалось прочитать растр дрейфа.': 'Could not read the drift raster.',
    'Не удалось пересчитать растр дрейфа на сетку кригинга.':
        'Could not resample the drift raster onto the kriging grid.',
    'Растр дрейфа и точки в разных системах координат. Совместите CRS, иначе '
    'выборка дрейфа в скважинах будет неверной.':
        'The drift raster and the points are in different coordinate systems. '
        'Match the CRS, otherwise the drift sampled at the wells will be '
        'wrong.',
    'Внешний дрейф отключён: точек со значением дрейфа %d, для модели нужно '
    'больше %d.':
        'External drift disabled: %d points carry a drift value, the model '
        'needs more than %d.',
    'Отброшено %d точек вне растра дрейфа (нет значения s).':
        '%d points outside the drift raster were dropped (no s value).',
    'Снят внешний дрейф степени %d: убрано %.1f%% дисперсии (s данных %.4g, '
    's остатка %.4g). Кригуются остатки, дрейф возвращается к оценке из '
    'растра. Вариограмму задавайте по остаткам.':
        'External drift of degree %d removed: %.1f%% of the variance taken '
        'out (s of data %.4g, s of residual %.4g). The residuals are kriged '
        'and the drift is added back from the raster. Fit the variogram on '
        'the residuals.',
    "%d ячеек оставлены пустыми, растр дрейфа их не покрывает.":
        '%d cells were left empty: the drift raster does not cover them.',
    'Добавить поверхность дрейфа и поле dz (для внешнего дрейфа)': 'Add a drift surface and a dz field (for external drift)',
    'Поверхность дрейфа (растр, демо)': 'Drift surface (raster, demo)',
    'Поверхность дрейфа (демо)': 'Drift surface (demo)',
    'Растр сторонней поверхности s, известной всюду: подаётся как дрейф в «Кригинг с внешним дрейфом», а поле dz скважин с ним линейно связано. Создаётся только при включённой галке поверхности дрейфа.':
        'A raster of a secondary surface s known everywhere: feed it as the drift to External Drift Kriging, while the wells dz field is linearly related to it. Created only when the drift-surface checkbox is on.',
    'Поверхность дрейфа (растр) и поле dz: dz линейно связано с поверхностью. Запустите «Кригинг с внешним дрейфом» по полю dz с этим растром как дрейфом - сравните с обычным «2D Kriging» по dz без дрейфа.':
        'Drift surface (raster) and dz field: dz is linearly related to the surface. Run External Drift Kriging on dz with this raster as the drift, and compare it with plain 2D Kriging on dz without the drift.',
    'Поверхность дрейфа (растр) + поле dz, для внешнего дрейфа': 'Drift surface (raster) + dz field, for external drift',
    "Даёт готовую пару для кригинга с внешним дрейфом. Это растр гладкой сторонней поверхности s, известной всюду, и поле dz скважин, линейно с ней связанное. Дальше запустите «Кригинг с внешним дрейфом» по полю dz с этим растром как дрейфом. Если вывод пропущен, поле dz не добавляется. По умолчанию выключено.":
        'Enable this output to get a pair for external drift kriging: a raster of a smooth secondary surface s (known everywhere) and a wells dz field linearly related to it. Run External Drift Kriging on dz with this raster as the drift. If the output is skipped, the dz field is not added. Off by default.',
    '01. Грид и изолинии': '01. Grid and isolines',
    '3. Дополнительные инструменты': '3. Additional tools',
    '3.04 Карта вероятности превышения': '3.04 Exceedance probability map',
    'P(<%.4g)': 'P(<%.4g)',
    'P(>%.4g)': 'P(>%.4g)',
    'Вероятность %s · %s': 'Probability %s · %s',
    'Канал растра оценки': 'Estimate raster band',
    'Канал растра ошибки': 'Error raster band',
    'Карта вероятности превышения порога по растрам оценки и стандартной ошибки кригинга. Локальное распределение принимается нормальным, Z ~ N(оценка, ошибка²), и вероятность считается одной формулой P(Z>порог) = Φ((оценка-порог)/ошибка). Свой кригинг не выполняется, берутся готовые растры, поэтому «2D Kriging» остаётся без изменений.\n\nКак получить входы: запустите «2D Kriging» (или «Кригинг с внешним дрейфом») и включите необязательный вывод стандартной ошибки. Подайте сюда растр оценки и растр ошибки - получите растр вероятности 0…1.\n\nПрименение: бортовые содержания (вероятность, что содержание выше кондиции), зоны риска по любому порогу. Для сильно скошенных полей нормальное допущение слишком грубое, и тогда точнее индикаторный кригинг по порогам.': 'An exceedance-probability map from the kriging estimate and standard-error rasters. The local distribution is taken as normal, Z ~ N(estimate, error²), and the probability is one formula P(Z>threshold) = Φ((estimate-threshold)/error). No kriging is run here, ready rasters are used, so \"2D Kriging\" stays unchanged.\n\nHow to get the inputs: run \"2D Kriging\" (or \"External Drift Kriging\") and enable the optional standard-error output. Feed the estimate raster and the error raster here to get a 0…1 probability raster.\n\nUse: cut-off grades (the probability that the grade is above the cut-off), risk zones for any threshold. For strongly skewed fields the normal assumption is rough - indicator kriging by thresholds is then more accurate.',
    'Не удалось открыть растр оценки.': 'Could not open the estimate raster.',
    'Не удалось открыть растр ошибки.': 'Could not open the error raster.',
    'Не удалось привести растр ошибки к сетке оценки.': 'Could not resample the error raster onto the estimate grid.',
    'Нет ячеек, где заданы и оценка, и ошибка.': 'No cells where both the estimate and the error are defined.',
    'Нужны оба растра: оценка и стандартная ошибка.': 'Both rasters are required: the estimate and the standard error.',
    'Порог': 'Threshold',
    'Порог %.4g, сторона %s. Вероятность ≥ 0.5 в %.0f%% ячеек с данными.': 'Threshold %.4g, side %s. Probability ≥ 0.5 in %.0f%% of cells with data.',
    'Растр вероятности (0…1)': 'Probability raster (0…1)',
    'Растр оценки (кригинг)': 'Estimate raster (kriging)',
    'Растр стандартной ошибки кригинга': 'Kriging standard-error raster',
    'Решётки оценки и ошибки различаются, ошибка приведена к сетке оценки билинейно.': 'The estimate and error grids differ; the error was resampled onto the estimate grid bilinearly.',
    'Сторона': 'Side',
    'выше': 'above',
    'выше порога: P(Z > порог)': 'above the threshold: P(Z > threshold)',
    'ниже': 'below',
    'ниже порога: P(Z < порог)': 'below the threshold: P(Z < threshold)',
    '3.05 Удельный расход (закон Дарси)': '3.05 Specific discharge (Darcy law)',
    'Задайте хотя бы один растр свойства: K или T.': 'Provide at least one property raster: K or T.',
    'Канал напора': 'Head band',
    'Канал растра K': 'K raster band',
    'Канал растра T': 'T raster band',
    'Не удалось прочитать растр K.': 'Could not read the K raster.',
    'Не удалось прочитать растр T.': 'Could not read the T raster.',
    'Растр водопроводимости T (м²/сут)': 'Transmissivity raster T (m²/day)',
    'Растр коэффициента фильтрации K (м/сут)': 'Hydraulic conductivity raster K (m/day)',
    'Растры K и T заданы как ln (экспонировать)': 'K and T rasters are given as ln (exponentiate)',
    'Расход через ширину Q = T·|∇h| (м²/сут)': 'Flow per width Q = T·|∇h| (m²/day)',
    'Расход через ширину Q · %s': 'Flow per width Q · %s',
    'Расход через ширину Q: медиана %.4g, максимум %.4g м²/сут.': 'Flow per width Q: median %.4g, maximum %.4g m²/day.',
    'Скорость фильтрации q = K·|∇h| (м/сут)': 'Specific discharge q = K·|∇h| (m/day)',
    'Скорость фильтрации q · %s': 'Specific discharge q · %s',
    'Скорость фильтрации q: медиана %.4g, максимум %.4g м/сут.': 'Specific discharge q: median %.4g, maximum %.4g m/day.',
    'Удельный расход подземного потока по закону Дарси. К геометрии потока (градиент напора и направление) добавляет свойства пласта, переводя безразмерный градиент в физический поток.\n\nВходы: растр напора и хотя бы один из растров свойств - коэффициент фильтрации K или водопроводимость T. Выходы: скорость фильтрации q = K·|∇h| (м/сут) и расход через единицу ширины потока Q = T·|∇h| (м²/сут), плюс направление и стрелки.\n\nКак получить K и T: кригуйте их по точкам испытаний. K и T обычно лог-нормальны (разброс на порядки), поэтому кригуйте ln(K) и ln(T), а тут включите «Растры заданы как ln». Истинная скорость воды v = q/n требует пористости и здесь не считается. Напорные и безнапорные пласты разумно криговать раздельно. Растры должны быть в одной системе координат.': 'Specific groundwater discharge by Darcy\'s law. To the flow geometry (head gradient and direction) it adds the aquifer properties, turning the dimensionless gradient into a physical flux.\n\nInputs: a head raster and at least one property raster - hydraulic conductivity K or transmissivity T. Outputs: specific discharge q = K·|∇h| (m/day) and flow per unit width Q = T·|∇h| (m²/day), plus direction and arrows.\n\nHow to get K and T: krige them from test points. K and T are usually log-normal (orders-of-magnitude spread), so krige ln(K) and ln(T) and tick \"rasters are given as ln\" here. The true water velocity v = q/n needs porosity and is not computed here. Confined and unconfined aquifers are best kriged separately. The rasters must share one coordinate system.',
    'Добавить поля K и T и напор (для удельного расхода)': 'Add K and T fields and head (for the specific discharge)',
    'Поля K и T (демо): K лог-нормально (K ≈ %.4g…%.4g м/сут), T = K·мощность. Для удельного расхода создайте калькулятором поля ln(K) и ln(T), кригуйте их, а при подаче в «Удельный расход (Дарси)» включите галку «Растры заданы как ln». Напор (head) кригуйте как обычно.': 'K and T fields (demo): K is log-normal (K ≈ %.4g…%.4g m/day), T = K·thickness. For the specific discharge, build ln(K) and ln(T) fields with the field calculator, krige them, and when feeding "Specific discharge (Darcy law)" tick "rasters are given as ln". Krige head as usual.',
    '3.03 Карта вероятности превышения': '3.03 Exceedance probability map',
    '3.04 Гидравлический градиент и направление потока': '3.04 Hydraulic gradient and flow direction',
    'ln (для лог-нормальных, напр. K, T)': 'ln (for log-normal, e.g. K, T)',
    'нет': 'none',
    'Преобразование значения': 'Value transform',
    'Логарифм: отброшено %d точек со значением ≤ 0 (ln определён только для положительных).': 'Logarithm: dropped %d points with value ≤ 0 (ln is defined for positive values only).',
    'Логарифм: положительных значений недостаточно для кригинга.': 'Logarithm: not enough positive values for kriging.',
    'Логарифмирование включено: кригуется ln(Z), оценка возвращается через exp (медиана). Вариограмму, наггет и среднее простого кригинга задавайте в единицах ln. Стандартная ошибка пересчитывается в исходные единицы дельта-методом.': 'Logarithm enabled: ln(Z) is kriged and the estimate is returned via exp (median). Set the variogram, nugget and simple-kriging mean in ln units. The standard error is converted back to the original units by the delta method.',
    "Для величин с разбросом на порядки: коэффициент фильтрации, водопроводимость, содержания с длинным правым хвостом. Кригуется ln(Z), а оценка возвращается через exp и потому выходит медианной, а не средней. Стандартная ошибка пересчитывается в исходные единицы дельта-методом. Значения должны быть положительными, а вариограмму и наггет задавайте в единицах ln.": 'Log-transform before kriging for quantities spanning orders of magnitude (hydraulic conductivity, transmissivity, grades with a long right tail). ln(Z) is kriged and the estimate is returned via exp, which is the median (geometric) estimate. The standard error is converted back to the original units by the delta method. Values must be positive. It removes the need to build an ln(Z) field by hand. Set the variogram and nugget in ln units.',
    '3.06 Разрез по линии': '3.06 Cross-section along a line',
    'В слое несколько линий, разрез построен по первой.': 'The layer has several lines; the section was built along the first.',
    'В слое нет линии.': 'The layer has no line.',
    'Вертикальное преувеличение (для чертежа)': 'Vertical exaggeration (for the drawing)',
    'Выборка растра': 'Raster sampling',
    "Геологический разрез по линии из набора поверхностей. Поверхности задаются списком и упорядочиваются сверху вниз (кровля, подошва, следующая кровля и так далее). Пласты строятся как полосы между соседними поверхностями, поэтому N поверхностей дают N-1 пластов.\n\nОдна поверхность это законный случай. Пластов не будет, а линия \nрельефа, рамка, оси и определение разреза построятся. С этого \nгеологический разрез обычно и начинается: профиль по ЦМР, поверх \nнего пересечения инструментом **4.05**, геология вниз рисуется \nвручную. Низ рамки в таком разрезе задавайте отметкой в \nдополнительных параметрах, иначе рамка обожмёт рельеф и рисовать \nпод ним будет негде.\n\nПо умолчанию порядок поверхностей берётся из дерева слоёв проекта (сверху вниз), совпадая с панелью слоёв. Снимите галочку **Порядок поверхностей из дерева слоёв проекта**, чтобы задать порядок вручную отметками в списке.\n\nПо умолчанию разрез строится по каждой линии слоя. Все разрезы попадают в один комплект слоёв и различаются полями **sec** (имя) и **sec_id**, поэтому подписи и фильтры делаются выражением по полю, а стили не назначаются заново. Имя берётся из поля линии, если оно задано, иначе нумеруется по порядку.\n\nНа чертеже разрезы разводятся раскладкой в общей чертёжной системе координат. Стопкой - у всех общий ноль расстояний, в ряд - общая отметка высоты, сеткой - и то и другое по строкам и столбцам. Шаг решётки берётся от самого крупного габарита плюс зазор, поэтому чертежи не пересекаются по построению. Вертикальный масштаб на весь прогон один, иначе разрезы были бы несопоставимы.\n\nВертикальный масштаб задаётся тремя способами. Отношение масштабов Г:В (1:N) - привычная для чертежа запись, вертикальный масштаб крупнее горизонтального в N раз. Множитель - то же число напрямую. Отношение габаритов чертежа - множитель подбирается так, чтобы ширина относилась к высоте как задано.\n\nДва выхода. Чертёж разреза - полигоны в осях расстояние вдоль линии и высота, с вертикальным преувеличением для макета и печати. Забор 3D - те же полосы как вертикальные стенки PolygonZ в реальных координатах, для просмотра в 3D Map View рядом с поверхностями. Забор раскладкой не смещается, он стоит в реальных координатах.\n\nПоверхности обычно получают кригингом (кровля, подошва пласта), а линию рисуют как обычный линейный слой. Расстояние и высота берутся в единицах карты. Свой кригинг инструмент не выполняет.\n\nСправочник пластов (слой проекта) - главный источник, когда задан. Имя и цвет каждого тела берутся из него по порядку залегания, а не из имён слоёв. Между кровлей и подошвой плагин находит тело в порядке справочника, поэтому межпластья названы верно, а там, где на разрезе показаны не все пласты, полоса помечается серой с перечнем пропущенного. Догадки по именам при этом отключаются.\n\nБез справочника полосы красятся по имени кровли своим детерминированным цветом, а межпластья остаются серыми. Тот же справочник подаётся в 4.02, и тогда полосы пластов и колонки скважин совпадают по цвету. Готовый стиль можно сохранить в .qml и дальше править штатными средствами QGIS.": 'A geological cross-section along a line from a set of surfaces. The surfaces are given as a list and ordered top to bottom (roof, floor, next roof, and so on). Beds are built as bands between adjacent surfaces, so N surfaces give N-1 beds.\n\nBy default the surface order is taken from the project layer tree (top to bottom), matching the Layers panel. Uncheck **Surface order from the project layer tree** to set the order by hand with the marks in the list.\n\nThe bed reference (a project layer) is the primary source when set: the name and colour of each body come from it by the order of bedding, not from the layer names. Between a roof and a floor the plugin finds the body in the reference order, so interbeds are named correctly, and where not all beds are shown on the section the band is honestly marked grey with the list of what is missing. The name guessing is turned off then.\n\nWithout a reference the bands are coloured by the roof name with their own deterministic colour, and interbeds stay grey. The same reference goes into 4.02, and then the bed bands and the borehole columns match in colour. A ready style can be saved as .qml and edited further with the standard QGIS means.\n\nA single surface is a legitimate case: there will be no beds, but the terrain line, the frame, the axes and the section definition are built. A geological section usually starts exactly there: a profile over the DEM, intersections plotted on top of it with tool 4.05, and the geology drawn downwards by hand. In such a section set the frame bottom by elevation in the advanced parameters, otherwise the frame hugs the terrain and there is no room to draw below it.',
    'Длина линии равна нулю.': 'The line length is zero.',
    'Забор 3D (PolygonZ, реальные координаты)': '3D fence (PolygonZ, real coordinates)',
    "Линия не пересекает поверхности, разрез пуст.": 'The line does not cross the surfaces: the section is empty.',
    'Линия разреза': 'Section line',
    'Не задана линия разреза.': 'No section line is set.',
    'Пласт %d (%s / %s): средняя мощность %.4g ед.': 'Bed %d (%s / %s): mean thickness %.4g units.',
    'Поверхности сверху вниз (кровли и подошвы)': 'Surfaces top to bottom (roofs and floors)',
    'Порядок поверхностей из дерева слоёв проекта': 'Surface order from the project layer tree',
    'Порядок из дерева включён, но проект недоступен - оставлен порядок из списка.': 'Order from the tree is on, but the project is unavailable - the list order is kept.',
    'Диагностика разреза. СК линии: %s. Растр[0] origin (%.3f, %.3f), пиксель (%.4g, %.4g).': 'Section diagnostics. Line CRS: %s. Raster[0] origin (%.3f, %.3f), pixel (%.4g, %.4g).',
    'Точек вдоль линии: %d. Первая точка: (%.3f, %.3f). Валидных проб высот: %d из %d.': 'Points along the line: %d. First point: (%.3f, %.3f). Valid elevation samples: %d of %d.',
    'Все пробы высот - NaN. Вероятно линия и поверхности в разных СК или линия вне охвата растров.': 'All elevation samples are NaN. The line and surfaces are probably in different CRSs, or the line is outside the rasters.',
    'Пропущено вырожденных полигонов чертежа: %d (пустые или нулевой площади, в слой не добавлены).': 'Degenerate drawing polygons skipped: %d (empty or zero-area, not added to the layer).',
    'Диагностика ЦМР. СК выхода: EPSG:%s. Origin (%.3f, %.3f), пиксель (%.4g, %.4g), размер %dx%d.': 'DEM diagnostics. Output CRS: EPSG:%s. Origin (%.3f, %.3f), pixel (%.4g, %.4g), size %dx%d.',
    'Часть поверхностей не найдена в дереве слоёв, их порядок оставлен как в списке: %s': 'Some surfaces were not found in the layer tree; their order is kept as in the list: %s',
    'Разрез (3D-забор)': 'Section (3D fence)',
    'Разрез (чертёж)': 'Section (drawing)',
    'Разрез построен: %d пластов, длина %.4g ед., шаг %.4g.': 'Section built: %d beds, length %.4g units, step %.4g.',
    'Чертёж разреза (расстояние × высота)': 'Section drawing (distance × elevation)',
    'Шаг выборки вдоль линии, ед. карты (0 = по ячейке)': 'Sampling step along the line, map units (0 = by cell)',
    'билинейно': 'bilinear',
    'ближайший': 'nearest',
    'Готово: три поверхности (две залежи) и линия. Подайте поверхности сверху вниз (1, 2, 3) и линию в «Разрез по линии».': 'Done: three surfaces (two beds) and a line. Feed the surfaces top to bottom (1, 2, 3) and the line into Cross-section along a line.',
    'Линия разреза (демо)': 'Section line (demo)',
    'Не задан экстент.': 'No extent is set.',
    'Поверхность 1 · кровля (демо)': 'Surface 1 · roof (demo)',
    'Поверхность 2 (подошва верхнего / кровля нижнего)': 'Surface 2 (floor of the upper / roof of the lower)',
    'Поверхность 2 · граница (демо)': 'Surface 2 · boundary (demo)',
    'Поверхность 3 · подошва (демо)': 'Surface 3 · floor (demo)',
    'Разрез 1': 'Section 1',
    '02. Топография: диагностика и правка': '02. Topography: diagnostics and repair',
    '2.08 Разделить горизонтали для проверки': '2.08 Split contours for validation',
    '2.09 Невязка горизонталей против ЦМР': '2.09 Contour residuals against the DEM',
    '2.10 Диагностика террасинга ЦМР': '2.10 Terracing check of a DEM',
    '2.11 Снятие ступеней (сглаживание с ограничением)': '2.11 Remove steps (clamped smoothing)',
    '90 процентиль |r|': '90th percentile |r|',
    '<p><i>Интерактивный график недоступен (нет plotly). Гистограмму можно построить по слою невязок.</i></p>': '<p><i>The interactive chart is unavailable (no plotly). A histogram can be built from the residual layer.</i></p>',
    '<p><i>Интерактивный график недоступен (нет plotly).</i></p>': '<p><i>The interactive chart is unavailable (no plotly).</i></p>',
    'RMSE': 'RMSE',
    'Базовая отметка уровней': 'Base elevation of the levels',
    'Бергштрихи: сторона выбрана %s, версия QGIS %d, знак %+d. Если штрихи смотрят вверх по склону, переключите параметр вручную.': 'Hachures: side chosen %s, QGIS version %d, sign %+d. If the ticks point uphill, switch the parameter by hand.',
    'В слое нет горизонталей с числовой отметкой и геометрией.': 'The layer holds no contours with a numeric elevation and a geometry.',
    'В слое нет горизонталей с числовой отметкой.': 'The layer holds no contours with a numeric elevation.',
    'Вертикальная кривизна': 'Vertical curvature',
    'Вертикальная кривизна: среднее модуля %.4g, 95 процентиль %.4g, максимум %.4g.': 'Vertical curvature: mean absolute %.4g, 95th percentile %.4g, maximum %.4g.',
    'Вертикальный масштаб: отношение масштабов Г:В = 1:%.4g, множитель vex = %.4g.': 'Vertical scale: scale ratio H:V = 1:%.4g, factor vex = %.4g.',
    'Воспроизведение входа (hold=0): среднее %+.4g, СКО %.4g, макс |r| %.4g, точек %d.': 'Reproduction of the input (hold=0): mean %+.4g, SD %.4g, max |r| %.4g, %d points.',
    'Вход воспроизводится заметно лучше, чем предсказываются отложенные горизонтали. Это нормальное поведение интерполятора, но именно вторая цифра говорит о качестве модели.': 'The input is reproduced markedly better than the held-out contours are predicted. This is normal behaviour for an interpolator, but it is the second figure that speaks of model quality.',
    'Габарит раскладки: X от %.4g до %.4g, Y от %.4g до %.4g.': 'Layout extent: X from %.4g to %.4g, Y from %.4g to %.4g.',
    'Гистограмма невязок': 'Histogram of residuals',
    'Горизонтали (линии)': 'Contours (lines)',
    'Горизонтали для определения сечения': 'Contours to detect the interval',
    'Горизонтали для построения': 'Contours for building',
    'Горизонтали для проверки': 'Contours for validation',
    'Готово: шесть поверхностей (пять пластов: три вмещающих и два промышленных), три линии разрезов и скважины. Поверхности уже лежат в дереве стопкой сверху вниз, порядок для «Разреза по линии» задавать не нужно. Инструмент строит разрез по первой линии слоя, остальные две ждут пакетной генерации. Скважины с полями h1...h6 и линию подайте в «Скважины на разрез». Разлом, маркер с Z и зона - для «Пересечения векторов с разрезом», опрокинутая TIN - для «Пересечения TIN с разрезом».': 'Done: six surfaces (five beds: three host and two ore), three section lines and boreholes. The surfaces already sit in the layer tree stacked top to bottom, so no order needs to be set for Cross-section along a line. The tool builds a section along the first line of the layer, the other two await batch generation. Feed the boreholes with the h1...h6 fields and the line into Boreholes on the section. The fault, the Z marker and the zone are for Vector intersection with the section, the overturned TIN for Intersect a TIN with the section.',
    "Делит горизонтали на два набора: по одному строят рельеф, по второму проверяют результат.\n\nДелится не по объектам, а по **отметкам**. Убрать из построения отдельные звенья одной горизонтали бессмысленно. Соседние звенья того же уровня подскажут ответ, и проверка окажется завышенной. Отложенный уровень исчезает целиком, и восстановить его интерполятор может только по соседним уровням, а это и есть предсказание.\n\nКрайние отметки набора всегда остаются в построении. За пределами набора интерполятор экстраполирует, и невязка там измеряла бы не то, ради чего проверка затевалась.\n\nОба выхода получают поле **hold**: 0 для построения, 1 для проверки. Инструмент **Невязка горизонталей против ЦМР** это поле узнаёт сам и печатает две цифры отдельно.\n\nРабочий порядок: разделить, построить рельеф по набору для построения (например **Topo2Raster**), затем измерить невязку по проверочному набору.\n\n": 'Splits the contours into two sets: one is used to build the relief, the other to check the result.\n\nThe split is by **elevation**, not by feature. Holding out individual pieces of a single contour is pointless: the neighbouring pieces of the same level give the answer away and the check comes out flattering. A held-out level disappears entirely, and the interpolator can only restore it from the neighbouring levels, which is what prediction means.\n\nThe extreme levels of the set always stay in the building set: beyond the range the interpolator extrapolates, and a residual there would measure something other than what the check is for.\n\nBoth outputs get a **hold** field: 0 for building, 1 for validation. The **Contour residuals against the DEM** tool recognises this field by itself and prints the two figures separately.\n\nWorking order: split, build the relief from the building set (with **Topo2Raster** for instance), then measure the residual on the validation set.\n\n',
    'Демо кладётся в заданный охват: начало %.1f %.1f, размер %dx%d ячеек.': 'The demo is placed in the given extent: origin %.1f %.1f, size %dx%d cells.',
    'Диагностика террасинга ЦМР': 'Terracing check of a DEM',
    'Допустимый сдвиг, доля сечения': 'Allowed shift, fraction of the interval',
    "Есть признаки террасинга, стоит посмотреть растр кривизны.": 'There are signs of terracing, worth a look at the curvature raster.',
    'Зазор между разрезами, доля от габарита': 'Gap between sections, fraction of the extent',
    "Заметная доля точек промахивается больше чем на половину сечения. Горизонтали по такой ЦМР встанут не там, где были исходные.": 'A noticeable share of points misses by more than half the contour interval: contours drawn from such a DEM will not sit where the original ones were.',
    "Заметное систематическое смещение. Поверхность в среднем сдвинута по высоте относительно горизонталей.": 'A noticeable systematic bias: on average the surface is shifted in elevation relative to the contours.',
    'Записаны поля drop_min и drop_mean. Подозрительные участки видно выражением drop_min < %.4g.': 'The drop_min and drop_mean fields are written. Suspect stretches show up with an expression such as drop_min < 0.005.',
    "Измеряет, насколько построенная ЦМР воспроизводит исходные горизонтали. В точках вдоль горизонтали берётся значение растра и сравнивается с отметкой горизонтали. Невязка положительна там, где ЦМР ниже горизонтали.\n\nВыдаются смещение (среднее), разброс (СКО и RMSE), медиана модуля, максимум и доля точек, промахнувшихся больше чем на половину сечения рельефа. Последняя величина практическая. Если она заметна, горизонталь, проведённая по такой ЦМР, встанет не там, где была исходная.\n\n**Что означает эта цифра.** Невязка в точках тех же горизонталей, которые подавались в построение, измеряет воспроизведение входа, а не точность предсказания. Интерполятор эти точки видел. Оценка почти обязана быть хорошей. Чтобы получить цифру предсказания, разделите горизонтали инструментом **Разделить горизонтали для проверки**, стройте рельеф по набору для построения, а сюда подайте оба набора. Поле **hold** инструмент узнает сам и напечатает две цифры отдельно. Разрыв между ними и есть настоящая мера качества.\n\nОтчёт HTML содержит гистограмму невязок, таблицу по отметкам и разбор полученных чисел.\n\n": 'Measures how well the built DEM reproduces the source contours. At points along a contour the raster value is taken and compared with the contour elevation. The residual is positive where the DEM lies below the contour.\n\nReported are the bias (mean), the spread (SD and RMSE), the median absolute value, the maximum, and the share of points that miss by more than half the contour interval. The last one is practical: if it is noticeable, a contour drawn from such a DEM will not sit where the original one was.\n\n**About what the figure means.** A residual at points of the very contours that were fed into the build measures reproduction of the input, not predictive accuracy: the interpolator has seen those points. The estimate is almost bound to look good. To get a figure of prediction, split the contours with **Split contours for validation**, build the relief from the building set, and feed both sets here: the tool recognises the **hold** field by itself and prints the two figures separately. The gap between them is the real measure of quality.\n\nThe HTML report holds a histogram of residuals, a table by elevation and a reading of the numbers.\n\n',
    'Исключено околоплоских ячеек: %.4g процента. Там перепад ниже шума, и отметка стоит на месте.': 'Cells excluded as nearly flat: %.4g percent. There the drop is below the noise and the elevation stands still.',
    'Итераций сглаживания': 'Smoothing iterations',
    "Рельеф, построенный по горизонталям, часто выходит ступенчатым. Склон идёт полками - у самой горизонтали площадка, между горизонталями резкий сброс. На отмывке это система концентрических полок, на профиле лестница. Инструмент находит такие ступени и даёт им число.\n\n**Вертикальная кривизна** смотрит на форму склона. Это вторая производная вдоль спуска, и у ступенчатой поверхности она вспыхивает на сбросах и гаснет на полках, а вся картина ложится полосами по рисунку горизонталей. Растр кривизны идёт на выход, и на нём ступени видно без статистики.\n\n**Притяжение отметок к уровням** смотрит на сами числа, без производных. У неискажённой поверхности отметки между соседними горизонталями лежат ровно, поэтому доля ячеек в узкой полосе вокруг уровня близка к ширине полосы, и отношение выходит около единицы. У террасированной отметки жмутся к уровням, и отношение растёт. Полтора это повод присмотреться, два и выше это диагноз.\n\nСпособы независимы. Форму склона и распределение самих отметок связывает только рельеф, поэтому совпадение двух показаний стоит дороже любого из них по отдельности.\n\nЯчейки с околонулевым уклоном в счёт не идут, и на реальных матрицах без этого не обойтись. Вода, залитые площадки и зоны без данных стоят на одной отметке, а таких ячеек бывают десятки процентов. На матрице, где водохранилище заняло сорок пять процентов площади, индекс без отсева упал вдвое ниже единицы и показал благополучие там, где его не было. Порог отсева задаётся долей сечения. Ячейка выпадает, если перепад высот на ней меньше сотой доли.\n\nСечение можно задать вручную, а можно взять из слоя горизонталей, и тогда инструмент возьмёт оттуда же базовую отметку.\n\nВ отчёте HTML лежит гистограмма фазы, то есть положения отметок внутри сечения. Ровная гистограмма означает, что ступеней нет. Пик в нуле означает, что есть.": 'Looks for terracing, the characteristic ailment of a relief built from contours. The slope goes in steps, with a bench near a contour level and an abrupt drop between levels. On a hillshade it looks like a wedding cake, on a profile like a staircase.\n\nThe check runs in two independent ways.\n\n**Vertical curvature** is the second derivative along the slope. On a stepped surface it spikes at the drops and is close to zero on the benches, and the whole picture repeats the pattern of the contours in bands. The curvature raster is produced as an output: terracing is visible on it by eye, without any statistics.\n\n**Attraction of elevations to the levels** is a direct check on the values themselves, without derivatives. On a healthy surface the elevations between adjacent levels are spread more or less evenly, so the share of cells in a narrow band around a level is close to the width of that band and the ratio comes out near one. On a terraced surface the elevations stick to the levels and the ratio grows. One and a half is a reason to look closer, two and above is terracing.\n\nThe contour interval can be set by hand or taken from a contour layer: the tool then takes both the interval and the base elevation from the real set.\n\nThe HTML report holds a histogram of the phase (the position of an elevation within the interval) and a reading of the numbers. A flat histogram means there is no terracing, a peak at zero means there is.\n\n',
    'Канал ЦМР': 'DEM band',
    'Куда положить (охват)': 'Where to place it (extent, optional)',
    'Куски помечены полем lowconf = 1. Ничего не удалено, спрячьте их фильтром слоя, если мешают.': 'The parts are marked with lowconf = 1. Nothing has been deleted, hide them with a layer filter if they get in the way.',
    'Линии разрезов (3 шт.)': 'Section lines (3)',
    'Линии разрезов (демо)': 'Section lines (demo)',
    'Линий на входе %d, кусков на выходе %d, из них ниже шума %d. Доля длины ниже шума %.3g процента.': 'Lines in %d, parts out %d, of them below the noise %d. Share of length below the noise %.3g percent.',
    'Линия «%s» не пересекает поверхности, разрез пуст.': 'Line %s does not cross the surfaces, the section is empty.',
    'Линия «%s» пропущена: %s': 'Line %s skipped: %s',
    'Мимо больше чем на половину сечения: %.4g процента точек.': 'Missing by more than half the interval: %.4g percent of the points.',
    'Наибольший сдвиг поверхности: %.4g м.': 'Largest shift of the surface: %.4g m.',
    'Не задан растр ЦМР.': 'No DEM raster is set.',
    'Не задан слой горизонталей.': 'No contour layer is set.',
    'Не удалось открыть растр ЦМР.': 'Could not open the DEM raster.',
    "Не удалось построить разрез. Проверьте линию и поверхности.": 'Could not build the section: check the line and the surfaces.',
    'Не удалось развернуть линии вверх по склону: %s': 'Could not orient the lines up the slope: %s',
    'Не учитывать ячейки с перепадом меньше, доля сечения': 'Ignore cells with a drop below, fraction of the interval',
    'Невязка горизонталей против ЦМР': 'Contour residuals against the DEM',
    'Невязка по отметкам': 'Residual by elevation',
    'Невязка: среднее %+.4g, СКО %.4g, RMSE %.4g, медиана |r| %.4g, макс |r| %.4g.': 'Residual: mean %+.4g, SD %.4g, RMSE %.4g, median |r| %.4g, max |r| %.4g.',
    'Невязки горизонталей': 'Contour residuals',
    "Нужно сечение рельефа. Задайте его или подайте горизонтали.": 'A contour interval is required: set it or supply contours.',
    'Нужны слой горизонталей и растр ЦМР.': 'A contour layer and a DEM raster are required.',
    "Обычно это водная поверхность или залитая площадка. Замаскируйте её до построения либо сместите уровни. Урез это отдельный объект, а не горизонталь.": 'This is usually a water surface or a flooded flat. Mask it before building, or shift the levels: a shoreline is a feature of its own, not a contour.',
    'Овражно-балочная сеть': 'Gully and ravine network',
    'Ориентация горизонталей вверх по склону…': 'Orienting the contours up the slope…',
    'Откладывать каждую N-ю отметку': 'Hold out every Nth elevation',
    'Отношение два и выше - отметки скапливаются у уровней горизонталей, поверхность ступенчатая. Такой рельеф даёт неверные уклоны и рвёт расчёты стока. Устраняется инструментом 2.11, который убирает ступени, не сдвигая горизонтали.': 'A ratio of two and above: the elevations stick to the contour levels, the surface is stepped. Such a relief gives wrong slopes and breaks flow computations.',
    "Отношение между полутора и двумя: признаки есть, но картина неоднозначна. Посмотрите растр кривизны. Если полосы повторяют рисунок горизонталей, это террасинг.": 'A ratio between one and a half and two: the signs are there but the picture is ambiguous. Look at the curvature raster: if the bands repeat the pattern of the contours, this is terracing.',
    'Отношение около единицы: отметки распределены между уровнями равномерно, признаков террасинга нет.': 'A ratio near one: the elevations are spread evenly between the levels, there are no signs of terracing.',
    'Отчёт до и после (HTML)': 'Before and after report (HTML)',
    'Отчёт о невязках (HTML)': 'Residual report (HTML)',
    'Отчёт о террасинге (HTML)': 'Terracing report (HTML)',
    'Охват не задан, демо кладётся в условное место %.0f %.0f. В местной системе координат задайте охват, иначе рельеф окажется далеко от ваших данных.': 'No extent is set, the demo is placed at the conventional spot %.0f %.0f. In a local coordinate system set the extent, otherwise the relief will land far from your data.',
    'Оценить не удалось. Проверьте сечение рельефа и то, что растр содержит отметки, а не что-то иное.': 'The check could not be made. Verify the contour interval and that the raster holds elevations rather than something else.',
    "Оценить не удалось. Проверьте сечение и данные.": 'The check could not be made: verify the interval and the data.',
    'Пакет: линий %d, построено %d, пропущено %d. Общий vex %.4g, шаг %.4g.': 'Batch: %d lines, %d built, %d skipped. Common vex %.4g, step %.4g.',
    'Поле имени разреза': 'Section name field',
    'Поле отметки': 'Elevation field',
    'Поле отметки горизонталей': 'Contour elevation field',
    'Полуширина полосы вокруг уровня, доля сечения': 'Half-width of the band around a level, fraction of the interval',
    'Порог перепада на ячейку, доля сечения': 'Drop-per-cell threshold, fraction of the interval',
    'Правка ограничена сверху, поэтому поверхность не могла уйти от исходной дальше указанного сдвига и не могла перескочить горизонталь. Формы тоньше исходного сечения инструмент не восстанавливает.': 'The correction is bounded from above, so the surface could not move further from the original than the shift shown and could not cross a contour. Forms finer than the source interval are not restored.',
    'Предсказание на отложенных (hold=1): среднее %+.4g, СКО %.4g, макс |r| %.4g, точек %d.': 'Prediction on the held-out set (hold=1): mean %+.4g, SD %.4g, max |r| %.4g, %d points.',
    'Признаков террасинга нет.': 'There are no signs of terracing.',
    'Притяжение к уровням: было %.3g, стало %.3g.': 'Attraction to levels: was %.3g, now %.3g.',
    'Притяжение к уровням: доля %.4g при ожидании %.4g, отношение %.3g.': 'Attraction to the levels: share %.4g against an expected %.4g, ratio %.3g.',
    'Проверка плоских площадок пропущена: %s': 'Flat-area check skipped: %s',
    "Проверочный набор пуст, уровней слишком мало для такого шага.": 'The validation set is empty: too few levels for such a step.',
    'Разбор': 'Reading',
    "Разброс велик относительно сечения рельефа. Формы срезаются или в данных много шума.": 'The spread is large relative to the contour interval: forms are being cut off or the data are noisy.',
    'Разрез %d': 'Section %d',
    'Разрез 2': 'Section 2',
    'Разрез 3': 'Section 3',
    'Разрез «%s», множитель vex %.4g.': 'Section %s, vex factor %.4g.',
    'Разрез «%s»: пластов %d, длина %.4g ед., смещение (%.4g, %.4g).': 'Section %s: %d beds, length %.4g units, offset (%.4g, %.4g).',
    'Разрез по каждой линии слоя': 'A section for every line of the layer',
    'Разрезов в определении: %d. Множитель vex %s.': 'Sections in the definition: %d. Factor vex %s.',
    'Раскладка нескольких разрезов': 'Layout of multiple sections',
    'Распределение отметок внутри сечения': 'Distribution of elevations within the interval',
    'Рельеф без ступеней': 'Relief without steps',
    'СК горизонталей и ЦМР различаются, точки пересчитываются. Точнее сравнивать в одной СК.': 'The contour and DEM coordinate systems differ, the points are reprojected. Comparing within one CRS is more accurate.',
    'СКО': 'SD',
    'Сдвиг выбора': 'Selection offset',
    'Сечение %.4g, допустимый сдвиг %.4g м, итераций %d.': 'Interval %.4g, allowed shift %.4g m, iterations %d.',
    'Сечение %.4g, полоса вокруг уровня %.3g сечения.': 'Interval %.4g, band around a level %.3g of the interval.',
    'Сечение из горизонталей: %.4g, базовая отметка %.4g.': 'Interval from the contours: %.4g, base elevation %.4g.',
    'Сечение из горизонталей: %.4g.': 'Interval from the contours: %.4g, base elevation %.4g.',
    'Сечение рельефа (0 = взять из горизонталей)': 'Contour interval (0 = take from the contours)',
    'Сечение рельефа (0 = определить по отметкам)': 'Contour interval (0 = detect from the elevations)',
    'Сечение рельефа по набору: %.4g.': 'Contour interval from the set: %.4g.',
    'Сечение рельефа: %.4g.': 'Contour interval: %.4g.',
    'Систематики не видно, разброс мал относительно сечения.': 'No systematic bias is visible, the spread is small relative to the interval.',
    "Создаёт синтетический рельеф: наклонная равнина, холмы, извилистая долина с постоянным падением. Рельеф детерминирован по зерну. Между холмами осознанно остаются локальные понижения, чтобы инструменту заполнения было что показывать. Служебный инструмент для примеров руководства и работы без сети, живые данные даёт инструмент 2.01. Выход: GeoTIFF float32 (или int16 флажком) в группе Топография.\n\nФлажок **Овражно-балочная сеть** врезает в рельеф тальвеги с крутыми бортами и отвершками под острым углом. Это самая трудная проверка для построения рельефа по горизонталям. Узкий врез между соседними горизонталями срезается, и на профиле поперёк оврага это видно сразу. Такой рельеф нужен как проверочный набор для инструментов 2.08 и 2.09.": 'Creates a synthetic relief: a tilted plain, hills, a winding valley with a steady fall. The relief is deterministic by seed. Local depressions are deliberately left between the hills so the filling tool has something to show. A service tool for the manual examples and for work without a network, live data come from tool 2.01. Output: a float32 GeoTIFF (or int16 by a tick) in the Topography group.\n\nThe **Gully and ravine network** tick cuts thalwegs with steep sides and tributaries at an acute angle into the relief. This is the hardest test for building a relief from contours: a narrow cut between adjacent contours is shaved off, and on a profile across the gully this shows at once. Such a relief is needed as a validation set for tools 2.08 and 2.09.',
    'Столбцов в сетке': 'Columns in the grid',
    'Сторона бергштрихов': 'Hachure side',
    'Сторона бергштрихов и подписей': 'Side of hachures and labels',
    'Профиль врезки': 'Burn profile',
    'постоянная глубина': 'constant depth',
    'жёлоб с уклоном к стоку': 'a chute sloping towards the outfall',
    'Продольный уклон дна жёлоба, м/м': 'Longitudinal slope of the chute bottom, m/m',
    'Трасса врезана жёлобом: глубина %.2f м, продольный уклон дна %.4g. Гидрология изменена намеренно, результат зависит от параметров.': 'The trace is burnt as a chute: depth %.2f m, longitudinal bottom slope %.4g. The hydrology is changed deliberately, the result depends on the parameters.',
    '2.06 Вершины и ямы': '2.06 Peaks and pits',
    "Находит вершины и ямы: ячейки, самые высокие или самые низкие в квадратном окне заданного радиуса, с перепадом к противоположному краю окна не меньше порога. Радиус отсекает второстепенные макушки рядом с главной, перепад отсекает кочки и лужи на равнине.\n\nИщутся всегда оба знака. Главный потребитель точек - поверхность в АвтоКАДе или Кредо, построенная по горизонталям. Без пикета внутри каждой замкнутой горизонтали вершина превращается в плоскую площадку, а яма в плоское дно. Объёмы тогда считаются с ошибкой до величины сечения. Точки несут отметку в Z геометрии и выгружаются в DXF вместе с горизонталями.\n\nВыход: точечный слой в группе Топография с полями z (отметка, м), drop (перепад, м, у ямы это глубина) и kind (peak или pit).": 'Finds peaks and pits: the cells that are the highest or the lowest within a square window of the given radius, with a relief to the opposite edge of the window no less than the threshold. The radius cuts off secondary tops next to the main one, the relief threshold cuts off bumps and puddles on a plain.\n\nBoth signs are always searched for. The main consumer of the points is a surface in AutoCAD or Credo built from contours: without a spot point inside every closed contour a peak turns into a flat pad and a pit into a flat bottom, and volumes come out wrong by up to the contour interval. The points carry the elevation in the geometry Z and are exported to DXF together with the contours.\n\nOutput: a point layer in the Topography group with the fields z (elevation, m), drop (relief, m, for a pit it is the depth) and kind (peak or pit).',
    'Минимальный перепад, м': 'Minimum relief, m',
    'Вершины и ямы (точки)': 'Peaks and pits (points)',
    'Найдено вершин: %d, ям: %d': 'Peaks found: %d, pits: %d',
    'Уровни вероятности (через пробел)': 'Probability levels (space separated)',
    "Уровни для векторных границ, доли от нуля до единицы. По умолчанию это 0.25, 0.5 и 0.75, и получаются полосы «уверенно нет», «спорно» с двух сторон и «уверенно да». При двух классах уровень 0.5 совпадает с границей зон, потому что класс побеждает ровно там, где его вероятность выше половины. При трёх и более классах это уже не одно и то же. Победить можно и с 0.4, а строится здесь вероятность быть данным классом, а не граница победителя.": 'Levels for the vector boundaries, fractions from 0 to 1. The default 0.25, 0.5 and 0.75 give the bands confidently-no, disputed on either side, and confidently-yes. With two classes the level 0.5 coincides with the zone boundary, because a class wins exactly where its probability exceeds one half. With three or more classes these are different things: a class can win with 0.4, and what is built here is the probability of being that class, not the boundary of the winner.',
    "Класс для контуров (пусто = все)": 'Class for the contours (empty = all)',
    "Имя класса ровно как в поле классов. При двух классах вписывайте тот, который интересует. Вероятности дополняют друг друга до единицы, и второй набор выйдет зеркальным дублем первого.": 'The class name exactly as in the class field. With two classes enter the one you care about: the probabilities complement each other to one, so the second set would be a mirror duplicate of the first.',
    'Бикубическое сглаживание границ': 'Bicubic smoothing of the boundaries',
    'Скругление границ (Chaikin), итераций': 'Boundary rounding (Chaikin), iterations',
    'Границы уровней вероятности (линии)': 'Probability level boundaries (lines)',
    'Полосы вероятности (полигоны)': 'Probability bands (polygons)',
    'Уровни вероятности не заданы или лежат вне интервала от 0 до 1 - векторные границы не строились.': 'No probability levels were given, or they fall outside the range from 0 to 1 - the vector boundaries were not built.',
    'Класс «%s» не найден. Классы в данных: %s.': 'Class \'%s\' was not found. Classes in the data: %s.',
    'Границы вероятности: классы %s, уровни %s.': 'Probability boundaries: classes %s, levels %s.',
    'Не удалось приписать класс «%s»: %s': 'Could not attach the class \'%s\': %s',
    'Не удалось собрать векторный выход: %s': 'Could not assemble the vector output: %s',
    'Не удалось убрать служебные поля: %s': 'Could not remove the housekeeping fields: %s',
    'границы': 'boundaries',
    'полосы': 'bands',
    'Качество подгонки R²=%.3f ниже %.2g: модель почти ничего не объясняет. Пользоваться её параметрами как есть нельзя - проверьте выбросы и парные близкие точки.': 'Fit quality R2=%.3f is below %.2g: the model explains next to nothing. Its parameters cannot be used as they are - check for outliers and pairs of nearby points.',
    "Доля наггета %.0f%% от суммарного порога. Связь на коротких расстояниях не разрешена. Кригинг по такой модели сглаживает оценку до среднего, а на карте дают «бычьи глаза».": 'The nugget is %.0f%% of the total sill: correlation at short distances is not resolved. Kriging with such a model smooths the estimate towards the mean and produces bull\'s eyes on the map.',
    'Первый шаг: h=%.4g, пар %d, γ=%.4g при дисперсии данных %.4g.': 'First lag: h=%.4g, pairs %d, gamma=%.4g against a data variance of %.4g.',
    'На первом шаге разброс уже выше общей дисперсии. Описать это можно только наггетом, и кригинг после такого подбора будет возвращать среднее вместо карты.': 'At the first lag the spread already exceeds the overall variance. Only a nugget can describe this, and kriging fitted this way returns the mean instead of a map.',
    'Пары, формирующие наггет (внутри первого шага):': 'Pairs that form the nugget (within the first lag):',
    '  расстояние %.4g, значения %.4g и %.4g, вклад γ=%.4g (x %.6g y %.6g / x %.6g y %.6g)': '  distance %.4g, values %.4g and %.4g, contribution gamma=%.4g (x %.6g y %.6g / x %.6g y %.6g)',
    'Ориентация горизонталей вверх по склону: %s.': 'Contour orientation uphill: %s.',
    'как есть': 'as is',
    "Строит изолинии из растра: равномерный шаг или явные уровни (через пробел), главные (утолщённые) изолинии флагом is_index, фильтр коротких линий.\n\nСкругление линий (Chaikin) слегка сглаживает контуры и убирает «октагоны» от грубого грида. Сглаживание самого поля выполняется в инструменте 2D Kriging.\n\nБикубическое сглаживание (сгущение грида ×2…×4) даёт гладкие изолинии без «октагонов» от грубой сетки - это основной способ сглаживания, сильнее скругления линий (Chaikin). Работает и для линий, и для контурных полигонов. Границы поясов совпадают с изолиниями.\n\nПо умолчанию строит и контурные полигоны (пояса между изолиниями) во временный слой - их границы СОВПАДАЮТ с изолиниями, покрытие сплошное. Чтобы их не строить - очистите поле «Контурные полигоны».\n\nПоля: линии - значение уровня (по умолчанию ELEV) и is_index (1 у главных), полигоны - ELEV_MIN/ELEV_MAX (диапазон пояса).\n\nФлажок **Топографические подписи** задаёт линиям одно направление относительно склона, и тогда верх цифры всегда смотрит вверх по склону, как на топокарте. QGIS отсчитывает верх подписи от направления линии, поэтому поворот текста задавать не нужно. В слое остаётся поле up_side: 1 означает, что линия оставлена как была, 0 что развёрнута.\n\nВажно: в настройках подписей слоя должно быть разрешено показывать перевёрнутые подписи. Иначе QGIS доворачивает текст ради читаемости и сводит разворот линий на нет. В стилях **Структура** и **Депрессия** это уже настроено. Если подписываете своим стилем, включите в разделе отрисовки подписей показ перевёрнутых. Топографическая подпись по определению бывает перевёрнутой. На склоне, обращённом на юг, цифра читается вверх ногами.": 'Builds isolines from a raster: a uniform step or explicit levels (space-separated), index (thicker) isolines via the is_index flag, a short-line filter.\n\nLine rounding (Chaikin) lightly smooths the contours and removes "octagons" from a coarse grid. Smoothing of the field itself is done in the 2D Kriging tool.\n\nBicubic smoothing (grid densification ×2…×4) gives smooth isolines without "octagons" from a coarse grid - it is the main smoothing method, stronger than line rounding (Chaikin). It works for both lines and contour polygons: band boundaries coincide with the isolines.\n\nBy default it also builds contour polygons (bands between isolines) into a temporary layer - their boundaries COINCIDE with the isolines, coverage is continuous. To skip them - clear the "Contour polygons" field.\n\nFields: lines - the level value (default ELEV) and is_index (1 on index lines); polygons - ELEV_MIN/ELEV_MAX (band range). The **Topographic labels** tick gives the lines a single direction relative to the slope, so that the top of the figure always faces up the slope, as on a topographic map. QGIS measures the top of a label from the direction of the line, so no text rotation needs to be set. The layer keeps an up_side field: 1 means the line was left as it was, 0 that it was reversed.\n\nImportant: the layer labelling must be allowed to show upside-down labels. Otherwise QGIS turns the text around for readability and cancels the effect of reversing the lines. In the **Structure** and **Depression** styles this is already set. If you label with a style of your own, enable showing upside-down labels in the label rendering section. A topographic label is upside down by definition on a slope facing south.',
    'Ступеней не осталось.': 'No steps are left.',
    'Ступени ослабли, но следы остались. Можно добавить итераций.': 'The steps have weakened but traces remain. More iterations can help.',
    'Ступени остались. Увеличьте количество итераций или проверьте, то ли сечение задано.': 'Steps remain. Increase the number of iterations or check that the interval is the right one.',
    'Террасинг - отметки заметно скапливаются у уровней горизонталей. Устраняется инструментом 2.11.': 'Terracing: the elevations noticeably stick to the contour levels.',
    'То же на уровне %.4g: ячеек %d, %.3g процента.': 'The same at level %.4g: %d cells, %.3g percent.',
    'Топографические подписи': 'Topographic labels',
    'Точек опробования %d, вне охвата ЦМР %d, горизонталей пропущено %d.': 'Sampling points %d, outside the DEM %d, contours skipped %d.',
    'Точки невязок': 'Residual points',
    'У разрезов разный вертикальный масштаб, чертежи будут несопоставимы. Пересоберите их одним прогоном 4.01.': 'The sections have different vertical scales and the drawings will not be comparable. Rebuild them in a single run of 4.01.',
    "Убирает ступени с рельефа, построенного по горизонталям, не сдвигая сами горизонтали.\n\nПоверхность сглаживается итеративно, но каждой точке запрещено уходить от исходного значения дальше заданной доли сечения. По умолчанию это половина сечения, то есть ошибка квантования. Поверхность, построенная по горизонталям с таким шагом, и так известна с этой точностью.\n\nОтсюда два свойства. Метод не может выдумать формы тоньше, чем позволяет исходное сечение, потому что размах правки ограничен сверху. Он не может перекинуть точку через горизонталь, сдвиг меньше половины шага между уровнями.\n\nИнструмент сам показывает результат правки. Индекс притяжения отметок к уровням считается до и после, и обе цифры уходят в журнал. Около единицы означает, что ступеней не осталось.\n\n**Чего инструмент не делает.** Он не возвращает того, чего в данных нет. Если узкий врез срезан при построении рельефа, сглаживание его не восстановит. Правка ограничена половиной сечения, а врез глубже. Не помогает он и на водной глади, там нужна маска, а не сглаживание.\n\nСечение задайте вручную или подайте слой горизонталей, тогда инструмент возьмёт шаг из него. Количество итераций управляет гладкостью. Полсотни хватает почти всегда, больше двухсот не даёт эффекта, потому что правка упирается в ограничение.\n\n": 'Removes the steps from a relief built out of contours without moving the contours themselves.\n\nThe surface is smoothed iteratively, but every point is forbidden to move away from its original value by more than a set fraction of the contour interval. By default that is half the interval, which is exactly the quantisation error: a surface built from contours of that spacing is known only to that accuracy anyway.\n\nTwo properties follow. The method cannot invent forms finer than the source interval allows, because the amplitude of the correction is bounded from above. And it cannot throw a point across a contour: the shift is smaller than half the step between levels.\n\nThe tool shows the result of the treatment by itself. The index of attraction of elevations to the levels is computed before and after, and both figures go to the log. A value near one means no steps are left.\n\n**What the tool does not do.** It does not bring back what is not in the data. If a narrow cut was shaved off when the relief was built, smoothing will not restore it: the correction is bounded by half the interval and the cut is deeper. Nor does it help on a water surface, where a mask is needed rather than smoothing.\n\nSet the interval by hand or supply a contour layer, and the tool will take the step from it. The number of iterations controls smoothness: fifty is almost always enough, beyond two hundred there is no point, because the correction runs into the clamp.\n\n',
    'Снятие ступеней: до и после': 'Removal of steps: before and after',
    'Уверенность горизонталей': 'Contour confidence',
    'Уверенность горизонталей: порог перепада %.4g м на ячейку (%.3g сечения).': 'Contour confidence: drop threshold %.4g m per cell (%.3g of the interval).',
    'Уровень %.4g проходит по площадке с околонулевым уклоном: задето %d ячеек, это %.3g процента данных. Изолиния там рассыпется на мелкие кольца и будет выглядеть утолщённой.': 'Level %.4g runs across an area with a near-zero slope: %d cells are touched, %.3g percent of the data. The contour there will break into small rings and look thickened.',
    'Уровней всего %d: в построение %d, в проверку %d. Объектов %d и %d.': 'Levels in total %d: %d for building, %d for validation. Features %d and %d.',
    'ЦМР (построенный рельеф)': 'DEM (the built relief)',
    'ЦМР (проверяемый рельеф)': 'DEM (the relief being checked)',
    'ЦМР со ступенями': 'DEM with steps',
    'Шаг опробования вдоль горизонтали (0 = только вершины)': 'Sampling step along the contour (0 = vertices only)',
    "Это воспроизведение входа, а не точность предсказания. Растр строился по этим же горизонталям. Чтобы получить цифру предсказания, разделите набор инструментом 2.08.": 'This is reproduction of the input, not predictive accuracy: the raster was built from these very contours. To obtain a figure of prediction, split the set with tool 2.08.',
    'автоматически': 'automatic',
    'в ряд слева направо': 'in a row, left to right',
    'величина': 'quantity',
    'вертикальная кривизна': 'vertical curvature',
    'воспроизведение входа': 'reproduction of the input',
    'до': 'before',
    'доля отметок у уровней': 'share of elevations at the levels',
    'допустимый сдвиг, м': 'allowed shift, m',
    'зеркально (задано вручную)': 'mirrored (set by hand)',
    'изолинии': 'contours',
    'исключено плоских, процентов': 'flat cells excluded, percent',
    'итераций': 'iterations',
    'как есть (задано вручную)': 'as is (set by hand)',
    'кривизна, 95 процентиль': 'curvature, 95th percentile',
    'кривизна, максимум': 'curvature, maximum',
    'кривизна, среднее модуля': 'curvature, mean absolute',
    'макс |r|': 'max |r|',
    'медиана |r|': 'median |r|',
    'мимо на полсечения, процентов': 'missing by half an interval, percent',
    'набор': 'set',
    'наибольший сдвиг, м': 'largest shift, m',
    'не переворачивать': 'do not flip',
    'не считать': 'do not compute',
    'невязка %{x:.3g}<br>точек %{y}<extra></extra>': 'residual %{x:.3g}<br>points %{y}<extra></extra>',
    'невязка (отметка минус ЦМР)': 'residual (elevation minus DEM)',
    'ожидаемая доля': 'expected share',
    'отметка %{x:.4g}<br>среднее %{y:.3g}<extra></extra>': 'elevation %{x:.4g}<br>mean %{y:.3g}<extra></extra>',
    'отметка горизонтали': 'contour elevation',
    'отношение': 'ratio',
    'отношение Г:В (ширина:высота чертежа)': 'H:V ratio (drawing width:height)',
    'отношение масштабов Г:В (1:N)': 'scale ratio H:V (1:N)',
    'перевернуть': 'flip',
    'положение отметки внутри сечения': 'position of the elevation within the interval',
    'поля и разрыв на подозрительных участках': 'fields plus a break on suspect stretches',
    'после': 'after',
    'предсказание на отложенных': 'prediction on the held-out set',
    'притяжение к уровням': 'attraction to levels',
    'разный': 'mixed',
    'сеткой': 'in a grid',
    'сечение рельефа': 'contour interval',
    'среднее': 'mean',
    'средняя невязка': 'mean residual',
    'стопкой сверху вниз': 'stacked top to bottom',
    'только поля drop_min и drop_mean': 'drop_min and drop_mean fields only',
    'точек': 'points',
    'фаза %{x:.3f}<br>ячеек %{y}<extra></extra>': 'phase %{x:.3f}<br>cells %{y}<extra></extra>',
    'ячеек': 'cells',
    '04. Разрез': '04. Cross-sections',
    '4.01 Разрез по линии': '4.01 Cross-section along a line',
    'Вертикальное преувеличение (как в разрезе)': 'Vertical exaggeration (as in the section)',
    'Готово: три поверхности (две залежи), линия и скважины. Поверхности и линию подайте в «Разрез по линии»; скважины с полями h1, h2, h3 и линию - в «Скважины на разрез».': 'Done: three surfaces (two beds), a line and boreholes. Feed the surfaces and the line into Cross-section along a line; feed the boreholes with the h1, h2, h3 fields and the line into Boreholes on a section.',
    'Интервалы пластов скважин (чертёж)': 'Borehole bed intervals (drawing)',
    'Коридор от линии, ед. карты (0 = все скважины)': 'Corridor from the line, map units (0 = all boreholes)',
    'Не задана линия или скважины.': 'No line or boreholes are set.',
    'Ни одна скважина не попала в коридор или не имеет отметок.': 'No borehole fell within the corridor or has elevations.',
    'Нужно минимум два поля отметок (кровля и подошва).': 'At least two elevation fields are needed (roof and floor).',
    'Поле номера скважины (для подписи)': 'Borehole number field (for the label)',
    'Поля отметок границ пластов (кровли и подошвы)': 'Bed-boundary elevation fields (roofs and floors)',
    'Проецирует скважины на линию разреза и показывает их колонками интервалов пластов в осях расстояние-высота, поверх чертежа из инструмента «Разрез по линии».\n\nГраницы пластов берутся из выбранных полей-отметок (кровли и подошвы). На каждой скважине их значения сортируются по убыванию, соседние пары дают интервалы пластов, поэтому порядок выбора полей и пропуски не важны. Каждый интервал получает номер пласта, а колонка - номер скважины.\n\nСкважина ставится на том расстоянии вдоль линии, куда падает её проекция. Дальние скважины отсекаются коридором (буфером вокруг линии). Вертикальное преувеличение задавайте таким же, как в «Разрез по линии», иначе колонки не лягут на пласты по высоте.': 'Projects boreholes onto the section line and shows them as columns of bed intervals in axes of distance and elevation, on top of the drawing from the Cross-section along a line tool.\n\nThe bed boundaries are taken from the chosen elevation fields (roofs and floors). On each borehole their values are sorted in descending order, adjacent pairs give the bed intervals, so the order of field selection and gaps do not matter. Each interval gets a bed number, and the column gets the borehole number.\n\nThe borehole is placed at the distance along the line where its projection falls. Distant boreholes are cut off by a corridor (a buffer around the line). Set the vertical exaggeration the same as in Cross-section along a line, otherwise the columns will not match the beds in height.',
    'Скважины': 'Boreholes',
    'Скважины вдоль линии (с отметками поверхностей)': 'Boreholes along the line (with surface elevations)',
    'Скважины на разрезе (интервалы)': 'Boreholes on the section (intervals)',
    'Спроецировано скважин: %d (интервалов %d), пропущено вне коридора %d.': 'Boreholes projected: %d (intervals %d), skipped outside the corridor %d.',
    'Устья скважин (подписи)': 'Borehole collars (labels)',
    'Поверхность 1 (кровля верхней вмещающей)': 'Surface 1 (roof of the upper host)',
    'Поверхность 2 (кровля 1-го промышленного)': 'Surface 2 (roof of the 1st industrial)',
    'Поверхность 3 (подошва 1-го промышленного)': 'Surface 3 (floor of the 1st industrial)',
    'Поверхность 4 (кровля 2-го промышленного)': 'Surface 4 (roof of the 2nd industrial)',
    'Поверхность 5 (подошва 2-го промышленного)': 'Surface 5 (floor of the 2nd industrial)',
    'Поверхность 6 (подошва нижней вмещающей)': 'Surface 6 (floor of the lower host)',
    'Поверхность 2 · кровля 1-го пром. (демо)': 'Surface 2 · roof of 1st industrial (demo)',
    'Поверхность 3 · подошва 1-го пром. (демо)': 'Surface 3 · floor of 1st industrial (demo)',
    'Поверхность 4 · кровля 2-го пром. (демо)': 'Surface 4 · roof of 2nd industrial (demo)',
    'Поверхность 5 · подошва 2-го пром. (демо)': 'Surface 5 · floor of 2nd industrial (demo)',
    'Поверхность 6 · подошва (демо)': 'Surface 6 · floor (demo)',
    "Готовый пример для инструментов разреза. Строит шесть гладких поверхностей, лежащих стопкой, с региональным падением и волнистой переменной мощностью. Между ними пять пластов в переслаивании: три вмещающих и два промышленных (2-й и 4-й, тонкие).\n\nПодайте шесть поверхностей сверху вниз (1...6) и линию в «Разрез по линии». Получите пять пластов на чертеже и 3D-забор. Кригинг для демо не нужен, поверхности уже растровые.\n\n**Структурные элементы с элементами залегания.** Три линии пересекают прямой Разрез 2 в разных местах при одном и том же истинном угле падения 25 градусов и разном азимуте падения. Видимый угол выйдет разным - 25, 18.25 и ноль, - и это лучший способ увидеть, что на чертёж выходит не истинный угол.\n\nЛинии нарочно поставлены поперёк разреза, а азимут падения задан полем. Он с направлением самой линии не связан. Первая версия демо располагала линию «по простиранию» параллельно разрезу, и она его попросту не пересекала - проверять нулевой случай было нечем.\n\nЭлементы поставлены на **Разрезе 2**, который прямой. На ломаном разрезе азимут звена меняется по ходу, и у излома эталон с инструментом брали его в разных звеньях. Третий элемент давал видимый угол 1.33 вместо нуля. Расчёт был верен в обоих случаях, но эталон обязан быть однозначным.\n\nОжидаемое значение считается по азимуту звена в точке пересечения, как это делает и сам инструмент, и записывается в поле **app_exp**. Поэтому сверка точная. Подайте слой в 4.05, укажите поля dip и dip_az, и app_dip обязан совпасть с app_exp до третьего знака.\n\n**Следы выхода для 4.12.** Три трёхмерные линии, лежащие на плоскостях с известным залеганием: пологая (20 градусов на юго-восток), крутая (72 на северо-запад) и намеренно прямая в плане. Первые две изогнуты, и 4.12 обязан вернуть по ним ровно те числа, что записаны в поля dip_true и az_true. Третья проверяет отказ. Через прямую в пространстве проходит бесконечно много плоскостей, и залегание по ней не определено - инструмент обязан отказать с причиной, а не выдать похожее на правду число. Крутая линия проверяет второе. Подгонка вида z = a*x + b*y + c на ней поплыла бы, а метод через собственные векторы считает её наравне с пологой.\n\n**Скважины с интервалами опробования.** Выдаётся готовая пара слоёв модели бурения: **устья collar** (точки с отметкой и глубиной забоя) и **интервалы interval** (таблица hole_id, from, to, code, глубины по стволу от устья). Требования те же, по которым выгружает Геоконструктор, поэтому инструмент **4.02 Скважины на разрезе** пробуется без своих данных: 4.10, потом 4.01 по любой линии, потом 4.02 с этой парой. Скважины стоят вдоль всех трёх линий и годятся также для 3D.\n\nВместе с ними выдаётся **справочник пластов демо**: те же коды, что стоят в интервалах, с порядком залегания, телом и цветом. Подайте его в **4.02**, и колонки скважин получат цвет и порядок в легенде. Поставляемый справочник из 4.11 кодов демо не знает, он собран по Верхнекамскому месторождению.\n\nПолосы пластов в 4.01 демо-справочник не красит, и это не недоделка, а устройство поиска. Пласт там ищется по именам слоёв кровли и подошвы, а поверхности демо названы просто номерами. На своих данных, где слои названы кодами пластов, тот же справочник красит и полосы, и колонки.\n\nЕщё выдаётся по многоканальному гриду на каждый промышленный пласт. Конвенция каналов: 1 кровля, 2 подошва, 3+ параметры (здесь содержание и минтип, независимые стохастические поля). Пласт как блочная модель: один файл кормит «Состав пласта на разрез» (каналы 1/2/3) и 3D-просмотр.": "A ready example for the section tools. It builds six smooth stacked surfaces with a regional dip and wavy variable thickness. Between them are five interbedded beds: three host beds and two industrial beds (the 2nd and 4th, thin).\n\nFeed the six surfaces top to bottom (1...6) and the line into Cross-section along a line. You get five beds on the drawing and a 3D fence. No kriging is needed for the demo, the surfaces are already rasters.\n\n**Structural elements with bedding attitudes.** Three lines cross the straight Section 2 at different places, sharing one and the same true dip of 25 degrees and differing in the dip direction. The apparent angle comes out different - 25, 18.25 and zero - and that is the best way to see that it is not the true angle that reaches the drawing.\n\nThe lines are deliberately set across the section while the dip direction is given by a field: it is not tied to the direction of the line itself. The first version of the demo placed the along-the-strike line parallel to the section, and it simply never crossed it - there was nothing to check the zero case with.\n\nThe elements are placed on **Section 2**, which is straight. On a bent section the azimuth of the segment changes along the way, and at a bend the reference and the tool took it from different segments: the third element gave an apparent angle of 1.33 instead of zero. Both computations were right, but a reference has to be unambiguous.\n\nThe expected value is computed from the azimuth of the segment at the point of intersection, exactly as the tool does, and written into the **app_exp** field. The check is therefore exact: feed the layer to 4.05, name the dip and dip_az fields, and app_dip must match app_exp to three decimals.\n\n**Outcrop traces for 4.12.** Three three-dimensional lines lying on planes of a known attitude: gentle (20 degrees to the south-east), steep (72 to the north-west) and deliberately straight in plan. The first two are curved, and 4.12 must return exactly the numbers written into the dip_true and az_true fields. The third checks the refusal: infinitely many planes pass through one straight line in space, the attitude is undefined and the tool must refuse with a reason rather than produce a plausible-looking number. The steep line checks the other thing: a fit of the form z = a*x + b*y + c would drift on it, while the method through eigenvectors handles it on a par with the gentle one.\n\n**Boreholes with sampling intervals.** A ready pair of drilling-model layers is produced: **collars** (points with an elevation and the end of hole) and **intervals** (a table of hole_id, from, to, code, depths along the hole from the collar). The contract is the same one Geoconstructor exports by, so tool **4.02 Boreholes on the section** can be tried without your own data: 4.10, then 4.01 along any line, then 4.02 with that pair. The boreholes stand along all three lines and suit 3D as well.\n\nAlong with them a **demo bed reference** is produced: the very codes that stand in the intervals, with the bedding order, the body kind and the colour. Feed it into **4.02** and the borehole columns get their colour and legend order. The bundled reference from 4.11 does not know the demo codes, it is built for the Verkhnekamskoye deposit.\n\nThe demo reference does not colour the bed bands in 4.01, and that is how the lookup works rather than an omission: there a bed is found by the names of the roof and floor layers, while the demo surfaces are named by plain numbers. On your own data, where the layers are named by bed codes, the same reference colours both the bands and the columns.\n\nA multiband grid per industrial bed is also produced. The band convention: 1 roof, 2 bottom, 3+ parameters (here content and mineral type, independent stochastic fields). A bed as a block model: one file feeds Bed composition on a section (bands 1/2/3) and the 3D viewer.",
    'Грид состава (содержание или класс)': 'Composition grid (content or class)',
    'Красит полосу одного пласта на разрезе по гриду состава вдоль линии. Берёт кровлю, подошву и грид состава, свой кригинг не делает.\n\nРежим «непрерывное» (содержание KCl, нерастворимый остаток): полоса режется на тонкие вертикальные срезы, каждый со средним значением, под градиентную заливку.\n\nРежим «категориальное» (минеральный тип, фации - сильвинит, замещение, галит): смежные срезы одного класса сливаются в фациальные зоны, под заливку по категориям. Зоны замещения видны как смена цвета вдоль линии.\n\nЗапускайте по каждому промышленному пласту отдельно. Вертикальное преувеличение задавайте таким же, как в «Разрез по линии».': 'Colours the band of one bed on the section by a composition grid along the line. It takes a roof, a floor and a composition grid, and runs no kriging of its own.\n\nThe \'continuous\' mode (KCl content, insoluble residue): the band is cut into thin vertical slices, each with a mean value, for a graduated fill.\n\nThe \'categorical\' mode (mineral type, facies - sylvinite, replacement, halite): adjacent slices of the same class merge into facies zones, for a categorized fill. Replacement zones show as a colour change along the line.\n\nRun it for each industrial bed separately. Set the vertical exaggeration the same as in Cross-section along a line.',
    'Кровля пласта (растр)': 'Bed roof (raster)',
    'Нужны линия, кровля, подошва и грид состава.': 'A line, roof, floor and composition grid are needed.',
    "Пласт и состав не пересекают линию, результат пуст.": 'The bed and composition do not cross the line: the result is empty.',
    'Подошва пласта (растр)': 'Bed floor (raster)',
    'Состав': 'Composition',
    'Состав пласта (3D)': 'Bed composition (3D)',
    'Состав пласта (чертёж)': 'Bed composition (drawing)',
    'Состав пласта: построено полигонов %d (%s).': 'Bed composition: %d polygons built (%s).',
    'зоны': 'zones',
    'категориальное (минтип, фации)': 'categorical (mineral type, facies)',
    'непрерывное (содержание)': 'continuous (content)',
    'срезы': 'slices',
    'Вертикальный масштаб': 'Vertical scale',
    'Вертикальный масштаб: множитель vex = %.4g.': 'Vertical scale: exaggeration vex = %.4g.',
    'Вертикальный масштаб: отношение Г:В ~ %.4g:1, множитель vex ~ %.4g.': 'Vertical scale: H:V ratio ~ %.4g:1, exaggeration vex ~ %.4g.',
    'Значение масштаба (отношение Г:В или множитель)': 'Scale value (H:V ratio or exaggeration)',
    'множитель': 'exaggeration factor',
    'отношение Г:В (ширина:высота)': 'H:V ratio (width:height)',
    '03. Дополнительные инструменты анализа': '03. Additional analysis tools',
    '4.04 Пересечение поверхностей с разрезом': '4.04 Intersect surfaces with the section',
    'В определении нет линии.': 'The definition has no line.',
    'В слое оси нет точки.': 'The axis layer has no point.',
    'Возвращает объекты, нарисованные на чертеже разреза, в реальные координаты. Горизонтальная координата вершины читается как расстояние вдоль линии (даёт план X, Y), высота - как отметка Z = высота / vex.\n\nЛиния и vex берутся из определения разреза - того же, по которому строился чертёж. Геометрия выходит с отметкой Z в реальной системе координат.\n\nТак нарисованный на разрезе объект (контур залежи, нарушение, граница) попадает обратно в план и в 3D.': 'Returns objects drawn on the section drawing to real coordinates. The horizontal coordinate of a vertex is read as the distance along the line (giving the plan X, Y), the height as the elevation Z = height / vex.\n\nThe line and vex come from the section definition - the same one the drawing was built with. The geometry comes out with a Z elevation in the real coordinate system.\n\nThis is how an object drawn on the section (an ore outline, a fault, a boundary) gets back into the plan and into 3D.',
    'Возвращено в план объектов: %d.': 'Objects returned to plan: %d.',
    'Гриды не открылись.': 'The grids could not be opened.',
    'Коридор от линии (0 = все объекты)': 'Corridor from the line (0 = all objects)',
    'Линии поверхностей (3D)': 'Surface lines (3D)',
    'Линии поверхностей на разрезе (чертёж)': 'Surface lines on the section (drawing)',
    'Множитель vex из определения: %.4g.': 'Exaggeration vex from the definition: %.4g.',
    'Нанесено поверхностей: %d.': 'Surfaces placed: %d.',
    'Наносит поверхности-гриды на разрез линиями в осях расстояние-высота. Каждый грид выбирается вдоль линии разреза, и его сечение ложится на чертёж рядом с пластами.\n\nЛиния и вертикальный масштаб берутся из определения разреза (линейный слой с полем vex - его выдаёт «Разрез по линии»). Поэтому линии гридов совпадают с разрезом без ручной подгонки.\n\nГодится для водоносных горизонтов, маркирующих поверхностей, кровли соли, поверхностей аномалий.': 'Places surface grids onto the section as lines in distance-elevation axes. Each grid is sampled along the section line, and its trace lies on the drawing next to the beds.\n\nThe line and the vertical scale come from the section definition (a line layer with a vex field produced by Cross-section along a line). So the grid lines match the section without manual fitting.\n\nGood for water tables, marker surfaces, the salt roof, anomaly surfaces.',
    'Нет объектов для проекции.': 'No objects to project.',
    'Ни один объект не спроецирован (коридор или геометрия).': 'No object was projected (corridor or geometry).',
    'Нужны определение и объекты.': 'A definition and objects are needed.',
    'Нужны определение разреза и хотя бы один грид.': 'A section definition and at least one grid are needed.',
    'Нужны ось и поверхности.': 'An axis and surfaces are needed.',
    'Объекты в плане (с отметкой Z)': 'Objects in plan (with Z elevation)',
    'Объекты для проекции': 'Objects to project',
    'Объекты на разрезе': 'Objects on the section',
    'Объекты на разрезе (чертёж)': 'Objects on the section (drawing)',
    'Объекты с разреза в плане': 'Section objects in plan',
    'Объекты с чертежа разреза': 'Objects from the section drawing',
    'Определение разреза': 'Section definition',
    "Определение разреза (линия с полем vex для других инструментов)": 'Section definition (a line with a vex field for other tools)',
    'Определение разреза (линия с полем vex)': 'Section definition (a line with a vex field)',
    'Ось ствола (точка устья)': 'Shaft axis (collar point)',
    'Поверхности на разрезе': 'Surfaces on the section',
    'Поверхности-гриды': 'Surface grids',
    'Поверхности-гриды (маркирующие)': 'Surface grids (markers)',
    'Поле отметки (если геометрия без Z)': 'Elevation field (if the geometry has no Z)',
    'Проецирует объекты (точки, линии, полигоны) на разрез. Для каждой вершины горизонталь - расстояние вдоль линии до её проекции, высота - отметка из 3D-геометрии или из выбранного поля.\n\nЛиния и вертикальный масштаб берутся из определения разреза. Дальние объекты отсекаются коридором. Результат в тех же осях, что и чертёж разреза, кладётся поверх него.\n\nТак на разрез наносят аномалии, точки опробования, трассы, контуры - всё, что нужно увидеть в плоскости разреза.': 'Projects objects (points, lines, polygons) onto the section. For each vertex the horizontal coordinate is the distance along the line to its projection, the height is the elevation from the 3D geometry or from a chosen field.\n\nThe line and the vertical scale come from the section definition. Distant objects are cut off by a corridor. The result is in the same axes as the section drawing and is placed on top of it.\n\nThis is how anomalies, sampling points, traces and outlines are placed on the section - anything to be seen in the section plane.',
    'Радиус ствола, ед. карты': 'Shaft radius, map units',
    'Развёртка стенки (дуга × высота)': 'Wall unwrap (arc × elevation)',
    'Развёртка стенки ствола': 'Shaft wall unwrap',
    'Развёртка: поверхностей %d, окружность %.4g ед, шаг %.4g градусов.': 'Unwrap: %d surfaces, circle %.4g units, step %.4g degrees.',
    'Спроецировано объектов: %d, пропущено вне коридора %d.': 'Objects projected: %d, skipped outside the corridor %d.',
    'Угловой шаг, градусы': 'Angular step, degrees',
    "Цилиндрический разрез - развёртка стенки шахтного ствола. Вокруг оси ствола на заданном радиусе берётся окружность с угловым шагом (по умолчанию 1 градус), и поверхности-гриды выбираются вдоль неё.\n\nРазвёртка ложится в оси длина дуги по окружности - высота. Каждая маркирующая поверхность даёт линию своего пересечения со стенкой ствола. При падении пластов линии наклонены и волнисты.\n\nОсь задаётся точечным слоем (устье), радиус - в единицах карты. Вертикальный масштаб как у разреза.": 'A cylindrical section - the unwrapped wall of a mine shaft. Around the shaft axis at a given radius a circle is taken with an angular step (1 degree by default), and the surface grids are sampled along it.\n\nThe unwrap lies in axes of arc length along the circle and elevation. Each marker surface gives the line of its intersection with the shaft wall: where the beds dip the lines are tilted and wavy.\n\nThe axis is set by a point layer (the collar), the radius is in map units. The vertical scale is as in the section.',
    'Шаг выборки вдоль линии (0 = по ячейке)': 'Sampling step along the line (0 = by cell)',
    'Гидравлический градиент': 'Hydraulic gradient',
    'Изолинии': 'Isolines',
    'Индикаторный кригинг': 'Indicator kriging',
    'Кригинг': 'Kriging',
    'Кригинг с внешним дрейфом': 'External drift kriging',
    'Пример разреза': 'Section example',
    'Пример скважин': 'Example boreholes',
    'Разрез': 'Section',
    'Удельный расход': 'Specific discharge',
    'Инструмент: %s': 'Tool: %s',
    'Создано: %s': 'Created: %s',
    'Угловые вертикали разреза': 'Section corner verticals',
    'Угловые вертикали разреза (чертёж)': 'Section corner verticals (drawing)',
    'Угловые точки разреза': 'Section corner points',
    'Угловые точки разреза (чертёж)': 'Section corner points (drawing)',
    'Горизонтальные оси разреза': 'Section horizontal axes',
    'Горизонтальные оси с отметками (чертёж)': 'Horizontal axes with elevation ticks (drawing)',
    'Количество отметок высоты на осях': 'Number of elevation ticks on the axes',
    'Таблица углов разреза': 'Section corner table',
    'Таблица углов: азимут и расстояние (чертёж)': 'Corner table: azimuth and distance (drawing)',
    '4.02 Скважины на разрезе': '4.02 Boreholes on the section',
    '4.03 Состав пласта на разрезе': '4.03 Bed composition on the section',
    'Масштаб взят из определения разреза: vex = %.4g.': 'Scale taken from the section definition: vex = %.4g.',
    'Определение разреза (для общего масштаба)': 'Section definition (for a shared scale)',
    '3.06 Гауссова симуляция (SGS)': '3.06 Gaussian simulation (SGS)',
    'SGS P10': 'SGS P10',
    'SGS P90': 'SGS P90',
    'SGS вероятность превышения': 'SGS exceedance probability',
    'SGS медиана P50': 'SGS median P50',
    'SGS среднее (E-type)': 'SGS mean (E-type)',
    'SGS стандартное отклонение': 'SGS standard deviation',
    'Ансамбль крупный (>400 МБ в памяти). Уменьшите количество реализаций или огрубите ячейку, если не хватит памяти.': 'The ensemble is large (>400 MB in memory). Reduce the number of realizations or coarsen the cell if you run out of memory.',
    'Вариограмма баллов: %s, наггет %.3f, порог %.3f, радиус %.4g (R2=%.2f).': 'Score variogram: %s, nugget %.3f, sill %.3f, range %.4g (R2=%.2f).',
    'Вероятность ВЫШЕ порога (иначе ниже)': 'Probability ABOVE the threshold (otherwise below)',
    'Вероятность превышения порога': 'Exceedance probability',
    'Гауссова симуляция': 'Gaussian simulation',
    'Квантиль P10': 'P10 quantile',
    'Квантиль P90': 'P90 quantile',
    'Макс. количество соседей на узел': 'Max neighbours per node',
    'Медиана P50': 'Median P50',
    'Модель вариограммы баллов': 'Score variogram model',
    'Не удалось подобрать вариограмму нормальных баллов (мало точек или нет структуры).': 'Could not fit a normal-score variogram (too few points or no structure).',
    'Поле значения': 'Value field',
    'Порог отсечки для вероятности': 'Cut-off threshold for probability',
    'Последовательная гауссова симуляция: ансамбль равновероятных реализаций вместо одной сглаженной оценки кригинга. Каждая реализация воспроизводит гистограмму и вариограмму данных и проходит через скважины, поэтому по набору реализаций видна НЕОПРЕДЕЛЁННОСТЬ - разброс, квантили P10/P50/P90, вероятность превышения отсечки. Там, где реализации расходятся, оценка слабая.\n\nВариограмма нормальных баллов подбирается автоматически. Выходы - растры: среднее по ансамблю (E-type), стандартное отклонение (неопределённость), квантили P10/P50/P90 и при заданном пороге карта вероятности превышения. Время растёт с размером грида и количеством реализаций - начинайте с грубой ячейки и 50-100 реализаций.': 'Sequential Gaussian simulation: an ensemble of equally probable realizations instead of a single smoothed kriging estimate. Each realization reproduces the data histogram and variogram and passes through the boreholes, so the set of realizations shows the UNCERTAINTY - spread, P10/P50/P90 quantiles, exceedance probability. Where the realizations diverge, the estimate is weak.\n\nThe normal-score variogram is fitted automatically. Outputs are rasters: the ensemble mean (E-type), the standard deviation (uncertainty), the P10/P50/P90 quantiles and, when a threshold is set, an exceedance-probability map. Runtime grows with grid size and the number of realizations - start with a coarse cell and 50-100 realizations.',
    'Радиус поиска (0 = авто, 3 радиуса вариограммы)': 'Search radius (0 = auto, 3 variogram ranges)',
    'Сетка %d x %d, ячейка %.4g, реализаций %d.': 'Grid %d x %d, cell %.4g, realizations %d.',
    'Слишком мало точек для симуляции (нужно хотя бы 8).': 'Too few points for simulation (at least 8 needed).',
    'Среднее по ансамблю (E-type)': 'Ensemble mean (E-type)',
    'Стандартное отклонение (неопределённость)': 'Standard deviation (uncertainty)',
    'Точки (скважины)': 'Points (boreholes)',
    'Количество реализаций': 'Number of realizations',
    'авто': 'auto',
    'гауссова': 'gaussian',
    'сферическая': 'spherical',
    'экспоненциальная': 'exponential',
    '4.05 Пересечение векторов с разрезом': '4.05 Vector intersection with the section',
    '4.07 Проекция объектов на разрез': '4.07 Project objects onto the section',
    '4.08 Спроецировать с разреза': '4.08 Unproject from the section',
    '4.09 Развёртка стенки ствола (бета)': '4.09 Shaft wall unwrap (beta)',
    '4.10 Пример для разреза (демо)': "4.10 Example for a section (demo)",
    'Масштаб Z (вертикальное преувеличение)': 'Z scale (vertical exaggeration)',
    'Смещение Z': 'Z offset',
    'Разнос по Z (шаг на каждый следующий грид)': 'Z spacing (step per next grid)',
    'Прореживание узлов (каждый N-й)': 'Node thinning (every Nth)',
    'Нужен хотя бы один грид.': 'At least one grid is required.',
    'Грид не открылся: %s': 'Grid could not be opened: %s',
    'Грид пропущен (мал или пуст): %s': 'Grid skipped (too small or empty): %s',
    'Меш записан: %s (узлов %d, треугольников %d).':
        'Mesh written: %s (%d nodes, %d triangles).',
    'Слой меша не загрузился: %s': 'Mesh layer failed to load: %s',
    'Вертикальное преувеличение': 'Vertical exaggeration',
    'Разнос по Z (шаг вниз)': 'Z spacing (step down)',
    'Поверхности (растры проекта):': 'Surfaces (project rasters):',
    'Отметьте хотя бы один растр.': 'Check at least one raster.',
    'Показано поверхностей: %d.': 'Surfaces shown: %d.',
    'Пропущено: %s': 'Skipped: %s',
    'Скважины (точки)': 'Boreholes (points)',
    'Поля отметок': 'Elevation fields',
    '(нет)': '(none)',
    'Скважин: %d.': 'Boreholes: %d.',
    'Прозрачность поверхностей (процентов)': 'Surface transparency (percent)',
    'Сверху': 'Top view',
    'Сбоку': 'Side view',
    'Снимок PNG…': 'PNG snapshot…',
    'Сохранить снимок': 'Save the snapshot',
    'Снимок сохранён: %s': 'Snapshot saved: %s',
    'кровля': 'roof',
    'подошва': 'bottom',
    'Пласт 1-й пром. (каналы: кровля, подошва, содержание, минтип)': '1st industrial bed (bands: roof, bottom, content, mineral type)',
    'Пласт 2-й пром. (каналы: кровля, подошва, содержание, минтип)': '2nd industrial bed (bands: roof, bottom, content, mineral type)',
    'Пласт 1-й пром. (демо)': '1st industrial bed (demo)',
    'Пласт 2-й пром. (демо)': '2nd industrial bed (demo)',

    'содержание': 'content',
    'минтип': 'mineral type',
    'Канал кровли': 'Roof band',
    'Канал подошвы': 'Bottom band',
    'Канал состава': 'Composition band',
    'Канал высот (Z)': 'Elevation band (Z)',
    'Канал атрибута': 'Attribute band',
    'Окраска поверхностей атрибутом (растр)': 'Colour surfaces by attribute (raster)',
    'Кровля (растр)': 'Roof (raster)',
    'Подошва (растр)': 'Bottom (raster)',
    'Параметры (растры, берётся канал 1)': 'Parameters (rasters, band 1 is taken)',
    'Канал содержания (пусто - без содержания)': 'Content band (empty = no content)',
    'Плотность руды, т/м³': 'Ore density, t/m³',
    'Контур подсчёта (полигоны, необязательно)': 'Reserve contour (polygons, optional)',
    'HTML-файлы (*.html)': 'HTML files (*.html)',
    'Канал содержания вне грида.': 'The content band is outside the grid.',
    'мощность': 'thickness',
    'Площадь подсчёта': 'Computed area',
    'Мощность средняя / мин / макс': 'Thickness mean / min / max',
    'Объём': 'Volume',
    'Плотность': 'Density',
    'Запасы руды': 'Ore reserves',
    'Содержание (взвешенное по мощности)': 'Content (thickness-weighted)',
    'Запасы металла': 'Metal reserves',
    'Ячеек с отрицательной мощностью': 'Cells with a negative thickness',
    'Блоков выгружено: %d.': 'Blocks exported: %d.',
    'Полигоны доменов': 'Domain polygons',
    'Поле кода домена (число, необязательно)': 'Domain code field (numeric, optional)',
    'Грид не открылся.': 'The grid did not open.',
    'Домены записаны в канал %d. Ячеек в доменах: %d.': 'Domains written to band %d. Cells in domains: %d.',
    'Модель «было» (центроиды)': 'The "before" model (centroids)',
    'Модель «стало» (центроиды)': 'The "after" model (centroids)',
    'Разность (центроиды)': 'Difference (centroids)',

    'Слоёв по вертикали (деление колонки)': 'Vertical layers (column split)',
    'Канал плотности (пусто - брать значение выше)': 'Density band (empty = use the value above)',

    '3.07 Фрактальная размерность': '3.07 Fractal dimension',
    'Поверхность (растр)': 'Surface (raster)',
    'Канал высот': 'Elevation band',
    'Полурадиус окна, ячеек': 'Window half-radius, cells',
    'Количество шагов вариограммы': 'Number of variogram lags',
    'Фрактальная размерность (D)': 'Fractal dimension (D)',
    'Записать H вторым каналом': 'Write H as band 2',
    'Изолинии по карте D: «1.2 Изолинии из растра», канал 1.': 'Isolines over the D map: "1.2 Isolines from a raster", band 1.',
    'Окно или шаги велики для этого грида.': 'The window or the lags are too large for this grid.',
    'Глобально: D = %.3f, H = %.3f.': 'Globally: D = %.3f, H = %.3f.',
    '3.08 Box-counting маски': '3.08 Mask box-counting',
    "Классический box-counting: растр бинаризуется порогом (объект - значения "
    "больше порога), маска покрывается ячейками убывающего размера, а наклон "
    "log N от log(1/размер) даёт одну размерность D на всю маску.\n\nЛинейный "
    "объект даёт D около единицы, сплошное пятно около двойки. Изрезанные "
    "контуры замещения или выработок ложатся между ними, и именно эта середина "
    "интересна. Точность на конечных масках порядка ±0.1. Поэтому число "
    "годится для сравнения масок между собой, а не как абсолютная "
    "мера.\n\nРезультат печатается в журнал вместе с таблицей размеров и счётов "
    "и возвращается числом D.":
        'Classic box-counting: the raster is binarised by a threshold '
        '(the object - values above it), the mask is covered by cells of '
        'a decreasing size, the slope of log N versus log(1/size) gives '
        'one dimension D for the whole mask. A linear object gives D near '
        '1, a blob - near 2, rugged replacement or workings outlines - in '
        'between. The accuracy on finite masks is about ±0.1 - use it to '
        'compare masks with each other rather than as an absolute '
        'measure.\n\nThe result is printed to the log with a table of '
        'sizes and counts and returned as the number D.',
    'Растр маски': 'Mask raster',
    'Порог (объект: значение > порога)': 'Threshold (object: value > threshold)',
    'Размерность D': 'Dimension D',
    'Маска пуста: нет значений выше порога.': 'The mask is empty: no values above the threshold.',
    'Пикселей в маске: %d.': 'Pixels in the mask: %d.',
    'Box-counting: D = %.3f.': 'Box-counting: D = %.3f.',
    '2.06 Размерность линий и границ': '2.06 Line and boundary dimension',
    "Считает размерность каждой линии методом циркуля (Ричардсона): линия проходится хордами убывающего раствора, наклон log N от log r даёт D. Прямая даёт 1, изрезанная линия - больше. для изолиний это диагностика сглаживания. Пересглаженные изолинии теряют изрезанность, и D падает к единице, а сравнение D до и после сглаживания показывает, сколько геометрии утрачено.\n\nВыход - те же линии с полями D и steps (количество шагов минимального циркуля), среднее D печатается в журнал. Полигоны принимаются тоже, меряется внешнее кольцо границы. Короткие линии (меньше 30 вершин или очень малой длины) получают пустое D.":
        'Computes the dimension of every line by the divider (Richardson) '
        'method: the line is walked with chords of a decreasing span, the '
        'slope of log N versus log r gives D. A straight line gives 1, a '
        'rugged one - more; for isolines this is a smoothing diagnostic: '
        'oversmoothed isolines lose their ruggedness and D drops towards '
        'one, and comparing D before and after smoothing shows how much '
        'geometry was eaten.\n\nPolygons are accepted too: the exterior '
        'ring of the boundary is measured. The output is the same lines '
        'with the D and steps fields (the step count of the smallest '
        'divider); the mean D is printed to the log. Short lines (fewer '
        'than 30 vertices or of a very small length) get an empty D.',
    'Линии': 'Lines',
    'Линии или полигоны': 'Lines or polygons',
    'Объекты с размерностью': 'Features with the dimension',
    'Линии с размерностью': 'Lines with the dimension',
    'Среднее D по %d линиям: %.3f.': 'Mean D over %d lines: %.3f.',
    '2.07 Размерность Минковского (векторы)': '2.07 Minkowski dimension (vectors)',
    "Box-counting напрямую по векторам. Линии и границы полигонов покрываются сеткой убывающего размера, наклон log N от log(1/размер) даёт размерность Минковского. Прямая линия и гладкая граница дают D около 1, речная сеть - 1.1-1.5, сильно изрезанная береговая линия - до 1.3 и выше.\n\nКаждый объект получает поле D_mink. отдельно считается и печатается в журнал D всего слоя как единого множества - для речной сети это размерность сети целиком, она выше размерности отдельных рукавов. Метод дополняет циркуль из 2.9: циркуль меряет извилистость одной линии, Минковский - заполнение плоскости набором объектов.\n\nПараметры: K - количество ступеней размеров (8-12 обычно, слишком большое K уводит мелкие ячейки ниже масштаба детальности линии, и D занижается к 1). Сдвигов сетки - случайные смещения с минимальным покрытием, снимают привязку к сетке (3-5). Фактор уплотнения - шаг выборки вдоль сегментов в долях ячейки, 0 - только вершины. Каждый объект получает и D_r2 - качество лог-лог аппроксимации. Ниже 0.85 оценке доверять нельзя.":
        'Box-counting directly over vectors: lines and polygon boundaries '
        'are covered by a grid of a decreasing size, the slope of log N '
        'versus log(1/size) gives the Minkowski dimension. A straight line '
        'and a smooth boundary give D near 1, a river network - 1.1-1.5, a '
        'heavily rugged coastline - up to 1.3 and above.\n\nEvery feature '
        'gets a D_mink field; separately the D of the whole layer as one '
        'set is computed and printed to the log - for a river network that '
        'is the dimension of the network as a whole, higher than that of '
        'the individual branches. The method complements the divider of '
        '2.06: the divider measures the sinuosity of one line, Minkowski - '
        'the plane filling by a set of features.\n\nParameters: K - the '
        'size-ladder steps (8-12 typically; a too large K takes the small '
        'cells below the line detail scale and D drops towards 1); grid '
        'offsets - random shifts with the minimal cover, remove the grid '
        'alignment (3-5); the densify factor - the sampling step along '
        'the segments as a cell fraction, 0 - vertices only. Every feature '
        'also gets D_r2 - the log-log fit quality: below 0.85 the estimate '
        'cannot be trusted.',
    'Количество размеров сетки': 'Number of grid sizes',
    'Размерность слоя': 'Layer dimension',
    'Размерность Минковского слоя: D = %.3f.': 'Minkowski dimension of the layer: D = %.3f.',
    'Количество размеров сетки (K)': 'Number of grid sizes (K)',
    'Сдвигов сетки на размер': 'Grid offsets per size',
    "Фактор уплотнения выборки (0 = вершины)": 'Sampling densify factor (0 = vertices)',
    'R² аппроксимации слоя': 'Layer fit R²',
    'Размерность Минковского слоя: D = %.3f (R² = %.3f).': 'Minkowski dimension of the layer: D = %.3f (R² = %.3f).',
    'R² ниже 0.85: степенной закон не выдержан, оценке '
    'доверять нельзя (уменьшите K или проверьте данные).':
        'R² below 0.85: the power law does not hold, the estimate cannot '
        'be trusted (reduce K or check the data).',

    '2.08 Создать пример для фракталов (демо)': '2.08 Create a fractal example (demo)',
    'Генерирует учебные объекты для фрактальных инструментов: '
    'ветвящуюся речную сеть (поле order - порядок притока), полигон '
    'водосбора с изрезанной границей и отдельную береговую линию '
    '(срединные смещения). Реки подавайте в 2.07 - размерность '
    'сети, берег и границу водосбора - в 2.06 и 2.07; растеризуйте '
    'водосбор - и он же пример для 3.08.':
        'Generates study features for the fractal tools: a branching river '
        'network (the order field - the tributary order), a basin polygon '
        'with a rugged boundary and a separate coastline (midpoint '
        'displacements). Feed the rivers into 2.07 - the network '
        'dimension; the coast and the basin boundary - into 2.06 and 2.07; '
        'rasterise the basin - and it doubles as an example for 3.08.',
    'Охват': 'Extent',
    'Реки (демо)': 'Rivers (demo)',
    'Водосбор (демо)': 'Basin (demo)',
    'Берег (демо)': 'Coast (demo)',
    'Рек сгенерировано: %d.': 'Rivers generated: %d.',



    'Isoliner развивается на задачах реальных предприятий. '
    'Если вашему производству не хватает функции - напишите '
    'нам: https://www.informpp.ru/главная-страница/'
    'предприятиям':
        'Isoliner grows on the tasks of real mining operations. '
        'If your production is missing a feature - contact us: '
        'https://www.informpp.ru/%D0%B3%D0%BB%D0%B0%D0%B2%D0%BD%D0%B0%D1%8F-%D1%81%D1%82%D1%80%D0%B0%D0%BD%D0%B8%D1%86%D0%B0/%D0%BF%D1%80%D0%B5%D0%B4%D0%BF%D1%80%D0%B8%D1%8F%D1%82%D0%B8%D1%8F%D0%BC',



    'Фильтр слоёв…': 'Filter layers…',
    'Все': 'All',
    'Ничего': 'None',
    'Слои': 'Layers',
    'Векторы': 'Vectors',
    'Параметры слоя': 'Layer settings',
    'Режим': 'Mode',
    'Авто': 'Auto',
    'Поверхность': 'Surface',
    'Внешний атрибут (растр)': 'External attribute (raster)',
    'канал %d': 'band %d',
    'Окраска': 'Colouring',
    'Поле подписи скважин': 'Borehole label field',
    'Задать свой цвет': 'Set a custom colour',






    'Плоскость разреза (линия)': 'Section plane (line)',
    'Плоскостей разреза: %d.': 'Section planes: %d.',





    'Окраска: %s [%.4g … %.4g].': 'Colour: %s [%.4g … %.4g].',



    'Слой для пересечения (линии или полигоны)': 'Layer to intersect (lines or polygons)',
    'Поле подписи (необязательно)': 'Label field',
    'Чертёж разреза (для высоты рамки)': 'Section drawing (for frame height, optional)',
    'Низ диапазона Z (если нет чертежа)': 'Bottom of Z range (if no drawing)',
    'Верх диапазона Z (если нет чертежа)': 'Top of Z range (if no drawing)',
    'Вертикали на разрезе (линии без Z)': 'Verticals on the section (lines without Z)',
    'Точки пересечения (линии с Z)': 'Intersection points (lines with Z)',
    'Полосы зон на разрезе (полигоны)': 'Zone bands on the section (polygons)',
    'Вертикали на разрезе': 'Verticals on the section',
    'Точки на разрезе': 'Points on the section',
    'Полосы зон на разрезе': 'Zone bands on the section',
    'Нужны определение разреза и слой для пересечения.': 'A section definition and a layer to intersect are required.',
    'Пересечения: точек %d, вертикалей %d, полос %d.': 'Intersections: %d points, %d verticals, %d bands.',
    'Для объектов без отметки Z нужна высота рамки: подайте чертёж разреза или задайте диапазон Z. Такие объекты пропущены.': 'Objects without a Z elevation need a frame height: supply the section drawing or set a Z range. Such objects were skipped.',
    'Разлом для пересечения (2D-линия)': 'Fault for intersection (2D line)',
    'Маркер с отметкой Z (3D-линия)': 'Marker with Z elevation (3D line)',
    'Зона замещения для пересечения (полигон)': 'Replacement zone for intersection (polygon)',
    'Разлом (демо, 2D)': 'Fault (demo, 2D)',
    'Разлом A': 'Fault A',
    'Маркер с Z (демо, 3D)': 'Marker with Z (demo, 3D)',
    'Маркер K (с Z)': 'Marker K (with Z)',
    'Зона (демо, полигон)': 'Zone (demo, polygon)',
    'Зона замещения': 'Replacement zone',
    'Высота рамки из определения: %.4g..%.4g.': 'Frame height from the definition: %.4g..%.4g.',
    'Для объектов без отметки Z нужна высота рамки. Возьмите определение от «Разрез по линии» (в нём уже есть высота) либо подайте чертёж разреза или задайте диапазон Z. Такие объекты пропущены.': 'Objects without a Z elevation need a frame height. Use a definition from "Cross-section along a line" (it already carries the height), or supply the section drawing or set a Z range. Such objects were skipped.',
    "Наносит векторные объекты на разрез по точному пересечению с линией разреза, в осях расстояние-высота.\n\nПравило по типу объекта. Линия БЕЗ отметки высоты (плоская в плане - разлом, граница, контур) даёт вертикаль на всю высоту в станции пересечения. Известно где, неизвестно на какой глубине. Линия С отметкой (3D, координата Z - наклонный объект, контур поверхности) даёт точку на реальной высоте в месте пересечения. Полигон (зона в плане - замещение, шахтное поле, лицензия) даёт вертикальную полосу на интервале, где разрез идёт сквозь зону.\n\nЛиния и vex берутся из определения разреза. Высота рамки тоже берётся из определения (его пишет «Разрез по линии»), поэтому для объектов без Z подавать ничего не нужно. Если в определении высоты нет, она берётся из чертежа разреза или из диапазона Z в дополнительных параметрах.\n\n\n**Обрезка сверху по линии рельефа.** Подайте слой линий рельефа с чертежа, тот самый, что выдаёт «Разрез по линии». Верх зон и разломов ляжет по рельефу, а не по рамке, и кромка полосы повторит его переломы. Берётся именно линия с чертежа, а не растр ЦМР: разрез мог строиться по другой поверхности, и тогда растр с чертежом разойдутся, а обрезать надо по тому, что человек видит. Разрезы сопоставляются по полю sec_id.\n\n**Сохранять имя и стиль исходного слоя** - две галочки для случая, когда подан один слой. Выход тогда называется по нему («Геология на разрезе» вместо «Полосы зон на разрезе»), а оформление берётся у самого слоя, а не из штатного стиля модуля. Раскраска по полю переносится вместе с атрибутами, поэтому категорийный стиль геологии ложится на разрез как есть, без ручного повторения палитры. Слоёв подано несколько - обе галочки молчат и в журнал уходит строка почему. Линия с отметкой Z даёт точку, и линейный стиль на неё не встанет, там тоже остаётся штатный.\n\n**Обрезка снизу по линии низа** устроена так же и работает по той же линии с чертежа. Подайте слой подошвы, почвы пласта или любой нижней поверхности, и низ зон и разломов ляжет по ней. Когда линии нет, низ остаётся по рамке. Если в слое несколько поверхностей, обрезка идёт по огибающей: сверху по самой высокой, снизу по самой низкой. Нужна одна конкретная поверхность, подайте слой, отфильтрованный по полю name.\n\n**Угол и азимут падения.** Линия без отметки по умолчанию даёт вертикаль. Известно где, неизвестно под каким углом. Если заданы **угол падения** и **азимут падения** (полями по имени или постоянными на слой), вместо вертикали рисуется след падения от поверхности вниз.\n\nНа чертёж выходит не истинный угол, а **видимый**: tg(видимый) = tg(истинный) * cos(азимут падения - азимут разреза). Разрез вкрест простирания даёт истинный угол, разрез по простиранию - ноль, и объект ложится горизонтально. Азимут разреза берётся по звену, на котором лежит пересечение, поэтому на ломаном профиле наклон в разных местах разный.\n\n**Прореживание вершин полос.** Кромка ставит узел в каждой станции выборки, и на длинном разрезе их выходят сотни. Чертёж тяжелеет, а лишних вершин не видно. Допуск задаётся в метрах высоты, ноль отключает. Узлы выбрасываются парами. Верх и низ обязаны стоять в одних станциях, иначе там, где кромки почти сходятся, полоса вывернулась бы бантиком.\n\nНаклон работает и для линий, и для полигонов. Линия даёт след падения от поверхности вниз, полоса зоны становится параллелограммом. Каждый узел низа съезжает по падению на величину своего перепада. Вертикальной полоса остаётся только тогда, когда углы не заданы или видимый угол вышел нулевым - при разрезе точно по простиранию.\n\nАзимут обязателен. Из геометрии он не выводится, один и тот же объект может падать в любую сторону. Без него объекты остаются вертикальными - молчаливое допущение «плоскость перпендикулярна разрезу» и есть частая ошибка построения. Сторону наклона задавать не надо, её решает знак косинуса.\n\n**Длина следа** задаётся по горизонтали в метрах, ноль означает до рамки. Короткий след-указатель обычно берут в полтора-два сантиметра на листе. При 1:2000 это 30-40 м.\n\nВ атрибуты пишутся три числа: **dip** (истинный), **dip_az** и **app_dip** (видимый). Мерить угол транспортиром по чертежу нельзя - вертикальный масштаб искажает нарисованный наклон, как искажает и всё остальное на разрезе.\n\n**Поле нижней отметки** задаёт низ полос и вертикалей поштучно, чтобы наносить зоны своей глубины, а не на всю рамку. По умолчанию значение читается как абсолютная отметка. Флажок в дополнительных параметрах переключает его на глубину от верха объекта. Низ ниже рамки не опускается.\n\n**Атрибуты объектов переносятся на разрез.** Флажок включён по умолчанию. Слоёв подаётся несколько, схемы у них разные, поэтому колонки сводятся в один общий набор. Поле, которого у слоя нет, остаётся пустым, а одинаковое имя в разных слоях считается одной колонкой. Имена, совпадающие со служебными (sec, src, label, d, z, d1, d2), переименовываются с суффиксом. Иначе атрибут объекта молча подменил бы координату разреза. Благодаря этому полосы и вертикали красятся по возрасту, индексу или любому своему полю без ручного связывания.\n\nВ отличие от «Проекции объектов на разрез» (приблизительной, по коридору) это точное пересечение.": 'Places vector objects on the section by exact intersection with the section line, in distance-elevation axes.\n\nRule by object type. A line WITHOUT an elevation (flat in plan - fault, boundary, contour) gives a full-height vertical at the crossing station: the where is known, the depth is not. A line WITH an elevation (3D, a Z coordinate - an inclined object, a surface contour) gives a point at the real elevation of the crossing. A polygon (a plan zone - replacement, mine field, licence) gives a vertical band over the interval where the section runs through the zone.\n\nThe line and vex are taken from the section definition. The frame height is taken from the definition too (written by "Cross-section along a line"), so nothing needs to be supplied for objects without Z. If the definition has no height, it is taken from the section drawing or from the Z range in the advanced parameters.\n\nUnlike "Project objects onto the section" (approximate, corridor-based) this is an exact intersection.\n\n**Clipping from above by the terrain line.** Supply the terrain line layer from the drawing, the one Cross-section along a line outputs. The top of zones and faults will follow the terrain rather than the frame, and the upper edge of a band will repeat its breaks. The line from the drawing is used rather than the DEM raster: the section may have been built over a different surface, and then the raster and the drawing would diverge, while clipping must follow what the person sees. Sections are matched by the sec_id field.\n\n**Keep the name and the style of the source layer** are two checkboxes for the case of a single supplied layer. The output is then named after it ("Geology on the section" instead of "Zone bands on the section"), and the appearance is taken from the layer itself rather than from the standard style of the module. A colouring by a field travels together with the attributes, so a categorised geology style lands on the section as it is, without repeating the palette by hand. If several layers are supplied both checkboxes stay silent and a line explaining why goes to the log. A line with a Z elevation gives a point, and a line style will not fit it, so the standard one stays there too.\n\n**Clipping from below by the bottom line** works the same way and uses the same line from the drawing: supply the layer of the sole, the floor of a seam or any lower surface, and the bottom of zones and faults will follow it. With no line supplied the bottom stays on the frame. If the layer holds several surfaces, clipping follows the envelope: the highest one above, the lowest one below. When one particular surface is needed, supply the layer filtered by the name field.\n\n**Dip and dip direction.** A line without an elevation gives a vertical by default: the position is known, the angle is not. When the **dip** and the **dip direction** are given (by field name or as constants for the layer), a dip trace is drawn from the surface downwards instead of the vertical.\n\nWhat reaches the drawing is not the true angle but the **apparent** one: tan(apparent) = tan(true) * cos(dip direction - section azimuth). A section across the strike gives the true angle, a section along the strike gives zero and the object honestly lies flat. The azimuth of the section is taken from the segment carrying the intersection, so on a bent profile the inclination differs from place to place.\n\n**Thinning the vertices of the bands.** An edge puts a node at every sampling station, and on a long section they run into hundreds: the drawing gets heavy while the extra vertices are invisible to the eye. The tolerance is given in metres of elevation, zero switches it off. Nodes are dropped in pairs: the top and the bottom must stand at the same stations, otherwise where the edges nearly converge the band would tie itself into a bow.\n\nThe inclination works both for lines and for polygons. A line gives a dip trace from the surface downwards, a zone band becomes a parallelogram: every node of the bottom slides down-dip by its own drop. A band stays vertical only when the angles are not given or the apparent angle came out zero - with a section exactly along the strike.\n\nThe dip direction is required: it does not follow from the geometry, one and the same object may dip either way. Without it the objects stay vertical - the silent assumption that the plane is perpendicular to the section is a common error of construction. The side of the inclination needs no parameter, the sign of the cosine decides it.\n\n**The trace length** is set horizontally in metres, zero means down to the frame. A short pointer trace is usually taken as one and a half to two centimetres on the sheet: at 1:2000 that is 30-40 m.\n\nThree numbers go into the attributes: **dip** (true), **dip_az** and **app_dip** (apparent). The angle must not be measured with a protractor on the drawing - the vertical exaggeration distorts the drawn inclination, as it distorts everything else on a section.\n\n**The bottom elevation field** sets the bottom of bands and verticals per feature, so zones of their own depth can be drawn instead of the full frame. By default the value is read as an absolute elevation. A checkbox in the advanced parameters switches it to a depth from the top of the feature. The bottom is never taken below the frame.\n\n**Feature attributes are carried onto the section.** The checkbox is on by default. Several layers are supplied and their schemas differ, so the columns are merged into one common set: a field a layer does not have stays empty, and the same name in different layers counts as one column. Names that clash with the service ones (sec, src, label, d, z, d1, d2) are renamed with a suffix, otherwise a feature attribute would silently replace a section coordinate. Thanks to this the bands and verticals can be coloured by age, index or any field of your own without manual joining.\n\n',
    'Слои для пересечения (линии и полигоны)': 'Layers to intersect (lines and polygons)',
    'Нужны определение разреза и хотя бы один слой для пересечения.': 'A section definition and at least one layer to intersect are required.',
    '4.06 Пересечение TIN с разрезом': '4.06 Intersect a TIN with the section',
    'Грани TIN (слои 3D-полигонов, PolygonZ)': 'TIN faces (layers of 3D polygons, PolygonZ)',
    'Меш-слой (2.5D, для общности)': 'Mesh layer (2.5D, for generality)',
    'Трасса TIN на разрезе (чертёж)': 'TIN trace on the section (drawing)',
    'Трасса TIN (3D)': 'TIN trace (3D)',
    'Трасса TIN на разрезе': 'TIN trace on the section',
    'Нужны определение разреза и хотя бы один слой граней или меш.': 'A section definition and at least one faces layer or a mesh are required.',
    'Граней обработано: %d, сегментов трассы: %d.': 'Faces processed: %d, trace segments: %d.',
    'Слой «%s» без 3D-полигонов (нет Z) - пропущен.': 'Layer "%s" has no 3D polygons (no Z) - skipped.',
    'Меш не прочитан: %s': 'Mesh not read: %s',
    'Трасса пуста: TIN не пересекает линию разреза или нет 3D-граней.': 'Empty trace: the TIN does not cross the section line or there are no 3D faces.',
    'Готово: шесть поверхностей (пять пластов: три вмещающих и два промышленных), линия и скважины. Поверхности и линию подайте в «Разрез по линии»; скважины с полями h1...h6 и линию - в «Скважины на разрез». Разлом, маркер с Z и зона - для «Пересечения векторов с разрезом», опрокинутая TIN - для «Пересечения TIN с разрезом».': 'Done: six surfaces (five beds: three host and two ore), a line and boreholes. Feed the surfaces and the line into "Cross-section along a line"; the boreholes with fields h1...h6 and the line into "Boreholes on the section". The fault, the Z marker and the zone are for "Vector intersection with the section", the overturned TIN for "Intersect a TIN with the section".',
    'Опрокинутая TIN (3D-грани для пересечения)': 'Overturned TIN (3D faces for intersection)',
    'Опрокинутая TIN (демо)': 'Overturned TIN (demo)',
    'Складка (опрокинутая)': 'Fold (overturned)',
    'О плагине…': 'About…',
    'О плагине': 'About',
    'Руководство (PDF)': 'Manual (PDF)',
    'История изменений': 'Changelog',
    'Версия %s': 'Version %s',
    'Исходный код': 'Source code',
    'Сообщить об ошибке': 'Report an issue',
    'Поддержать разработку': 'Support development',
    'Руководство не найдено.': 'Manual not found.',
    # 5.07 Создать пример полиэдра (демо)
    'Пример': 'Example',
    'Куб': 'Cube',
    'Тетраэдр': 'Tetrahedron',
    'Размер, ед. карты': 'Size, map units',
    'Выдать как TIN (триангулировать)': 'Output as TIN (triangulate)',
    'X начала': 'X of origin',
    'Y начала': 'Y of origin',
    'Не удалось собрать геометрию из WKT.':
        'Could not build geometry from WKT.',
    'Нативный тип {0} на этой сборке недоступен - вывод как MultiPolygon Z. '
    'Нативный PolyhedralSurface / TIN и QSFCGAL доступны с QGIS 3.40.':
        'The native {0} type is unavailable on this build, output as '
        'MultiPolygon Z. Native PolyhedralSurface / TIN and QSFCGAL are '
        'available from QGIS 3.40.',
    'Не удалось создать выходной слой типа %s.':
        'Could not create an output layer of type %s.',
    'Тип геометрии: %s Z.': 'Geometry type: %s Z.',
    'Граней: %d.': 'Patches: %d.',
    'Оболочка замкнута (водонепроницаема).':
        'Shell is closed (watertight).',
    'Оболочка НЕ замкнута: открытых рёбер %d.':
        'Shell is NOT closed: open edges %d.',
    'Охват (окно вида) - размещение и размер':
        'Extent (map view) - placement and size',
    'Мощность, ед. карты':
        'Thickness, map units',
    'Отметка залегания (подошва), ед. карты':
        'Base elevation (floor), map units',
    'Диапазон Z: %.3f .. %.3f (ед. карты).':
        'Z range: %.3f .. %.3f (map units).',
    'Тел: %d.':
        'Bodies: %d.',
    'Свита x%d (демо)': 'Suite x%d (demo)',
    'Куб (демо)': 'Cube (demo)',
    'Тетраэдр (демо)': 'Tetrahedron (demo)',
    'Объектов: %d, граней всего: %d.': 'Objects: %d, faces total: %d.',
    'Не удалось разнести свиту по слоям (%s) - вывод одним слоем.':
        'Could not split the suite into layers (%s) - output as one layer.',
    'Анизотропия (отношение осей Y/X)':
        'Anisotropy (Y/X axis ratio)',
    'Грид (минимальная кривизна)':
        'Grid (minimum curvature)',
    'Коэффициент релаксации (SOR)':
        'Relaxation factor (SOR)',
    'Максимум итераций':
        'Maximum iterations',
    "Натяжение (0 = мин. кривизна, 1 = мембрана)":
        'Tension (0 = minimum curvature, 1 = membrane)',
    'Натяжение на границе':
        'Boundary tension',
    'Охват (0 = по точкам)':
        'Extent (0 = from points)',
    'Порог невязки (0 = авто, 0.01% размаха)':
        'Residual threshold (0 = auto, 0.01% of the range)',
    'Сетка %d x %d, ячейка %.4g. Порог невязки %.4g.':
        'Grid %d x %d, cell %.4g. Residual threshold %.4g.',
    'Сошлось за %d итераций (невязка %.4g).':
        'Converged in %d iterations (residual %.4g).',
    'Узлов-данных: %d из %d.':
        'Data nodes: %d of %d.',
    'Достигнут потолок %d итераций, невязка %.4g больше порога %.4g. Увеличьте количество итераций или порог невязки.':
        'Reached the cap of %d iterations, residual %.4g exceeds the threshold %.4g. Increase the iterations or the residual threshold.',
    "Строит грид методом минимальной кривизны. Поверхность ведёт себя как тонкая упругая пластина, проходящая через данные с минимумом изгиба (решение бигармонического уравнения). Метод неточный - данные воспроизводятся приближённо, зато поверхность максимально гладкая, поэтому его любят для карт геофизических полей и любых плавных величин.\n\nНатяжение подмешивает мембранный член: 0 - чистая минимальная кривизна, 1 - натянутая мембрана (меньше выбросов между пробами). Отдельно задаётся натяжение на границе. Решение итеративное (SOR обходом девятью цветами). Сетка сходится, пока изменение узла не станет меньше порога невязки или не исчерпаются итерации.\n\nРазмер ячейки 0 = min(охват)/50. Порог невязки 0 = 0.01 процента от размаха данных. Выход - грид, готовый для «1.2 Изолинии из растра». Это детерминированная альтернатива кригингу без подбора вариограммы; кригинг же даёт оценку с погрешностью.":
        'Builds a grid by minimum curvature: the surface behaves like a thin elastic plate passing through the data with the least bending (a solution of the biharmonic equation). The method is not exact - the data are honored approximately - but the surface is as smooth as possible, which is why it is favored for maps of geophysical fields and any smooth quantity.\n\nTension mixes in a membrane term: 0 is pure minimum curvature, 1 is a taut membrane (fewer overshoots between samples). Boundary tension is set separately. The solution is iterative (SOR with a nine-colour sweep): the grid converges until a node changes by less than the residual threshold or the iterations run out.\n\nCell size 0 = min(extent)/50. Residual threshold 0 = 0.01 percent of the data range. The output is a grid ready for "1.2 Isolines from raster". It is a deterministic alternative to kriging without variogram fitting; kriging, in turn, gives an estimate with an error.',
    'Скользящий контроль (leave-one-out) для метода гридирования - кригинга или минимальной кривизны. Каждая проверяемая точка по очереди исключается, её значение предсказывается методом по остальным и сравнивается с фактом. По ошибкам считаются ME (смещение), MAE, RMSE и R - объективная оценка качества метода и сравнение методов между собой.\n\nКак в Surfer: можно проверять случайную выборку из N точек (на больших данных быстрее), ограничить проверку подобластью (фильтр по охвату и по значению) и задать буфер исключения - соседние точки в прямоугольнике вокруг проверяемой не участвуют в её оценке (нужно для сгущённых кластеров, иначе оценка просто повторяет соседа).\n\nВыходы: слой точек с ошибками и HTML-отчёт (график оценка/факт, гистограмма, метрики). Для минимальной кривизны переоценка идёт с тёплого старта от полного решения, поэтому каждая точка считается быстро, но на очень больших выборках уменьшайте N.':
        'Leave-one-out cross-validation for a gridding method - kriging or minimum curvature. Each validation point is removed in turn, its value is predicted by the method from the rest and compared with the fact. From the errors it computes ME (bias), MAE, RMSE and R - an objective quality measure for the method and a way to compare methods.\n\nLike in Surfer: you can validate a random subset of N points (faster on large data), restrict validation to a subarea (extent and value filters) and set an exclusion buffer - neighbouring points in a rectangle around the validation point are left out of its estimate (needed for dense clusters, otherwise the estimate just repeats a neighbour).\n\nOutputs: an error point layer and an HTML report (estimate-vs-fact plot, histogram, metrics). For minimum curvature each re-estimate warm-starts from the full solution, so a point is fast to compute, but reduce N on very large samples.',
    '== Кросс-валидация метода (LOO) ==':
        '== Method cross-validation (LOO) ==',
    'HTML (*.html)':
        'HTML (*.html)',
    'HTML-отчёт':
        'HTML report',
    'ME (смещение):   %+.4g':
        'ME (bias):       %+.4g',
    'MSDR:            %.3f':
        'MSDR:            %.3f',
    'RMSE:            %.4g':
        'RMSE:            %.4g',
    'Буфер исключения по X (0 = выкл.)':
        'Exclusion buffer in X (0 = off)',
    'Буфер исключения по Y (0 = выкл.)':
        'Exclusion buffer in Y (0 = off)',
    'Кросс-валидация метода: %s · %s':
        'Method cross-validation: %s · %s',
    'Метод':
        'Method',
    'Метод: %s. Проверяем %d из %d точек.':
        'Method: %s. Validating %d of %d points.',
    'Мин. кривизна: анизотропия (Y/X)':
        'Min curvature: anisotropy (Y/X)',
    'Мин. кривизна: коэффициент релаксации':
        'Min curvature: relaxation factor',
    'Мин. кривизна: максимум итераций':
        'Min curvature: maximum iterations',
    'Мин. кривизна: натяжение (0..1)':
        'Min curvature: tension (0..1)',
    'Мин. кривизна: натяжение на границе':
        'Min curvature: boundary tension',
    'Мин. кривизна: охват сетки (0 = по точкам)':
        'Min curvature: grid extent (0 = from points)',
    'Мин. кривизна: порог невязки (0 = авто)':
        'Min curvature: residual threshold (0 = auto)',
    'Мин. кривизна: размер ячейки (0 = авто)':
        'Min curvature: cell size (0 = auto)',
    'Минимальная кривизна':
        'Minimum curvature',
    'Натяжение':
        'Tension',
    'Оценка метода (LOO)':
        'Method estimate (LOO)',
    'Ошибки CV (%s) %s':
        'CV errors (%s) %s',
    'Ошибки кросс-валидации':
        'Cross-validation errors',
    'После фильтров осталось меньше двух проверяемых точек.':
        'Fewer than two validation points remain after the filters.',
    'Прервано.':
        'Cancelled.',
    'Проверяемых точек (0 = авто, min(N, 100))':
        'Points to validate (0 = auto, min(N, 100))',
    'Проверять при Z не выше (пусто = нет)':
        'Validate where Z is at most (empty = none)',
    'Проверять при Z не ниже (пусто = нет)':
        'Validate where Z is at least (empty = none)',
    'Проверять только в охвате (0 = везде)':
        'Validate only within the extent (0 = everywhere)',
    'Сетка':
        'Grid',
    'Ячейка':
        'Cell',
    'кригинг':
        'kriging',
    'мин. кривизна':
        'min. curvature',
    'минимальная кривизна':
        'minimum curvature',
    'Наклон Best Fit': 'Best-fit slope',
    '1.0 - идеал, меньше 1 - занижение высоких значений': '1.0 is ideal, below 1 means high values are underestimated',
    'Сдвиг Best Fit': 'Best-fit intercept',
    '0 - идеал': '0 is ideal',
    'Угол Best Fit': 'Best-fit angle',
    '45° - идеал': '45° is ideal',
    'Best Fit (оценка по факту): наклон %.3f, сдвиг %+.3g, угол %.1f°': 'Best fit (estimate vs fact): slope %.3f, intercept %+.3g, angle %.1f°',
    'серая - идеал (1:1), синяя - регрессия': 'grey - ideal (1:1), blue - regression',
    "Ячеистая декластеризация (порт GSLIB declus). Когда пробы сгущены неравномерно - одни блоки разбурены плотнее, - глобальная статистика без весов смещается в сторону переразведанных участков. Если гуще бурили богатые зоны, среднее и гистограмма завышены. Инструмент даёт каждой пробе вес, обратный локальной плотности (в скоплении меньше, на разрежённых участках больше), и считает представительное декластеризованное среднее.\n\nРазмер ячейки подбирается автоматически (свип по размерам, выбор по минимуму декластеризованного среднего) либо задаётся вручную. На регулярной сети декластеризация ничего не меняет - веса равны.\n\nВыход: слой точек с полем весов wt и HTML-отчёт (сводка, гистограмма сырая против взвешенной, кривая среднего). Декластеризованное среднее - готовая оценка для подсчёта запасов и для «Среднего» простого кригинга (1.1). Поле wt подаётся в гауссову симуляцию (3.06) для взвешенной гистограммы.":
        'Cell declustering (a port of GSLIB declus). When samples are clustered unevenly - some blocks drilled denser - the naive global statistics shift toward the over-sampled areas: if rich zones were drilled denser, the mean and histogram are overstated. The tool gives each sample a weight inversely proportional to the local density (less in a cluster, more on its own) and computes a representative declustered mean.\n\nThe cell size is chosen automatically (a sweep over sizes, picking the minimum declustered mean) or set manually. On a regular grid declustering changes nothing - the weights are equal.\n\nOutput: a point layer with a wt weight field and an HTML report (summary, a histogram of the values, original and weighted, and the curve of the mean against cell size). The declustered mean is a ready estimate for reserve calculation and for the Mean of simple kriging (1.1). The wt field feeds the Gaussian simulation (3.06) for a weighted histogram.',
    'Декластеризованное среднее - представительная оценка для подсчёта запасов и для «Среднего» простого кригинга. Поле весов wt подаётся в SGS (3.06) для взвешенной гистограммы.':
        'The declustered mean is a representative estimate for reserve calculation and for the Mean of simple kriging. The wt weight field feeds SGS (3.06) for a weighted histogram.',
    '== Декластеризация ==': '== Declustering ==',
    'plotly недоступен, отчёт без графиков (%s).': 'plotly unavailable, report without charts (%s).',
    'Авто (перебор размеров)': 'Auto (size sweep)',
    'Вес декластеризации': 'Declustering weight',
    'Веса декластеризации (%s)': 'Declustering weights (%s)',
    'Гистограмма строится с весами декластеризации (поле «%s»).': 'The histogram is built with declustering weights (field "%s").',
    "Гистограмма: исходная и взвешенная": 'Histogram: original and weighted',
    'Декластеризация: %s': 'Declustering: %s',
    'Декластеризованное среднее': 'Declustered mean',
    'Декластеризованное среднее: %.4g (%+.2f%%)': 'Declustered mean: %.4g (%+.2f%%)',
    'Значение': 'Value',
    'Значение (%s)': 'Value (%s)',
    'Максимум среднего (скопления в бедном)': 'Maximum mean (clusters in the poor)',
    'Минимум среднего (скопления в богатом)': 'Minimum mean (clusters in the rich)',
    'Среднее без весов': 'Naive mean',
    'Среднее без весов:          %.4g': 'Naive mean:              %.4g',
    'Не удалось прочитать поле весов - веса игнорируются.': 'Could not read the weight field - weights ignored.',
    'Показатель': 'Metric',
    'Поле весов декластеризации (из 1.0, необязательно)': 'Declustering weight field (from 1.0, optional)',
    'Поле весов содержит пустые или неположительные значения - веса игнорируются.':
        'The weight field has empty or non-positive values - weights ignored.',
    'Размер ячейки': 'Cell size',
    'Размер ячейки для ручного режима': 'Cell size for manual mode',
    'Размер ячейки не задан - взят %.4g.': 'Cell size not set - using %.4g.',
    'Ручной размер': 'Manual size',
    'Сдвиг': 'Shift',
    'Слишком мало точек.': 'Too few points.',
    'Смещений начала сетки (усреднение)': 'Grid-origin offsets (averaging)',
    'Соотношение ячейки Y/X': 'Cell Y/X ratio',
    'Среднее от размера ячейки': 'Mean vs cell size',
    'Точек: %d, размер ячейки: %.4g': 'Points: %d, cell size: %.4g',
    'Точки с весами декластеризации': 'Points with declustering weights',
    'Цель перебора': 'Sweep objective',
    'Сколько размеров перебрать': 'Number of sizes in the sweep',
    'Это среднее ставьте в «Среднее» простого кригинга, а поле wt - в поле весов SGS.':
        'Put this mean into the Mean of simple kriging, and the wt field into the SGS weight field.',
    'взвешенная': 'weighted',
    'выбор': 'chosen',
    'декл. среднее': 'decl. mean',
    "исходная": 'original',
    '1.05 Декластеризация (веса)': '1.05 Declustering (weights)',
    '1.01 2D Kriging (точки → растр)': '1.01 2D Kriging (points → raster)',
    '1.02 Минимальная кривизна (точки → растр)': "1.02 Minimum curvature (points → raster)",
    '1.04 Изолинии из растра': '1.04 Isolines from raster',
    '1.06 Вариограмма (экспериментальная)': '1.06 Variogram (experimental)',
    '1.07 Вариограммная карта (анизотропия)': '1.07 Variogram map (anisotropy)',
    '1.08 Кросс-валидация вариограммы': '1.08 Variogram cross-validation',
    '1.09 Кросс-валидация метода (LOO)': '1.09 Method cross-validation (LOO)',
    '1.10 Пример скважин (демо)': "1.10 Example wells (demo)",
    'Пары взвешены декластеризацией (поле «%s»).': 'Pairs weighted by declustering (field "%s").',
    'Поле весов декластеризации (из 1.05)': 'Declustering weight field (from 1.05)',
    'Доли классов взвешены декластеризацией (поле «%s»).': 'Class proportions weighted by declustering (field "%s").',
    'Метрики взвешены декластеризацией (поле «%s»).': 'Metrics weighted by declustering (field "%s").',
    '05. Геологическая модель (бета)': '05. Geological model (beta)',
    '06. Гидрология': '06. Hydrology',
    '07. Фрактальный анализ': '07. Fractal analysis',
    '5.01 Согласованность пачки пластов': '5.01 Consistency of a bed stack',
    'Кровли и подошвы пластов': 'Roofs and floors of the beds',
    'Справочник пластов (порядок сверху вниз)': 'Bed reference (order from top down)',
    'Допуск выклинивания, м': 'Pinch-out tolerance, m',
    'Зоны несогласованности': 'Zones of inconsistency',
    'Пары кровля-подошва разобраны так:': 'The roof-floor pairs were parsed as follows:',
    'Не сложилось в пары:': 'Did not form a pair:',
    'Подайте растры пластов.': 'Supply the bed rasters.',
    'Ни одной пары кровля-подошва. Имена слоёв должны оканчиваться на признак роли, например B_top и B_bottom.': 'Not a single roof-floor pair. The layer names must end with a mark of the role, for example B_top and B_bottom.',
    'Растры разного размера: %s. Приведите пачку к одной сетке.': 'Rasters of different size: %s. Bring the stack to one grid.',
    'Несогласованность найдена на площади %.0f м2. Это места, где независимо построенные поверхности разошлись, и смотреть их надо разрезом, а не картой.': 'Inconsistency found over an area of %.0f m2. These are the places where independently built surfaces diverged; they should be looked at on a section rather than on a map.',
    'Пачка согласована: перехлёстов и отрицательных мощностей нет.': 'The stack is consistent: no overlaps and no negative thicknesses.',
    'имя не содержит признака кровли или подошвы': 'the name carries no mark of a roof or a floor',
    'для пласта уже есть слой этой роли': 'the bed already has a layer of this role',
    'для пласта нет подошвы': 'the bed has no floor',
    'для пласта нет кровли': 'the bed has no roof',
    "Проверяет, согласована ли пачка кровель и подошв между собой. Ничего не исправляет. Считает и показывает, а решение остаётся за геологом.\n\n**Откуда берётся несогласованность.** Кровли и подошвы обычно строятся кригингом независимо друг от друга. Каждая поверхность знает свои замеры и ничего не знает о соседях. Пока пласты выдержаны, это остаётся незаметным. В зоне выклинивания, где мощность идёт к нулю, две независимо построенные поверхности почти неизбежно пересекаются, и дальше по такой пачке считаются отрицательные объёмы.\n\n**Что проверяется.** Выклинивание - мощность в пределах допуска от нуля, это геология, а не дефект. Отрицательная мощность - кровля ниже подошвы. Перехлёст соседей - подошва вышележащего опустилась ниже кровли нижележащего, хотя каждый пласт по одиночке при этом может быть цел.\n\n**Пары собираются по именам слоёв.** Суффиксы кровли и подошвы разбираются сами: B_top и B_bottom дают пласт B. Как разобрано каждое имя, печатается в журнал таблицей, а неразобранное перечисляется отдельно. Имя, которое не удалось разобрать, не угадывается. Порядок берётся из дерева слоёв, если справочник пластов не задан.\n\n**Допуск выклинивания** по смыслу равен точности построения поверхностей. При нуле численный шум в зоне схождения посыплется в ошибки.\n\n**Карта зазора** показывает, где пачка ближе всего к перехлёсту. Число в журнале говорит «сколько», карта - «где». Перехлёст возникнет там при следующем пересчёте поверхностей. Наименьший зазор в метр при мощностях в десятки означает, что междупластье тоньше погрешности построения.\n\n**Если перехлёст занял почти всю площадь**, а внутри пластов чисто, инструмент предупредит, что пласты, скорее всего, поданы снизу вверх. Геология так не выглядит - настоящий перехлёст местный и соседствует с выклиниванием.\n\nВ журнал идёт площадь, а не количество ячеек. Тысяча ячеек на метровой сетке и на тридцатиметровой различаются в девятьсот раз.": 'Checks whether a stack of roofs and floors is consistent with itself. It corrects nothing: it counts and shows, and the decision stays with the geologist.\n\n**Where the inconsistency comes from.** Roofs and floors are usually built by kriging independently of one another: every surface knows its own measurements and nothing about its neighbours. While the beds hold up, this passes. In a pinch-out zone, where the thickness runs to zero, two independently built surfaces almost inevitably cross, and negative volumes are then computed over such a stack.\n\n**What is checked.** Pinch-out - the thickness within the tolerance of zero, which is geology rather than a defect. Negative thickness - the roof below the floor. Overlap of neighbours - the floor of the upper bed has dropped below the roof of the lower one; every bed on its own may be intact at that.\n\n**The pairs are assembled from the layer names.** The roof and floor suffixes are parsed automatically: B_top and B_bottom give the bed B. How every name was parsed is printed to the log as a table, and the unparsed ones are listed separately - guessing blindly is worse than saying it did not understand. The order comes from the layer tree unless a bed reference is given.\n\n**The pinch-out tolerance** equals, in meaning, the accuracy of the surfaces. At zero the numerical noise in the convergence zone spills into errors.\n\n**The gap map** shows where the stack comes closest to an overlap. The number in the log says how much, the map says where, and the second matters more: that is where the overlap will appear at the next recomputation of the surfaces. A smallest gap of a metre against thicknesses of tens means that the interbed is thinner than the error of construction.\n\n**If the overlap covers nearly the whole area** while the beds are clean inside, the tool warns: the beds were most likely supplied bottom-up. Geology does not look like that - a real overlap is local and sits next to a pinch-out.\n\nThe log carries an area rather than a count of cells: a thousand cells on a metre grid and on a thirty-metre one differ nine hundredfold.',
    'Наименьший зазор до соседа, м': 'Smallest gap to the neighbour, m',
    "Похоже, пласты поданы снизу вверх. Внутри пластов чисто, а перехлёст занимает почти всю площадь. Геология так не выглядит - настоящий перехлёст местный и соседствует с выклиниванием. Проверьте порядок, он должен идти сверху вниз.": 'The beds appear to be supplied bottom-up: everything is clean inside the beds while the overlap covers nearly the whole area. Geology does not look like that - a real overlap is local and sits next to a pinch-out. Check the order: it must run from top down.',
    "Наименьший зазор по всей пачке %.2f м. Карта зазора показывает, где именно пачка ближе всего к перехлёсту. Там он и возникнет при следующем пересчёте поверхностей.": 'The smallest gap over the whole stack is %.2f m. The gap map shows where the stack comes closest to an overlap: that is where it will appear at the next recomputation of the surfaces.',
    'Порядок пластов из дерева слоёв проекта': 'Bed order from the project layer tree',
    'Порядок пластов взят из справочника.': 'The bed order is taken from the reference.',
    'Порядок пластов взят из дерева слоёв проекта: %s.': 'The bed order is taken from the project layer tree: %s.',
    "Наименьший зазор по всей пачке %.2f м. Карта показывает, где именно пачка ближе всего к перехлёсту. Там он и возникнет при следующем пересчёте поверхностей.": 'The smallest gap over the whole stack is %.2f m. The map shows where the stack comes closest to an overlap: that is where it will appear at the next recomputation of the surfaces.',
    "Справочник не описывает поданные пласты, ни один код не совпал. Порядок взят из дерева слоёв.": 'The reference does not describe the beds supplied: not a single code matched. The order was taken from the layer tree.',
    'В справочнике нашлись не все пласты (%d из %d), остальные встанут после них в порядке слоёв.': 'Not all the beds were found in the reference (%d of %d); the rest will follow them in the order of the layers.',
    '5.02 Создать пример пачки (демо)': '5.02 Create a bed stack example (demo)',
    'Шаг сети скважин, ячеек': 'Borehole grid step, cells',
    'Кровля пласта %s': 'Roof of bed %s',
    'Подошва пласта %s': 'Floor of bed %s',
    'Устья скважин collar (демо)': 'Borehole collars (demo)',
    'Интервалы interval (демо)': 'Intervals (demo)',
    'Границы выклинивания (демо)': 'Pinch-out boundaries (demo)',
    'Кровля тела %s': 'Top of body %s',
    'Подошва тела %s': 'Bottom of body %s',
    'Мощность водозащитной толщи (демо)': 'Water-protective thickness (demo)',
    'Купол со срезанной верхушкой в стороне от складки. Зеркало не задано числом, оно получено: соль растворена там, где поднялась выше уровня воды на отметке %.0f м, и там зеркало идёт по этому уровню. Пласт сведён к нулю на %.1f га, оборван зеркалом на %.1f га. Ниже зеркала опускается вся пачка, поэтому первой исчезает покровная соль, а под сводом обрывается и следующий пласт.': 'A salt dome with a dissolved top stands aside from the fold. The mirror is not set as a number, it is derived: the salt is dissolved where it rose above the water level at %.0f m, and there the mirror follows that level. A bed is brought to zero over %.1f ha and truncated by the mirror over %.1f ha. Everything below the mirror is lowered onto it, so the cover salt goes first and under the crest the next bed is truncated too.',
    'Водозащитная толща от кровли пласта B до подошвы водоносных горизонтов: от %.0f до %.0f м, тоньше %.0f м на %.1f га. Тоньше всего она над куполом: соль там растворена, и воде до пласта ближе. Порог здесь демонстрационный, а не нормативный.': 'The water-protective sequence from the roof of bed B to the base of the aquifers: from %.0f to %.0f m, thinner than %.0f m over %.1f ha. It is thinnest above the dome: the salt there is dissolved, and the water is closer to the bed. The threshold here is illustrative, not a norm.',
    '5.02 Пример разреза (демо)': '5.02 Example section (demo)',
    'Демо-разрез': 'Demo section',
    'Не задана папка для поверхностей.': 'No folder for the surfaces is set.',
    'Папка для поверхностей': 'Folder for the surfaces',
    'Скважин %d, из них %d вскрывают тело больше одного раза. Номер вскрытия лежит в поле entry. Наклонных %d, восходящих из выработки %d: у них отметки точек вскрытия считаются по оси, а не по устью.': 'Boreholes %d, of them %d penetrate a body more than once. The number of the penetration lies in the entry field. Inclined %d, upward from a working %d: for them the elevations of the penetration points are computed along the axis rather than from the collar.',
    'Складка: %.0f м поперёк, %.0f м вдоль простирания. У её замка одно тело вскрывается трижды, соседнее дважды - там z(x, y) не существует, и гриды в этом месте неверны по построению.': 'Fold: %.0f m across, %.0f m along strike. At its hinge one body is penetrated three times and the neighbouring one twice - there z(x, y) does not exist, and the grids are wrong by construction.',
    'Уровень растворения %.0f м. Под зеркало выходит: %s. Тела сведены к нулю на %.1f га - это то, что растворено и вынесено. Водозащитная толща от кровли В до зеркала: от %.0f до %.0f м, тоньше всего над сводом купола.': 'Dissolution level %.0f m. Under the mirror lie: %s. Bodies are brought to zero over %.1f ha - that is what has been dissolved and carried away. The water-protective sequence from the roof of bed B to the mirror runs from %.0f to %.0f m, thinnest over the crest of the dome.',
    "Строит учебный разрез верхнекамского типа: полная колонка из справочника пластов, от покровных отложений до нижней соли, со складкой, выклиниванием, соляным куполом и скважинами, которые всё это вскрывают.\n\n**Складка.** У её замка вертикальная скважина пересекает одно и то же тело трижды: в горизонтальном крыле, в верхней дуге и в нижней. Соседнее вскрывается дважды. Значит над точкой в плане оказывается несколько кровель, и z(x, y) перестаёт существовать как функция. Никакая плотность сети этого не исправит. Дело не в разрешении, а в непригодности представления. Гриды строятся по первому сверху вскрытию - ровно так, как их собрал бы человек, не заметивший опрокидывания, и 5.01 на них обязана показать перехлёст.\n\n**Выклинивание.** Мощность пласта сводится к нулю сглаженной ступенью между двумя границами. Границы выдаются линиями - тем самым входом, который нужен для построения тренда мощности.\n\n**Купол и эрозия.** Уровень растворения это отметка, до которой дошла вода. Соль, поднятая куполом выше него, растворена и вынесена, а срез переносится проходом сверху вниз. Поверхность, оказавшаяся выше, опускается на уровень. Зеркало это кровля не назначенного тела, а того, которое уцелело: в стороне от купола переходная пачка, над сводом покровная соль. Что именно выходит под зеркало, показывает растр subcrop. Соляно-мергельная толща легла на срезанную соль и заполняет всё до подошвы терригенно-карбонатной, поэтому над куполом она тонкая.\n\n**Водозащитная толща** считается от кровли пласта В до зеркала и выдаётся растром vzt. Над сводом она тоньше, часть соли растворена.\n\nПоверхности пишутся в папку по файлу на контакт и грузятся в группу в порядке колонки. Тридцать семь отдельных строк в диалоге открывать было бы нечем. Всё детерминировано, одни параметры дают один и тот же разрез.": 'Builds a teaching section of the Verkhnekamskoye type: the full column from the bed reference, from the cover deposits down to the lower salt, with a fold, a pinch-out, a salt dome and boreholes that penetrate all of it.\n\n**The fold.** At its hinge a vertical borehole crosses one and the same body three times: in the horizontal limb, in the upper arc and in the lower one. The neighbouring body is penetrated twice. So above a point in plan there are several roofs, and z(x, y) ceases to exist as a function. No density of the network will fix that: the matter is not the resolution but the unfitness of the representation. The grids are built from the first penetration from the top - exactly as a person would assemble them without noticing the overturning, and 5.01 must show overlaps on them.\n\n**The pinch-out.** The thickness of a bed is brought to zero by a smoothed step between two boundaries. The boundaries are produced as lines - the very input needed to build a thickness trend.\n\n**The dome and erosion.** The dissolution level is the elevation the water reached. Salt lifted by the dome above it has been dissolved and carried away, and the cut is transferred from the top down: a surface that went above the level is lowered onto it. The mirror is the roof not of an appointed body but of the one that survived: aside from the dome the transition unit, over the crest the cover salt. Which body comes out under the mirror is shown by the subcrop raster. The salt-marl sequence settled on the dissolved salt and fills everything up to the base of the terrigenous-carbonate one, so over the dome it is thin.\n\n**The water-protective sequence** is measured from the roof of bed B to the mirror and is produced as the vzt raster. Over the crest it is thinner: part of the salt has been dissolved.\n\nThe surfaces are written to a folder, one file per contact, and are loaded into a group in the order of the column. Thirty-seven separate rows in the dialog would be unopenable. Everything is deterministic: the same parameters give the same section.',
    '6.08 Створы и кривые расходов': '6.08 Cross-sections and rating curves',
                                "Строит по створу зависимость расхода от отметки - то, чем обосновывают затопление. Связь работает в обе стороны. По расходу видно, до какой отметки поднимается вода, по отметке в створе считается расход.\n\n**Профиль** берётся по вершинам створа, отметка из Z вершины. Промеренная отметка точнее любой модели рельефа, поэтому источником служит сама геометрия створа, а не срез ЦМР. Створы с промерами приходят из **6.10** и из демо **6.11**, а\nсрез с ЦМР и слой промеров отдельными точками появятся следующим шагом.\n\n**Участки** на левый берег, русло и правый берег задаётся одним из двух способов. Либо створ приходит одной линией, а границы стоят в полях расстояниями по профилю. Либо тремя линиями с полем роли и общим именем - тогда разбивка на участки живёт в геометрии, как гидрологи и рисуют профили. Считать раздельно обязательно. Шероховатость поймы и русла различается в разы, и единый счёт занижает русловую составляющую.\n\n**Поля створа**: sec имя, km километраж в км, div_l и div_r границы участков расстояниями по профилю в м, n_left, n_channel, n_right\nшероховатость по участкам, slope уклон в м/м, role роль линии при\nподаче тремя линиями. Полный перечень полей всех входов и выходов с\nединицами есть в руководстве.\n\nЕдиницы: **уклон** безразмерен, метр на метр, то есть 0.0004, а не промилле. В подвале чертежа он же выводится в промилле отдельным\nполем, потому что в отчётных таблицах пишут так. **Шероховатость**\nзадаётся коэффициентом Маннинга: 0.030 для чистого русла, 0.070 для\nзаросшей поймы. Формула метрическая, расход выходит в м³/с, и для\nфутов она потребовала бы своего множителя. В подвале рядом идёт\nобратная величина 1/n, как её и печатают на гидростворе.\n\nПоля с ожидаемыми именами - sec, km, div_l, div_r, n_left, n_channel, n_right, slope - подхватываются сами, и подхваченные\nпечатаются в журнал. Явный выбор всегда старше найденного.\n\n**Шероховатость и уклон** берутся из полей створа, а не из параметров. Створов много, и у каждого свои значения, а калибровка сводится к правке таблицы. Параметры служат умолчанием для створов без полей, принятые значения идут в журнал. Уклон умеет считаться **по цепочке створов** от километража и отметок дна, как его и прописывают вручную.\n\nДля чертежа гидроствора отдельно выдаётся **подвал** - строка на участок\nс шириной, средней глубиной, площадью, уклоном, шероховатостью,\nскоростью, расходом и долей от суммарного на заданной отметке. Без\nотметки берётся первая по обеспеченности. Рядом идут **отметки земли\nи расстояния** точками - нижние строки того же чертежа. Собирается\nлист компоновкой: инструмент отдаёт данные, оформление живёт в макете.\n\n**Расход** считается по Маннингу отдельно на каждом участке и складывается. Смоченный периметр берётся по твёрдым границам, без вертикальных границ участков.\n\nНаблюдаемые уровни подаются своей таблицей: отметка и подпись. Это\nзамер, а не расчёт, на кривую он не опирается и наносится рядом с расчётными,\nвида УВ 472.90 X/2021. В слое уровней такие строки помечены kind=obs.\n\nРасходы обеспеченности - 1%%, 5%%, 10%% - подаются таблицей пар обеспеченность-расход. Из рядов наблюдений их считает\nгидрологическая статистика, а не этот инструмент. По кривой каждому расходу\nнаходится отметка, и уровни выходят линиями на чертёж, как их и\nнаносят на гидростворе, плюс строками в отчёт.\n\nФормула описывает установившееся равномерное движение. Кривая это гидравлическая характеристика створа, а не расчёт волны попуска. Уклон входит в расход корнем, поэтому ошибка в нём сказывается прямо, и значение всегда печатается в журнал.": 'Builds the dependence of discharge on elevation for a cross-section - what flooding is justified by. The link works both ways: from a discharge one sees how high the water rises, from an elevation at the section the discharge is computed.\n\n**The profile** is taken along the vertices of the section, the elevation from the vertex Z. A surveyed elevation is more accurate than any terrain model, so the source is the geometry of the section itself rather than a DEM sample. Sections with survey data come from **6.10** and from the demo **6.11**, and\nsampling from a DEM and a separate layer of survey points will appear at the next step.\n\n**The division** into the left bank, the channel and the right bank is set in one of two ways. Either the section arrives as a single line and the boundaries stand in fields as distances along the profile. Or as three lines with a role field and a common name - then the division lives in the geometry, the way hydrologists draw profiles. Counting them separately is mandatory: the roughness of the floodplain and of the channel differ several times over, and a single count understates the channel part.\n\n**Fields of the section**: sec the name, km the chainage in km, div_l and div_r the part boundaries as distances along the profile in m, n_left, n_channel, n_right the roughness by part, slope the slope in m/m, role the role of the line when supplied as three lines. The full list of fields of every input and output with units is in the manual.\n\nUnits: the **slope** is dimensionless, metre per metre, that is 0.0004 rather than per mille. In the drawing footer it is also output in per mille as a separate field, because that is how it is written in report tables. The **roughness** is set as the Manning coefficient: 0.030 for a clean channel, 0.070 for an overgrown floodplain. The formula is metric, the discharge comes out in m3/s, and for feet it would require its own factor. In the footer the inverse 1/n goes next to it, the way it is printed on a gauging section.\n\nFields with the names of the contract - sec, km, div_l, div_r, n_left, n_channel, n_right, slope - are picked up on their own, and the picked ones\nare printed to the log. An explicit choice is always senior to what has been found.\n\n**Roughness and slope** are taken from the fields of the section rather than from the parameters: there are many sections and each has its own values, and calibration then comes down to editing a table. The parameters serve as a default for sections without fields, the accepted values go to the log. The slope can also be computed **from the chain of sections** from the chainage and the bed elevations, the way it is written out by hand.\n\nFor the drawing of a gauging section a **footer** is produced separately - a row per part with the width, mean depth, area, slope, roughness, velocity, discharge and the share of the total at a given level. Without a level the first one by probability is taken. Next to it go the **ground elevations and distances** as points - the bottom rows of the same drawing. The sheet is assembled by the layout: the tool gives the data, the design lives in the template.\n\n**The discharge** is computed by Manning separately on every part and summed. The wetted perimeter is taken along solid boundaries, without the vertical planes of the division.\n\nObserved levels are supplied by their own table: an elevation and a label. This is a measurement rather than a computation, it does not rely on the curve and is drawn next to the computed ones, in the manner of UV 472.90 X/2021. In the layer of levels such rows are marked kind=obs.\n\nProbability discharges - 1%, 5%, 10% - are supplied as a table of probability and discharge pairs: computing them from observation series is not our business, that is hydrological statistics. For every discharge a level is found along the curve, and the levels come out as lines onto the drawing, the way they are put on a gauging section, plus as rows in the report.\n\nThe formula describes steady uniform flow: the curve is a hydraulic characteristic of the section rather than a computation of a release wave. The slope enters the discharge under a square root, so an error in it tells directly, and the value is always printed to the log.',
    'Створы (линии)': 'Cross-sections (lines)',
    'Шероховатость по умолчанию': 'Default roughness',
    'Уклон по умолчанию': 'Default slope',
    'Уклон по цепочке створов': 'Slope from the chain of sections',
    'Шаг по отметке, м': 'Step in elevation, m',
    "Верхняя отметка (пусто = верх профиля)": 'Upper elevation (empty = top of the profile)',
    'Кривая расходов (таблица)': 'Rating curve (table)',
    'Профили створов (чертёж)': 'Section profiles (drawing)',
    'Не задан слой створов.': 'No layer of cross-sections is set.',
    'Уклон посчитан по цепочке из %d створов, размах %.5g - %.5g.': 'The slope is computed from a chain of %d sections, range %.5g to %.5g.',
    'Створ «%s» пропущен: в геометрии нет отметок Z.': 'Section "%s" is skipped: the geometry carries no Z elevations.',
    'Створ «%s»: участков %d, отметки из источника «%s», уклон %.5g, расход до %.4g м³/с.': 'Section "%s": %d parts, elevations from the source "%s", slope %.5g, discharge up to %.4g m3/s.',
    "Ни один створ не построен. Проверьте отметки и геометрию.": 'No section has been built: check the elevations and the geometry.',
    'Кривая расходов': 'Rating curve',
    'Профили створов': 'Section profiles',
    'Построено створов: %d.': 'Sections built: %d.',
    'Кривые расходов по створам': 'Rating curves by section',
    'Створ %s': 'Section %s',
    'Километраж %s, уклон %.5g, отметки из источника «%s».': 'Chainage %s, slope %.5g, elevations from the source "%s".',
    'Отметка, м': 'Elevation, m',
    'Q м³/с': 'Q m3/s',
    'Итого Q, м³/с': 'Total Q, m3/s',
    'Площадь, м²': 'Area, m2',
    'Метод: живое сечение по профилю, расход по Маннингу отдельно на каждом участке, смоченный периметр по твёрдым границам. Формула описывает установившееся равномерное движение.': 'Method: the flow area from the profile, the discharge by Manning separately on every part, the wetted perimeter along solid boundaries. The formula describes steady uniform flow.',
    '6.11 Пример реки (демо)': '6.11 Example river (demo)',
            "Строит учебную цепочку створов с известным ответом: долина с руслом и двумя поймами, отметки в Z вершин, поля участков, шероховатости, уклона и километража заполнены.\n\nРусло и поймы имеют разную шероховатость, поэтому на кривой видно, как включается пойма: до бровок расход растёт круто, выше перелома пологая пойменная часть добавляет площадь, но мало добавляет расхода.\n\nКроме створов выдаются **таблица промеров** парами расстояние-отметка,\nто есть вход для **6.10**, и **поверхность долины** растром, то\nесть вход для **6.09**: резать затоплению нечего, пока долина\nсуществует только линиями. Поверхность строится из тех же створов,\nчто и кривые, поэтому полигон затопления и кривая расходов говорят\nоб одной долине, а не о двух похожих.\n\nЕщё одной таблицей идут учебные **наблюдаемые уровни** с подписями\nдат, чтобы было на чём показать замеры рядом с расчётными.\n\nОтдельной таблицей идут учебные **расходы обеспеченности**. Настоящие\nвыходят из статистики рядов наблюдений и плагином не считаются. Эти\nвзяты долями от наибольшего на кривой, чтобы уровни и подвал\nчертежа было на чём показать без экстраполяции.\n\nЕщё одна таблица это **полосы характеристик**: растительность и\nгрунт по створу. Полоса идёт сплошь через несколько участков\nсразу, и на ней видно третий вид строки подвала, тот, который\nнельзя задать полем створа. Это вход подвала чертежа в **6.08**.\n\nВторым выходом идёт эталонная кривая, посчитанная ядром напрямую. Расхождение с тем, что даст **6.08** на этих же створах, есть ошибка инструмента, а не данных. Ответ известен заранее. Всё детерминировано.": 'Builds a teaching chain of cross-sections with a known answer: a valley with a channel and two floodplains, elevations in the vertex Z, the fields of division, roughness, slope and chainage filled in.\n\nThe channel and the floodplains have different roughness, so the curve shows how the floodplain comes in: up to the banks the discharge grows steeply, above the break the gentle floodplain part adds area but adds little discharge.\n\nBesides the sections it produces a **table of soundings** as distance and elevation pairs,\nthat is the input for **6.10**, and a **valley surface** as a raster, that is\nthe input for **6.09**: there is nothing for the flooding to cut while the valley\nexists as lines only. The surface is built from the same sections as the curves,\nso the flood extent and the rating curve speak of one valley rather than of two similar ones.\n\nOne more table holds teaching **observed levels** with date labels, so that measurements have something to be shown on next to the computed ones.\n\nA separate table holds teaching **probability discharges**: the real ones come out of the statistics of observation series and are not computed by the plugin, while these are taken as fractions of the largest on the curve so that the levels and the drawing footer have something to be shown on without extrapolation.\n\nOne more table is the **bands of properties**: vegetation and soil along the section. A band runs continuously across several parts at once, and on it the third kind of footer row is visible, the one that cannot be set by a field of the section. This is the input of the drawing footer in **6.08**.\n\nThe second output is a reference curve computed by the core directly. A discrepancy with what **6.08** gives on the same sections is an error of the tool rather than of the data: the answer is known in advance. Everything is deterministic.',
    'Количество створов': 'Number of sections',
    'Шаг по километражу, км': 'Chainage step, km',
    'Створы (демо)': 'Cross-sections (demo)',
    'Эталонная кривая (демо)': 'Reference curve (demo)',
    'Створов %d, ширина долины %.0f м, русло %.0f м при глубине %.1f м, шероховатость русла %.3f и поймы %.3f, уклон %.5g. Эталонная кривая: расход до %.4g м³/с.': 'Sections %d, valley width %.0f m, channel %.0f m at a depth of %.1f m, channel roughness %.3f and floodplain %.3f, slope %.5g. Reference curve: discharge up to %.4g m3/s.',
    'Отчёт HTML': 'HTML report',
    'Створ': 'Section',
    'Поля подхвачены по ожидаемым именам: %s.': 'Fields picked up by the names of the contract: %s.',
    '6.09 Полигон затопления': '6.09 Flood extent polygon',
            "Отрезает поверхность отметкой воды и выдаёт контур затопления и глубину.\n\n**Желаемый расход по готовой кривой.** Кривая не зависит от расхода,\nона характеристика створа. Поэтому для любого расхода, а не только\nрасчётного, отметки берутся обратным ходом по уже посчитанной\nкривой. Подайте створы на карте, таблицу кривой и расход. По\nкаждому створу найдётся своя отметка, из них поднимется поверхность\nводы, и пересобирать 6.08 не потребуется. Створ, у которого расход\nвне кривой, пропускается с предупреждением.\n\nУровень вдоль реки не постоянен, вверх по течению он выше. Если подать\n**уровни по створам** линиями с отметкой, инструмент поднимет из них\nповерхность воды и будет считать глубину от неё. Иначе вся площадь\nрежется одной отметкой, и долина заливается там, где дно ниже этой\nотметки, хотя вода туда не доходит. Линии берутся прямо с выхода\n**6.08**.\n\nОтметку можно задать прямо, а можно **расходом**: тогда она берётся обратным ходом по кривой от **6.08** - тем самым, что на ручных построениях рисуют красной стрелкой. Кривая подаётся таблицей, расход числом, принятая отметка печатается в журнал.\n\nИнструмент отделён от 6.08 намеренно. У него другой вход и другой потребитель, и пересчитывать всю кривую ради одного полигона незачем.\n\nМелкие пятна отсекаются по площади. На равнинной пойме одиночные ячейки ниже уреза дают крап, который к разливу отношения не имеет. Связности с руслом инструмент не проверяет - замкнутые понижения в стороне от реки останутся, и это видно на карте.": 'Cuts the surface by a water level and produces the flood extent and the depth.\n\n**A desired discharge over a curve already computed.** The curve does not depend on the discharge, it is a characteristic of the section. Therefore for any discharge, not only the design one, the levels are taken backwards along the curve already computed: supply the sections on the map, the table of the curve and a discharge. Every section gets its own level, a water surface rises from them, and there is no need to run 6.08 again. A section whose discharge falls outside the curve is skipped with a warning.\n\nThe level is not constant along the river: upstream it is higher. If **levels at the sections** are supplied as lines with an elevation, the tool raises a water surface out of them and computes the depth from it. Otherwise the whole area is cut by a single elevation, and the valley is flooded where the bed lies below that elevation even though the water does not reach there. The lines come straight from the output of **6.08**.\n\nThe level can be set directly or by a **discharge**: then it is taken backwards along the curve from **6.08** - the very move drawn as a red arrow on manual constructions. The curve is supplied as a table, the discharge as a number, the accepted level is printed to the log.\n\nThe tool is deliberately separate from 6.08: it has a different input and a different consumer, and there is no point in running the whole curve computation for the sake of one polygon.\n\nSmall patches are dropped by area: on a flat floodplain single cells below the water line give speckle that has nothing to do with the flood. The tool does not check connectivity with the channel - closed depressions away from the river will remain, and that is visible on the map.',
    'Отметка воды, м': 'Water level, m',
    'Кривая расходов (из 6.08)': 'Rating curve (from 6.08)',
    'Расход, м³/с (если отметка не задана)': 'Discharge, m3/s (if the level is not set)',
    "Имя створа в кривой (пусто = первый)": 'Section name in the curve (empty = the first one)',
    'Наименьшая площадь пятна, м²': 'Smallest patch area, m2',
    'Контур затопления': 'Flood extent',
    'Глубина затопления': 'Flood depth',
    'В таблице кривой нет строк «итого» с полями level и q.': 'The curve table has no total rows with the level and q fields.',
    'Кривая взята по створу «%s».': 'The curve is taken for section "%s".',
    'Расход %.4g больше наибольшего на кривой (%.4g): отметку пришлось бы экстраполировать.': 'The discharge %.4g is above the largest on the curve (%.4g): the level would have to be extrapolated.',
    'Не задана поверхность.': 'No surface is set.',
    'Задайте отметку воды либо кривую расходов и расход.': 'Set either a water level or a rating curve together with a discharge.',
    'Отметка получена обратным ходом по кривой: расход %.4g м³/с даёт %.3f м.': 'The level is obtained backwards along the curve: a discharge of %.4g m3/s gives %.3f m.',
    'Отметка воды задана: %.3f м.': 'The water level is set: %.3f m.',
    'Не удалось прочитать поверхность.': 'The surface could not be read.',
    'На отметке %.3f м вода не выходит на поверхность.': 'At %.3f m the water does not reach the surface.',
    'Все пятна затопления мельче заданной площади.': 'All flood patches are smaller than the given area.',
    "Затоплено %.2f га, пятен %d, отброшено мелких %d. Наибольшая глубина %.2f м. Связность с руслом не проверялась. Замкнутые понижения в стороне от реки остаются в контуре.": 'Flooded %.2f ha, patches %d, small ones dropped %d. The greatest depth is %.2f m. Connectivity with the channel has not been checked: closed depressions away from the river stay in the extent.',
    '6.10 Импорт таблиц створов': '6.10 Import section tables',
                "Превращает таблицу промеров в створы с отметками в вершинах.\n\nСуществующие программы держат профиль парами расстояние от начала створа и абсолютная отметка, и за годы работы таких таблиц накапливается много. Перебивать их вручную ради перехода в ГИС незачем. Инструмент читает их напрямую и строит линии с Z, готовые для **6.08**.\n\nЕсли створы уже оцифрованы на карте, подайте их слоем. Промеры лягут вдоль настоящих линий, и расстояние по створу станет расстоянием вдоль линии. Тогда никакой схемы не нужно вовсе.\n\nБез слоя линий геометрия строится прямыми створами: направление задаётся азимутом, положение по километражу, шаг между створами параметром. Это схема, а не съёмка - её место на месте поправит любой сдвиг линий, а расчёт кривой от плановой привязки не зависит вовсе, ему нужны расстояния вдоль створа и отметки.\n\nРасчётные свойства переносятся вместе с профилем, если они в таблице есть: границы участков div_l и div_r, шероховатости\nn_left, n_channel, n_right и уклон slope. Без них вернулась бы\nгеометрия, но не расчёт, и кривая по восстановленным створам\nразошлась бы с исходной.\n\nПоля с ожидаемыми именами - sec, dist, elev, km - подхватываются сами.": 'Turns a table of soundings into sections with elevations in the vertices.\n\nExisting programs keep the profile as pairs of a distance from the start of the section and an absolute elevation, and over years of work many such tables accumulate. There is no point in retyping them by hand for the sake of moving into GIS: the tool reads them directly and builds lines with Z, ready for **6.08**.\n\nIf the sections are already digitized on the map, supply them as a layer: the soundings will lie\nalong the real lines, and the distance along the section becomes the distance\nalong the line. Then no scheme is needed at all.\n\nWithout a line layer the geometry is built as straight sections: the direction is set by an azimuth, the position by the chainage, the spacing between sections by a parameter. This is a scheme rather than a survey - any shift of the lines is corrected on the spot, and the computation of the curve does not depend on the planimetric placement at all, it needs the distances along the section and the elevations.\n\nComputation properties are carried along with the profile if the table holds them: the division boundaries div_l and div_r, the roughness values n_left, n_channel, n_right and the slope. Without them the geometry would come back but not the computation, and the curve over the restored sections would part from the original one.\n\nFields with the names of the contract - sec, dist, elev, km - are picked up on their own.',
    'Таблица промеров': 'Table of soundings',
    'Азимут створа, градусы': 'Section azimuth, degrees',
    'Шаг между створами, м (без километража)': 'Spacing between sections, m (without chainage)',
    'Створы из таблицы': 'Sections from a table',
    'Не задана таблица.': 'No table is set.',
    "Нужны поля расстояния и отметки. Задайте их явно.": 'The distance and elevation fields are required: set them explicitly.',
    'В таблице нет ни одной пары расстояние-отметка.': 'The table holds no distance and elevation pair at all.',
    "Ни одного створа, в каждом меньше двух промеров.": 'Not a single section: each holds fewer than two soundings.',
    "Створов построено %d, пропущено %d (меньше двух промеров). Плановая привязка схематична. На расчёт кривой она не влияет, ему нужны расстояния вдоль створа и отметки.": 'Sections built %d, skipped %d (fewer than two soundings). The planimetric placement is schematic: it does not affect the computation of the curve, which needs the distances along the section and the elevations.',
    'Таблица промеров (демо)': 'Table of soundings (demo)',
    'Поверхность долины (демо)': 'Valley surface (demo)',
    'Размер ячейки поверхности, м': 'Surface cell size, m',
    "Километраж первого створа %.3f принят за начало цепочки. Положение считается от него, а не от нуля километража.": 'The chainage of the first section %.3f is taken as the start of the chain: the position is measured from it rather than from zero chainage.',
    "У %d промеров расстояние по створу больше длины линии на карте. Они прижаты к её концу. Скорее всего линия короче промеренного профиля.": 'For %d soundings the distance along the section exceeds the length of the line on the map: they are pressed to its end. Most likely the line is shorter than the surveyed profile.',
    "Для %d створов линии на карте не нашлось, они построены схемой. Проверьте имена.": 'For %d sections no line was found on the map, they are built by the scheme: check the names.',
    'Линии створов на карте (если есть)': 'Section lines on the map (if any)',
    'Поле имени створа в слое линий (обычно sec)': 'Section name field in the line layer (usually sec)',
    'СК выхода (метрическая), если линий нет': 'Output CRS (metric), if there are no lines',
    'Линий створов подано %d: промеры раскладываются вдоль них, схема не используется.': 'Section lines supplied %d: the soundings are laid along them, the scheme is not used.',
    'Из таблицы переносятся расчётные свойства: %s.': 'Computation properties carried from the table: %s.',
    'Расходы обеспеченности: поля prob и q (таблица)': 'Probability discharges: fields prob and q (table)',
    'Уровни обеспеченности (чертёж)': 'Probability levels (drawing)',
    'Уровни обеспеченности': 'Probability levels',
    'Уровень': 'Level',
    'В таблице обеспеченностей не найдено поле расхода (q): уровни не считаются.': 'The probability table holds no discharge field (q): the levels are not computed.',
    'Створ «%s»: расход %.4g выше кривой, уровень не найден.': 'Section "%s": the discharge %.4g is above the curve, no level found.',
    'Отметка для подвала чертежа': 'Level for the drawing footer',
    'Подвал чертежа (таблица)': 'Drawing footer (table)',
    'Подвал чертежа': 'Drawing footer',
    'Отметки земли и расстояния (чертёж)': 'Ground elevations and distances (drawing)',
    'Отметки земли и расстояния': 'Ground elevations and distances',
    'Расходы обеспеченности (демо)': 'Probability discharges (demo)',
    'Наблюдаемые уровни: поля level и label (таблица)': 'Observed levels: fields level and label (table)',
    'Наблюдаемые уровни (демо)': 'Observed levels (demo)',
    'В таблице наблюдаемых уровней не найдено поле отметки (level): они не наносятся.': 'The table of observed levels holds no elevation field (level): they are not drawn.',
    'Створ «%s»: отметки %.2f..%.2f, ширина %.1f м, вершин %d, площадь на верхней отметке %.1f м², шероховатости %s.': 'Section "%s": elevations %.2f..%.2f, width %.1f m, vertices %d, area at the top level %.1f m2, roughness %s.',
    'Створ «%s»: профиль плоский, кривая выйдет нулевой. Проверьте, что в геометрии есть отметки Z.': 'Section "%s": the profile is flat, the curve will come out zero. Check that the geometry carries Z elevations.',
    'Створ %d: км %.3f, отметки %.2f..%.2f, вершин %d.': 'Section %d: chainage %.3f, elevations %.2f..%.2f, vertices %d.',
    'Поле имени створа (обычно sec)': 'Section name field (usually sec)',
    'Поле роли: левый, русло, правый (обычно role)': 'Role field: left, channel, right (usually role)',
    'Поле километража (обычно km)': 'Chainage field (usually km)',
    'Поле границы участка: левый берег (обычно div_l)': 'Part boundary field: left bank (usually div_l)',
    'Поле границы участка: правый берег (обычно div_r)': 'Part boundary field: right bank (usually div_r)',
    'Поле шероховатости: левый берег (обычно n_left)': 'Roughness field: left bank (usually n_left)',
    'Поле шероховатости: русло (обычно n_channel)': 'Roughness field: channel (usually n_channel)',
    'Поле шероховатости: правый берег (обычно n_right)': 'Roughness field: right bank (usually n_right)',
    'Поле уклона (обычно slope)': 'Slope field (usually slope)',
    'Поле расстояния по створу (обычно dist)': 'Distance along the section field (usually dist)',
    'Урез как плоскость': 'Water edge as a plane',
    "Урез работает изолинией. Закреплена только линия берега, поверхность внутри определяется точками и структурными линиями.": 'The water edge works as a contour: only the shore line is fixed, the surface inside is defined by the points and the structural lines.',
    "Включено «Заполнить понижения в итоге», а урез работает изолинией. Русло и дно будут заровнены на последнем шаге, потому что для заполнения это обычное понижение. Снимите галочку, если строите ЦМР с дном.": '"Fill depressions at the end" is on while the water edge works as a contour: the channel and the bed will be levelled out at the last step, because for the filling this is an ordinary depression. Clear the checkbox if you are building a DEM with a bed.',
    "Понижения заполняются поверх русла, построенного урезом-изолинией. Дно сейчас исчезнет.": 'The depressions are filled over a channel built by a contour water edge: the bed is about to disappear.',
    'Уровни по створам, линии с отметкой (из 6.08)': 'Levels at the sections, lines with an elevation (from 6.08)',
    'Поле отметки уровня (обычно level)': 'Level elevation field (usually level)',
    "В слое уровней нет линий с отметкой. Проверьте поле.": 'The layer of levels holds no lines with an elevation: check the field.',
    'Задайте отметку воды, либо кривую расходов и расход, либо уровни по створам линиями.': 'Set a water level, or a rating curve together with a discharge, or levels at the sections as lines.',
    'Поверхность воды построена по %d уровням на створах: отметки %.2f..%.2f. Глубина считается от неё, а не от плоскости.': 'The water surface is built from %d level vertices at the sections: elevations %.2f..%.2f. The depth is computed from it rather than from a plane.',
    'Замеры оси скважин (демо)': 'Borehole axis surveys (demo)',
    'Замеры оси скважин': 'Borehole axis surveys',
    'Наземные наблюдения (демо)': 'Ground observations (demo)',
    'Наземные наблюдения': 'Ground observations',
    'След выхода на поверхность (демо)': 'Outcrop trace (demo)',
    'След выхода на поверхность': 'Outcrop trace',
    "Наземных наблюдений %d, цепочек следа выхода %d. Мощность вышележащего тела вдоль следа равна нулю, и этот ноль известен, а не оценен. Вес у него выше скважинного.": 'Ground observations %d, chains of the outcrop trace %d. The thickness of the overlying body along the trace is zero, and this zero is known rather than estimated: its weight is higher than that of a borehole.',
    'Линии контакта (демо)': 'Contact lines (demo)',
    'Линии контакта': 'Contact lines',
    "Линий контакта %d, источник в поле source, вес в поле weight. Плотность узлов у линии выше точечной, поэтому слой отдельный. Прореживание и вес назначаются линии, а не каждому узлу.": 'Contact lines %d, the source in the source field, the weight in the weight field. The density of vertices along a line is higher than that of points, hence a separate layer: the thinning and the weight are assigned to the line rather than to every vertex.',
    '5.03 Сборка пачки от рельефа': '5.03 Assembly of a stack from the relief',
        "Собирает колонку сверху вниз: от рельефа, тело за телом по справочнику. Для каждого тела строится растр мощности по скважинам, подошва получается вычитанием мощности из вышележащей поверхности, и она же служит верхом для следующего.\n\n**Схема исключает пересечение поверхностей.** Если мощности неотрицательны, поверхности не могут пересечься, потому что получаются вычитанием одна из другой. Непротиворечивость выходит по построению, а не проверкой после.\n\n**Опорной может быть не рельеф.** Если подать прослеженный контакт и\nуказать, чьей кровлей он служит, сборка идёт от него в обе стороны:\nвниз вычитанием мощностей, вверх прибавлением. Ошибка тогда делится\nпополам вместо накопления вниз от рельефа, и это единственный\nразумный путь для глубоких пачек.\n\n**Ограничение тоже понятное.** Ошибка каждой мощности складывается с предыдущими, и к нижним телам накопленное отклонение способно превысить саму мощность. Схема для неглубоких пачек и инженерных задач, где верхний контакт и есть дневная поверхность. Для глубоких пачек опорной берут прослеженный контакт и идут от него в обе стороны.\n\n**Мощность считается по стволу и приводится к вертикали.** У наклонной скважины вскрытая мощность больше истинной, и без поправки на угол мощность пачки выйдет завышенной. Угол берётся из поля у устья, без него ствол считается вертикальным.\n\n**Отсутствие тела в скважине это ноль**, а не пропуск. Между такой скважиной и соседней мощность уходит в ноль, и тело выклинивается само.\n\n**Линии контакта дают достоверные нули.** Там, где тело выходит на поверхность, мощность всего вышележащего равна нулю по определению границы, и это значение известно, а не оценено. Узлы линии прореживаются. Густота оцифровки не должна превращаться в вес.": 'Builds the column from the top down: from the relief, body after body along the reference. For every body a raster of thickness is built from the boreholes, the floor is obtained by subtracting the thickness from the overlying surface, and it serves as the top for the next one.\n\n**The merit of the scheme is not its simplicity.** If the thicknesses are non-negative, the surfaces cannot intersect: they are obtained by subtracting one from another. Consistency comes out by construction rather than by a check afterwards.\n\n**The datum may be not the relief.** If a traced contact is supplied and it is said whose roof it serves as, the assembly goes from it in both directions: downwards by subtracting thicknesses, upwards by adding them. The error is then halved instead of accumulating downwards from the relief, and this is the only reasonable path for deep stacks.\n\n**The limitation is just as plain.** The error of every thickness adds up with the previous ones, and for the lower bodies the accumulated deviation can exceed the thickness itself. The scheme is for shallow stacks and engineering tasks, where the upper contact is the daylight surface itself. For deep stacks a traced contact is taken as the datum and the assembly goes from it in both directions.\n\n**The thickness is measured along the hole and reduced to the vertical.** In an inclined borehole the penetrated thickness is greater than the true one, and without a correction for the angle the stack swells. The angle is taken from a field at the collar, without it the hole is treated as vertical.\n\n**The absence of a body in a borehole is a zero**, not a gap: between such a borehole and its neighbour the thickness goes to zero, and the body pinches out on its own.\n\n**Contact lines give reliable zeros.** Where a body reaches the surface, the thickness of everything above it is zero by the definition of the boundary, and this value is known rather than estimated. The vertices of the line are thinned: the density of the digitizing must not turn into weight.',
    'Рельеф (ЦМР)': 'Relief (DEM)',
    'Интервалы по стволу': 'Intervals along the hole',
    'Линии контакта (нули мощности)': 'Contact lines (zero thickness)',
    'Поле кода линии (обычно code)': 'Line code field (usually code)',
    "Шаг прореживания линий, м (0 = по ячейке)": 'Line thinning step, m (0 = by the cell)',
    'Мощности по скважинам (точки)': 'Thicknesses by borehole (points)',
    'Нужны рельеф, устья, интервалы и справочник.': 'The relief, the collars, the intervals and the reference are required.',
    "Не найдены обязательные поля. Задайте их явно.": 'The mandatory fields were not found: set them explicitly.',
    'Справочник пуст.': 'The reference is empty.',
    'Колонка из справочника, %d тел: %s.': 'The column from the reference, %d bodies: %s.',
    'Интервалов без устья: %d, пропущены.': 'Intervals without a collar: %d, skipped.',
    "Линии контакта дали %d узлов после прореживания шагом %.1f м. Вдоль них мощность вышележащих тел нулевая.": 'The contact lines gave %d vertices after thinning with a step of %.1f m: along them the thickness of the overlying bodies is zero.',
    'Тело «%s» пропущено: меньше трёх замеров мощности.': 'The body "%s" is skipped: fewer than three thickness measurements.',
    "Ни одно тело не собрано. Проверьте разбивку и справочник.": 'Not a single body has been built: check the logging and the reference.',
    "Собрано тел: %d. Мощности от %.2f до %.2f м. Перехлёстов быть не может. Подошвы получены вычитанием неотрицательных мощностей, и непротиворечивость выходит по построению.": 'Bodies built: %d. Thicknesses from %.2f to %.2f m. Overlaps are impossible: the floors are obtained by subtracting non-negative thicknesses, and consistency comes out by construction.',
    'Мощности по скважинам': 'Thicknesses by borehole',
    'Справочник пластов': 'Bed reference',
    'Устья скважин': 'Borehole collars',
    'Опорная поверхность (если не от рельефа)': 'Datum surface (if not from the relief)',
    'Код тела, чья кровля опорная': 'Code of the body whose roof is the datum',
    'Задайте код тела, чья кровля служит опорной поверхностью, из справочника.': 'Set the code of the body whose roof serves as the datum surface, from the reference.',
    "Опорная поверхность и рельеф на разных сетках. Приведите их к одной.": 'The datum surface and the relief are on different grids: bring them to one.',
    'Опорная поверхность: кровля «%s», тело %d из %d. Вверх от неё собирается %d тел, вниз %d: ошибка делится пополам вместо накопления вниз от рельефа.': 'Datum surface: the roof of "%s", body %d of %d. Upwards from it %d bodies are built, downwards %d: the error is halved instead of accumulating downwards from the relief.',
    'Уровень растворения, зеркало (если есть)': 'Dissolution level, the mirror (if any)',
    'Допуск совпадения с зеркалом, м': 'Tolerance of coincidence with the mirror, m',
    "Зеркало и пачка на разных сетках. Приведите их к одной.": 'The mirror and the stack are on different grids: bring them to one.',
    "Зеркало подано: %.2f га нулевой мощности признаны срезом, остальное осталось выклиниванием. Разница не в арифметике. При срезе кровля лежит на зеркале, и выше тела нет.": 'The mirror is supplied: %.2f ha of zero thickness are recognized as a cut, the rest stays a pinch-out. The difference is not arithmetic: at a cut the roof lies on the mirror and there is no body above.',
    "Зеркало не подано. Срез и выклинивание неразличимы, все нулевые мощности показаны выклиниванием.": 'No mirror is supplied: a cut and a pinch-out are indistinguishable, all zero thicknesses are shown as a pinch-out.',
    '5.04 Коррекция пачки по статистике мощностей': '5.04 Correction of a stack by the statistics of thicknesses',
    "Правит унаследованную пачку, которую никто не станет пересобирать заново. Приём известен из практики. По замерам считается статистика мощности каждого тела, берётся доверительный интервал, и мощности на гриде **срезаются по его границам**. Всё, что вышло за них, заменяется самой границей. Из исправленных мощностей пачка собирается заново от верхней поверхности.\n\nКоличество ячеек при этом не меняется, в отличие от выбрасывания. Место остаётся, изменена только величина. В статистике приём называется винзорированием.\n\n**Что именно делает срезание.** Оно отделяет артефакт интерполяции от геологии. Мощность вне интервала на выдержанном теле почти наверняка есть разгон метода между скважинами, а не настоящее утолщение. Там, где тело закономерно меняет мощность, интервал широк, и правка не срабатывает.\n\n**Статистика берётся из замеров, если они поданы.** Мощности по скважинам - выход 5.03 или своя таблица. Без них интервал считается по самому гриду, и это менее надёжно. Грид уже содержит артефакт, который ищут.\n\n**Перехлёсты уходят по построению.** Пачка пересобирается вычитанием неотрицательных мощностей, поэтому поверхности после правки пересечься не могут. Правка ложится поверх результата и не связана с исходными измерениями. Путь через искусственные точки в местах перехлёста остаётся на будущее.": 'Fixes an inherited stack that nobody is going to reassemble from scratch. The move is known from practice: the statistics of the thickness of every body is computed from the measurements, a confidence interval is taken, and the thicknesses on the grid are **cut by its bounds** - everything beyond them is replaced by the bound itself. From the corrected thicknesses the stack is reassembled from the upper surface.\n\nThe number of cells does not change, unlike with discarding: the place remains, only the value is disarmed. In statistics the move is called winsorizing.\n\n**What the cutting actually does.** It separates an artefact of interpolation from geology. A thickness outside the interval on a persistent body is almost certainly a run-away of the method between boreholes rather than a real thickening. Where a body changes its thickness in a regular way, the interval is wide and the correction does not fire.\n\n**The statistics come from the measurements if they are supplied.** Thicknesses by borehole are the output of 5.03 or a table of your own. Without them the interval is computed from the grid itself, and that is weaker: the grid already holds the artefact we are looking for.\n\n**Overlaps go away by construction.** The stack is reassembled by subtracting non-negative thicknesses, so the surfaces cannot intersect after the correction. The price is that the correction lies on top of the result and is not connected to the original measurements: the finer path through artificial points in the places of overlap is left for the future.',
    'Мощности по скважинам (из 5.03)': 'Thicknesses by borehole (from 5.03)',
    'Поле кода пласта (обычно code)': 'Bed code field (usually code)',
    'Поле мощности (обычно thick)': 'Thickness field (usually thick)',
    'Ширина интервала в сигмах': 'Interval width in sigmas',
    "Нижняя граница мощности, м (пусто = из сигм)": 'Lower bound of thickness, m (empty = from sigmas)',
    "Верхняя граница мощности, м (пусто = из сигм)": 'Upper bound of thickness, m (empty = from sigmas)',
    'Папка для исправленных поверхностей': 'Folder for the corrected surfaces',
    'Величина правки, м': 'Amount of the correction, m',
    "Подайте кровли и подошвы парами. Их количество должно быть чётным.": 'Supply roofs and floors in pairs: their number must be even.',
    'Статистика по замерам: тел %d, всего значений %d.': 'Statistics from the measurements: bodies %d, values in total %d.',
    "Мощности по скважинам не поданы. Интервал считается по самому гриду, а он уже содержит искомый артефакт.": 'Thicknesses by borehole are not supplied: the interval is computed from the grid itself, and it already holds the artefact we are looking for.',
    '%s: интервал %.2f..%.2f м по источнику «%s», правка затронула %.2f га.': '%s: the interval %.2f..%.2f m from the source "%s", the correction touched %.2f ha.',
    'Величина правки': 'Amount of the correction',
    'Правка затронула %.2f га суммарно. Пачка пересобрана вычитанием неотрицательных мощностей, поэтому перехлёстов после неё быть не может.': 'The correction touched %.2f ha in total. The stack has been reassembled by subtracting non-negative thicknesses, so overlaps after it are impossible.',
    'замеры': 'measurements',
    'грид': 'the grid',
    '5.05 Манифест модели': '5.05 Model manifest',
    "Записывает, какую роль играет каждый слой проекта: опорная поверхность, контакт тела, зеркало, устья, интервалы, замеры оси, справочник, наземные наблюдения.\n\n**Зачем.** После сборки проект превращается в набор растров и таблиц без явной структуры. Что из этого что, знает пользователь, но голова не передаётся вместе с проектом.\n\n**Где живёт.** В пользовательских свойствах проекта QGIS - штатное место, которое сохраняется в файле проекта и переносится вместе с ним. Ничего внешнего не нужно.\n\n**Манифест необязателен.** Инструменты читают его, но не требуют. Есть роли - входы находятся сами. Нет ролей, потому что проект чужой или унаследованный, - всё работает по явному выбору, как раньше. Манифест сокращает путь, а не становится условием работы.\n\nРоли угадываются по именам слоёв, и это подсказка, а не решение за пользователя. Имя ничего не гарантирует, поэтому разметка выдаётся таблицей на проверку. Чужие роли, записанные другими модулями, сохраняются. Манифест общий, и вычищать незнакомое значит мешать соседним модулям.": 'Records what role every layer of the project plays: the datum surface, a contact of a body, the mirror, the collars, the intervals, the axis surveys, the reference, the ground observations.\n\n**What for.** After the assembly the project turns into a heap of rasters and tables with no explicit structure. What is what is known to the user, but the head does not travel with the project.\n\n**Where it lives.** In the custom properties of the QGIS project - the regular place, which is saved in the project file and travels with it. Nothing external is needed.\n\n**The rule that matters more than the others.** The tools read the manifest but do not require it. If the roles are there, the inputs are found on their own. If they are not, because the project is foreign or inherited, everything works by explicit choice as before. The manifest shortens the path rather than becoming a condition of work.\n\nThe roles are guessed from the names of the layers, and this is a hint rather than a decision for the user: a name guarantees nothing, so the markup is produced as a table for checking. Foreign roles written by other modules are kept: the manifest is shared, and clearing out the unfamiliar means breaking the work of neighbours.',
    "Слои модели (пусто = весь проект)": 'Model layers (empty = the whole project)',
    'Записать роли в проект': 'Write the roles into the project',
    'Очистить манифест перед записью': 'Clear the manifest before writing',
    'Роли слоёв (таблица)': 'Layer roles (table)',
    'Манифест живёт в проекте, а проекта нет.': 'The manifest lives in a project, and there is no project.',
    'В проекте нет слоёв.': 'The project holds no layers.',
    'из манифеста': 'from the manifest',
    'по имени слоя': 'by the layer name',
    'не распознано': 'not recognized',
    "Записано ролей: %d. Чужие роли из манифеста сохранены. Манифест общий, и вычищать незнакомое значит мешать соседним модулям.": 'Roles written: %d. Foreign roles from the manifest are kept: it is shared, and clearing out the unfamiliar means breaking the work of neighbours.',
    "Запись выключена. Таблица выдана на проверку, проект не изменён.": 'Writing is off: the table is produced for checking, the project is untouched.',
    "Слоёв просмотрено %d: из манифеста %d, из файла поверхности %d, угадано по имени %d, не распознано %d. Догадка по имени это подсказка, а не решение. Имя слоя ничего не гарантирует. Роль из файла поставил инструмент, который эту поверхность сделал.": 'Layers examined %d: from the manifest %d, from the surface file %d, guessed by name %d, not recognized %d. A guess by name is a hint rather than a decision: the name of a layer guarantees nothing. A role taken from the file was set by the tool that built that surface.',
    'Роли слоёв': 'Layer roles',
    '5.06 Складчатость поверхности': '5.06 Folding of a surface',
    "Считает, насколько поверхность смята, по разбросу отметок вокруг местного наклона.\n\n**Складчатость мерится по поверхности, а не по мощности.** Цилиндрическая складка с постоянной истинной мощностью существует и по мощности невидима. Тело изгибается, не меняя толщины.\n\n**Прямая дисперсия отметок не годится.** На общем наклоне она велика всюду, и спокойный склон получает ту же оценку, что смятая зона. Поэтому в каждом окне подгоняется плоскость и считается разброс остатков вокруг неё. Наклон уходит, извилистость остаётся. Тренд именно линейный, квадратичный вобрал бы в себя часть самой складчатости.\n\n**Одно окно ничего не решает.** Дисперсия зависит от масштаба, и правильная мера это скорость её роста с размером окна. Наклон в двойном логарифме и есть эта скорость. На спокойной поверхности он около нуля, на смятой заметно больше. Задайте несколько окон через запятую, и выйдет карта наклона.\n\n**Остаток выдаётся отдельно** и годится входом для фрактальной размерности. На детрендированной поверхности наклон вариограммы описывает извилистость, а не общее падение слоя.\n\nМощность из базы остаётся вторым, независимым признаком складчатости. Она вскрытая, а не истинная, и на крыле растёт тем сильнее, чем круче залегание. Два разных измерения, сходящихся в одном месте, надёжнее одного.": 'Computes how crumpled a surface is, from the spread of elevations around the local slope.\n\n**Folding is measured on the surface rather than on the thickness.** A cylindrical fold with a constant true thickness exists and is invisible in the thickness altogether: the body bends without changing its thickness.\n\n**A plain variance of elevations will not do.** On a general slope it is large everywhere, and a quiet hillside gets the same score as a crumpled zone. Therefore a plane is fitted in every window and the spread of the residuals around it is computed: the slope goes, the sinuosity remains. The trend is linear on purpose, a quadratic one would absorb part of the folding itself.\n\n**One window decides nothing.** The variance depends on scale, and the proper measure is the rate of its growth with the size of the window. The slope in a double logarithm is that rate: on a quiet surface it is about zero, on a crumpled one noticeably larger. Give several windows separated by commas and a map of the slope comes out.\n\n**The residual is produced separately** and serves as an input for the fractal dimension: on a detrended surface the slope of the variogram describes the sinuosity rather than the general dip of the bed.\n\nThe thickness from the database stays a second, independent sign of folding: it is the penetrated thickness rather than the true one, and on a limb it grows the more steeply the steeper the dip. Two different measurements meeting in one place are more reliable than one.',
    'Поверхность (кровля тела)': 'Surface (roof of a body)',
    'Окно, м': 'Window, m',
    'Окна для наклона по масштабу, м через запятую': 'Windows for the slope by scale, m separated by commas',
    'Дисперсия со снятым наклоном, м²': 'Variance with the slope removed, m2',
    'Наклон по масштабу': 'Slope by scale',
    'Остаток поверхности (для 7.01)': 'Residual of the surface (for 7.01)',
    'Окно %.0f м это %d ячеек при размере ячейки %.1f м.': 'A window of %.0f m is %d cells at a cell size of %.1f m.',
    'Складчатость (дисперсия)': 'Folding (variance)',
    "Дисперсия от %.3g до %.3g м², медиана %.3g. Спокойная поверхность даёт около нуля. Наклон снят подгонкой плоскости, и остаётся только извилистость.": 'The variance runs from %.3g to %.3g m2, median %.3g. A quiet surface gives about zero: the slope is removed by fitting a plane, and only the sinuosity remains.',
    'Складчатость (наклон по масштабу)': 'Folding (slope by scale)',
    'Наклон по масштабу считался по окнам %s ячеек: от %.2f до %.2f, медиана %.2f. Около нуля означает, что разброс не растёт с масштабом, то есть поверхность спокойна.': 'The slope by scale was computed over windows of %s cells: from %.2f to %.2f, median %.2f. About zero means the spread does not grow with scale, that is the surface is quiet.',
    "Окон для наклона меньше двух, карта наклона не строится. Одно окно о складчатости не говорит, потому что дисперсия зависит от масштаба.": 'Fewer than two windows for the slope: the map of the slope is not built. A single window says nothing about folding, because the variance depends on scale.',
    'Остаток поверхности': 'Residual of the surface',
    'Уровни по створам на карте (для 6.09)': 'Levels at the sections on the map (for 6.09)',
    'Уровни по створам на карте': 'Levels at the sections on the map',
    "Слой уровней лежит вне охвата поверхности. Похоже, подан чертёжный слой уровней. У него по горизонтали расстояние вдоль створа, а не координата на карте. Возьмите выход «Уровни по створам на карте» из 6.08.": 'The layer of levels lies outside the extent of the surface. It looks like the drawing layer of levels has been supplied: along its horizontal axis runs the distance along the section rather than a map coordinate. Take the output "Levels at the sections on the map" from 6.08.',
    'Створы на карте (для расхода по кривой)': 'Sections on the map (for a discharge along the curve)',
    'Створ «%s»: расход %.4g вне кривой, створ пропущен.': 'Section "%s": the discharge %.4g is outside the curve, the section is skipped.',
    "Расход %.4g м³/с разнесён по %d створам обратным ходом по готовой кривой, пропущено %d. Поверхность воды поднята по ним, пересобирать кривую не потребовалось.": 'The discharge of %.4g m3/s is spread over %d sections backwards along the curve already computed, %d skipped. The water surface is raised from them: there was no need to rebuild the curve.',
    "Расход вне кривой на всех створах. Уровень нельзя найти, не считая кривую заново.": 'The discharge is outside the curve at every section: the level cannot be found without computing the curve anew.',
    'Разломы (линии, барьеры влияния)': 'Faults (lines, barriers of influence)',
    'Амплитуда разлома, единицы значения': 'Fault throw, units of the value',
    'Разломы (линии, разрыв поверхности)': 'Faults (lines, break of the surface)',
    "Разломов подано %d, звеньев %d, перекрытых рёбер сетки %d. Ребро между соседними узлами, пересечённое линией, из шаблона выпадает, и поверхность вдоль разлома рвётся. В полосе шириной два узла вдоль линии работает мембрана. Тринадцатиточечный шаблон кривизны дотягивается на две ячейки и перешагнул бы разрыв.": 'Faults supplied %d, segments %d, blocked grid edges %d. An edge between neighbouring nodes crossed by the line drops out of the stencil, and the surface breaks along the fault. Within a band two nodes wide along the line a membrane is used: the thirteen-point curvature stencil reaches two cells out and would step over the break.',
    'Разлом (демо)': 'Fault (demo)',
    'Разлом с амплитудой %.3g: значения сдвинуты по одну сторону от линии. Линия не доходит до краёв площади, и выше её конца поверхность обязана смыкаться.': 'A fault with a throw of %.3g: the values are shifted on one side of the line. The line does not reach the edges of the area, and above its end the surface must close up.',
    "Разломов подано %d, звеньев %d. Замер за разломом в выборку не идёт, и поверхность вдоль линии рвётся. Разлом проверяется точной геометрией, в сетку он не переводится, поэтому пустых ячеек вдоль линии не возникает. По видимости отбираются только соседи. Ковариации между самими замерами остаются евклидовыми, иначе система потеряет положительную определённость.": 'Faults supplied %d, segments %d. A measurement behind a fault does not enter the sample, and the surface breaks along the line. The fault is tested by exact geometry and is never turned into cells, so no empty cells appear along the line. Only the neighbours are selected by visibility: the covariances between the measurements themselves stay Euclidean, otherwise the system would lose positive definiteness.',
    "Наименьшая толщина полигона, ячеек (0 = не отсекать)": 'Smallest polygon thickness, cells (0 = do not cut off)',
    'Отброшено полос тоньше %.3g: %d. Такой полигон не возникает из склона, он только из скачка между соседними ячейками - у разлома, обрыва или края области.': 'Strips thinner than %.3g dropped: %d. Such a polygon does not arise from a slope, only from a jump between neighbouring cells - at a fault, a cliff or the edge of the area.',
    'Разломы (линии, разрыв изолиний)': 'Faults (lines, break of isolines)',
    'Разрез изолиний линиями разломов…': 'Splitting the isolines by the fault lines…',
    "Разломы поданы. Изолинии режутся по линии, и граница поясов идёт точно по ней. Разрыв живёт в векторной части, поэтому ступенек по ячейкам не будет.": 'Faults are supplied: the isolines are split along the line and the boundary of the belts runs exactly along it. The break lives in the vector part, so there will be no steps by cells.',
    'Зона складки (демо)': 'Fold zone (demo)',
    'Поверхность растворения (демо)': 'Dissolution surface (demo)',
    'Справочник пластов (демо-пачка)': 'Bed reference (demo stack)',
    'Демо-пачка': 'Demo stack',
    'гриды здесь недействительны': 'the grids are void here',
    'Нужна метрическая система координат.': 'A metric coordinate system is required.',
    'Складка в середине площади: %.0f м поперёк, %.0f м вдоль простирания. У её замка один пласт вскрывается трижды, соседний дважды - там z(x, y) не существует, и гриды в этом месте неверны по построению.': 'The fold sits in the middle of the area: %.0f m across and %.0f m along the strike. At its hinge one bed is penetrated three times and its neighbour twice - z(x, y) does not exist there, and the grids in that place are wrong by construction.',
    'Скважин %d, из них %d вскрывают пласт больше одного раза. Номер вскрытия лежит в поле entry.': '%d boreholes, of which %d penetrate a bed more than once. The number of the penetration is in the entry field.',
    'Купол со срезанной верхушкой в стороне от складки: зеркало растворения на отметке %.0f м. Пласт сведён к нулю на %.1f га, оборван зеркалом на %.1f га. Срез переносится сверху вниз по всей пачке: каждая поверхность опускается до зеркала, если оказалась выше. Над сводом верхний пласт ложится на зеркало с нулевой мощностью, следующий обрывается. На краю среза мощность сходит к нулю и выглядит выклиниванием - различает их совпадение кровли с поверхностью растворения.': 'A salt dome with a dissolved top stands aside from the fold: the dissolution mirror is at %.0f m. A bed is brought to zero over %.1f ha and truncated by the mirror over %.1f ha. The cut is carried from the top down through the whole stack: every surface drops to the mirror if it went above it. Over the crest the upper bed lies on the mirror with zero thickness, the next one is truncated. At the edge of the cut the thickness goes to zero and looks like a pinch-out - what tells them apart is the roof lying on the dissolution surface.',
    "Строит учебную пачку из трёх пластов со сложной геологией: выклинивание, лежачая складка с опрокинутым залеганием и скважины, которые всё это вскрывают.\n\n**Главное в этом примере - складка.** У её замка вертикальная скважина пересекает один и тот же пласт трижды: в горизонтальном крыле, в верхней дуге и в нижней. Соседний пласт вскрывается дважды. Значит над точкой в плане оказывается несколько кровель, и z(x, y) перестаёт существовать как функция. Никакая плотность сети этого не исправит. Дело не в разрешении, а в непригодности представления.\n\n**Гриды строятся по первому сверху вскрытию** - ровно так, как их собрал бы человек, не заметивший опрокидывания. В зоне складки они неверны по построению, и это нарочно: 5.01 на них обязана показать перехлёст и отрицательные мощности. Вне складки пачка обычная и согласованная.\n\n**Выклинивание** задано отдельно: мощность нижнего пласта сводится к нулю сглаженной ступенью между двумя границами. Границы выдаются линиями - тем самым входом, который нужен для построения тренда мощности.\n\n**Купол со срезанной верхушкой** стоит в стороне от складки. Купол поднимает пачку целиком, а поверхность растворения срезает поднятое сверху, и срезается не один пласт, а вся пачка вниз до глубины растворения. Срез переносится проходом сверху вниз: поверхность, оказавшаяся выше зеркала, опускается на него. Верхний пласт над сводом ложится на зеркало с нулевой мощностью, следующий обрывается. Пласт не выбрасывается в nodata сознательно: выброшенный обрывался бы на разрезе отвесной стенкой по границе ячейки, и чертёж шёл бы ступенями. Со сведением к нулю полоса сходит на зеркале клином. На краю среза мощность сходит к нулю и выглядит как выклинивание - отличает их то, что оборванная кровля лежит на поверхности растворения.\n\n**Колонка доведена до дневной поверхности.** Ниже зеркала лежат покровная соль ПКС и промышленные пласты, выше - СМТ, ТКТ и верхняя толща, заполняющая промежуток до рельефа. Подошва водоносных горизонтов взята по кровле СМТ, и отсюда же считается водозащитная толща: от кровли первого промышленного пласта до воды. Над куполом она тоньше всего, потому что соль там растворена, и это ровно та карта, ради которой такие модели и строят.\n\nМодель бурения описывает соляную часть: надсолевые толщи заданы поверхностями, а не интервалами по стволу.\n\nВыходы: четырнадцать растров кровель и подошв всей колонки, мощность водозащитной толщи, устья и интервалы модели бурения, границы выклинивания, контур зоны складки и справочник пластов. Всё детерминировано: одни параметры дают одну и ту же пачку.": 'Builds a teaching stack of three beds with awkward geology: a pinch-out, a recumbent fold with overturned bedding, and boreholes that penetrate all of it.\n\n**The fold is the point of this example.** At its hinge a vertical borehole crosses one and the same bed three times: in the horizontal limb, in the upper arc and in the lower one. The neighbouring bed is penetrated twice. So above a point in plan there are several roofs, and z(x, y) ceases to exist as a function. No density of the network will fix that: the matter is not the resolution but the unfitness of the representation.\n\n**The grids are built from the first penetration from the top** - exactly as a person would assemble them without noticing the overturning. In the fold zone they are wrong by construction, and that is deliberate: 5.01 must show overlaps and negative thicknesses on them. Outside the fold the stack is ordinary and consistent.\n\n**The pinch-out** is set separately: the thickness of the lower bed is brought to zero by a smoothed step between two boundaries. The boundaries are produced as lines - the very input needed to build a thickness trend.\n\n**A salt dome with a dissolved top** stands aside from the fold. The dome lifts the whole stack, the dissolution surface cuts away what has been lifted, and it is not one bed that is cut but the whole stack down to the depth of dissolution. The cut is carried from the top down: a surface that went above the mirror is lowered onto it. Over the crest the upper bed lies on the mirror with zero thickness, the next one is truncated. A bed is deliberately not thrown into nodata: a discarded bed would end on the section as a vertical wall along a cell edge, and the drawing would go in steps. Brought to zero, the band closes on the mirror as a wedge. At the edge of the cut the thickness goes to zero and looks like a pinch-out - what tells them apart is the truncated roof lying on the dissolution surface.\n\n**The column reaches the ground surface.** Below the mirror lie the cover salt PKS and the industrial beds, above it the SMT, the TKT and the upper unit filling the gap up to the relief. The base of the aquifers is taken at the roof of the SMT, and the water-protective thickness is measured from there: from the roof of the first industrial bed up to the water. Above the dome it is thinnest, because the salt there is dissolved, and that is exactly the map such models are built for.\n\nThe drilling model describes the salt part: the units above the mirror are given as surfaces, not as intervals along the hole.\n\nOutputs: fourteen rasters of roofs and floors for the whole column, the water-protective thickness, the collars and intervals of a drilling model, the pinch-out boundaries, the outline of the fold zone and a bed reference. Everything is deterministic: the same parameters give the same stack.',
    '7.01 Фрактальная размерность': '7.01 Fractal dimension',
    '7.02 Box-counting маски': '7.02 Box-counting of masks',
    '7.03 Размерность линий и границ': '7.03 Dimension of lines and boundaries',
    '7.04 Размерность Минковского (векторы)': '7.04 Minkowski dimension (vectors)',
    '7.05 Пример для фракталов (демо)': '7.05 Example for fractals (demo)',
    'Создаёт точечный слой геофизических профилей электроразведки для обучения и проверки инструментов без реальных данных. Несколько параллельных профилей с пикетами, вдоль которых заданы кажущееся сопротивление ρк (Ом·м) и потенциал естественного поля ЕП (мВ).\n\nВ данные заложена низкоомная аномалия - обводнённая или замещённая зона, где ρк проваливается с фоновых десятков Ом·м до единиц, а ЕП даёт отрицательный минимум. Аномалия вытянута поперёк профилей, поэтому проявляется при интерполяции ρк изолиниями: точки -> 2D Kriging по полю rho_k -> карта сопротивления -> изолинии, оконтуривающие аномалию.\n\nОбласть задаётся экстентом. Фоновое и минимальное ρк, амплитуду ЕП и шум можно изменить в разделе «Дополнительно».\n\nПоля результата: profile (номер профиля), picket_m (пикет в метрах от начала профиля), pk (метка ПК), rho_k (ρк, Ом·м), sp (ЕП, мВ).':
        'Creates a point layer of electrical-prospecting geophysical profiles for learning and testing the tools without real data. Several parallel profiles with pickets carrying apparent resistivity rho_k (Ohm*m) and self-potential SP (mV).\n\nThe data contains a low-resistivity anomaly - a water-bearing or replaced zone where rho_k drops from a background of tens of Ohm*m to units, and SP shows a negative minimum. The anomaly is elongated across the profiles, so it shows up when rho_k is interpolated into isolines: points -> 2D Kriging on rho_k -> a resistivity map -> isolines outlining the anomaly.\n\nThe area is set by an extent. The background and minimum rho_k, the SP amplitude and the noise can be changed under Advanced.\n\nOutput fields: profile (profile number), picket_m (picket in metres from the profile start), pk (a ПК label), rho_k (rho_k, Ohm*m), sp (SP, mV).',
    '1.11 Пример геофизических профилей (демо)': "1.11 Example geophysical profiles (demo)",
    'ρк, Ом·м': 'rho_k, Ohm*m',
    'Амплитуда аномалии ЕП, мВ (обычно < 0)': 'SP anomaly amplitude, mV (usually < 0)',
    'Геофизические профили': 'Geophysical profiles',
    'Геофизические профили (демо)': 'Geophysical profiles (demo)',
    'ЕП, мВ': 'SP, mV',
    'Интерполируйте поле rho_k инструментом 1.01 2D Kriging и постройте изолинии - низкоомная аномалия оконтурится.':
        'Interpolate the rho_k field with tool 1.01 2D Kriging and build isolines - the low-resistivity anomaly will be outlined.',
    'Минимальное ρк в аномалии, Ом·м': 'Minimum rho_k in the anomaly, Ohm*m',
    'Не задан охват.': 'No extent set.',
    'Не создан слой результата.': 'Output layer not created.',
    'Пикет (ПК)': 'Picket (PK)',
    'Пикет, м': 'Picket, m',
    'Профилей: %d, точек: %d. ρк от %.4g до %.4g Ом·м, ЕП от %.1f до %.1f мВ.':
        'Profiles: %d, points: %d. rho_k from %.4g to %.4g Ohm*m, SP from %.1f to %.1f mV.',
    'Профиль': 'Profile',
    'Фоновое ρк, Ом·м': 'Background rho_k, Ohm*m',
    'Количество профилей': 'Number of profiles',
    'Шаг пикетов, м': 'Picket step, m',
    'Шум ρк (доля, лог-масштаб)': 'rho_k noise (fraction, log scale)',
    'Создаёт точечный слой геофизических профилей для обучения и проверки инструментов без реальных данных. Параллельные профили с пикетами. Два режима.\n\nЭлектроразведка: кажущееся сопротивление ρк (Ом·м), потенциал естественного поля ЕП (мВ) и вызванная поляризация ВП (мВ/В). Заложена низкоомная аномалия компактным пятном (обводнение или замещение), а не полосой, поэтому профили не синхронны. ρк проваливается с фоновых десятков Ом·м до единиц, ЕП даёт отрицательный минимум. Поле rho_k интерполируется 2D Kriging или минимальной кривизной, аномалия оконтуривается изолиниями.\n\nОседания (мульда): оседание (мм) в виде мульды сдвижения над отработанной площадью, по нескольким турам. По одним пикетам можно посчитать разность между турами.\n\nВо всех режимах добавлены отметка z (м) и истинное значение без шума для проверки точности интерполяции против эталона. Диапазоны и число туров меняются в разделе «Дополнительно».\n\nПоля электроразведки: profile, picket_m, pk, z, rho_k, rho_true, sp, vp. Поля оседаний: profile, picket_m, pk, tour, z, settle, settle_true.':
        'Creates a point layer of geophysical profiles for learning and testing the tools without real data. Parallel profiles with pickets. Two modes.\n\nElectrical prospecting: apparent resistivity rho_k (Ohm*m), self-potential SP (mV) and induced polarisation IP (mV/V). A low-resistivity anomaly is embedded as a compact spot (water saturation or replacement), not a stripe, so the profiles are not synchronous. rho_k drops from a background of tens of Ohm*m to units, SP shows a negative minimum. The rho_k field is interpolated with 2D Kriging or minimum curvature, the anomaly is outlined by isolines.\n\nSubsidence (trough): settlement (mm) as a subsidence trough over a mined area, across several tours. The difference between tours at the same pickets gives the settlement rate.\n\nIn all modes a surface elevation z (m) and a noise-free true value are added, to check interpolation accuracy against a reference. Ranges and the number of tours are changed under Advanced.\n\nElectrical fields: profile, picket_m, pk, z, rho_k, rho_true, sp, vp. Subsidence fields: profile, picket_m, pk, tour, z, settle, settle_true.',
    'Интерполируйте rho_k (2D Kriging или минимальная кривизна) и постройте изолинии - аномалия-пятно оконтурится. Поле rho_true - эталон без шума для проверки точности.':
        'Interpolate rho_k (2D Kriging or minimum curvature) and build isolines - the spot anomaly will be outlined. The rho_true field is a noise-free reference for accuracy checks.',
    'Оседания: профилей %d, туров %d, точек %d. Мульда до %.1f мм. Разность settle между турами по одним пикетам даёт скорость оседания.':
        'Subsidence: %d profiles, %d tours, %d points. Trough down to %.1f mm. The settle difference between tours at the same pickets gives the settlement rate.',
    'Электроразведка: профилей %d, точек %d. ρк %.4g..%.4g Ом·м, ЕП %.1f..%.1f мВ.':
        'Electrical prospecting: %d profiles, %d points. rho_k %.4g..%.4g Ohm*m, SP %.1f..%.1f mV.',
    'ρк без шума, Ом·м': 'rho_k without noise, Ohm*m',
    'Амплитуда аномалии ВП, мВ/В': 'IP anomaly amplitude, mV/V',
    'ВП, мВ/В': 'IP, mV/V',
    'Максимальное оседание (мульда), мм': 'Maximum subsidence (trough), mm',
    'Оседание без шума, мм': 'Subsidence without noise, mm',
    'Оседание, мм': 'Subsidence, mm',
    'Оседания (мульда)': 'Subsidence (trough)',
    'Отметка z, м': 'Elevation z, m',
    'Отметка поверхности: амплитуда, м': 'Surface elevation: amplitude, m',
    'Отметка поверхности: база, м': 'Surface elevation: base, m',
    'Тур': 'Tour',
    'Количество туров (для оседаний)': 'Number of tours (for subsidence)',
    'Электроразведка (ρк, ЕП, ВП)': 'Electrical prospecting (rho_k, SP, IP)',
    'Знак оседания': 'Subsidence sign',
    'Вниз (отрицательное)': 'Down (negative)',
    'Величина (положительное)': 'Magnitude (positive)',
    'Профили оседаний (мульда, туров: %d)': 'Subsidence profiles (trough, tours: %d)',
    'Профили электроразведки (ρк, ЕП, ВП)': 'Electrical-prospecting profiles (rho_k, SP, IP)',
    'Скважины разреза (демо)': 'Section wells (demo)',
    'Устья скважин collar (модель бурения)': 'Borehole collars (drilling model)',
    '4.02 Скважины на разрезе (модель бурения)': '4.02 Boreholes on sections (drilling model)',
    'Не нашлось поле «%s» (%s): задайте его в дополнительных параметрах.': 'Field \'%s\' (%s) was not found: set it in the advanced parameters.',
    'Поля: collar (%s), interval (%s).': 'Fields: collar (%s), interval (%s).',
    '(без кода)': '(no code)',
    'прочее': 'other',
    'Интервалы скважин interval (таблица)': 'Borehole intervals (table)',
    'Устья collar (демо)': 'Collars (demo)',
    'Устьев принято %d из %d, интервалов %d из %d.': 'Collars accepted %d of %d, intervals %d of %d.',
    'Пропущено: %s.': 'Skipped: %s.',
    'Принято с оговоркой: %s.': 'Accepted with a note: %s.',
    'устьев без hole_id: %d': 'collars without hole_id: %d',
    'устьев без отметки z: %d': 'collars without elevation z: %d',
    'устьев без координат: %d': 'collars without coordinates: %d',
    'повторов hole_id (взято первое): %d': 'duplicate hole_id (first kept): %d',
    'устьев без забоя eoh: %d': 'collars without eoh: %d',
    'интервалов без hole_id: %d': 'intervals without hole_id: %d',
    'интервалов с пустыми глубинами: %d': 'intervals with empty depths: %d',
    'интервалов нулевой длины: %d': 'zero-length intervals: %d',
    'интервалов без устья: %d': 'intervals without a collar: %d',
    'переставлено from и to: %d': 'from and to swapped: %d',
    'интервалов без кода: %d': 'intervals without a code: %d',
    'интервалов за забоем (как есть): %d': 'intervals beyond eoh (as is): %d',
    'перехлёстов (как есть): %d': 'overlaps (as is): %d',
    'разрывов между интервалами (как есть): %d': 'gaps between intervals (as is): %d',
    '4.11 Выноска скважин на разрез (модель бурения)': '4.11 Drillholes on sections (drilling model)',
    'Вынесено колонок %d (интервалов %d) на %d разрезов.': 'Placed %d columns (%d intervals) on %d sections.',
    'Интервалы скважин (3D)': 'Borehole intervals (3D)',
    'Интервалы скважин (interval, таблица)': 'Borehole intervals (interval, table)',
    'Интервалы скважин (чертёж)': 'Borehole intervals (drawing)',
    'Не заданы обязательные поля модели (hole_id, z, from, to).': 'Required model fields are not set (hole_id, z, from, to).',
    "Ни одна скважина не попала в коридор ни одного разреза. Ближайшее устье названо в журнале выше. Если удаление в разы больше коридора, линии и устья лежат в разных местах, если немного больше - расширьте коридор.": 'No borehole fell within the corridor of any section. The nearest collar is in the log above: if the distance exceeds the corridor manyfold, the lines and collars live in different places, if only slightly - widen the corridor.',
    'СК устьев %s переведена в СК определения %s.': 'Collar CRS %s reprojected to the definition CRS %s.',
    'Первое устье: %.2f, %.2f.': 'First collar: %.2f, %.2f.',
    'Ближайшее устье в %.1f ед. карты.': 'Nearest collar at %.1f map units.',
    "Ни одна скважина не собралась. Проверьте hole_id и глубины.": 'No borehole assembled: check hole_id and depths.',
    'Нужны устья collar и таблица интервалов interval.': 'Collars and an interval table are needed.',
    'Поле глубины забоя (обычно eoh)': 'End of hole depth field (usually eoh)',
    'Поле подписи устья (по умолчанию number)': 'Collar label field (number by default)',
    'Обрезать интервалы по рамке чертежа (zmin и zmax)': 'Clip intervals by the drawing frame (zmin and zmax)',
    'Допуск обрезки, ед. отметки': 'Clipping tolerance, elevation units',
    'Чертёж разреза (полигоны из 4.01, для обрезки)': 'Section drawing (polygons from 4.01, for clipping)',
    'Обрезка по чертежу разреза включена.': 'Clipping by the section drawing is on.',
    'Рамка: интервалов подрезано %d, за рамкой %d, скважин целиком за рамкой %d.': 'Frame: %d intervals trimmed, %d beyond the frame, %d boreholes entirely beyond the frame.',
    'Поле идентификатора скважины, устья (обычно hole_id)': 'Borehole id field, collars (usually hole_id)',
    'Поле идентификатора скважины, интервалы (обычно hole_id)': 'Borehole id field, intervals (usually hole_id)',
    'Поле кода пласта, чем красим (обычно code)': 'Bed code field, what we colour by (usually code)',
    'Поле конца интервала (обычно to)': 'Interval end field (usually to)',
    'Поле начала интервала (обычно from)': 'Interval start field (usually from)',
    'Поле отметки устья (обычно z)': 'Collar elevation field (usually z)',
    # сообщения чистых модулей и подписи, найденные проверкой кириллицы
    # в английском интерфейсе (5.13.46)
    '%s %.1f га': '%s %.1f ha',
    '%s (подошва)': '%s (floor)',
    '%s (правка)': '%s (corrected)',
    '%s: мощность от %.2f до %.2f м, выклинивание %.0f м2, отрицательная мощность %.0f м2%s': '%s: thickness from %.2f to %.2f m, pinch-out %.0f m2, negative thickness %.0f m2%s',
    '%s: наименьший зазор %.2f м, перехлёст %.0f м2': '%s: smallest gap %.2f m, overlap %.0f m2',
    ', известное опрокидывание %.0f м2': ', known overturn %.0f m2',
    'Civil 3D пишет футы двух видов, международный и геодезический.': 'Civil 3D writes two kinds of feet, international and US survey.',
    'Civil 3D, режим выгрузки «Points Only».': 'Civil 3D, «Points Only» export mode.',
    'CoordinateSystem в схеме необязателен.': 'CoordinateSystem is optional in the schema.',
    'Epsilon не может быть отрицательным.': 'Epsilon cannot be negative.',
    'GEDTM30: высоты приведены к метрам.': 'GEDTM30: elevations converted to metres.',
    'H, м': 'H, m',
    'L, м': 'L, m',
    'Mapzen: уровень {}, пиксель на местности {:.1f} м, плиток {}.': 'Mapzen: zoom level {}, ground pixel {:.1f} m, tiles {}.',
    'Q, м³/с': 'Q, m3/s',
    'Trimble Business Center выгружает трассу поверхностью по бровкам.': 'Trimble Business Center exports an alignment as a surface of breaklines.',
    'fit поддерживает только модели 0/1/2 (sph/exp/gauss)': 'fit supports only models 0/1/2 (sph/exp/gauss)',
    'segment_azimuths ждёт список вершин (x, y), а не геометрию': 'segment_azimuths expects a list of (x, y) vertices, not a geometry',
    'В файле больше одного корневого элемента': 'The file has more than one root element',
    'В файле не указана система координат, слои получат систему проекта. Проверьте её до работы с результатом': 'The file does not state a coordinate system, the layers get the project one. Check it before working with the result',
    'В файле не указаны единицы измерения, числа взяты как есть. Если файл в футах, отметки и длины окажутся втрое меньше': 'The file does not state the units, the numbers are taken as they are. If the file is in feet, elevations and lengths come out three times too small',
    'В файле объявлены сущности XML. Такие файлы не читаются: раскрытие сущностей это известный способ раздуть разбор до отказа машины': 'The file declares XML entities. Such files are not read: entity expansion is a known way to blow up parsing until the machine fails',
    'Встречается у выгрузок, собранных вручную.': 'Found in exports assembled by hand.',
    'Высота записана в Z геометрии: %d линий, поле %s.': 'Elevation written into the geometry Z: %d lines, field %s.',
    'Доля области работ должна быть от 0.05 до 0.9.': 'The work area share must be from 0.05 to 0.9.',
    'Достигнут предел {} проходов, результат может быть неполным на очень сложном рельефе.': 'The limit of {} passes was reached, the result may be incomplete on very complex terrain.',
    'Единица измерения «%s» неизвестна, пересчёт не выполнен': 'Unit «%s» is unknown, no conversion done',
    'Заполнение сошлось, проходов: {}.': 'Depression filling converged, passes: {}.',
    'Запрос к {}': 'Request to {}',
    'Источник: GEDTM30 (единый COG, bare-earth).': 'Source: GEDTM30 (single COG, bare earth).',
    'Каменная соль замещения': 'Replacement rock salt',
    'Кодировка файла не распознана': 'The file encoding is not recognised',
    'Корневой элемент «%s», а ожидался LandXML': 'The root element is «%s», LandXML was expected',
    'Кривая без центра заменена хордой: по координатам начала и конца дуга не восстанавливается': 'A curve without a centre was replaced by a chord: the arc cannot be restored from the start and end coordinates',
    'Лишний закрывающий тег XML: %s': 'Extra closing XML tag: %s',
    'Маска должна быть по форме растра.': 'The mask must have the shape of the raster.',
    'Матрица меток не совпадает с матрицей разностей.': 'The label matrix does not match the difference matrix.',
    'Минимальная трасса по схеме.': 'The minimal alignment by the schema.',
    'Минимальный размер демо-рельефа 20x20 ячеек.': 'The demo relief must be at least 20x20 cells.',
    'Найдено в бакете: {} из {}': 'Found in the bucket: {} of {}',
    'Написание из выгрузок съёмочных программ.': 'The form written by survey programs.',
    'Не выбран ни один слой топоосновы.': 'No base topography layer is selected.',
    'Не удалось открыть COG GEDTM30. Проверьте соединение и прокси, либо источник временно недоступен.': 'Could not open the GEDTM30 COG. Check the connection and proxy, or the source is temporarily unavailable.',
    'Не удалось открыть ни одной плитки GLO-30. Либо нет доступа к сети (проверьте соединение и прокси), либо рамка целиком лежит в океане.': 'Could not open a single GLO-30 tile. Either there is no network access (check the connection and proxy) or the extent lies entirely in the ocean.',
    'Не удалось открыть ни одной плитки Mapzen. Проверьте соединение и прокси: плитки читаются с s3.amazonaws.com.': 'Could not open a single Mapzen tile. Check the connection and proxy: tiles are read from s3.amazonaws.com.',
    'Не удалось прочитать COG GEDTM30 (unscale).': 'Could not read the GEDTM30 COG (unscale).',
    'Не удалось прочитать COG GEDTM30 (unscale): {}': 'Could not read the GEDTM30 COG (unscale): {}',
    'Не удалось собрать VRT-мозаику Mapzen.': 'Could not build the Mapzen VRT mosaic.',
    'Не удалось собрать VRT-мозаику из плиток.': 'Could not build the VRT mosaic of tiles.',
    'Не удалось спроецировать рамку в целевую СК. Проверьте, что рамка попадает в область действия выбранной СК.': 'Could not project the extent into the target CRS. Check that the extent falls within the area of use of the chosen CRS.',
    'Неизвестный пример: %s': 'Unknown example: %s',
    'Неизвестный способ снятия тренда: %r': 'Unknown detrending method: %r',
    'Нет ни одной точки.': 'There are no points.',
    'Ожидается двумерный грид не меньше 2x2.': 'A two-dimensional grid of at least 2x2 is expected.',
    'Открыто плиток: {} из {}': 'Tiles opened: {} of {}',
    'Охват пуст.': 'The extent is empty.',
    'ПК%d': 'PK%d',
    'ПК%d+%02d': 'PK%d+%02d',
    'Перепроецирование не удалось. Проверьте доступ к сети: варп читает данные источника по HTTP.': 'Reprojection failed. Check network access: the warp reads the source data over HTTP.',
    'Переходные кривые пишут все дорожные программы, формы записи разные.': 'All road design programs write transition curves, in different forms.',
    'Переходных': 'Transition',
    'Переходных кривых заменено хордой: %d. Длина трассы на них занижена': 'Transition curves replaced by a chord: %d. The alignment length is understated on them',
    'Плиток по рамке: {}': 'Tiles in the extent: {}',
    'Поверхности разного размера, приведите к одной сетке.': 'The surfaces differ in size, bring them to one grid.',
    'Поверхность «%s» - отброшено граней со ссылкой на неизвестную точку: %d': 'Surface «%s» - faces dropped that refer to an unknown point: %d',
    'Поверхность «%s» задана только бровками, точек и граней в файле нет. Бровки прочитаны линиями: %d. Поверхность не создана': 'Surface «%s» is given by breaklines only, the file has no points or faces. Breaklines read as lines: %d. The surface is not created',
    'Поверхность «%s» задана точками без граней, триангуляции в файле нет. Стройте её отдельно по этим точкам': 'Surface «%s» is given by points without faces, the file has no triangulation. Build it separately from these points',
    'Поверхность «%s» пуста, точек в файле нет. Поверхность не создана': 'Surface «%s» is empty, the file has no points. The surface is not created',
    'Подробная ЦМР не выходит за маску врезки: полосы перекрытия нет, поправка по высоте не снята. Расширьте маску внутрь участка или задайте буфер по данным съёмки.': 'The detailed DEM does not extend beyond the graft mask: there is no overlap band, the height correction was not taken. Widen the mask into the area or set a buffer by the survey data.',
    'Поле высоты %s не найдено, Z не записан.': 'Elevation field %s not found, Z not written.',
    'Порядок в схеме не закреплён, поэтому в чтении есть переключатель.': 'The schema does not fix the order, so reading has a switch.',
    'Пустая рамка: проверьте координаты.': 'Empty extent: check the coordinates.',
    'Пустое имя тега XML': 'Empty XML tag name',
    'Размер начальной решётки должен быть по числу осей.': 'The initial lattice size must match the number of axes.',
    'Размер ячейки должен быть больше нуля.': 'The cell size must be greater than zero.',
    'Размерности lo, hi и n должны совпадать.': 'The dimensions of lo, hi and n must match.',
    'Рамка {:.2f} кв. градуса при пределе {:.2f}. Публичные серверы Overpass не любят большие запросы. Уменьшите рамку или поднимите предел в параметрах.': 'The extent is {:.2f} square degrees with a limit of {:.2f}. Public Overpass servers dislike large requests. Reduce the extent or raise the limit in the parameters.',
    'Рамка велика для ячейки {:.1f} м: взят уровень {} вместо {}, пиксель источника {:.1f} м. Для полной подробности уменьшите рамку.': 'The extent is large for a {:.1f} m cell: zoom level {} taken instead of {}, source pixel {:.1f} m. Reduce the extent for full detail.',
    'Рамка вырождается в выбранной СК (нулевой габарит). Выберите СК, подходящую для этой территории, или оставьте целевую СК пустой (тогда возьмётся UTM по центру).': 'The extent degenerates in the chosen CRS (zero size). Choose a CRS suited to this territory, or leave the target CRS empty (UTM at the centre is then taken).',
    'Рамка выходит за пределы EPSG:4326. Рамка через антимеридиан не поддерживается.': 'The extent goes beyond EPSG:4326. An extent across the antimeridian is not supported.',
    'Рамка не пересекается с покрытием GEDTM30.': 'The extent does not intersect the GEDTM30 coverage.',
    'Рамка требует {} плиток при пределе {}. Уменьшите рамку или поднимите предел в параметрах.': 'The extent needs {} tiles with a limit of {}. Reduce the extent or raise the limit in the parameters.',
    'Расчёт прерван: %s\n\nПодробности в журнале:\n%s': 'Calculation stopped: %s\n\nDetails in the log:\n%s',
    'Решётка должна иметь хотя бы одну ячейку.': 'The lattice must have at least one cell.',
    'Сервер не ответил: {}': 'The server did not respond: {}',
    'Серверы Overpass недоступны или отклонили запрос ({}). Проверьте сеть, уменьшите рамку или повторите позже: публичные серверы имеют лимиты нагрузки.': 'Overpass servers are unavailable or refused the request ({}). Check the network, reduce the extent or try later: public servers have load limits.',
    'Сильвинит': 'Sylvinite',
    'Слишком глубокая вложенность XML': 'XML nesting is too deep',
    'Схема LandXML 1.2, базовое написание.': 'LandXML 1.2 schema, basic form.',
    'Тег XML закрыт не тем именем: открыт %s, закрыт %s': 'XML tag closed with a different name: opened %s, closed %s',
    'Точки должны быть массивом (m, ndim).': 'Points must be an (m, ndim) array.',
    'УВ %.2f %s': 'WL %.2f %s',
    'УВВ%g%%': 'HWL%g%%',
    'УГ-%d': 'C-%d',
    'Файл XML оборван: тег %s не закрыт': 'The XML file is truncated: tag %s is not closed',
    'Файл не разобран как XML: корневого элемента нет': 'The file was not parsed as XML: there is no root element',
    'Файл оборван внутри CDATA': 'The file is truncated inside CDATA',
    'Файл оборван внутри комментария XML': 'The file is truncated inside an XML comment',
    'Файл оборван внутри объявления XML': 'The file is truncated inside an XML declaration',
    'Файл оборван внутри тега XML': 'The file is truncated inside an XML tag',
    'ЦМР должны быть приведены к одной сетке.': 'The DEMs must be brought to one grid.',
    'Частичное замещение кс': 'Partial replacement',
    'Число значений и точек должно совпадать.': 'The number of values and points must match.',
    'бровка поверхности «%s»': 'breakline of surface «%s»',
    'бровка слева': 'left edge',
    'в адресе нет шаблона x': 'the address has no x template',
    'в адресе нет шаблона y': 'the address has no y template',
    'в адресе нет шаблона z': 'the address has no z template',
    'в справочнике не найдены столбцы: %s': 'columns not found in the reference: %s',
    'в справочнике не нашлось пригодных строк': 'the reference has no usable rows',
    'в справочнике нет строк': 'the reference has no rows',
    'верх': 'top',
    'выше %.6g': 'above %.6g',
    'геологическая карта': 'geological map',
    'границы участков вне профиля или переставлены': 'part boundaries are outside the profile or swapped',
    'дазиметрия: вспомогательный растр пуст внутри полигона - откат на равномерное': 'dasymetry: the auxiliary raster is empty inside the polygon - falling back to uniform',
    'длина линии равна нулю': 'the line length is zero',
    'для пласта нет %s': 'the bed has no %s',
    'для уклона по цепочке нужно не меньше двух створов': 'a slope along the chain needs at least two cross-sections',
    'журнал не заведён': 'no log file',
    'канава': 'ditch',
    'кровли': 'roof',
    'кромка проезжей части': 'carriageway edge',
    'масса <= 0 или пуста: объект пропущен': 'mass <= 0 or empty: feature skipped',
    'масса <= 0 или пуста: полигон пропущен': 'mass <= 0 or empty: polygon skipped',
    'не задана система координат (crs)': 'no coordinate system set (crs)',
    'не удалось назначить группу слоя: %s': 'could not assign the layer group: %s',
    'не удалось поставить слой на загрузку: %s': 'could not queue the layer for loading: %s',
    'не удалось прочитать CSV (кодировка)': 'could not read the CSV (encoding)',
    'не удалось свернуть узел слоя: %s': 'could not collapse the layer node: %s',
    'не удалось упорядочить слои группы: %s': 'could not order the layers of the group: %s',
    'нет верха с этим значением связи': 'no top with this link value',
    'нет ни одного узла с высотой': 'there is not a single node with elevation',
    'нет низа с этим значением связи': 'no bottom with this link value',
    'ниже %.6g': 'below %.6g',
    'носитель точки вне сетки: масса потеряна': 'the point support is outside the grid: mass lost',
    'нужен хотя бы один узел с высотой: точки или изолинии': 'at least one node with elevation is needed: points or isolines',
    'нужна хотя бы одна поверхность': 'at least one surface is needed',
    'нужно минимум две вершины линии': 'the line needs at least two vertices',
    'нужно хотя бы два окна': 'at least two windows are needed',
    'нужны минимум два створа': 'at least two cross-sections are needed',
    'обнажение': 'outcrop',
    'объект вне области СК, пропущен: %s': 'feature outside the CRS area, skipped: %s',
    'окно меньше трёх ячеек': 'the window is smaller than three cells',
    'поверхность земли': 'ground surface',
    'подошвы': 'floor',
    'полигон не покрыл ни одной ячейки: масса потеряна': 'the polygon covered no cell: mass lost',
    'профиль %s: ни одной годной структуры': 'profile %s: no usable structure',
    'пустой охват': 'empty extent',
    'различается только регистр: «%s» и «%s»': 'only the case differs: «%s» and «%s»',
    'различаются только пробелами: «%s» и «%s»': 'only spaces differ: «%s» and «%s»',
    'расстояний и отметок разное число': 'distances and elevations differ in number',
    'расстояния вдоль створа обязаны не убывать': 'distances along the cross-section must not decrease',
    'сигма %.3g поднята до полуячейки %.3g': 'sigma %.3g raised to half a cell %.3g',
    'совпадают на вид, но набраны в разных раскладках: «%s» и «%s»': 'look the same but are typed in different keyboard layouts: «%s» and «%s»',
    'строка %d (%s): %s отличается от заданного в первой строке профиля (%.4g против %.4g), взято первое': 'row %d (%s): %s differs from the first row of the profile (%.4g against %.4g), the first is taken',
    'строка %d (%s): анизотропия должна быть больше нуля, взята единица': 'row %d (%s): anisotropy must be greater than zero, one is taken',
    'строка %d (%s): вклад C не число или отрицателен': 'row %d (%s): contribution C is not a number or is negative',
    'строка %d (%s): модель не распознана: %r': 'row %d (%s): model not recognised: %r',
    'строка %d (%s): радиус корреляции должен быть больше нуля': 'row %d (%s): the correlation range must be greater than zero',
    'строка %d (%s): структура %d уже была, строка пропущена': 'row %d (%s): structure %d already given, row skipped',
    'строка %d: пустое имя профиля': 'row %d: empty profile name',
    'точка замыкания вне области СК: %s': 'pour point outside the CRS area: %s',
    'Не сошлись hole_id. В интервалах: %s. В устьях: %s. Сравните написание: хвостовой пробел, регистр, ноль в номере, похожие буквы кириллицы и латиницы.': 'hole_id values did not match. In intervals: %s. In collars: %s. Compare the spelling: a trailing space, case, a zero in the number, look-alike Cyrillic and Latin letters.',
    'Похоже, %s.': 'It looks like %s.',
    'Д1': 'D1',
    'Д2': 'D2',
    'вертикальная': 'vertical',
    'восходящая': 'upward',
    'наклонная': 'inclined',
    'Покровные отложения': 'Cover deposits',
    'Вмещающий 1': 'Host 1',
    'Вмещающий 2': 'Host 2',
    'Вмещающий 3': 'Host 3',
    'Промышленный 1': 'Ore bed 1',
    'Промышленный 2': 'Ore bed 2',
    'Аз': 'Az',
    'низ': 'bottom',
    '© ООО «Информ++»': '© Inform++ LLC',
    'Пример Isoliner': 'Isoliner example',
    'ось трассы': 'alignment axis',
    # подписи, переводимые через переменную цикла (5.02, 5.03, 8.01)
    'collar (демо)': 'collar (demo)',
    'interval (демо)': 'interval (demo)',
    'Границы выклинивания': 'Pinch-out boundaries',
    'Зона складки': 'Fold zone',
    'Поверхность (грани)': 'Surface (faces)',
    'Трассы': 'Alignments',
    'Продольный профиль (линия с отметками)': 'Longitudinal profile (line with elevations)',
    'Створы на местности': 'Cross-sections on the ground',
    'Поле идентификатора устья (обычно hole_id)': 'Collar id field (usually hole_id)',
    'Поле угла падения ствола (обычно dip)': 'Hole dip field (usually dip)',
    'Поле идентификатора интервала (обычно hole_id)': 'Interval hole id field (usually hole_id)',
    'Поле кода в справочнике (обычно code)': 'Code field in the bed reference (usually code)',
    'Поле порядка залегания (обычно order)': 'Bed order field (usually order)',
    'Разрез «%s»: скважин %d, вне коридора %d.': 'Section \'%s\': %d boreholes, %d outside the corridor.',
    'Скважины на разрезе (модель)': 'Boreholes on the section (model)',
    'Стволы скважин (чертёж)': 'Borehole traces (drawing)',
    'Якоря подписей интервалов (чертёж)': 'Label anchors of intervals (drawing)',
    'Устья на чертеже (подписи)': 'Collars on the drawing (labels)',
    'Устья скважин (collar)': 'Borehole collars (collar)',
    'Модель бурения: устьев %d, интервалов %d (поля Д1 и Д2, номера между полями повторяются).': 'Drilling model: %d collars, %d intervals (fields D1 and D2, numbers repeat between fields).',
    "Оценка плотности, где замер задан не точкой, а носителем конечного размера: точка с сигмой неопределённости, отрезок линии (коридор полуширины), полигон. Единичная масса замера размазывается по носителю. Масса сохраняется, плотность обратна площади носителя, поэтому грубые привязки (регион, «где-то на Каме») самоослабляются геометрически, без порогов.\n\nЭто оценка плотности (сколько и где), не интерполяция значения - для значений остаётся кригинг. Тип геометрии один на запуск, смешение - серией запусков в один растр (дописывание).\n\nПоля: масса (по умолчанию 1 на объект), точность (для точек сигма в единицах карты, для линий полуширина коридора), для линий from_m/to_m - вырезка интервала по линейной привязке.\n\nВыход - трёхканальный растр: канал 1 плотность (масса на км², не зависит от размера ячейки), каналы 2-3 служебные (Σm·σ и Σm), чтобы дописывание и карта эффективной сигмы были точны. Необязательный второй растр - средневзвешенная сигма по ячейке (карта эффективной точности, аналог кригинговой дисперсии).\n\nИнвариант: интеграл плотности равен сумме масс входа, пишется в журнал. Дазиметрия для полигонов - масса пропорциональна вспомогательному растру (население и т.п.), при пустом растре внутри полигона откат на равномерное. Слой должен быть в метрической системе координат.":
        'Density estimation where a measurement is given not by a point but by a finite-size support: a point with an uncertainty sigma, a line segment (a corridor of half-width), a polygon. The unit mass of a measurement is spread over its support. Mass is conserved and density is inverse to the support area, so coarse georeferencing (a region, "somewhere on the Kama") self-attenuates geometrically, without thresholds.\n\nThis is density estimation (how much and where), not value interpolation - kriging remains for values. One geometry type per run; mix by a series of runs into one raster (append).\n\nFields: mass (default 1 per object); precision (for points the sigma in map units, for lines the corridor half-width); for lines from_m/to_m cut an interval by linear referencing.\n\nOutput is a three-band raster: band 1 density (mass per km2, independent of cell size), bands 2-3 service (sum m*sigma and sum m) so that append and the effective-sigma map stay exact. Optional second raster - mass-weighted sigma per cell (effective precision map, an analogue of kriging variance).\n\nInvariant: the density integral equals the sum of input masses, written to the log. Dasymetry for polygons - mass proportional to an auxiliary raster (population etc.); if the raster is empty inside the polygon, fall back to uniform. The layer must be in a metric coordinate system.',
    "Синтетический набор для инструмента 3.07 с заранее известной суммарной массой. Точки (масса 500, сигмы от долей ячейки до крупных), линии (масса 200, у одной вырезка интервала from_m/to_m), полигоны (масса 300, один под дазиметрию) и вспомогательный растр. Итого 1000.\n\nЗапустите 3.07 на слое точек, и интеграл плотности должен дать ровно 500, на линиях 200, на полигонах 300. Расхождение означает ошибку расчёта, а не погрешность сетки. Поля: mass, prec, from_m, to_m.":
        'A synthetic set for tool 3.07 with a known total mass, to check the invariant by eye. Points (mass 500, sigmas from fractions of a cell to large), lines (mass 200, one with a from_m/to_m interval cut), polygons (mass 300, one for dasymetry) and an auxiliary raster. Total mass 1000.\n\nRun 3.07 on the point layer - the density integral should give 500, on lines 200, on polygons 300. Fields: mass, prec, from_m, to_m.',
    'Демо создано. Масса: точки 500, линии 200, полигоны 300, итого 1000. Прогоните 3.07 на каждом слое - интеграл плотности должен совпасть.':
        'Demo created. Mass: points 500, lines 200, polygons 300, total 1000. Run 3.07 on each layer - the density integral should match.',
    '3.07 Плотность по замерам (переменная опора)': '3.07 Density from measurements (variable support)',
    '3.08 Пример для плотности (демо)': "3.08 Example for density (demo)",
    'Вспом. растр (дазиметрия)': 'Auxiliary raster (dasymetry)',
    'Вспом. растр для дазиметрии': 'Auxiliary raster for dasymetry',
    'Вспом. растр для дазиметрии (полигоны)': 'Auxiliary raster for dasymetry (polygons)',
    'Демо-линии': 'Demo lines',
    'Демо-линии (плотность)': 'Demo lines (density)',
    'Демо-полигоны': 'Demo polygons',
    'Демо-полигоны (плотность)': 'Demo polygons (density)',
    'Демо-точки': 'Demo points',
    'Демо-точки (плотность)': 'Demo points (density)',
    'Донормировать внутри': 'Renormalise inside',
    'Дописать в существующий растр (3 канала)': 'Append to an existing raster (3 bands)',
    'Дописывание в растр %d×%d, ячейка %.4g.': 'Appending into a %d×%d raster, cell %.4g.',
    'Замеры (точки, линии или полигоны)': 'Measurements (points, lines or polygons)',
    'Не задан слой замеров.': 'No measurement layer set.',
    'Носитель за краем области': 'Support beyond the area edge',
    'Область (по умолчанию по слою)': 'Area (by layer by default)',
    'Объектов: %d. Масса входа: %.6g. Масса на сетке: %.6g. Расхождение: %.3g.':
        'Objects: %d. Input mass: %.6g. Mass on grid: %.6g. Discrepancy: %.3g.',
    'Плотность (переменная опора)': 'Density (variable support)',
    'Поле from_m (линии, интервал)': 'Field from_m (lines, interval)',
    'Поле to_m (линии, интервал)': 'Field to_m (lines, interval)',
    'Поле «%s» не найдено в слое. Выберите поле значения Z.': 'Field "%s" not found in the layer. Select a Z value field.',
    'Поле массы (по умолчанию 1)': 'Mass field (default 1)',
    'Поле точности (сигма точки / полуширина линии)': 'Precision field (point sigma / line half-width)',
    'Потерять массу (с предупреждением)': 'Lose mass (with a warning)',
    'Размер ячейки, м': 'Cell size, m',
    'Растр дописывания должен иметь 3 канала (плотность, Σm·σ, Σm).':
        'The append raster must have 3 bands (density, sum m*sigma, sum m).',
    "Сигма по умолчанию, м (0 = полуячейка)": 'Default sigma, m (0 = half-cell)',
    'Слой в градусах. Перепроецируйте в метрическую систему координат.':
        'The layer is in degrees. Reproject to a metric coordinate system.',
    'Часть массы за пределами области (см. режим края).': 'Some mass is outside the area (see the edge mode).',
    'Эффективная сигма': 'Effective sigma',
    'Ячейка вспом. растра, м': 'Auxiliary raster cell, m',
    'плотность, масса/км²': 'density, mass/km2',
    "Генерирует учебные объекты для фрактальных инструментов: ветвящуюся речную сеть (поле order - порядок притока), полигон водосбора с изрезанной границей и отдельную береговую линию (срединные смещения).\n\nСвоих данных при первом знакомстве не нужно. Сеть, берег и границу водосбора подавайте в 7.03 или 7.04, а растеризованный водосбор в 7.02. Изрезанная граница и плавная береговая линия дают заметно разные числа. На этой паре и видно, что инструмент меряет извилистость, а не длину.":
        'Generates training objects for the fractal tools: a branching river network (the order field - tributary order), a catchment polygon with a rugged boundary and a separate coastline (midpoint displacement). Feed the rivers into 6.11 - network dimension; the coast and the catchment boundary into 6.10 and 5.04; rasterise the catchment - it is also an example for 5.02.',
    'Журнал…': 'Log…',
    'Открыть файл журнала Isoliner': 'Open the Isoliner log file',
    'Журнал': 'Log',
    'Журнал ещё не создан.': 'The log has not been created yet.',
    'Карта плотности (переменная опора)': 'Density map (variable support)',
    'Карта плотности…': 'Density map…',
    "Пустых ячеек в результате: %d (%.1f процента). Пусто там, где нет НИ ОДНОЙ из двух поверхностей. Обычно региональная не покрывает заданный охват. Переход между поверхностями пустот не оставляет, он считается весом, а не вырезанием дыры.": 'Empty cells in the result: %d (%.1f percent). A cell is empty where NEITHER of the two surfaces exists: usually the regional one does not cover the given extent. The transition between the surfaces leaves no voids - it is computed by a weight rather than by cutting a hole.',
    'Поправка одним числом: %.4g. Наклонная плоскость на постоянном расхождении даёт то же самое - разница между режимами видна только там, где невязка меняется по площади.': 'Correction by a single number: %.4g. A tilted plane gives the same on a constant offset - the difference between the modes shows only where the offset changes across the area.',
    'Расхождение не снимается по вашему выбору. В шов оно войдёт как есть: медиана по кольцу %.4g.': 'The offset is not removed, as you chose. It goes into the seam as it is: the median over the ring is %.4g.',
    "К границам прижата десятая часть площади и больше. Там поверхность не оценена, а срезана. Замеров рядом нет, и сплайн уходит куда угодно. Смотрите на пустые места внутри облака точек и на края. Решётка грубее растянет влияние замеров дальше, но дыру размером в несколько ячеек этим не закрыть, там нужны данные.": 'A tenth of the area or more is pressed against the bounds. There the surface is not estimated but cut: there are no measurements nearby and the spline goes anywhere. Look at the empty places inside the cloud of points and at the edges: a coarser lattice spreads the influence of the measurements further, but a hole several cells wide cannot be closed that way - it needs data.',
    'Поверхности пачки построены.': 'The surfaces of the suite are built.',
    'Растры поверхностей записаны.': 'The rasters of the surfaces are written.',
    'Разрезы и структурные элементы готовы.':
        'The sections and the structural elements are ready.',
    'Дополнительно': 'Advanced',
    'Isoliner': 'Isoliner',
    "Строит поверхность по разбросанным точкам мультисеточными B-сплайнами (метод Ли, Волберга и Шина, 1997).\n\nУстройство. Берётся грубая решётка контрольных точек, по ней строится сплайн, приближающий данные. Он приближает грубо, поэтому считается остаток, решётка удваивается, и остаток приближается заново. Так уровень за уровнем.\n\nОтличие метода. Система уравнений не решается вообще, коэффициент считается явно по точкам своего носителя. Работа линейна по количеству точек, и миллионы замеров считаются там, где кригинг неприменим в принципе.\n\nНачальная решётка задаёт радиус влияния. Чем она грубее, тем дальше расходится замер. Разное количество ячеек по осям даёт анизотропию - на разведочной сети, вытянутой по простиранию, это то, что нужно. Количество уровней управляет гладкостью. Один-два дают тренд, восемь и больше сажают поверхность на замеры.\n\nЧего НЕ даёт: ни ошибки оценки, ни модели ковариации, ни весов. Это аппроксиматор, а не оценщик, и он не знает, насколько хорош его ответ. Кросс-валидация 1.09 и карта ошибки к нему неприменимы. Отсюда и главное применение: тренд, который дальше уточняют кригингом остатков.\n\nПоверхность гладкая по построению, с непрерывной производной. Пики при этом сглаживаются, и на содержаниях это заметнее, чем на рельефе и трендах. Точного попадания в замеры ждать нельзя даже на постоянных данных - метод приближает, а не интерполирует.\n\nЗа пределами облака точек поверхность уходит куда угодно. У краевых коэффициентов нет данных. Поэтому результат по умолчанию обрезается выпуклой оболочкой точек.\n\nГраницы результата задают физически возможный диапазон: содержание не бывает отрицательным, доля не бывает больше единицы. Между замерами гладкая поверхность выходит за диапазон, и срез возвращает её к границе. Срез служит и признаком. Если к границе прижата заметная доля площади, поверхность там не оценена, а срезана, и надо менять решётку или количество уровней. Сколько срезано и насколько далеко уходило, пишется в журнал.\n\nДля величин, которые не бывают отрицательными и меняются на порядки (содержания, проницаемость), поверхность строят по логарифму величины и возвращают через экспоненту. Тогда ноль недостижим по построению, и плато у границы не возникает.\n\nРазмер ячейки задаётся отдельно от решёток. Решётка управляет формой поверхности, ячейка - подробностью её записи в растр. При нуле берётся пятьсот ячеек по длинной стороне охвата.\n\nОстановка по невязке прекращает дробление раньше срока. Если наибольшее расхождение в точках стало меньше заданного, следующий уровень ловил бы уже не структуру, а шум замеров. Ноль отключает проверку, и уровни идут до заданного количества.": 'Builds a surface over scattered points with multilevel B-splines (the method of Lee, Wolberg and Shin, 1997).\n\nHow it works. A coarse lattice of control points is taken and a spline approximating the data is built over it. It approximates coarsely, so the residual is computed, the lattice is doubled, and the residual is approximated anew. Level after level.\n\nWhat it is good at: no system of equations is solved at all, a coefficient is computed explicitly over the points of its support. The work is linear in the number of points, and millions of measurements are handled where kriging does not apply at all.\n\nThe initial lattice sets the radius of influence: the coarser it is, the further a measurement spreads. Different numbers of cells per axis give anisotropy - on a survey grid stretched along the strike that is what is needed. The number of levels controls the smoothness: one or two give a trend, eight and more sit the surface on the measurements.\n\nWhat it does NOT give: neither an error of the estimate, nor a model of covariance, nor weights. This is an approximator rather than an estimator, and it does not know how good its answer is. Cross-validation 1.09 and a map of the error do not apply to it. Hence the main use: a trend that is then refined by kriging of the residuals.\n\nThe surface is smooth by construction, with a continuous derivative. For terrain and trends that is a plus, for grades a minus: peaks get smoothed. An exact hit into the measurements must not be expected even on constant data - the method approximates rather than interpolates.\n\nBeyond the cloud of points the surface goes anywhere: the edge coefficients have no data. So the result is clipped by the convex hull of the points by default.\n\nThe bounds of the result set the physically possible range: a grade is never negative, a fraction is never above one. Between measurements a smooth surface overshoots the range, and cutting to the bound is more useful than the «as it came out» look. But it is also a sign: if a noticeable share of the area is pressed against a bound, the surface there is not estimated but cut, and the lattice or the number of levels has to change. How much was cut and how far it went is reported in the log.\n\nFor quantities that are never negative and vary by orders of magnitude (grades, permeability) it is better not to cut but to build the surface over the logarithm of the quantity and return it through the exponent: then zero is unreachable by construction and no plateau appears at the bound.\n\nThe cell size is set separately from the lattices: the lattice governs the shape of the surface, the cell only the detail of writing it into a raster. At zero five hundred cells along the longer side of the extent are taken.\n\nStopping by the residual ends the refinement early: if the largest discrepancy at the points has become smaller than the given value, the next level would catch noise rather than structure. Zero turns the check off and the levels run to the given count.',
    'Верхняя граница результата (пусто = нет)': 'Upper bound of the result (empty = none)',
    'Нижняя граница результата (пусто = нет)': 'Lower bound of the result (empty = none)',
    'Нижняя граница результата больше верхней.': 'The lower bound of the result is greater than the upper one.',
    'Срезано к границам: снизу %d ячеек, сверху %d (%.1f процента). Наибольший вылет: под нижнюю на %.6g, над верхней на %.6g.': 'Cut to the bounds: %d cells from below, %d from above (%.1f percent). The largest excursion: %.6g below the lower bound, %.6g above the upper.',
    'Замеров в совпадающих точках: %d пар, наибольшее расхождение между ними %.6g. В такой точке метод даёт среднее, поэтому невязка там не исчезает, сколько уровней ни дроби, а на промежуточных уровнях она может и подрасти. Обычно это две скважины с одинаковыми координатами или дубли в таблице - проверьте данные.': 'Measurements at coinciding points: %d pairs, the largest discrepancy between them %.6g. At such a point the method gives their mean, so the residual there does not vanish however far the lattice is refined, and at intermediate levels it may even grow. Usually these are two holes with the same coordinates or duplicates in the table - check the data.',
    'На %d уровне (уровнях) наибольшая невязка подрастала. Совпадающих точек не найдено, значит поверхность раскачивается на резком перепаде между близкими замерами. Среднеквадратичная при этом падает.': 'At %d level(s) the largest residual grew. No coinciding points were found, so the surface swings on a sharp step between close measurements. The root-mean-square keeps falling meanwhile.',
    '1.03 MBA: мультисеточные B-сплайны (точки → растр)': "1.03 MBA: multilevel B-splines (points → raster)",
    "MBA не даёт ошибки оценки, поэтому кросс-валидация 1.09 и карта ошибки к нему неприменимы. Для подсчёта запасов стройте им тренд, а остатки уточняйте кригингом.": 'MBA gives no error of the estimate: cross-validation 1.09 and a map of the error do not apply to it. For reserve estimation build a trend with it and refine the residuals by kriging.',
    'Запас вокруг оболочки': 'Margin around the hull',
    'Начальная решётка по X, ячеек': 'Initial lattice in X, cells',
    'Начальная решётка по Y, ячеек': 'Initial lattice in Y, cells',
    'Не задан слой точек.': 'The layer of points is not set.',
    'Оболочка не построена, обрезки нет.': 'The hull was not built, there is no clipping.',
    'Обрезано выпуклой оболочкой: осталось %.1f процента ячеек. За пределами облака точек поверхность держать нельзя - там у решётки нет данных.': 'Clipped by the convex hull: %.1f percent of the cells are left. Beyond the cloud of points the surface must not be kept - the lattice has no data there.',
    'Обрезать выпуклой оболочкой точек': 'Clip by the convex hull of the points',
    "Остановка по невязке (0 = не проверять)": 'Stop by the residual (0 = do not check)',
    'Охват (по умолчанию по точкам)': 'Extent (by the points by default)',
    'Охват вырожден.': 'The extent is degenerate.',
    'Поверхность MBA': 'MBA surface',
    'Предел размера растра, млн ячеек': 'Limit on the size of the raster, millions of cells',
    'При такой ячейке вышло бы %.3g млн ячеек при пределе %.3g млн. Задайте ячейку крупнее (примерно от %.4g).': 'With such a cell the result would take %.3g million cells against a limit of %.3g million. Set a coarser cell (from about %.4g).',
    'Сетка %d x %d, ячейка %.6g.': 'Grid %d by %d, cell %.6g.',
    'Точек с замерами: %d.': 'Points with measurements: %d.',
    'Точек с числовым значением меньше четырёх.': 'Fewer than four points carry a numeric value.',
    'Точки с замерами': 'Points with measurements',
    'Уровень %d: решётка %s, наибольшая невязка %.6g.': 'Level %d: lattice %s, the largest residual %.6g.',
    'Уровней построено: %d. Невязка в точках: наибольшая %.6g, среднеквадратичная %.6g.': 'Levels built: %d. Residual at the points: the largest %.6g, the root-mean-square %.6g.',
    'Количество уровней (гладкость)': 'Number of levels (smoothness)',
    'Ячейка не задана, взята %.6g.': 'The cell was not set, %.6g is taken.',
    'Цепочек: %d, из них замкнутых %d, открытых %d.': 'Chains: %d, of them closed %d, open %d.',
    "Режет TIN (поверхность из 3D-треугольников) разрезом и кладёт трассу на чертёж в осях расстояние-высота.\n\nГлавное отличие от «Пересечения поверхностей» (4.04, гриды): грид это z = f(x,y), одно значение на точку, опрокинутое он не возьмёт. TIN из настоящих 3D-граней может нависать. Над одной станцией несколько отметок, и трасса заворачивается, складки с опрокинутыми крыльями ложатся как есть.\n\nВход - слои 3D-полигонов (PolygonZ, грани TIN, причём не треугольники разбиваются веером) и/или меш-слой. Линия и vex берутся из определения разреза, высота - с самих граней, поэтому для TIN ничего задавать не нужно.\n\nВнимание: меш QGIS это 2.5D (z как скаляр на вершине), опрокинутое в нём не представимо. Нависание дают только настоящие 3D-грани от геомоделлера.\n\nОтрезки сечения можно собрать в замкнутые кольца - отдельный выход «Замкнутые сечения». Кольцо получается само, если сомкнулось. У замкнутой оболочки сечение замкнуто, у поверхности (TIN рельефа, кровля пласта) открыто по построению, и его концы лежат на краю граней. Домыкать такую цепочку нельзя. Хорда между концами - выдуманная линия, а площадь по ней - выдуманное число. Сколько колец сомкнулось и сколько осталось открытыми, пишется в журнал вместе с наибольшим зазором в концах.\n\nДопуск смыкания задаётся в единицах чертежа. Концы соседних треугольников совпадают лишь приближённо. Если замкнутая оболочка даёт открытые цепочки, увеличьте его.\n\nПоля исходного объекта переносятся в кольца, если перечислить их имена через запятую. Слоёв граней бывает несколько, поля у них разные, поэтому поле, которого в слое нет, останется пустым. Значения кладутся текстом.": 'Cuts a TIN (a surface of 3D triangles) with the section and places the trace on the drawing in distance-elevation axes.\n\nThe key difference from "Intersect surfaces" (4.04, grids): a grid is z = f(x,y), one value per point, and cannot represent overturning. A TIN of true 3D faces can overhang: several elevations above one station, and the trace folds back - recumbent folds with overturned limbs come out as they are.\n\nInputs are layers of 3D polygons (PolygonZ, TIN faces; non-triangles are fan-split) and/or a mesh layer. The line and vex come from the section definition, the height from the faces themselves, so nothing needs to be set for a TIN.\n\nNote: a QGIS mesh is 2.5D (z as a scalar per vertex), overturning is not representable in it. Overhangs come only from true 3D faces from a geomodeller.\n\nThe segments of a section can be assembled into closed rings - a separate output, «Closed sections». A ring appears BY ITSELF if it closes: the section of a closed shell is closed, while that of a surface (a TIN of terrain, the roof of a seam) is open by construction and its ends lie on the edge of the faces. Such a chain must not be closed by force: a chord between the ends is an invented line and an area over it is an invented number. How many rings closed and how many stayed open is reported in the log along with the largest gap between the ends.\n\nThe tolerance for closing is set in drawing units: the ends of neighbouring triangles coincide only approximately. If a closed shell leaves open chains, raise it.\n\nFields of the source object are carried into the rings if their names are listed, separated by commas. There may be several layers of faces with different fields, so a field missing from a layer stays empty. The values are written as text.',
    'Допуск смыкания колец, ед. чертежа': 'Tolerance for closing the rings, drawing units',
    'Замкнутые сечения (полигоны)': 'Closed sections (polygons)',
    'Замкнутые сечения TIN': 'Closed sections of the TIN',
    "Открытая цепочка это сечение ПОВЕРХНОСТИ, а не тела. Её концы лежат на краю граней, и хорда между ними была бы выдуманной линией. Наибольший зазор в концах %.4g. Если резалась замкнутая оболочка, увеличьте допуск смыкания.": 'An open chain is a section of a SURFACE rather than of a solid: its ends lie on the edge of the faces, and a chord between them would be an invented line. The largest gap between the ends is %.4g. If a closed shell was cut, raise the tolerance for closing.',
    'Перенести поля исходного объекта (имена через запятую)': 'Carry over fields of the source object (names separated by commas)',
    'Данные на сетке результата: подробная %.1f процента, региональная %.1f процента.': 'Data on the grid of the result: detailed %.1f percent, regional %.1f percent.',
    'Не удалось привести поверхность к сетке результата.': 'Could not bring the surface onto the grid of the result.',
    'Поправка плоскостью: от %.4g до %.4g по полю. Плоскость считается по кольцу, а применяется ко всему охвату - на большой рамке проверьте края.': 'Correction by a plane: from %.4g to %.4g over the field. The plane is fitted over the ring but applied to the whole extent - check the edges on a large frame.',
    "Сшивает подробную поверхность с региональной в одну. Подробная съёмка в открытую ЦМР, куст разведочных скважин в региональную модель кровли, детальный участок опробования в общую карту содержаний. Устройство одно, величина любая.\n\nСтупеней на стыке две, и они разной природы. Первая - систематическое расхождение: у рельефа это разные вертикальные системы (местная против геоидной, расхождение в метрах), у геологии - разные методики увязки. Оно снимается по кольцу перекрытия вокруг зоны врезки, медианой, потому что среднее сместили бы выбросы, а в кольце это крыши, кроны и одиночные скважины.\n\nВторая - несовпадение форм на самом стыке. Здесь работает вес: внутри зоны единица, за буфером ноль, в кольце плавный переход с нулевой производной на концах. Переход выходит гладким по построению, и в шов не попадает форма, придуманная интерполяцией пропуска.\n\nШирина буфера задаётся в ячейках РЕГИОНАЛЬНОЙ поверхности. Переход должен быть длиннее размера её ячейки, иначе смешивать нечего. Три-пять ячеек обычно достаточно.\n\nЗона врезки должна быть УЖЕ покрытия подробной поверхности. Кольцо перекрытия берётся снаружи зоны, и если подробные данные обрываются ровно по ней, расхождение снимать не с чего. Об этом инструмент говорит прямо и не сшивает молча.\n\nПрогалы внутри подробной поверхности закрываются региональной.\n\nОхват результата по умолчанию берётся по региональной поверхности. Сшивка нужна ради всей округи, а не ради куска под участком. Можно взять охват подробной или задать вручную.\n\nЯчейка результата по умолчанию как у подробной поверхности, но задаётся отдельно, и на большом охвате это обязательно. Подробная съёмка бывает сантиметровой, региональная - тридцатиметровой на десятки километров. В шаге подробной такой растр вышел бы в триллион ячеек. Предел размера задаётся в дополнительных параметрах, при его превышении инструмент отказывается работать и называет подходящую ячейку.\n\nПри укрупнении подробная поверхность осредняется, а не выбирается по узлам. Выборка потеряла бы то, ради чего съёмку и делали.": 'Sews a detailed surface together with a regional one. A detailed survey into an open DEM, a cluster of exploration holes into a regional model of a seam roof, a detailed sampling area into a general grade map: the arrangement is the same, the quantity is any.\n\nThere are two kinds of step at the joint, of different nature. The first is a systematic offset: for terrain these are different vertical systems (a local one against a geoid-based one, a discrepancy of metres), for geology different methods of adjustment. It is removed over the ring of overlap around the graft area, by the median: a mean would be dragged away by outliers, and in the ring those are roofs, canopies and single holes.\n\nThe second is a mismatch of shapes at the joint itself. Here a weight does the work: one inside the area, zero beyond the buffer, a smooth transition with zero slope at both ends in the ring. The transition comes out smooth by construction, and no shape invented by interpolating a hole gets into the seam.\n\nThe width of the buffer is set in cells of the REGIONAL surface: the point of it is for the transition to be longer than the size of its cell, otherwise there is nothing to blend. Three to five cells are usually enough.\n\nThe graft area has to be NARROWER than the coverage of the detailed surface: the ring of overlap is taken outside the area, and if the detailed data end exactly along it, there is nothing to measure the offset against. The tool says so plainly instead of sewing silently.\n\nGaps inside the detailed surface are closed by the regional one.\n\nThe extent of the result is taken from the regional surface by default: the graft is made for the whole surroundings rather than for the patch under the site. The extent of the detailed surface or one set by hand can be used instead.\n\nThe cell of the result is the cell of the detailed surface by default, but it is set separately, and on a large extent that is a must. A detailed survey may be centimetric while a regional one is thirty metres over tens of kilometres: at the detailed step such a raster would run to a trillion cells. The limit on the size sits in the advanced parameters; beyond it the tool refuses to work and names a fitting cell.\n\nWhen coarsened, the detailed surface is averaged rather than sampled at the nodes: sampling would lose what the survey was made for.',
    'Охват результата': 'Extent of the result',
    'По региональной поверхности': 'By the regional surface',
    'По подробной поверхности': 'By the detailed surface',
    'Задать вручную': 'Set by hand',
    'Охват вручную': 'Extent by hand',
    'Охват задан вручную, но не указан.': 'The extent is set by hand but not given.',
    "Ячейка результата (0 = как у подробной поверхности)": 'Cell of the result (0 = same as the detailed surface)',
    'Предел размера результата, млн ячеек': 'Limit on the size of the result, millions of cells',
    'Зона врезки не попала на сетку результата.': 'The graft area does not fall on the grid of the result.',
    'Результат: сетка %d x %d, ячейка %.4g (подробная %.4g, региональная %.4g).': 'Result: grid %d by %d, cell %.4g (detailed %.4g, regional %.4g).',
    "Подробная поверхность укрупняется до ячейки результата осреднением. Выборка по узлам потеряла бы то, ради чего съёмку и делали.": 'The detailed surface is coarsened to the cell of the result by averaging: sampling at the nodes would lose what the survey was made for.',
    'При охвате %.6g на %.6g и ячейке %.4g вышло бы %.3g млн ячеек при пределе %.3g млн. Задайте ячейку крупнее (примерно от %.4g) либо сузьте охват. Подробность внутри зоны врезки ограничена ячейкой результата, а не съёмкой.': 'With an extent of %.6g by %.6g and a cell of %.4g the result would take %.3g million cells against a limit of %.3g million. Set a coarser cell (from about %.4g) or narrow the extent. The detail inside the graft area is bounded by the cell of the result, not by the survey.',
    '1.12 Врезка подробной поверхности в региональную': '1.12 Graft a detailed surface into a regional one',
    'Подробная поверхность': 'Detailed surface',
    'Региональная поверхность': 'Regional surface',
    'Канал подробной': 'Band of the detailed surface',
    'Канал региональной': 'Band of the regional surface',
    'Зона врезки (полигоны)': 'Graft area (polygons)',
    'Ширина перехода, ячеек региональной поверхности': 'Width of the transition, cells of the regional surface',
    'Снятие систематического расхождения': 'Removing the systematic offset',
    'Медиана по кольцу': 'Median over the ring',
    'Наклонная плоскость по кольцу': 'Tilted plane over the ring',
    'Не снимать': 'Do not remove',
    'Минимум ячеек перекрытия': 'Minimum cells of overlap',
    'Сшитая поверхность': 'Grafted surface',
    'Не заданы обе поверхности.': 'Both surfaces have to be set.',
    'Не задана зона врезки.': 'The graft area is not set.',
    'В слое зоны врезки нет полигонов.': 'The graft area layer holds no polygons.',
    'Зона врезки не попала на сетку подробной поверхности.': 'The graft area does not fall on the grid of the detailed surface.',
    'Не удалось открыть подробную поверхность.': 'Could not open the detailed surface.',
    'Не удалось открыть региональную поверхность.': 'Could not open the regional surface.',
    'Сетка %d x %d, ячейка подробной %.4g, ячейка региональной %.4g.': 'Grid %d by %d, detailed cell %.4g, regional cell %.4g.',
    'Зона врезки %d ячеек, переход %.4g ячеек региональной (%.4g ячеек рабочей сетки).': 'Graft area %d cells, transition %.4g cells of the regional surface (%.4g cells of the working grid).',
    'Кольцо перекрытия: %d ячеек. Расхождение до поправки: медиана %.4g, разброс от %.4g до %.4g. После поправки медиана %.4g.': 'Ring of overlap: %d cells. Offset before the correction: median %.4g, spread from %.4g to %.4g. After the correction the median is %.4g.',
    'Перекрытие всего %d ячеек при пороге %d: поправка посчитана по горстке ячеек и может быть случайной. Расширьте зону врезки внутрь участка либо увеличьте ширину перехода.': 'The overlap is only %d cells against a threshold of %d: the correction rests on a handful of cells and may be accidental. Shrink the graft area inwards or widen the transition.',
    'Перепад между соседними ячейками: в шве %.4g, по остальному полю %.4g.': 'Step between neighbouring cells: %.4g at the seam, %.4g over the rest of the field.',
    'Шов заметнее самого поля. Обычно это значит, что расхождение снято неверно или переход слишком узкий.': 'The seam stands out more than the field itself. Usually that means the offset was removed wrongly or the transition is too narrow.',
    'Подоснова…': 'Basemap…',
    'Подоснова': 'Basemap',
    'Подложить карту или космоснимок под данные': 'Put a map or satellite imagery under the data',
    'Isoliner - Подоснова': 'Isoliner - Basemap',
    'Источники': 'Sources',
    'Положить под остальные слои': 'Put below the other layers',
    'Добавить': 'Add',
    'Закрыть': 'Close',
    'В папке basemaps нет файлов .qlr.': 'The basemaps folder holds no .qlr files.',
    'Отметьте хотя бы один источник.': 'Tick at least one source.',
    'Добавлено: ': 'Added: ',
    'Не удалось подключить: ': 'Could not connect: ',
    'Система координат проекта не задана. Подоснова ляжет неверно.': 'The coordinate system of the project is not set. The basemap will land in the wrong place.',
    'В системе координат проекта не задан датум. Подоснова ляжет со сдвигом.': 'The coordinate system of the project has no datum. The basemap will land with a shift.',
    'Карта плотности': 'Density map',
    'Живой предпросмотр плотности с переменной опорой': 'Live preview of variable-support density',
    'Замеры': 'Measurements',
    'Поле массы': 'Mass field',
    'Поле точности': 'Precision field',
    'Сигма по умолчанию, м': 'Default sigma, m',
    "0 = полуячейка": '0 - half-cell',
    'Ячейка растра, м': 'Raster cell, m',
    'Размер ячейки итогового растра': 'Cell size of the resulting raster',
    'Носитель за краем': 'Support beyond the edge',
    'Потерять массу': 'Lose mass',
    'Поле from_m (линии)': 'Field from_m (lines)',
    'Поле to_m (линии)': 'Field to_m (lines)',
    'Построить изолинии плотности': 'Build density isolines',
    'Слой эффективной сигмы (доверие)': 'Effective-sigma layer (trust)',
    'Демо': 'Demo',
    'Записать растр': 'Write raster',
    'Слой не выбран.': 'No layer selected.',
    'Нет данных для предпросмотра.': 'No data for the preview.',
    'Объектов: %d.  Масса входа: %.6g.  На сетке: %.6g.  Потеряно на краю: %.2f%%':
        'Objects: %d.  Input mass: %.6g.  On grid: %.6g.  Lost at the edge: %.2f%%',
    'Предпросмотр %d×%d, максимум %.4g масса/км². Полный расчёт - по кнопке «Записать растр».':
        'Preview %d×%d, maximum %.4g mass/km2. Full computation - via the "Write raster" button.',
    'Предпросмотр не построен: %s': 'Preview failed: %s',
    'Приблизьте карту к нужной области.': 'Zoom the map to the area you need.',
    'Демо создано: масса точек 500, линий 200, полигонов 300. Выберите слой и смотрите предпросмотр.':
        'Demo created: mass of points 500, lines 200, polygons 300. Select a layer and watch the preview.',
    'Изолинии плотности': 'Density isolines',
    'Эффективная сигма (доверие)': 'Effective sigma (trust)',
    'Эффективная сигма постоянна (%.4g): у слоя одинаковая точность, карта доверия вырождена.':
        'Effective sigma is constant (%.4g): the layer has uniform precision, the trust map is degenerate.',
    # --- 2. Топография ---
    '02. Топография': '02. Topography',
    '2.01 Загрузка ЦМР по рамке': '2.01 Download DEM by extent',
    '2.02 Загрузка топоосновы по рамке': '2.02 Download base topography by extent',
    '2.07 Демо-рельеф': '2.07 Demo relief',
    'Epsilon уклона при заполнении, м': 'Slope epsilon for filling, m',
    "Epsilon уклона, м (0 = только ямы)": 'Slope epsilon, m (0 = pits only)',
    'Входная ЦМР': 'Input DEM',
    'Выберите целевую СК с кодом EPSG.': 'Choose a target CRS with an EPSG code.',
    'Высота, ячеек': 'Height, cells',
    'Гидрологическая коррекция (заполнение понижений)': 'Hydrological correction (fill depressions)',
    'Гидрологическая коррекция...': 'Hydrological correction...',
    'Готово: %dx%d ячеек, зерно %d.': 'Done: %dx%d cells, seed %d.',
    'Данные: Copernicus DEM © ESA.': 'Data: Copernicus DEM © ESA.',
    'Данные: © участники OpenStreetMap, ODbL.': 'Data: © OpenStreetMap contributors, ODbL.',
    'Демо-рельеф': 'Demo relief',
    'Компактный int16 (для поставки демо)': 'Compact int16 (for demo shipping)',
    'Не выбран ни один слой для загрузки.': 'No layer selected for download.',
    'Не удалось открыть входной растр через GDAL.': 'Failed to open the input raster via GDAL.',
    'Поднято ячеек: %d, максимальный подъём: %.2f м': 'Raised cells: %d, maximum raise: %.2f m',
    'Получено объектов (%s): %d': 'Features received (%s): %d',
    'Предел площади рамки, кв. градусов': 'Extent area limit, square degrees',
    'Предел количества плиток 1x1 градус': 'Limit of 1x1 degree tiles',
    'Рамка загрузки': 'Download extent',
    'СК выхода (метрическая)': 'Output CRS (metric)',
    'Таймаут запроса, с': 'Request timeout, s',
    'ЦМР (метрическая СК)': 'DEM (metric CRS)',
    "Целевая СК (пусто = СК проекта или UTM по центру)": 'Target CRS (empty = project CRS or UTM by center)',
    'Целевая СК должна быть метрической, градусные гриды в анализ не пускаем.': 'The target CRS must be metric, degree grids are not allowed into the analysis.',
    'Ширина, ячеек': 'Width, cells',
    'Водотоки (тальвеги)': 'Watercourses (streamlines)',
    'Водоёмы': 'Water bodies',
    'Вершины с отметками': 'Peaks with elevations',
    'Обрывы и насыпи': 'Cliffs and embankments',
    'Береговая линия': 'Coastline',
    'Водотоки': 'Watercourses',
    'Водоёмы (полигоны)': 'Water bodies (polygons)',
    'Вершины': 'Peaks',
    'Обрывы и насыпи (линии)': 'Cliffs and embankments (lines)',
    'Береговая линия (линии)': 'Coastline (lines)',

    # --- 2. Топография, расчётные инструменты ---
    '6.01 Сток и аккумуляция (D8)': '6.01 Flow and accumulation (D8)',
    '6.02 Речная сеть': '6.02 River network',
    '6.03 Бассейны и водоразделы': '6.03 Basins and watersheds',
    '2.05 Уклон и экспозиция': '2.05 Slope and aspect',
    '2.06 Вершины': '2.06 Peaks',
    'Аккумуляция, ячеек': 'Accumulation, cells',
    'Бассейнов: %d': 'Basins: %d',
    'Бассейны (полигоны)': 'Basins (polygons)',
    'Бассейны (растр меток)': 'Basins (label raster)',
    'Вершины (точки)': 'Peaks (points)',
    'Заполнить понижения перед расчётом': 'Fill depressions before computing',
    'Звеньев сети: %d': 'Network links: %d',
    'Максимальная аккумуляция: %d ячеек': 'Maximum accumulation: %d cells',
    'Минимальное превышение, м': 'Minimum drop, m',
    'Найдено вершин: %d': 'Peaks found: %d',
    'Направления стока (коды ESRI)': 'Flow directions (ESRI codes)',
    'Ни одна точка замыкания не попала на грид.': 'No pour point falls on the grid.',
    'Порог аккумуляции устья, ячеек (без точек)': 'Mouth accumulation threshold, cells (without points)',
    'Порог аккумуляции, ячеек': 'Accumulation threshold, cells',
    'Радиус окна, м': 'Window radius, m',
    'Радиус притяжки точек, м': 'Point snap radius, m',
    'Разметка бассейнов...': 'Labeling basins...',
    'Речная сеть': 'River network',
    'Точек замыкания принято: %d': 'Pour points accepted: %d',
    "Точки замыкания (пусто = устья)": 'Pour points (empty = mouths)',
    'Трассировка сети...': 'Tracing the network...',
    'Уклон, градусы': 'Slope, degrees',
    'Экспозиция, градусы': 'Aspect, degrees',
    'Заполнение понижений...': 'Filling depressions...',
    'Направления стока D8...': 'D8 flow directions...',
    'Аккумуляция...': 'Accumulation...',
    'Ячейка ЦМР не квадратная: %.6g по X и %.6g по Y. Допуск 0.1 процента, переинтерполируйте грид в квадратную ячейку.': 'The DEM cell is not square: %.6g in X and %.6g in Y. The tolerance is 0.1 percent, resample the grid to a square cell.',

    # --- 2.03 Topo2Raster ---
    '2.03 Topo2Raster (рельеф из векторов)': '2.03 Topo2Raster (terrain from vectors)',
    'Во входных слоях не нашлось ни одного узла с высотой.': 'No node with elevation found in the input layers.',
    'Готово: %dx%d ячеек.': 'Done: %dx%d cells.',
    'Заполнить понижения в итоге': 'Fill depressions in the result',
    'Итераций сглаживания на уровень': 'Smoothing iterations per level',
    'Минимальное падение тальвега, м/ячейку': 'Minimum streamline drop, m/cell',
    'Мультисеточная интерполяция...': 'Multigrid interpolation...',
    'Нужен хотя бы один слой с высотами: точки или изолинии.': 'At least one layer with elevations is required: points or contours.',
    'Обрывы (барьеры сглаживания)': 'Cliffs (smoothing barriers)',
    "Охват (пусто = по слоям)": 'Extent (empty = from layers)',
    'Поле высоты изолиний': 'Contour elevation field',
    'Поле высоты точек': 'Point elevation field',
    'Рельеф': 'Terrain',
    'СК первого слоя должна быть метрической, градусные гриды в анализ не пускаем.': 'The CRS of the first layer must be metric, degree grids are not allowed into the analysis.',
    'Тальвеги (вниз по течению)': 'Streamlines (downstream)',
    'Точки высот': 'Elevation points',
    'Узлов с высотой: %d': 'Nodes with elevation: %d',
    'Укажите поле высоты изолиний.': 'Set the contour elevation field.',
    'Укажите поле высоты точек.': 'Set the point elevation field.',

    # --- 2. Топография: обкатка 3.0.1 ---
    'Топография': 'Topography',
    'Целевая СК: %s': 'Target CRS: %s',
    'Нужна метрическая СК.': 'A metric CRS is required.',
    'Загружает по рамке из OpenStreetMap слои для работы с рельефом: водотоки (в OSM рисуются вниз по течению, это готовые тальвеги), водоёмы как плоскости постоянной высоты, вершины с отметками ele, обрывы и насыпи как линии разрыва, береговую линию. Выход в СК проекта. Публичные серверы Overpass имеют лимиты, для больших территорий уменьшайте рамку. Водоёмы берутся из замкнутых контуров way, составные мультиполигоны пока пропускаются. Выход: до пяти слоёв в группе Топография. Общие поля name и osm_id, у водотоков дополнительно waterway, у водоёмов water, у вершин ele (высота, м), у обрывов kind. Данные: © участники OpenStreetMap, ODbL.': 'Downloads terrain-related layers from OpenStreetMap by extent: watercourses (drawn downstream in OSM, ready-made streamlines), water bodies as constant-elevation planes, peaks with ele marks, cliffs and embankments as breaklines, the coastline. Output is in the project CRS. Public Overpass servers have limits, shrink the extent for large areas. Water bodies come from closed ways, compound multipolygons are skipped for now. Output: up to five layers in the Topography group. Common fields name and osm_id, watercourses also carry waterway, water bodies water, peaks ele (elevation, m), cliffs kind. Data: © OpenStreetMap contributors, ODbL.',
    "Считает направления стока D8 (Jenson-Domingue) и аккумуляцию: сколько ячеек стекает в каждую, включая её саму. Направления кодируются как в ArcGIS: E=1, SE=2, S=4, SW=8, W=16, NW=32, N=64, NE=128, сток=0. Береговая ячейка льёт в nodata, ячейка на рамке уходит с грида только без более низкого соседа внутри. Флажок заполнения понижений включён по умолчанию. На сырой ЦМР поток останавливается в ямах. Выход: два растра в группе Топография, направления GeoTIFF byte (nodata 255) и аккумуляция GeoTIFF float32 в ячейках (nodata -1).": 'Computes D8 flow directions (Jenson-Domingue) and accumulation: how many cells drain into each one, itself included. Directions are coded as in ArcGIS: E=1, SE=2, S=4, SW=8, W=16, NW=32, N=64, NE=128, sink=0. A shore cell pours into nodata, a cell on the frame leaves the grid only without a lower neighbor inside. The fill checkbox is on by default: on a raw DEM flow stops in pits. Output: two rasters in the Topography group, directions as a byte GeoTIFF (nodata 255) and accumulation as a float32 GeoTIFF in cells (nodata -1).',
    "Извлекает речную сеть. Ячейки с аккумуляцией не ниже порога связываются в звенья от истоков и слияний вниз по течению. Вершины линий идут вниз по течению, как водотоки в OSM, выход годится тальвегами для Topo2Raster. Поля: порядок Стралера, аккумуляция в замыкании звена, длина. Порог в ячейках: площадь водосбора истока, делённая на площадь ячейки. Для ЦМР 30 м порог 1000 даёт начало рек с водосбора около 0.9 кв. км. Выход: линейный слой в группе Топография с полями order, acc_out и length_m.": 'Extracts the river network: cells with accumulation at or above the threshold are linked from heads and junctions downstream. Line vertices run downstream, like OSM watercourses, so the output works as streamlines for Topo2Raster. Fields: Strahler order, accumulation at the link outlet, length. Threshold is in cells: head catchment area divided by cell area. For a 30 m DEM a threshold of 1000 starts rivers at a catchment of about 0.9 sq. km. Output: a line layer in the Topography group with fields order, acc_out and length_m.',
    'Делит территорию на бассейны. С точками замыкания каждая точка притягивается к ячейке с наибольшей аккумуляцией в радиусе притяжки и собирает весь свой водосбор. Без точек бассейны строятся от устьев: ячеек, откуда поток покидает грид, с аккумуляцией не ниже порога. Границы полигонов - водоразделы. Ячейки, не попавшие ни в один бассейн, получают метку 0 и в полигоны не выводятся. Выход: полигоны в группе Топография с полями basin и area_m2, опционально растр меток GeoTIFF int32 (nodata 0).': 'Divides the area into basins. With pour points every point snaps to the cell with the highest accumulation within the snap radius and collects its whole catchment. Without points basins are built from mouths: cells where flow leaves the grid with accumulation at or above the threshold. Polygon boundaries are the watersheds. Cells outside every basin get label 0 and are not exported to polygons. Output: polygons in the Topography group with fields basin and area_m2, optionally a label raster as an int32 GeoTIFF (nodata 0).',
    "Уклон в градусах и экспозиция по ядру Horn 3x3, как в gdaldem. Экспозиция - азимут спуска в градусах от севера по часовой стрелке, у плоских ячеек -1. Ячейки nodata и их соседи тоже получают nodata, потому что ядро через пропуски не считается.\n\nВыход: два растра GeoTIFF float32 в группе Топография, nodata -9999.": 'Slope in degrees and aspect with the Horn 3x3 kernel, as in gdaldem. Aspect is the downslope azimuth in degrees from north clockwise, flat cells get -1. Nodata cells and their neighbors get nodata: the kernel is not computed across holes. Output: two float32 GeoTIFF rasters in the Topography group, nodata -9999.',
    'Находит вершины: ячейки, самые высокие в квадратном окне заданного радиуса, с превышением над минимумом окна не меньше порога. Радиус отсекает второстепенные макушки рядом с главной, превышение отсекает кочки на равнине. Выход: точечный слой в группе Топография с полями z (высота, м) и drop (превышение, м).': 'Finds peaks: cells that are the highest in a square window of the given radius, with a drop over the window minimum at or above the threshold. The radius suppresses secondary tops next to the main one, the drop suppresses bumps on a plain. Output: a point layer in the Topography group with fields z (elevation, m) and drop (drop, m).',
    'Создаёт синтетический рельеф: наклонная равнина, холмы, извилистая долина с постоянным падением. Рельеф детерминирован по зерну. Между холмами осознанно остаются локальные понижения, чтобы инструменту заполнения было что показывать. Служебный инструмент для примеров руководства и работы без сети, живые данные даёт инструмент 2.01. Выход: GeoTIFF float32 (или int16 флажком) в группе Топография.': 'Creates synthetic terrain: a tilted plain, hills, a winding valley with constant fall. The relief is deterministic by seed. Local depressions are left between the hills on purpose so the filling tool has something to show. A utility tool for manual examples and offline work, live data comes from tool 2.01. Output: a float32 GeoTIFF (or int16 by checkbox) in the Topography group.',

    # --- 2.01: два источника (3.1.0) ---
    'Источник рельефа': 'Terrain source',
    'Copernicus GLO-30 (DSM, поверхность)': 'Copernicus GLO-30 (DSM, surface)',
    'GEDTM30 (DTM, без леса и построек)': 'GEDTM30 (DTM, forest and buildings removed)',
    'Данные: GEDTM30 © OpenGeoHub, CC BY 4.0.': 'Data: GEDTM30 © OpenGeoHub, CC BY 4.0.',
    'Загружает ЦМР по рамке из открытого хранилища, без регистрации и ключей. Два источника на выбор. Copernicus GLO-30 - модель поверхности (DSM): высоты по кронам и кровлям, плиточная мозаика без швов. GEDTM30 - модель рельефа (DTM, CC BY 4.0): лес и постройки сняты машинным обучением по ICESat-2 и GEDI, под пологом леса точнее GLO-30, единый глобальный COG. Данные перепроецируются в метрическую систему координат с кубической интерполяцией. Флажок гидрокоррекции заполняет ложные понижения, чтобы вода текла вниз. Выход готов для изолиний (1.04) и всей группы Топография. Выход: GeoTIFF float32, высоты в метрах, слой попадает в группу Топография дерева слоёв. Данные: GLO-30 - Copernicus DEM © ESA, GEDTM30 - © OpenGeoHub, CC BY 4.0.': 'Downloads a DEM by extent from an open store, no registration or keys. Two sources to choose from. Copernicus GLO-30 is a surface model (DSM): heights over canopy and rooftops, a seamless tiled mosaic. GEDTM30 is a terrain model (DTM, CC BY 4.0): forest and buildings removed by machine learning from ICESat-2 and GEDI, more accurate than GLO-30 under forest canopy, a single global COG. The data is reprojected into a metric coordinate system with cubic resampling. The hydrological correction checkbox fills spurious depressions so water flows downhill. The output is ready for isolines (1.04) and the whole Topography group. Output: a float32 GeoTIFF, elevations in meters, the layer lands in the Topography group of the layer tree. Data: GLO-30 - Copernicus DEM © ESA, GEDTM30 - © OpenGeoHub, CC BY 4.0.',

    # --- FPDEMS и переменный урез (3.2.0) ---
    '2.04 Подготовка рельефа': '2.04 Terrain preparation',
    'Выберите хотя бы одну модификацию: сглаживание или заполнение понижений.': 'Select at least one modification: smoothing or depression filling.',
    'Заполнить понижения': 'Fill depressions',
    'Озёра и урез воды': 'Lakes and water edge',
    'Подготовленная ЦМР': 'Prepared DEM',
    "Поле отметки уреза (пусто = Z узлов или берег)": 'Water-edge elevation field (empty = node Z or shore)',
    'Сгладить рельеф (FPDEMS, сохраняет бровки)': 'Smooth terrain (FPDEMS, preserves edges)',
    'Сглаживание рельефа (FPDEMS)...': 'Terrain smoothing (FPDEMS)...',
    'Сглаживание: окно нормалей, ячеек': 'Smoothing: normals window, cells',
    'Сглаживание: порог различия нормалей, град': 'Smoothing: normals difference threshold, deg',
    'Сглаживание: количество проходов': 'Smoothing: number of passes',
            "Строит рельеф из векторных данных мультисеточной интерполяцией от грубой сетки к тонкой, по мотивам ANUDEM. Каждый тип входа работает своим ограничением: точки высот и изолинии - жёсткие узлы, тальвеги - принудительное падение вниз по течению (вершины линий должны идти вниз по течению, водотоки OSM и выход инструмента 6.02 подходят как есть), обрывы - барьер **Урез** работает в двух режимах. Плоскость заливает всю площадь внутри\nровной отметкой - это зеркало озера или пруда. Изолиния закрепляет\nтолько линию берега, а поверхность внутри остаётся за точками и\nструктурными линиями. Так строится русло с дном по промерам и\nтальвегу. Переключается галочкой **Урез как плоскость**.\n\nУрез-изолиния и **Заполнить понижения в итоге** работают навстречу друг другу. Первое строит русло, второе его заравнивает, потому что для заполнения русло это обычная яма. Заполнение нужно рельефу суши, чтобы вода стекала, и вредно ЦМР с дном. При таком сочетании инструмент предупреждает в журнале.\n\nсглаживания, поверхности по сторонам независимы, урез воды - по трём приоритетам на каждый объект: у полигона с трёхмерными вершинами урез интерполируется по их высотам и наклоняется вдоль русла, у полигона с отметкой в поле держится плоскостью, без того и другого уровень берётся по минимуму берега. Разнотипные объекты в одном слое разбираются каждый своей веткой. Нужен хотя бы один слой с высотами: точки или изолинии. Все слои приводятся к СК первого заданного слоя, она должна быть метрической. Финальное заполнение понижений флажком. Выход: GeoTIFF float32, высоты в метрах, nodata -9999, слой в группе Топография.\n\n**Трёхмерные тальвеги.** Если у линии тальвега есть отметки вершин, они становятся жёсткими узлами, а не только условием падения. Промер по руслу перестаёт быть подсказкой и начинает задавать дно. Отметки при этом один раз приводятся к падающим вниз по течению, потому что измерения шумят, и вершина, ушедшая вверх, спорила бы с принуждением падения каждую итерацию. Правка идёт только вниз, наибольшая её величина печатается в журнал. Линия без отметок ведёт себя как прежде, разнотипный слой разбирается по объектам.\n\n**Вес измеренных отметок** решает спор в общей ячейке. Точки высот и вершины уплотнённых изолиний идут одним потоком жёстких узлов, и при совпадении в ячейке простое среднее уравнивает их в правах. Измеренная отметка снята прибором, а вершина горизонтали нарисована по линии сечения и уклоняется на пределах половины сечения, поэтому вес больше единицы отдаёт ячейку измерению. Единица (по умолчанию) сохраняет прежнее поведение, старые прогоны воспроизводятся.\n\n**Граница области построения** ограничивает поверхность полигоном, как outer boundary в САПР. Маска накладывается после интерполяции, а не отсечением входа. Данные снаружи продолжают формировать поверхность у самой границы, и края не заворачиваются. Слой границы можно подавать в любой системе координат, геометрия переводится сама.": 'The **water edge** works in two modes. A plane fills the whole area inside with a flat elevation - that is the mirror of a lake or a pond. A contour fixes only the shore line, while the surface inside stays with the points and the structural lines: this is how a channel with a bed is built from soundings and a thalweg. Switched by the **Water edge as a plane** checkbox.\n\nA contour water edge and **Fill depressions at the end** work against each other: the first builds a channel, the second levels it out, because for the filling a channel is an ordinary pit. The filling is needed for the relief of the land so that water runs off, and it is harmful to a DEM with a bed. With such a combination the tool warns in the log.\n\nBuilds terrain from vector data by multigrid interpolation from a coarse grid to a fine one, in the spirit of ANUDEM. Every input type works as its own constraint: elevation points and contours are hard nodes, streamlines force a downstream drop (line vertices must run downstream, OSM watercourses and the output of tool 6.02 fit as is), cliffs are smoothing barriers with independent surfaces on both sides, the water edge follows three priorities per feature: a polygon with three-dimensional vertices gets its edge interpolated from their heights and sloped along the channel, a polygon with an elevation field is held as a plane, and without either the level is taken from the shore minimum. Mixed feature types in one layer are handled each by its own branch. At least one layer with elevations is required: points or contours. All layers are brought to the CRS of the first given layer, which must be metric. Final depression filling by checkbox. Output: a float32 GeoTIFF, elevations in meters, nodata -9999, the layer in the Topography group.\n\n**Three-dimensional thalwegs.** When a thalweg line carries vertex elevations, they become hard nodes rather than merely a fall condition: a survey along the channel stops being a hint and starts setting the bed. The elevations are brought once to a downstream fall, because measurements are noisy and a vertex that goes uphill would fight the fall enforcement on every iteration. The correction only goes downwards and its largest value is printed to the log. A line without elevations behaves as before, and a mixed layer is handled object by object.\n\nThe **The weight of measured elevations** settles the dispute inside a shared cell. Spot heights and the vertices of densified contours go as one stream of hard nodes, and when they land in the same cell a plain average puts them on an equal footing. A measured elevation was taken with an instrument, while a contour vertex was drawn along a section line and errs within half a contour interval, so a weight above one gives the cell to the measurement. One (the default) keeps the previous behaviour and old runs reproduce.\n\n**Boundary of the build area** limits the surface to a polygon, like the outer boundary in a CAD system. The mask is applied after the interpolation rather than by clipping the input: data outside keep shaping the surface right at the boundary, so the edges do not curl. The boundary layer may be supplied in any coordinate system, the geometry is transformed automatically.',
    "Готовит ЦМР к анализу двумя независимыми модификациями, каждая своим флажком. Сглаживание рельефа (FPDEMS, метод Линдсея и др. 2019) убирает избыточную шероховатость спутниковых моделей, но сохраняет бровки, стенки террас и берега рек. Фильтр работает не с высотами, а с полем нормалей поверхности, поэтому не заваливает структурные линии, в отличие от среднего и гауссова фильтров. Порог различия нормалей меньше - агрессивнее сохранение граней. Заполнение понижений (Планшона-Дарбу) поднимает ложные ямы, чтобы поток не останавливался. Epsilon задаёт минимальный уклон на плоскостях. Ноль поднимает только ямы до слива, положительное строит сквозной уклон, нужный для D8. Порядок: сначала сглаживание, потом заполнение. Выход: GeoTIFF float32, слой в группе Топография.": 'Prepares a DEM for analysis with two independent modifications, each by its own checkbox. Terrain smoothing (FPDEMS, Lindsay et al. 2019) removes excessive roughness of satellite models but preserves edges, terrace walls and river banks: it works on the field of surface normals rather than heights, so it does not flatten structural lines, unlike mean and Gaussian filters. A smaller normals-difference threshold preserves edges more aggressively. Depression filling (Planchon-Darboux) raises spurious pits so flow does not stop. Epsilon sets the minimum slope on flats: zero raises pits to the spill only, positive builds a through slope needed for D8. Order: smoothing first, then filling. Output: a float32 GeoTIFF, the layer in the Topography group.',

    "В поле «Ось ствола» подан не точечный слой. Нужна точка устья, вокруг неё разворачивается стенка ствола.":
        'The "Shaft axis" field was given a non-point layer. A collar point is required: the shaft wall is unwrapped around it.',
    "Во входном рельефе ступеней не было: притяжение к уровням %.3g, это ниже порога 1.5. Сглаживание всё равно сдвинуло отметки на %.4g м. Проверьте по 2.10, нужен ли этот шаг. Если ступеней нет, берите исходный рельеф.":
        'The input relief had no terracing: attraction to levels %.3g, which is below the 1.5 threshold. Smoothing still moved elevations by %.4g m. Check with 2.10 whether this step is needed: with no terracing, take the original relief.',
    'Отметки записаны в геометрию линий, поэтому они легли в отдельный файл: %s. По заданному пути %s остался слой без Z. В моделях и скриптах берите путь из результата, а не тот, что задавали.':
        'Elevations are written into the geometry of the lines, so they went to a separate file: %s. The layer at the given path %s is left without Z. In models and scripts take the path from the result, not the one you supplied.',
    "Уклон не посчитан ни в одной ячейке. Во входной ЦМР нет данных, либо всё закрыто nodata.":
        'Slope was not computed in a single cell: the input DEM has no data, or everything is covered by nodata.',
    'Уклон: от %.4g до %.4g градусов, медиана %.4g.':
        'Slope: from %.4g to %.4g degrees, median %.4g.',
    'Ячеек с данными %d из %d, из них плоских без экспозиции %d.':
        'Cells with data %d of %d, of them flat with no aspect %d.',
    'из файла поверхности': 'from the surface file',
    "Вызов без параметров: %s. Взяты значения из объявления инструмента. Значения прошлого запуска тут не подставляются. С ними один и тот же вызов давал на разных машинах разный результат. Задайте эти параметры явно, если нужны не заявленные значения.":
        'Called without parameters: %s. The values declared by the tool are used. Values of the previous run are not substituted here: with them the same call gave a different result on different machines. Set these parameters explicitly if you need values other than the declared ones.',
    'Система кригинга не решилась в %d ячейках из %d, это %.2g%% оценённой площади. Там значение взято по обратным расстояниям до тех же соседей, а дисперсия принята наибольшей. Обычные причины: совпадающие пробы, нулевой наггет, вырожденная вариограмма.':
        'The kriging system did not solve in %d cells out of %d, which is %.2g%% of the estimated area. There the value is taken by inverse distances to the same neighbours, and the variance is set to the largest one. Usual causes: coincident samples, a zero nugget, a degenerate variogram.',
    'скорость фильтрации q, м/сут': 'specific discharge q, m/day',
    'расход через ширину Q, м²/сут': 'discharge per width Q, m2/day',
    'Векторов потока: %d (шаг %d яч.). Поворот по полю «az», размер по полю «q», в нём %s. Вид величины и единица продублированы полями «kind» и «units».':
        'Flow vectors: %d (step %d cells). Rotation by the "az" field, size by the "q" field, which holds %s. The kind of quantity and the unit are duplicated by the "kind" and "units" fields.',
    'Не задан ни растр коэффициента фильтрации K, ни растр водопроводимости T. По закону Дарси расход это произведение градиента напора на одно из них, и без них считать нечего. Если нужен только градиент напора с направлением потока, возьмите инструмент «Гидравлический градиент».':
        'Neither the hydraulic conductivity raster K nor the transmissivity raster T is set. By Darcy law the discharge is the product of the head gradient and one of them, and without them there is nothing to compute. If you need only the head gradient with the flow direction, take the "Hydraulic gradient" tool.',
    'Инклинометрия: замеров %d по %d скважинам, вертикаль принята за %g. Ось строится методом минимальной кривизны, интервалы выносятся вдоль неё, отбор по коридору идёт по всей оси.':
        'Deviation survey: %d stations over %d holes, vertical taken as %g. The axis is built by the minimum curvature method, the intervals are placed along it, and the corridor selection follows the whole axis rather than the collar.',
    'Инклинометрия: наибольший шаг между замерами %.1f м.':
        'Deviation survey: the largest step between stations is %.1f m.',
    'Инклинометрия: наклонных скважин %d, наибольший снос забоя %.1f м (скв. %s). Без замеров %d скважин, они считаются вертикальными.':
        'Deviation survey: %d inclined holes, the largest bottom-hole offset is %.1f m (hole %s). %d holes have no stations and are treated as vertical.',
    '4.13 Содержания по пласту в устьях':
        '4.13 Bed grades at the collars',
    "Значения с низким охватом остаются в слое. Выбрасывать ли их, решает пользователь. Отбирайте по полю «cover» перед кригингом.":
        'Values with low coverage stay in the layer: throwing them away for the user would be wrong. Filter by the "cover" field before kriging.',
    'Интервалы по стволу (interval, таблица)':
        'Intervals along the hole (interval, table)',
    'Код пласта':
        'Bed code',
    'Наименьший охват пласта пробами, доля':
        'Smallest sample coverage of the bed, fraction',
    'Не выбрано ни одного поля содержаний. Набор компонентов у разных предприятий разный, поэтому задаётся полями самой таблицы проб.':
        'No grade field is selected. The set of components differs between companies, so it is taken from the fields of the sample table itself.',
    'Не задан выходной слой.':
        'The output layer is not set.',
    'Не задан код пласта. Он берётся из поля кода в таблице интервалов, например КрII.':
        'The bed code is not set. It comes from the code field of the interval table, for example KrII.',
    'Не найдены поля: %s. Укажите их явно.':
        'Fields not found: %s. Set them explicitly.',
    "Ни одна скважина не получила значений. Устья не стыкуются с интервалами по идентификатору.":
        'No hole received any value: the collars do not join the intervals by identifier.',
    'Нужны три таблицы: устья, интервалы и пробы.':
        'Three tables are required: collars, intervals and samples.',
    'Пласт «%s» не встретился ни в одной скважине. Проверьте код и поле кода.':
        'The bed "%s" was not met in any hole. Check the code and the code field.',
    'Поле идентификатора скважины, интервалы':
        'Hole identifier field, intervals',
    'Поле идентификатора скважины, пробы':
        'Hole identifier field, samples',
    'Поле идентификатора скважины, устья':
        'Hole identifier field, collars',
    'Поле кровли интервала (обычно from)':
        'Interval top field (usually from)',
    'Поле кровли пробы (обычно from)':
        'Sample top field (usually from)',
    'Поле подошвы интервала (обычно to)':
        'Interval bottom field (usually to)',
    'Поле подошвы пробы (обычно to)':
        'Sample bottom field (usually to)',
    'Поля содержаний':
        'Grade fields',
    'Пробы опробования (chem, таблица)':
        'Assay samples (chem, table)',
    'Содержания %s в устьях':
        'Grades of %s at the collars',
    'Содержания в устьях':
        'Grades at the collars',
    'Устья скважин (collar, точки)':
        'Collars (collar, points)',
    'Химия: приведено к %d интервалам пласта «%s» в %d скважинах, средний охват %.0f процентов.':
        'Chemistry: composited to %d intervals of the bed "%s" in %d holes, mean coverage %.0f percent.',
    'Химия: проб %d по %d скважинам, компоненты %s.':
        'Chemistry: %d samples over %d holes, components %s.',
    'Химия: скважин без проб по пласту %d, с охватом ниже порога %d, с перекрытием проб %d.':
        'Chemistry: %d holes without samples in the bed, %d below the coverage threshold, %d with overlapping samples.',
    "Средневзвешенные содержания по одному пласту, вынесенные в точки устьев скважин.\n\nНа входе три таблицы модели бурения: устья collar, интервалы interval с кодами пластов и пробы опробования chem с содержаниями. Проба стыкуется с интервалом по глубинам, а не по номеру записи. Нарезка опробования и нарезка литологии совпадают редко. Проба может лежать внутри пласта, пересекать границу двух или покрывать несколько.\n\nВес пробы это длина её перекрытия с пластом, поэтому проба, попавшая частично, учитывается частично.\n\n**Отсутствующее содержание не считается нулём.** Проба без значения по компоненту выпадает из среднего вместе со своим весом, а в результат кладётся охват, доля пласта, обеспеченная данными по этому компоненту. Подстановка нуля дала бы заведомо заниженное среднее, и тем сильнее, чем реже компонент встречается.\n\nНабор компонентов у разных предприятий разный, поэтому выбирается из полей самой таблицы, а не задан списком.\n\nВыход это точечный слой устьев: содержания, охват по каждому компоненту, мощность пласта по стволу и количество задевших проб. Слой готов ко входу 1.01 кригинга.":
        'Weighted-average grades of one bed, brought out to the points of the well collars.\n\nThree tables of the drilling model are the input: the collars, the intervals with bed codes, and the assay samples with grades. A sample is joined to an interval by depths rather than by record number: the sampling grid and the lithology grid rarely coincide, and a sample may lie inside a bed, cross the boundary of two, or span several.\n\nThe weight of a sample is the length of its overlap with the bed, so a sample that falls in partly is counted partly.\n\n**A missing grade is not treated as zero.** A sample without a value for a component drops out of the average together with its weight, and the coverage goes into the result: which share of the bed is backed by data for that particular component. Substituting zero would give a knowingly understated average, the more so the rarer the component is.\n\nThe set of components differs between companies, so it is chosen from the fields of the table itself rather than fixed by a list.\n\nThe output is a point layer of the collars: the grades, the coverage for each component, the thickness of the bed along the hole and the number of samples that touched it. The layer is ready as an input for 1.01 kriging.',
    'В таблице химии не найдены поля: %s. Укажите их явно.':
        'Fields not found in the chemistry table: %s. Set them explicitly.',
    "Кладёт скважины на чертежи разрезов из пары слоёв модели бурения: устья collar (hole_id, z, eoh, точки) и таблица интервалов interval (hole_id, from, to, code, глубины по стволу от устья). Таблица интервалов тоже необязательна. Без неё на чертёж идут стволы и подписи. Положение и глубину скважин показывают и на стадии проекта, когда геология ещё не описана. Длину ствола в этом случае задаёт только забой eoh, и скважина без забоя пропускается с указанием их количества.\n\nТретья таблица, **химия**, необязательна. С ней колонка красится не по коду пласта, а по содержанию. Выберите поле, и полосы получат непрерывную шкалу от бледной к густой, а размах значений уйдёт в журнал.\n\nВажно: при заданной химии колонка режется ПРОБАМИ, а не пластами. Это другая нарезка, и в одном слое они не совмещаются. Пробу берут по керну, границы пластов проводят по описанию. Интервалы литологии в этом случае на чертёж не идут. Проба без значения остаётся серой полосой, а не пропадает.\n\nЧетвёртая таблица, **инклинометрия**, необязательна. Без неё скважина считается вертикальной.\n\nИнклинометрия задаёт ось замерами: скважина, глубина по стволу, азимут от севера, зенитный угол. Соглашение об отсчёте вертикали определяется по самим данным. В одних базах вертикальная скважина это ноль, в других минус девяносто, и принятый отсчёт называется в журнале. Ось строится методом минимальной кривизны - между соседними замерами ствол считается дугой окружности, а не ломаной. Касательный метод при редких замерах уводит забой на десятки метров.\n\nС инклинометрией меняются три вещи. Интервалы выносятся вдоль оси, поэтому кровля и подошва пласта стоят на разных расстояниях по разрезу. Ствол выходит ломаной, а не отрезком. Отбор по коридору идёт по всей оси, а не по устью. Скважина с далёким устьем, но забоем у самой линии, иначе потерялась бы. Демонстрационный набор с наклонными скважинами выдаёт 4.10.\n\nТакую пару выдают «Пример для разреза» и выгрузка из Геоконструктора. Поля обеих таблиц находятся сами по ожидаемым именам, выбор полей спрятан в дополнительные параметры.\n\nЛинии, вертикальный масштаб и раскладка берутся из определения разреза, которое выдаёт «Разрез по линии». Один прогон кладёт колонки сразу на все чертежи, каждая скважина попадает на все разрезы, к которым она ближе коридора. Глубины переводятся в отметки вычитанием из z.\n\nЧитатель терпимый: пустые глубины пропускаются, перепутанные from и to меняются местами, перехлёсты и интервалы за забоем рисуются как есть, всё пропущенное считается и выводится сводкой в журнал. Прочие колонки таблицы интервалов едут в атрибуты как есть.\n\nПодпись устья берётся из поля number (или name, label), а без него из hole_id. Поле можно указать в дополнительных параметрах.\n\nПо умолчанию колонки обрезаются рамкой чертежа zmin и zmax из определения: интервал на кромке подрезается, интервал целиком за рамкой пропускается, ствол и подпись зажимаются рамкой. Допуск в дополнительных параметрах расширяет рамку, галочка выключает обрезку совсем. В атрибутах ztop и zbot остаются настоящие отметки интервала, обрезается только геометрия.\n\nЧертёж разреза - необязательный вход с полигонами полос из 4.01: колонки режутся по верхней и нижней огибающей полос в своей позиции, скважины не выходят за чертёж. Колонка за краем полос этим входом не режется, там работает рамка.\n\nЦвет интервала берётся из справочника пластов (слоя проекта) по коду пласта. Тот же справочник подаётся в 4.01, поэтому колонки скважин и полосы пластов совпадают по цвету, а порядок категорий в легенде идёт по залеганию. Коды вне справочника сохраняют свой детерминированный цвет. Без справочника всё работает как раньше.\n\nПодписи содержаний вешаются на слой **Якоря подписей интервалов**: точка посередине каждого интервала со всеми его атрибутами. На тонких полосах интервалов подписи ложатся неровно и на густой сети слипаются, а на точках размещение идёт штатным способом. Составная подпись собирается обычным выражением по полям интервала.":
        'Places boreholes onto section drawings from a drilling-model pair: collars (hole_id, z, end of hole) and the interval table (hole_id, from, to, code). Every borehole lands on every drawing of the definition, depths become elevations, the interval columns go into the attributes as is.\n\nThe collar label comes from the number field (or name, label), and without it from hole_id. The field can be set in the advanced parameters.\n\nBy default the columns are clipped by the drawing frame zmin and zmax from the definition: an interval on the edge is trimmed, an interval entirely beyond the frame is skipped, the trace and the label are clamped by the frame. The tolerance in the advanced parameters widens the frame, the checkbox turns clipping off. The ztop and zbot attributes keep the true interval elevations, only the geometry is clipped.\n\nThe section drawing is an optional input with the band polygons from 4.01: the columns are cut by the upper and lower envelope of the bands at their own position, so boreholes do not stick out of the drawing. A column beyond the bands is not cut by this input, the frame works there.\n\nThe interval colour comes from the bed reference (a project layer) by the bed code. The same reference goes into 4.01, so the borehole columns and the bed bands match in colour, and the order of the legend categories follows the bedding. Codes outside the reference keep their own deterministic colour. Without a reference everything works as before.\n\nLabels of grades are attached to the **Label anchors of intervals** layer: a point in the middle of every interval with all of its attributes. On thin interval bands the labelling engine places text poorly and on a dense network everything sticks together, on points the placement is regular. A composite label is assembled by an ordinary expression over the interval fields.\n\nThe table of intervals is optional as well. Without it the drawing receives the holes and the labels: the position and the depth of the holes are worth showing at the design stage too, before the geology is described. The length of a hole is then set by the end of hole depth alone, and a hole without it is skipped with their number reported.\n\nA third table, the **chemistry**, is optional. With it a column is coloured by the grade rather than by the bed code: choose a field, and the bands get a continuous scale from pale to dense, while the range of values goes to the log.\n\nImportant: with the chemistry set, the column is sliced by SAMPLES rather than by beds. This is a different slicing, and the two do not combine in one layer: a sample is taken from the core, while the bed boundaries are drawn from the description. The lithology intervals do not go to the drawing in that case. A sample without a value stays a grey band rather than disappearing.\n\nA fourth table, **inclinometry**, is optional: without it a hole is treated as vertical, as before.\n\nInclinometry defines the axis by survey stations: hole, measured depth along the hole, azimuth from north, zenith angle. The convention for the vertical is detected from the data itself: in some databases a vertical hole is zero, in others it is minus ninety, and the convention taken is named in the log. The axis is built by the minimum curvature method - between two stations the hole is taken as an arc of a circle rather than a straight leg: with sparse stations the tangential method carries the bottom tens of metres away.\n\nInclinometry changes three things. The intervals are carried along the axis, so the roof and the floor of a bed stand at different distances along the section. The hole comes out as a polyline rather than a segment. The corridor selection runs over the whole axis rather than over the collar: a hole with a distant collar but a bottom close to the line would otherwise be lost. A demonstration set with inclined holes is produced by 4.10.\n\n',
    'Поле идентификатора скважины, химия':
        'Hole identifier field, chemistry',
    'Поле содержания для раскраски':
        'Grade field for colouring',
    'Химия (chem, таблица)':
        'Chemistry (chem, table)',
    'Химия задана: колонка режется пробами, а не пластами. Интервалы литологии на чертёж не идут - это другая нарезка, и в одном слое они не совмещаются.':
        'Chemistry is set: the column is sliced by samples rather than by beds. The lithology intervals do not go to the drawing - this is a different slicing, and the two do not combine in one layer.',
    'Химия: в поле «%s» нет ни одного числового значения, красить нечем. Колонки выходят серыми.':
        'Chemistry: the "%s" field holds no numeric value at all, there is nothing to colour by. The columns come out grey.',
    'Химия: колонки покрашены по полю «%s». Значения от %.4g до %.4g, медиана %.4g, проб со значением %d из %d. Полосы без значения остаются серыми.':
        'Chemistry: the columns are coloured by the "%s" field. Values from %.4g to %.4g, median %.4g, %d samples out of %d carry a value. Bands without a value stay grey.',
    'нет данных':
        'no data',
    '3D: интервалов по оси инклинометрии %d из %d, остальные отвесно от устья.':
        '3D: %d intervals out of %d follow the deviation-survey axis, the rest hang vertically from the collar.',
    'Средний уклон водосбора, градусы':
        'Mean slope of the catchment, degrees',
    'Длина ГЛАВНОГО водотока от створа до истока, км':
        'Length of the MAIN stream from the gauge to the source, km',
    'Падение главного водотока, м':
        'Fall of the main stream, m',
    'СП 33-101: средний уклон склонов Iск, промилле':
        'SP 33-101: mean slope of the hillsides Isk, permille',
    'СП 33-101: суммарная длина ГОРИЗОНТАЛЕЙ, км':
        'SP 33-101: total length of the CONTOURS, km',
    'СП 33-101: суммарная длина горизонталей, км':
        'SP 33-101: total length of the contours, km',
    'СП 33-101: средневзвешенный уклон водотока, промилле':
        'SP 33-101: weighted mean slope of the stream, permille',
    'Длина речной СЕТИ внутри водосбора, км':
        'Length of the stream NETWORK inside the catchment, km',
    'Длина речной сети внутри водосбора, км':
        'Length of the stream network inside the catchment, km',
    'Густота речной сети, км на км²':
        'Stream network density, km per km²',
    'Порог аккумуляции для длины речной сети, ячеек (0 = не считать)':
        'Accumulation threshold for the stream network length, cells (0 = do not compute)',
    'Длина речной сети внутри водосбора при пороге аккумуляции %.4g ячеек: поля net_km и net_dens. Порог решает, что считать водотоком, и длина меняется вместе с ним в разы.':
        'The length of the stream network inside the catchment at an accumulation threshold of %.4g cells: the net_km and net_dens fields. The threshold decides what counts as a stream, and the length changes with it severalfold.',
    'Расчёт по СП 33-101 при сечении %.4g м: средний уклон склонов Iск и средневзвешенный уклон водотока. Поле sp_iso_km это суммарная длина ГОРИЗОНТАЛЕЙ в водосборе, множитель Σli в формуле, а не длина водотоков. Эти величины отличаются от физических и осмысленны только внутри нормативной методики.':
        'The SP 33-101 computation at a contour interval of %.4g m: the mean slope of the hillsides Isk and the weighted mean slope of the stream. The sp_iso_km field is the total length of the CONTOURS within the catchment, the Σli factor of the formula, not the length of the streams. These quantities differ from the physical ones and make sense only within the normative method.',
    ' (назван «%s»)':
        ' (named «%s»)',
    '8.01 Принять LandXML':
        '8.01 Read LandXML',
    '8.02 Записать LandXML':
        '8.02 Write LandXML',
    'Пишет набор файлов LandXML с одной и той же местностью, записанной по-разному. Нужен, чтобы проверить чтение на материале, ответ по которому известен заранее, и чтобы увидеть, как выглядит файл, пришедший из чужой программы.\n\nГеометрия во всех файлах одна: двенадцать съёмочных точек, две линии, поверхность из двадцати точек, трасса длиной 240 м с круговой кривой, продольный профиль и три створа. Различается только способ записи, поэтому результаты чтения сопоставимы между собой.\n\nВарианты отвечают тому, что программы пишут на деле. Футы выгружает Civil 3D, поверхность одними точками без граней тоже он, в режиме выгрузки точками. Поверхность одними бровками пишет Trimble Business Center, когда отдаёт трассу поверхностью. Порядок координат в схеме не закреплён, поэтому есть файл с обратным порядком. Раздел единиц и система координат по схеме необязательны, и файлы без них встречаются.\n\nПорядок работы простой. Напишите файлы, подайте их в **8.01 Принять LandXML** и сверьте журнал с описанием варианта. Для файла с обратным порядком координат снимите флажок порядка, иначе точки уедут за экватор.':
        "Writes a set of LandXML files holding one and the same terrain written in different ways. It is needed to check the reading against material whose answer is known in advance, and to see what a file coming from somebody else's program looks like.\n\nThe geometry is the same in every file: twelve survey points, two lines, a surface of twenty points, an alignment 240 m long with a circular curve, a profile and three cross sections. Only the way of writing differs, so the reading results are comparable.\n\nThe variants follow what the programs actually write. Feet are exported by Civil 3D, and so is the surface as points without faces, in its point export mode. The surface by breaklines alone is written by Trimble Business Center when it hands over an alignment as a surface. The coordinate order is not fixed by the schema, so there is a file with the reverse order. The units section and the coordinate system are optional by the schema, and files without them turn up.\n\nThe workflow is simple. Write the files, feed them into **8.01 Read LandXML** and check the log against the variant description. For the file with the reverse coordinate order clear the order checkbox, otherwise the points land beyond the equator.",
    '08. Обмен данными':
        '08. Data exchange',
    '8.03 Пример LandXML (демо)':
        "8.03 Example LandXML (demo)",
    'Варианты':
        'Variants',
    'Папка для файлов':
        'Folder for the files',
    'Не задана папка.':
        'No folder is set.',
    'Файлов записано: %d':
        'Files written: %d',
    'Подайте их в «8.01 Принять LandXML». Для файла с обратным порядком координат снимите флажок порядка.':
        'Feed them into "8.01 Read LandXML". For the file with the reverse coordinate order clear the order checkbox.',
    'Базовый: метры, север-восток, точки и грани':
        'Base: metres, northing-easting, points and faces',
    'Обратный порядок координат: восток-север':
        'Reverse coordinate order: easting-northing',
    'Футы (US survey foot)':
        'Feet (US survey foot)',
    'Без раздела единиц':
        'Without the units section',
    'Без системы координат':
        'Without a coordinate system',
    'Поверхность точками без граней':
        'Surface as points without faces',
    'Поверхность одними бровками':
        'Surface by breaklines alone',
    'Трасса с переходной кривой':
        'Alignment with a transition curve',
    'Точки без отметки, с oID и pntSurv':
        'Points without an elevation, with oID and pntSurv',
    'Трасса без профиля и створов':
        'Alignment without a profile and cross sections',
    'Метры, координаты север-восток, поверхность точками и гранями, трасса с круговой кривой, профиль и три створа. Одна грань помечена невидимой (i="1") и в чтение не идёт.':
        'Metres, northing-easting order, the surface as points and faces, an alignment with a circular curve, a profile and three cross sections. One face is marked invisible (i="1") and is not read.',
    'То же, но координаты записаны восток-север. Читается верно только при снятом флажке порядка координат.':
        'The same, but the coordinates are written easting-northing. Read correctly only with the coordinate order checkbox cleared.',
    'Футы (US survey foot). Проверяет пересчёт в метры: без него отметки вышли бы втрое больше.':
        'Feet (US survey foot). Exercises the conversion to metres, without which the elevations would come out three times larger.',
    'Без раздела Units. Числа берутся как есть, в журнал идёт предупреждение.':
        'Without the Units section. The numbers are taken as they are and a warning goes to the log.',
    'Без CoordinateSystem. Слои получают систему проекта, в журнал идёт предупреждение.':
        'Without CoordinateSystem. The layers get the project CRS and a warning goes to the log.',
    'Поверхность точками без граней. Триангуляции в файле нет, строить её заново придётся отдельно.':
        'The surface as points without faces. There is no triangulation in the file, it has to be built separately.',
    'Поверхность задана только бровками, без точек и граней. Читается как линии, поверхность при этом не создаётся.':
        'The surface is given by breaklines alone, without points and faces. It is read as lines and no surface is created.',
    'Трасса с переходной кривой. Кривая заменяется хордой, замена считается и пишется в журнал.':
        'An alignment with a transition curve. The curve is replaced by a chord, and the replacements are counted and reported in the log.',
    'Точки без отметки, с атрибутами oID, state и pntSurv вместо name и code. Отметка Z у таких точек пустая.':
        'Points without an elevation, with the oID, state and pntSurv attributes instead of name and code. The Z of such points is empty.',
    'Трасса одной прямой, без профиля и без створов. Проверяет, что выходы профиля и створов при этом не создаются.':
        'An alignment of one straight line, without a profile and without cross sections. Checks that the profile and cross-section outputs are then not created.',
    'LandXML files (*.xml)':
        'LandXML files (*.xml)',
    'В слое трассы нет линии с двумя вершинами.':
        'The alignment layer holds no line with two vertices.',
    'В файле нет ни одного читаемого раздела. Прочитаны бывают CgPoints, PlanFeatures, Surfaces и Alignments.':
        'The file holds no readable section. The ones that are read are CgPoints, PlanFeatures, Surfaces and Alignments.',
    'В файле сначала север, затем восток (по схеме)':
        'The file gives north first, then east (as the schema does)',
    'Граней записано: %d':
        'Faces written: %d',
    'Допуск спрямления кривых, м':
        'Curve chording tolerance, m',
    'Записан файл: %s':
        'File written: %s',
    'Линии LandXML':
        'LandXML lines',
    'Линий записано: %d':
        'Lines written: %d',
    "Не задан ни один слой, записывать нечего.":
        'Not a single layer is given: there is nothing to write.',
    'Не читаются намеренно: %s.':
        'Deliberately not read: %s.',
    'Охват прочитанного: X от %.2f до %.2f, Y от %.2f до %.2f. Если он лёг зеркально, поменяйте порядок координат.':
        'Extent of what was read: X from %.2f to %.2f, Y from %.2f to %.2f. If it came out mirrored, switch the coordinate order.',
    'Поверхность LandXML':
        'LandXML surface',
    'Поверхность «%s»: пропущено скрытых граней %d.':
        'Surface «%s»: hidden faces skipped: %d.',
    'Поверхность: слой трёхмерных граней':
        'Surface: a layer of 3D faces',
    'Поле имени линии':
        'Line name field',
    'Поле имени точки':
        'Point name field',
    'Поле кода точки':
        'Point code field',
    'Поле пикета поперечника':
        'Cross section station field',
    'Поперечники (линии с отметками)':
        'Cross sections (lines with elevations)',
    'Поперечники LandXML':
        'LandXML cross sections',
    "Поперечники записываются только вместе с трассой. Смещение точки считается от оси, и без оси его неоткуда взять.":
        'Cross sections are written only together with an alignment: the offset of a point is measured from the axis, and without an axis there is nowhere to take it from.',
    'Поперечников записано: %d':
        'Cross sections written: %d',
    "Поперечников пропущено: %d. У их трассы в файле нет геометрии, положить их на местность не по чему. В условных координатах рядом с остальными слоями они попали бы в две системы сразу.":
        'Cross sections skipped: %d. Their alignment has no geometry in the file, so there is nothing to place them on the ground by. Giving them out in local coordinates beside the other layers would be worse: the layer would end up in two coordinate systems at once.',
    'Пропущено объектов поверхности: %d. Гранью считается только треугольник, полигоны с другим количеством вершин надо триангулировать заранее.':
        'Surface features skipped: %d. Only a triangle counts as a face, polygons with another vertex count have to be triangulated beforehand.',
    'Профиль LandXML':
        'LandXML profile',
    'Прочитано: точек %d, линий %d, поверхностей %d (граней %d), трасс %d, поперечников %d.':
        'Read: points %d, lines %d, surfaces %d (faces %d), alignments %d, cross sections %d.',
    'Система координат (пусто = из файла)':
        'Coordinate reference system (empty = from the file)',
    'Система координат в файле не указана кодом%s, взята система проекта %s. Проверьте её до работы с результатом.':
        'The file gives no coordinate system code%s, the project system %s is used instead. Check it before working with the result.',
    'Система координат задана вызовом: %s':
        'The coordinate system is given by the call: %s',
    'Система координат из файла: %s':
        'Coordinate system from the file: %s',
    'Слои в градусах. LandXML хранит плоские координаты, перепроецируйте данные в метрическую систему.':
        'The layers are in degrees. LandXML holds plane coordinates, reproject the data into a metric system.',
    'Точек записано: %d':
        'Points written: %d',
    'Точки LandXML':
        'LandXML points',
    'Точки съёмки':
        'Survey points',
    'Трасса (одна линия)':
        'Alignment (a single line)',
    'Трасса записана: длина %.2f м, отметок в профиле %d.':
        'Alignment written: length %.2f m, elevations in the profile %d.',
    'Трассы LandXML':
        'LandXML alignments',
    'Файл LandXML':
        'LandXML file',
    'Файл LandXML не найден.':
        'The LandXML file was not found.',
    "Читает обменный файл LandXML, который пишут программы обработки тахеометрической съёмки: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nИз файла берутся точки съёмки с именем и кодом, именованные линии, поверхность гранями, трасса с пикетажем, продольный профиль и поперечники. Выходы необязательные. Снимите ненужные, файл всё равно разбирается один раз.\n\nПоверхность выдаётся трёхмерными гранями, поэтому её сразу режет разрезом инструмент 4.06. Поперечники ложатся на местность поперёк трассы с отметками в вершинах, такую линию принимают инструменты группы «Гидрология».\n\n**Порядок координат в файле** решает, что записано первым. По схеме это север, затем восток, но пишут и наоборот. Ошибка даёт зеркальный поворот, поэтому охват прочитанного печатается в журнал. Сверьте его с ожидаемым.\n\n**Допуск спрямления кривых** задаёт, насколько ломаная может отходить от дуги. Круговые кривые разбиваются по этому допуску, переходные заменяются хордой, и количество замен идёт в журнал. На них длина трассы занижена.\n\n**Система координат** берётся из файла, если он её называет. Заданная вызовом перекрывает файл.\n\nКадастровые участки, трубопроводные сети, дорожные объекты, полевые измерения и межевые знаки не читаются намеренно. Такие разделы перечисляются в журнале, а не пропускаются молча.":
        'Reads a LandXML exchange file, the format written by the programs that process total station surveys: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nFrom the file it takes survey points with a name and a code, named lines, a surface as faces, an alignment with stationing, a longitudinal profile and cross sections. The outputs are optional: switch off the ones you do not need, the file is parsed once either way.\n\nThe surface comes out as 3D faces, so tool 4.06 cuts it with a section straight away. Cross sections are placed on the ground across the alignment with elevations in their vertices, and a line like that is what the tools of the "Hydrology" group take.\n\n**The coordinate order in the file** decides what is written first. The schema says north, then east, but the reverse is written too. The mistake gives a mirrored turn, so the extent of what was read is printed to the log: check it against what you expect.\n\n**The curve chording tolerance** sets how far the polyline may depart from the arc. Circular curves are split by this tolerance, transition curves are replaced by a chord, and the number of replacements goes to the log: the length of the alignment is understated on them.\n\n**The coordinate system** is taken from the file when the file names it. The one given by the call overrides the file.\n\nCadastral parcels, pipe networks, roadway objects, field observations and monuments are deliberately not read. Such sections are listed in the log rather than passed over in silence.',
    "Собирает обменный файл LandXML из слоёв проекта. Файл открывают программы обработки съёмки: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nВходы необязательные, берётся то, что задано. Точечный слой уходит точками съёмки, линейный именованными линиями, слой трёхмерных граней поверхностью, линия трассы трассой с пикетажем и продольным профилем по отметкам её вершин.\n\n**Поперечники** записываются только вместе с трассой. Смещение точки считается от оси, и без оси его неоткуда взять. Смещение положительно справа по ходу трассы.\n\nФайл всегда пишется в метрах и по схеме, то есть сначала север, затем восток. Система координат берётся у первого заданного слоя и записывается кодом EPSG.\n\nСлои в метрической системе координат обязательны: LandXML хранит плоские координаты, и градусы в нём становятся бессмыслицей.":
        'Assembles a LandXML exchange file from the layers of the project. The file is opened by the programs that process surveys: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nThe inputs are optional, whatever is given is taken. A point layer goes out as survey points, a line layer as named lines, a layer of 3D faces as a surface, an alignment line as an alignment with stationing and a longitudinal profile built from the elevations of its vertices.\n\n**Cross sections** are written only together with an alignment: the offset of a point is measured from the axis, and without an axis there is nowhere to take it from. The offset is positive to the right along the alignment.\n\nThe file is always written in metres and as the schema says, that is north first, then east. The coordinate system is taken from the first layer given and written as an EPSG code.\n\nLayers in a metric coordinate system are required: LandXML holds plane coordinates, and degrees in it turn into nonsense.',
    "Читает обменный файл LandXML, который пишут программы обработки тахеометрической съёмки: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nИз файла берутся точки съёмки с именем и кодом, именованные линии, поверхность гранями, трасса с пикетажем, продольный профиль и поперечники. Выходы необязательные. Снимите ненужные, файл всё равно разбирается один раз.\n\nПоверхность выдаётся трёхмерными гранями, поэтому её сразу режет разрезом инструмент 4.06. Поперечники ложатся на местность поперёк трассы с отметками в вершинах, такую линию принимают инструменты группы «Гидрология».\n\n**Порядок координат в файле** решает, что записано первым. По схеме это север, затем восток, но пишут и наоборот. Ошибка даёт зеркальный поворот, поэтому охват прочитанного печатается в журнал. Сверьте его с ожидаемым.\n\n**Допуск спрямления кривых** задаёт, насколько ломаная может отходить от дуги. Круговые кривые разбиваются по этому допуску, переходные заменяются хордой, и количество замен идёт в журнал. На них длина трассы занижена.\n\n**Система координат** берётся из файла, если он её называет. Заданная вызовом перекрывает файл.\n\n**Поля выходных слоёв.**\n\nТочки съёмки: **name** имя точки из файла, **code** код съёмки, **desc** описание, **z** отметка (пусто, если в файле её нет; в геометрии точки в этом случае стоит ноль).\n\nЛинии: **name** имя линии, **desc** описание, а при его отсутствии имя набора линий, **npts** количество вершин.\n\nПоверхность: **surface** имя поверхности из файла, **tri** номер грани внутри этой поверхности, начиная с единицы. Каждый объект слоя это один треугольник.\n\nТрассы: **name** имя трассы, **desc** описание, **sta_start** пикет начала трассы, **length_m** длина из файла в метрах. Длина берётся объявленной в файле, а не измеряется по ломаной. На спрямлённых кривых они расходятся.\n\nПродольный профиль: **align** имя своей трассы, **npts** количество отметок. Объект это линия трассы в плане, у которой в вершинах стоят отметки профиля.\n\nПоперечники: **align** имя трассы, **sta** пикет поперечника, **name** его имя из файла, **surf** имя поверхности сечения (в файле их бывает несколько на один поперечник, земля и проект, и каждая даёт свою линию), **npts** количество точек.\n\nКадастровые участки, трубопроводные сети, дорожные объекты, полевые измерения и межевые знаки не читаются намеренно. Такие разделы перечисляются в журнале, а не пропускаются молча.":
        'Reads a LandXML exchange file, the format written by the programs that process total station surveys: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nFrom the file it takes survey points with a name and a code, named lines, a surface as faces, an alignment with stationing, a longitudinal profile and cross sections. The outputs are optional: switch off the ones you do not need, the file is parsed once either way.\n\nThe surface comes out as 3D faces, so tool 4.06 cuts it with a section straight away. Cross sections are placed on the ground across the alignment with elevations in their vertices, and a line like that is what the tools of the "Hydrology" group take.\n\n**The coordinate order in the file** decides what is written first. The schema says north, then east, but the reverse is written too. The mistake gives a mirrored turn, so the extent of what was read is printed to the log: check it against what you expect.\n\n**The curve chording tolerance** sets how far the polyline may depart from the arc. Circular curves are split by this tolerance, transition curves are replaced by a chord, and the number of replacements goes to the log: the length of the alignment is understated on them.\n\n**The coordinate system** is taken from the file when the file names it. The one given by the call overrides the file.\n\n**The fields of the output layers.**\n\nSurvey points: **name** the name of the point from the file, **code** the survey code, **desc** the description, **z** the elevation (empty when the file has none; the geometry of the point then carries a zero).\n\nLines: **name** the name of the line, **desc** the description, and the name of the set of lines when there is none, **npts** the number of vertices.\n\nSurface: **surface** the name of the surface from the file, **tri** the number of the face within that surface, starting from one. Every feature of the layer is one triangle.\n\nAlignments: **name** the name of the alignment, **desc** the description, **sta_start** the start station, **length_m** the length from the file in metres. The length is the one declared in the file rather than measured along the polyline: on chorded curves the two differ.\n\nLongitudinal profile: **align** the name of its alignment, **npts** the number of elevations. A feature is the alignment line in plan whose vertices carry the elevations of the profile.\n\nCross sections: **align** the name of the alignment, **sta** the station of the cross section, **name** its name from the file, **surf** the name of the section surface (a file often holds several per cross section, the ground and the design, and each gives its own line), **npts** the number of points.\n\nCadastral parcels, pipe networks, roadway objects, field observations and monuments are deliberately not read. Such sections are listed in the log rather than passed over in silence.',
    "Собирает обменный файл LandXML из слоёв проекта. Файл открывают программы обработки съёмки: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nВходы необязательные, берётся то, что задано. Точечный слой уходит точками съёмки, линейный именованными линиями, слой трёхмерных граней поверхностью, линия трассы трассой с пикетажем и продольным профилем по отметкам её вершин.\n\n**Поперечники** записываются только вместе с трассой. Смещение точки считается от оси, и без оси его неоткуда взять. Смещение положительно справа по ходу трассы.\n\nФайл всегда пишется в метрах и по схеме, то есть сначала север, затем восток. Система координат берётся у первого заданного слоя и записывается кодом EPSG.\n\n**Какие поля читаются со входов.**\n\nУ точек берутся два поля на выбор: имя уходит в атрибут name точки, код в атрибут code. Без выбранного поля имени точка получает порядковый номер, без поля кода код остаётся пустым. Отметка берётся из третьей координаты геометрии, а не из поля.\n\nУ линий берётся одно поле, имя. Без него линия получает порядковый номер. Отметки вершин идут из геометрии, у плоской линии записываются нули.\n\nУ поверхности поля не читаются. Каждый объект должен быть треугольником с отметками в вершинах, всё остальное пропускается со счётом в журнале.\n\nУ трассы поля не читаются, берётся первая линия слоя. Пикетаж начинается с нуля, продольный профиль собирается из отметок её вершин.\n\nУ поперечников берётся одно поле, пикет. Без него пикет вычисляется как средний пикет вершин линии, спроецированных на трассу. Смещения считаются от оси, отметки берутся из вершин.\n\nСлои в метрической системе координат обязательны: LandXML хранит плоские координаты, и градусы в нём становятся бессмыслицей.":
        'Assembles a LandXML exchange file from the layers of the project. The file is opened by the programs that process surveys: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nThe inputs are optional, whatever is given is taken. A point layer goes out as survey points, a line layer as named lines, a layer of 3D faces as a surface, an alignment line as an alignment with stationing and a longitudinal profile built from the elevations of its vertices.\n\n**Cross sections** are written only together with an alignment: the offset of a point is measured from the axis, and without an axis there is nowhere to take it from. The offset is positive to the right along the alignment.\n\nThe file is always written in metres and as the schema says, that is north first, then east. The coordinate system is taken from the first layer given and written as an EPSG code.\n\n**Which fields are read from the inputs.**\n\nTwo fields are taken from the points, both optional: the name goes into the name attribute of the point, the code into the code attribute. Without a name field the point gets an ordinal number, without a code field the code stays empty. The elevation comes from the third coordinate of the geometry rather than from a field.\n\nOne field is taken from the lines, the name. Without it a line gets an ordinal number. The elevations of the vertices come from the geometry, a flat line is written with zeros.\n\nNo fields at all are read from the surface: every feature has to be a triangle with elevations in its vertices, everything else is skipped and counted in the log.\n\nNo fields are read from the alignment, the first line of the layer is taken. The stationing starts at zero and the longitudinal profile is assembled from the elevations of its vertices.\n\nOne field is taken from the cross sections, the station. Without it the station is computed as the mean station of the vertices of the line projected onto the alignment. The offsets are measured from the axis, the elevations come from the vertices.\n\nLayers in a metric coordinate system are required: LandXML holds plane coordinates, and degrees in it turn into nonsense.',
    'Поле пикета створа':
        'Cross section station field',
    'Прочитано: точек %d, линий %d, поверхностей %d (граней %d), трасс %d, створов %d.':
        'Read: points %d, lines %d, surfaces %d (faces %d), alignments %d, cross sections %d.',
    'Створов записано: %d':
        'Cross sections written: %d',
    "Створов пропущено: %d. У их трассы в файле нет геометрии, положить их на местность не по чему. В условных координатах рядом с остальными слоями они попали бы в две системы сразу.":
        'Cross sections skipped: %d. Their alignment has no geometry in the file, so there is nothing to place them on the ground by. Giving them out in local coordinates beside the other layers would be worse: the layer would end up in two coordinate systems at once.',
    'Створы (линии с отметками)':
        'Cross sections (lines with elevations)',
    'Створы LandXML':
        'LandXML cross sections',
    "Створы записываются только вместе с трассой. Смещение точки считается от оси, и без оси его неоткуда взять.":
        'Cross sections are written only together with an alignment: the offset of a point is measured from the axis, and without an axis there is nowhere to take it from.',
    "Собирает обменный файл LandXML из слоёв проекта. Файл открывают программы обработки съёмки: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nВходы необязательные, берётся то, что задано. Точечный слой уходит точками съёмки, линейный именованными линиями, слой трёхмерных граней поверхностью, линия трассы трассой с пикетажем и продольным профилем по отметкам её вершин.\n\n**Створы** записываются только вместе с трассой. Смещение точки считается от оси, и без оси его неоткуда взять. Смещение положительно справа по ходу трассы.\n\nФайл всегда пишется в метрах и по схеме, то есть сначала север, затем восток. Система координат берётся у первого заданного слоя и записывается кодом EPSG.\n\n**Какие поля читаются со входов.**\n\nУ точек берутся два поля на выбор: имя уходит в атрибут name точки, код в атрибут code. Без выбранного поля имени точка получает порядковый номер, без поля кода код остаётся пустым. Отметка берётся из третьей координаты геометрии, а не из поля.\n\nУ линий берётся одно поле, имя. Без него линия получает порядковый номер. Отметки вершин идут из геометрии, у плоской линии записываются нули.\n\nУ поверхности поля не читаются. Каждый объект должен быть треугольником с отметками в вершинах, всё остальное пропускается со счётом в журнале.\n\nУ трассы поля не читаются, берётся первая линия слоя. Пикетаж начинается с нуля, продольный профиль собирается из отметок её вершин.\n\nУ створов берётся одно поле, пикет. Без него пикет вычисляется как средний пикет вершин линии, спроецированных на трассу. Смещения считаются от оси, отметки берутся из вершин.\n\nСлои в метрической системе координат обязательны: LandXML хранит плоские координаты, и градусы в нём становятся бессмыслицей.":
        'Assembles a LandXML exchange file from the layers of the project. The file is opened by the programs that process surveys: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nThe inputs are optional, whatever is given is taken. A point layer goes out as survey points, a line layer as named lines, a layer of 3D faces as a surface, an alignment line as an alignment with stationing and a longitudinal profile built from the elevations of its vertices.\n\n**Cross sections** are written only together with an alignment: the offset of a point is measured from the axis, and without an axis there is nowhere to take it from. The offset is positive to the right along the alignment.\n\nThe file is always written in metres and as the schema says, that is north first, then east. The coordinate system is taken from the first layer given and written as an EPSG code.\n\n**Which fields are read from the inputs.**\n\nTwo fields are taken from the points, both optional: the name goes into the name attribute of the point, the code into the code attribute. Without a name field the point gets an ordinal number, without a code field the code stays empty. The elevation comes from the third coordinate of the geometry rather than from a field.\n\nOne field is taken from the lines, the name. Without it a line gets an ordinal number. The elevations of the vertices come from the geometry, a flat line is written with zeros.\n\nNo fields at all are read from the surface: every feature has to be a triangle with elevations in its vertices, everything else is skipped and counted in the log.\n\nNo fields are read from the alignment, the first line of the layer is taken. The stationing starts at zero and the longitudinal profile is assembled from the elevations of its vertices.\n\nOne field is taken from the cross sections, the station. Without it the station is computed as the mean station of the vertices of the line projected onto the alignment. The offsets are measured from the axis, the elevations come from the vertices.\n\nLayers in a metric coordinate system are required: LandXML holds plane coordinates, and degrees in it turn into nonsense.',
    "Читает обменный файл LandXML, который пишут программы обработки тахеометрической съёмки: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nИз файла берутся точки съёмки с именем и кодом, именованные линии, поверхность гранями, трасса с пикетажем, продольный профиль и створы. Выходы необязательные. Снимите ненужные, файл всё равно разбирается один раз.\n\nПоверхность выдаётся трёхмерными гранями, поэтому её сразу режет разрезом инструмент 4.06. Створы ложатся на местность поперёк трассы с отметками в вершинах, такую линию принимают инструменты группы «Гидрология».\n\n**Порядок координат в файле** решает, что записано первым. По схеме это север, затем восток, но пишут и наоборот. Ошибка даёт зеркальный поворот, поэтому охват прочитанного печатается в журнал. Сверьте его с ожидаемым.\n\n**Допуск спрямления кривых** задаёт, насколько ломаная может отходить от дуги. Круговые кривые разбиваются по этому допуску, переходные заменяются хордой, и количество замен идёт в журнал. На них длина трассы занижена.\n\n**Система координат** берётся из файла, если он её называет. Заданная вызовом перекрывает файл.\n\n**Поля выходных слоёв.**\n\nТочки съёмки: **name** имя точки из файла, **code** код съёмки, **desc** описание, **z** отметка (пусто, если в файле её нет, и тогда в геометрии точки стоит ноль).\n\nЛинии: **name** имя линии, **desc** описание, а при его отсутствии имя набора линий, **npts** количество вершин.\n\nПоверхность: **surface** имя поверхности из файла, **tri** номер грани внутри этой поверхности, начиная с единицы. Каждый объект слоя это один треугольник.\n\nТрассы: **name** имя трассы, **desc** описание, **sta_start** пикет начала трассы, **length_m** длина из файла в метрах. Длина берётся объявленной в файле, а не измеряется по ломаной. На спрямлённых кривых они расходятся.\n\nПродольный профиль: **align** имя своей трассы, **npts** количество отметок. Объект это линия трассы в плане, у которой в вершинах стоят отметки профиля.\n\nСтворы: **align** имя трассы, **sta** пикет створа, **name** его имя из файла, **surf** имя поверхности сечения (в файле их бывает несколько на один створ, земля и проект, и каждая даёт свою линию), **npts** количество точек.\n\nКадастровые участки, трубопроводные сети, дорожные объекты, полевые измерения и межевые знаки не читаются намеренно. Такие разделы перечисляются в журнале, а не пропускаются молча.":
        'Reads a LandXML exchange file, the format written by the programs that process total station surveys: Credo, Trimble Business Center, Topcon Magnet, Leica Infinity, Civil 3D.\n\nFrom the file it takes survey points with a name and a code, named lines, a surface as faces, an alignment with stationing, a longitudinal profile and cross sections. The outputs are optional: switch off the ones you do not need, the file is parsed once either way.\n\nThe surface comes out as 3D faces, so tool 4.06 cuts it with a section straight away. Cross sections are placed on the ground across the alignment with elevations in their vertices, and a line like that is what the tools of the "Hydrology" group take.\n\n**The coordinate order in the file** decides what is written first. The schema says north, then east, but the reverse is written too. The mistake gives a mirrored turn, so the extent of what was read is printed to the log: check it against what you expect.\n\n**The curve chording tolerance** sets how far the polyline may depart from the arc. Circular curves are split by this tolerance, transition curves are replaced by a chord, and the number of replacements goes to the log: the length of the alignment is understated on them.\n\n**The coordinate system** is taken from the file when the file names it. The one given by the call overrides the file.\n\n**The fields of the output layers.**\n\nSurvey points: **name** the name of the point from the file, **code** the survey code, **desc** the description, **z** the elevation (empty when the file has none; the geometry of the point then carries a zero).\n\nLines: **name** the name of the line, **desc** the description, and the name of the set of lines when there is none, **npts** the number of vertices.\n\nSurface: **surface** the name of the surface from the file, **tri** the number of the face within that surface, starting from one. Every feature of the layer is one triangle.\n\nAlignments: **name** the name of the alignment, **desc** the description, **sta_start** the start station, **length_m** the length from the file in metres. The length is the one declared in the file rather than measured along the polyline: on chorded curves the two differ.\n\nLongitudinal profile: **align** the name of its alignment, **npts** the number of elevations. A feature is the alignment line in plan whose vertices carry the elevations of the profile.\n\nCross sections: **align** the name of the alignment, **sta** the station of the cross section, **name** its name from the file, **surf** the name of the section surface (a file often holds several per cross section, the ground and the design, and each gives its own line), **npts** the number of points.\n\nCadastral parcels, pipe networks, roadway objects, field observations and monuments are deliberately not read. Such sections are listed in the log rather than passed over in silence.',
    # окно выбора языка (langdialog.py) и пункт меню
    'Язык…': 'Language…',
    'Язык интерфейса и язык справки': 'Interface language and help language',
    'Язык модулей Информ++': 'Language of the Inform++ plugins',
    'Как в QGIS': 'As in QGIS',
    'Язык интерфейса': 'Interface language',
    'Язык справки': 'Help language',
    "Интерфейс - это меню, названия инструментов и подписи полей. Справка - это боковая справка инструмента, подсказки полей и руководство PDF. Выбор хранится в общих настройках модулей Информ++.":
        'The interface is the menus, the tool names and the field labels. The help is the side help of a tool, the field hints and the PDF manual. The choice is kept in the shared settings of the Inform++ plugins.',
    # псевдонимы полей демо-слоёв (5.13.31)
    "Скважина":
        "Borehole",
    "Отметка кровли, м":
        "Roof elevation, m",
    "Мощность, м":
        "Thickness, m",
    "Содержание X, %":
        "Grade X, %",
    "Напор, м":
        "Head, m",
    "Коэффициент фильтрации K, м/сут":
        "Hydraulic conductivity K, m/day",
    "Водопроводимость T, м²/сут":
        "Transmissivity T, m²/day",
    "Минеральный тип":
        "Mineral type",
    "Значение для дрейфа dz":
        "Drift value dz",
    "Название":
        "Name",
    "Амплитуда разлома":
        "Fault throw",
    "Масса":
        "Mass",
    "Размытие σ, м":
        "Spread σ, m",
    "Начало участка, м":
        "Segment start, m",
    "Конец участка, м":
        "Segment end, m",
    "Дазиметрия (1 = да)":
        "Dasymetry (1 = yes)",
    "Тип линии":
        "Line type",
    "Пара":
        "Pair",
    "Угол падения, °":
        "Dip, °",
    "Азимут падения, °":
        "Dip direction, °",
    "Ожидаемый видимый угол, °":
        "Expected apparent dip, °",
    "Истинный угол падения, °":
        "True dip, °",
    "Истинный азимут падения, °":
        "True dip direction, °",
    "Примечание":
        "Note",
    "Отметка устья, м":
        "Collar elevation, m",
    "Глубина забоя, м":
        "End of hole, m",
    "Глубина от, м":
        "Depth from, m",
    "Глубина до, м":
        "Depth to, m",
    "KCl, %":
        "KCl, %",
    "Глубина по стволу, м":
        "Measured depth, m",
    "Азимут, °":
        "Azimuth, °",
    "Зенитный угол, °":
        "Inclination from vertical, °",
    "Порядок в колонке":
        "Order in the column",
    "Вид тела":
        "Body kind",
    "Цвет":
        "Colour",
    "Толща":
        "Sequence",
    "Поверхность 1, м":
        "Surface 1, m",
    "Поверхность 2, м":
        "Surface 2, m",
    "Поверхность 3, м":
        "Surface 3, m",
    "Поверхность 4, м":
        "Surface 4, m",
    "Поверхность 5, м":
        "Surface 5, m",
    "Поверхность 6, м":
        "Surface 6, m",
    "Наклон оси, °":
        "Axis dip, °",
    "Вид":
        "Kind",
    "Номер вскрытия":
        "Penetration number",
    "Вес":
        "Weight",
    "Точек в линии":
        "Points in the line",
    "Источник":
        "Source",
    "Пласт":
        "Bed",
    "Километраж, км":
        "Chainage, km",
    "Граница левой поймы, м":
        "Left floodplain boundary, m",
    "Граница правой поймы, м":
        "Right floodplain boundary, m",
    "Шероховатость левой поймы":
        "Left floodplain roughness",
    "Шероховатость русла":
        "Channel roughness",
    "Шероховатость правой поймы":
        "Right floodplain roughness",
    "Уклон":
        "Slope",
    "Отметка дна, м":
        "Bed elevation, m",
    "Уровень, м":
        "Level, m",
    "Площадь сечения, м²":
        "Flow area, m²",
    "Подпись":
        "Label",
    "Обеспеченность, %":
        "Exceedance probability, %",
    "Порядок притока":
        "Stream order",
    "Профильная линия":
        "Profile line",
    "Номер по профилю":
        "Order along the profile",
    "Репер":
        "Benchmark",
    "Оседание в предыдущем туре, мм":
        "Subsidence at the previous survey, mm",
    "Скорость оседания, мм/год":
        "Subsidence rate, mm/yr",
    "Относительная координата z":
        "Relative coordinate z",
    # псевдонимы полей выходных слоёв (5.13.32)
    "Причина отбраковки":
        "Reason for rejection",
    "Номер":
        "Number",
    "Значение изолинии":
        "Contour value",
    "Утолщённая (1 = да)":
        "Index contour (1 = yes)",
    "Нижняя граница пояса":
        "Band lower bound",
    "Верхняя граница пояса":
        "Band upper bound",
    "Замкнутое тело (1 = да)":
        "Closed solid (1 = yes)",
    "Наименьший перепад на ячейку":
        "Smallest drop per cell",
    "Средний перепад на ячейку":
        "Mean drop per cell",
    "Слабые данные (1 = да)":
        "Weak data (1 = yes)",
    "Серия":
        "Series",
    "Лаг (расстояние)":
        "Lag (distance)",
    "Полувариограмма γ":
        "Semivariance γ",
    "Пар точек":
        "Point pairs",
    "Профиль обработки":
        "Processing profile",
    "Номер структуры":
        "Structure number",
    "Модель (код)":
        "Model (code)",
    "Силл":
        "Sill",
    "Радиус влияния":
        "Range",
    "Перцентиль обрезки проб, %":
        "Sample clipping percentile, %",
    "Срезать к границе":
        "Cap to the bound",
    "Дата подбора":
        "Fit date",
    "Автор":
        "Author",
    "Вероятность":
        "Probability",
    "Класс":
        "Class",
    "Вероятность от":
        "Probability from",
    "Вероятность до":
        "Probability to",
    "Номер пояса":
        "Band number",
    "Азимут потока, °":
        "Flow azimuth, °",
    "Градиент, м/м":
        "Gradient, m/m",
    "Вид величины":
        "Quantity",
    "Единицы":
        "Units",
    "Код объекта OSM":
        "OSM object id",
    "Тип водотока":
        "Watercourse type",
    "Тип водоёма":
        "Water body type",
    "Порядок Стралера":
        "Strahler order",
    "Аккумуляция в замыкании, ячеек":
        "Accumulation at the outlet, cells",
    "Длина, м":
        "Length, m",
    "Бассейн":
        "Basin",
    "Перепад, м":
        "Drop, m",
    "Вершина или яма":
        "Peak or pit",
    "Для проверки (1 = да)":
        "Held out for checking (1 = yes)",
    "Номер горизонтали":
        "Contour number",
    "Отметка горизонтали, м":
        "Contour elevation, m",
    "Отметка ЦМР, м":
        "DEM elevation, m",
    "Невязка, м":
        "Residual, m",
    "Модуль невязки, м":
        "Absolute residual, m",
    "Номер исходного объекта":
        "Source feature number",
    "Объект":
        "Feature",
    "Водосбор":
        "Catchment",
    "Замыкание водосбора":
        "Catchment outlet",
    "Объём насыпи, м³":
        "Fill volume, m³",
    "Объём выемки, м³":
        "Cut volume, m³",
    "Баланс, м³":
        "Net balance, m³",
    "Площадь насыпи, м²":
        "Fill area, m²",
    "Площадь выемки, м²":
        "Cut area, m²",
    "Наибольшая насыпь, м":
        "Largest fill, m",
    "Наибольшая выемка, м":
        "Largest cut, m",
    "Ячеек":
        "Cells",
    "Вывод":
        "Verdict",
    "Вид линии":
        "Line kind",
    "Перепад поперёк, м":
        "Drop across, m",
    "Средний уклон сторон, °":
        "Mean side slope, °",
    "Причина":
        "Reason",
    "Опорных точек":
        "Support points",
    "Причина пропуска":
        "Reason for skipping",
    "Крутой участок, м":
        "Steep stretch, m",
    "Длина пути, м":
        "Path length, m",
    "Средний уклон":
        "Mean slope",
    "Отметка начала, м":
        "Start elevation, m",
    "Отметка конца, м":
        "End elevation, m",
    "Причина остановки":
        "Reason for stopping",
    "Номер разреза":
        "Section number",
    "Номер пласта":
        "Bed number",
    "Поверхность кровли":
        "Roof surface",
    "Поверхность подошвы":
        "Floor surface",
    "Средняя мощность, м":
        "Mean thickness, m",
    "Длина разреза, м":
        "Section length, m",
    "Положение":
        "Position",
    "Расстояние по разрезу, м":
        "Distance along the section, m",
    "X":
        "X",
    "Y":
        "Y",
    "Шаг выборки, м":
        "Sampling step, m",
    "Низ рамки, м":
        "Frame bottom, m",
    "Верх рамки, м":
        "Frame top, m",
    "Сдвиг чертежа по X":
        "Drawing offset X",
    "Сдвиг чертежа по Y":
        "Drawing offset Y",
    "Вид строки":
        "Row kind",
    "Текст":
        "Text",
    "Отметка кровли интервала, м":
        "Interval top elevation, m",
    "Отметка подошвы интервала, м":
        "Interval bottom elevation, m",
    "Отступ от линии разреза, м":
        "Offset from the section line, m",
    "Цвет интервала":
        "Interval colour",
    "Среднее значение":
        "Mean value",
    "Начало среза по разрезу, м":
        "Slice start along the section, m",
    "Конец среза по разрезу, м":
        "Slice end along the section, m",
    "Исходный слой":
        "Source layer",
    "Видимый угол падения, °":
        "Apparent dip, °",
    "Начало по разрезу, м":
        "Start along the section, m",
    "Конец по разрезу, м":
        "End along the section, m",
    "Замкнуто (1 = да)":
        "Closed (1 = yes)",
    "Зазор в концах":
        "End gap",
    "Площадь сечения":
        "Section area",
    "Плоскостность (0-1)":
        "Planarity (0-1)",
    "Отклонение от плоскости, м":
        "Deviation from the plane, m",
    "Мощность по стволу, м":
        "Thickness along the hole, m",
    "Охват пробами, доля":
        "Sample coverage, fraction",
    "Проб":
        "Samples",
    "Охват по %s, доля":
        "Coverage of %s, fraction",
    "Слой":
        "Layer",
    "Код слоя":
        "Layer id",
    "Роль":
        "Role",
    "Часть сечения":
        "Part of the section",
    "Смоченный периметр, м":
        "Wetted perimeter, m",
    "Вид элемента":
        "Element kind",
    "Строка подвала":
        "Footer row",
    "Номер участка":
        "Part number",
    "Покрытие":
        "Cover",
    "Уровень воды, м":
        "Water level, m",
    "Наибольшая глубина, м":
        "Largest depth, m",
    "Точек в профиле":
        "Points in the profile",
    "Шагов циркуля":
        "Divider steps",
    "Размерность Минковского":
        "Minkowski dimension",
    "Качество аппроксимации R²":
        "Fit quality R²",
    "Имя":
        "Name",
    "Код съёмки":
        "Survey code",
    "Описание":
        "Description",
    "Номер грани":
        "Face number",
    "Пикет начала":
        "Start station",
    "Трасса":
        "Alignment",
    "Поверхность сечения":
        "Section surface",
    "Репер начала":
        "Start benchmark",
    "Репер конца":
        "End benchmark",
    "Длина интервала, м":
        "Interval length, m",
    "Наклон по реперам, мм/м":
        "Tilt by benchmarks, mm/m",
    "Наклон по гриду, мм/м":
        "Tilt by the grid, mm/m",
    "Расхождение наклона, мм/м":
        "Tilt difference, mm/m",
    "Расстояние по профилю, м":
        "Distance along the profile, m",
    "Кривизна по реперам, 10⁻⁶ 1/м":
        "Curvature by benchmarks, 10⁻⁶ 1/m",
    "Кривизна по гриду, 10⁻⁶ 1/м":
        "Curvature by the grid, 10⁻⁶ 1/m",
    "Расхождение кривизны, 10⁻⁶ 1/м":
        "Curvature difference, 10⁻⁶ 1/m",
    "Радиус кривизны, км":
        "Radius of curvature, km",
    "Начальная длина, м":
        "Initial length, m",
    "Текущая длина, м":
        "Current length, m",
    "Деформация по интервалу, мм/м":
        "Strain by interval, mm/m",
    "Оценка по кривизне, мм/м":
        "Estimate from curvature, mm/m",
    "Расхождение, мм/м":
        "Difference, mm/m",
    "Подписи полей в файл не записаны: %s":
        "Field labels were not written to the file: %s",
    # 2.01: третий источник Mapzen (5.13.35)
    'Загружает ЦМР по рамке из открытого хранилища, без регистрации и ключей. Источника четыре.\n\nCopernicus GLO-30 это модель поверхности (DSM), то есть высоты по кронам и кровлям, плиточной мозаикой без швов. GEDTM30 это модель рельефа (DTM, CC BY 4.0), где лес и постройки сняты машинным обучением по ICESat-2 и GEDI. Под пологом леса GEDTM30 точнее, и лежит он единым глобальным COG.\n\nMapzen Terrain Tiles это сборка открытых ЦМР. В России это SRTM 30 м южнее 60-й широты и ArcticDEM севернее. За рубежом в сборку входят национальные модели: США от 1 до 10 м, Великобритания 2 м, Норвегия 10 м, Австралия 5 м, Новая Зеландия 8 м, а также EU-DEM по Европе. Уровень плиток подбирается по размеру ячейки, и там, где есть подробные данные, мелкая ячейка даёт настоящую подробность. Большинство источников сборки это модели поверхности, как GLO-30. Если рамка велика для заданной ячейки, уровень огрубляется, и журнал об этом предупреждает.\n\nGEM-15 это экспериментальный набор Google Research с ячейкой 15 м, высоты от геоида EGM96. Канал DTM это рельеф без леса и построек, DSM это поверхность. России, Китая, Монголии, Гренландии и Антарктиды в наборе нет, вода, снег и лёд вырезаны. Рамка целиком вне покрытия завершается отказом, при частичном покрытии журнал называет долю пустых ячеек.\n\nДанные перепроецируются в метрическую систему координат с кубической интерполяцией. Флажок гидрокоррекции заполняет ложные понижения, чтобы вода текла вниз.\n\nВыход: GeoTIFF float32, высоты в метрах, слой попадает в группу Топография дерева слоёв и готов для изолиний (1.04) и всей группы. Данные: GLO-30 - Copernicus DEM © ESA, GEDTM30 - © OpenGeoHub, CC BY 4.0, Mapzen - открытые источники, перечень и ссылки на авторов печатаются в журнал. GEM-15 - This dataset is produced by Google, CC BY 4.0.\n\n**Размер ячейки** задаётся в метрах целевой системы координат. GLO-30 и GEDTM30 тридцатиметровые, поэтому для них мельче тридцати брать незачем. Подробности от этого не появится, вырастет только объём файла. У Mapzen мельче тридцати имеет смысл там, где в сборке есть подробные национальные данные. У GEM-15 родная ячейка 15 м.\n\n**Сгладить рельеф (FPDEMS)** убирает избыточную шероховатость спутниковой ЦМР, не заваливая бровки. Работает оно не с высотами, а с полем нормалей поверхности. Вес соседа тем больше, чем ближе его нормаль к нормали центра. На бровке нормали по сторонам разные, поэтому сглаживание через неё подавлено, и грань сохраняется. Обычные фильтры вроде среднего или Гаусса размывают всё подряд.\n\nПоведение настраивают три параметра. **Сглаживание: окно нормалей** задаёт размер площадки в ячейках, по которой ищутся соседи. Больше окно - сильнее сглаживание и дольше счёт. **Сглаживание: порог различия нормалей** в градусах решает, что считать бровкой. Сосед с нормалью, отличающейся сильнее порога, в сглаживание не идёт. Меньше порог - больше граней сохраняется, но и шум держится дольше. **Сглаживание: количество проходов** повторяет подгонку высот под сглаженное поле нормалей. Обычно хватает значения по умолчанию, увеличивать стоит, если поверхность осталась ступенчатой.\n\n**Предел количества плиток** страхует от случайно огромной рамки. Плитка это квадрат один на один градус, и запрос на пол-страны означает часы загрузки и гигабайты. При превышении инструмент останавливается и просит уменьшить рамку. Поднимайте предел осознанно.': 'Downloads a DEM by extent from an open store, no registration or keys. Four sources to choose from. Copernicus GLO-30 is a surface model (DSM): heights over canopy and rooftops, a seamless tiled mosaic. GEDTM30 is a terrain model (DTM, CC BY 4.0): forest and buildings removed by machine learning from ICESat-2 and GEDI, more accurate than GLO-30 under forest canopy, a single global COG.\n\nMapzen Terrain Tiles is a compilation of open DEMs. In Russia it is SRTM 30 m south of 60° N and ArcticDEM to the north. Abroad it includes national models: the USA from 1 to 10 m, the UK 2 m, Norway 10 m, Australia 5 m, New Zealand 8 m, and EU-DEM over Europe. The tile level is chosen by the cell size, and where detailed data exist a fine cell gives real detail. Most of its sources are surface models, like GLO-30. If the extent is large for the given cell, the level is coarsened and the log warns about it. GEM-15 is an experimental Google Research dataset with a 15 m cell, heights from the EGM96 geoid. The DTM band is the terrain without forest and buildings, DSM is the surface. Russia, China, Mongolia, Greenland and Antarctica are not in the dataset, water, snow and ice are cut out. An extent entirely outside the coverage ends with a refusal, with partial coverage the log names the share of empty cells. The data is reprojected into a metric coordinate system with cubic resampling. The hydrological correction checkbox fills spurious depressions so water flows downhill. The output is ready for isolines (1.04) and the whole Topography group. Output: a float32 GeoTIFF, elevations in meters, the layer lands in the Topography group of the layer tree. Data: GLO-30 - Copernicus DEM © ESA, GEDTM30 - © OpenGeoHub, CC BY 4.0, Mapzen - open sources, their list and the links to the authors are printed to the log. GEM-15 - This dataset is produced by Google, CC BY 4.0.\n\n**Cell size** is given in metres of the target coordinate system. GLO-30 and GEDTM30 are thirty metres, so for them there is no point taking anything finer: no detail will appear, only the file size will grow. With Mapzen a cell finer than thirty makes sense where the compilation holds detailed national data. GEM-15 has a native 15 m cell.\n\n**Smoothing (FPDEMS)** removes the excess roughness of a satellite DEM without flattening the breaks of slope. It works not on the elevations but on the field of surface normals: the weight of a neighbour is the larger the closer its normal is to the normal of the centre. On a break of slope the normals on the two sides differ, so smoothing across it is suppressed and the edge survives. Ordinary filters such as a mean or a Gaussian blur everything alike.\n\nThree controls tune its behaviour. **Normals window** sets the size of the patch in cells over which the neighbours are looked up: a larger window means stronger smoothing and a longer run. **Normal difference threshold** in degrees decides what counts as a break of slope: a neighbour whose normal differs by more than the threshold does not enter the smoothing. A smaller threshold keeps more edges but also keeps the noise longer. **Number of passes** repeats the fitting of the elevations to the smoothed field of normals: the default is usually enough, raise it if the surface has stayed stepped.\n\n**Tile limit** guards against an accidentally huge extent. A tile is a one-by-one degree square, and a request covering half a country means hours of downloading and gigabytes of data. On exceeding the limit the tool stops and asks for a smaller extent. Raise the limit deliberately.',
    'Mapzen Terrain Tiles (сборка SRTM, ArcticDEM и национальных ЦМР)':
        'Mapzen Terrain Tiles (SRTM, ArcticDEM and national DEMs)',
    'Данные: Mapzen Terrain Tiles (AWS Open Data). По России это SRTM (USGS) и ArcticDEM (PGC). При публикации указывайте авторов по списку: %s':
        'Data: Mapzen Terrain Tiles (AWS Open Data). Over Russia these are SRTM (USGS) and ArcticDEM (PGC). When publishing, credit the authors from the list: %s',
    # 9. Сдвижения (5.13.28)
    "Срок между турами, мес":
        "Interval between surveys, months",
    "Доля предыдущего тура":
        "Share of the previous survey",
    "Демо-мульда: скорость оседания, мм/год":
        "Demo trough: subsidence rate, mm/yr",
    "Скорость: предыдущий тур %.0f %% мульды, срок %.1f мес, наибольшая скорость %.1f мм/год.":
        "Rate: previous survey %.0f %% of the trough, interval %.1f months, largest rate %.1f mm/yr.",
    "Задайте растр кривизны, измеренные интервалы или то и другое.":
        "Set a curvature raster, measured intervals, or both.",
    "ε = mₑ·K·L (действующие Указания)":
        "ε = mₑ·K·L (current Instructions)",
    "Сверка по %d профилям. Расхождение грида с реперами по наклону %.4g мм/м (СКО), по кривизне %.4g 10⁻⁶ 1/м (СКО).":
        "Check over %d profiles. Grid against benchmarks, tilt %.4g mm/m (RMS), curvature %.4g 10⁻⁶ 1/m (RMS).",
    "Формула оценки":
        "Estimation formula",
    "Поле оседания реперов":
        "Benchmark subsidence field",
    "Длина полумульды задана: L = %.1f м.":
        "Half-trough length given: L = %.1f m.",
    "Демо-мульда: оседание, мм":
        "Demo trough: subsidence, mm",
    "Грид оседаний":
        "Subsidence grid",
    "9.03 Пример мульды (демо)":
        "9.03 Example subsidence trough (demo)",
    "Сдвижения":
        "Subsidence",
    "Измеренные интервалы (линии)":
        "Measured intervals (lines)",
    "База разностей %.4g м, ячейка %.4g м, qᵢ = %.4f, qₖ = %.4f.":
        "Difference base %.4g m, cell %.4g m, qᵢ = %.4f, qₖ = %.4f.",
    "В гриде оседаний нет ни одного значения.":
        "The subsidence grid holds no value at all.",
    "В растре кривизны нет значений, оценка пустая.":
        "The curvature raster holds no values, the estimate is empty.",
    "миллиметры":
        "millimetres",
    "Грид в градусах. Наклон и кривизна считаются в метрах, перепроецируйте грид в метрическую СК.":
        "The grid is in degrees. Tilt and curvature are computed in metres, reproject the grid into a metric CRS.",
    "постоянная (δ₀ = 55°)":
        "permanent (δ₀ = 55°)",
    "Реперов без значения или без геометрии: %d, они пропущены.":
        "Benchmarks without a value or a geometry: %d, skipped.",
    "оседание со знаком минус (разность отметок)":
        "subsidence with a minus sign (elevation difference)",
    "Кривизна вдоль наклона, 10⁻⁶ 1/м":
        "Curvature along the tilt, 10⁻⁶ 1/m",
    "Поле имени репера":
        "Benchmark name field",
    "Реперов на двух профилях: %d, шаг %.2f м.":
        "Benchmarks on two profiles: %d, spacing %.2f m.",
    "Поле начальной длины (пусто = длина линии)":
        "Initial length field (empty = line length)",
    "Профиль I-I по формулам Указаний: наибольший наклон %.4g мм/м, кривизна от %.4g до %.4g 10⁻⁶ 1/м.":
        "Profile I-I by the formulas of the Instructions: largest tilt %.4g mm/m, curvature from %.4g to %.4g 10⁻⁶ 1/m.",
    "Горизонтальные деформации земной поверхности, растяжение и сжатие, двумя путями. Растяжение идёт со знаком плюс, сжатие со знаком минус.\n\n**Оценка по кривизне.** Там, где интервалы между реперами не измеряются, деформация оценивается по формуле 4.34 Указаний, ε = mₑ·K·L. Кривизна K берётся из выхода 9.01 (**Кривизна**, 10⁻⁶ 1/м). Коэффициент mₑ зависит от величины кривизны и считается по п. 4.27. Знак деформации идёт от кривизны.\n\n**Длина полумульды** L задаётся числом или вычисляется по глубине, которую задаёт **Глубина разработки** H, L = (ctg δ₀ + ctg ψ)·H. Угол полных сдвижений ψ = 55°. Граничный угол δ₀ выбирается параметром **Граница выработанного пространства**, 55° у постоянных границ и 65° у временных и длительно остановленных.\n\n**Формула оценки** по умолчанию та, что в действующих Указаниях, с длиной полумульды L. В редакции 2014 года вместо L стоял **Интервал l₀** между точками, и та же кривизна давала деформацию примерно на порядок меньше. Вариант оставлен для пересчёта старых отчётов.\n\n**Измеренные интервалы** это линии между соседними реперами. Длины берутся из полей, которые задают **Поле начальной длины** и **Поле текущей длины**. Деформация интервала считается по формуле 4.27 как относительное изменение длины. Флажок **Приводить к 15-метровому интервалу** умножает её на q_ε. Если растр кривизны тоже задан, в каждый интервал пишется и оценка в его середине, а расхождение печатается в журнал. Так проверяется, насколько оценка по кривизне годится на этом участке.\n\nВыходы: растр оценки в мм/м и линейный слой деформаций по интервалам с полями l0_m, l1_m, eps (мм/м), eps_est (оценка) и d_eps (разность).":
        "Horizontal strain of the ground surface, extension and compression, in two ways. Extension goes with a plus sign, compression with a minus sign.\n\n**Estimate from curvature.** Where the intervals between benchmarks are not measured, the strain is estimated by formula 4.34 of the Instructions, ε = mₑ·K·L. The curvature K is taken from the output of 9.01 (**Curvature**, 10⁻⁶ 1/m). The coefficient mₑ depends on the magnitude of the curvature and is computed by clause 4.27. The sign of the strain follows the curvature.\n\n**The half-trough length** L is given as a number or computed from the **Mining depth** H, L = (ctg δ₀ + ctg ψ)·H. The angle of full subsidence ψ = 55°. The limit angle δ₀ is chosen by the **Boundary of the mined-out space** parameter, 55° at permanent boundaries and 65° at temporary and long stopped ones.\n\n**The estimation formula** by default is the one of the current Instructions, with the half-trough length L. In the 2014 edition the **Interval l₀** between points stood in place of L, and the same curvature gave a strain about an order of magnitude smaller. The option is kept for recomputing old reports.\n\n**Measured intervals** are lines between neighbouring benchmarks with an **Initial length field** and a **Current length field**. The strain of an interval is computed by formula 4.27 as the relative change of length. The **Reduce to a 15-metre interval** box multiplies it by q_ε. If the curvature raster is set as well, the estimate at the middle of each interval is written too, and the difference is printed to the log. This shows how well the curvature estimate works on this site.\n\nOutputs: a raster of the estimate in mm/m and a line layer of strain by interval with the fields l0_m, l1_m, eps (mm/m), eps_est (estimate) and d_eps (difference).",
    "Поле профиля (пусто = один профиль)":
        "Profile field (empty = one profile)",
    "Оценка по кривизне против замеров: среднее расхождение %.4g мм/м, СКО %.4g мм/м по %d интервалам.":
        "Curvature estimate against measurements: mean difference %.4g mm/m, RMS %.4g mm/m over %d intervals.",
    "плюс":
        "plus",
    "Максимальное оседание, м":
        "Maximum subsidence, m",
    "определить по данным":
        "detect from the data",
    "Длина полумульды по глубине: H = %.1f м, δ₀ = %.0f°, ψ = %.0f°, L = %.1f м.":
        "Half-trough length from the depth: H = %.1f m, δ₀ = %.0f°, ψ = %.0f°, L = %.1f m.",
    "Реперы профильных линий (демо)":
        "Profile line benchmarks (demo)",
    "Знак оседания определён по данным: %s. Размах от %.4g до %.4g м.":
        "Subsidence sign detected from the data: %s. Range from %.4g to %.4g m.",
    "Мульда оседания над прямоугольной выработкой, построенная по типовой функции S(z) из таблицы Указаний. Наклон и кривизна такой мульды известны заранее, поэтому на ней проверяются 9.01 и 9.02.\n\n**Глубина разработки** H, **Длина выработки** D11 и **Ширина выработки** D12 задают мульду. Выработка стоит в центре, длинной стороной с запада на восток. Длина полумульды L = (ctg δ₀ + ctg ψ)·H, граничный угол δ₀ выбирается параметром **Граница выработанного пространства**, угол полных сдвижений ψ = 55°. Пример рассчитан на полную подработку, D ≥ 1.4H. Тогда у мульды есть плоское дно, а от его края идёт полумульда длиной L. Неполную подработку Указания считают иначе, и демо её не моделирует, а только предупреждает.\n\n**Максимальное оседание** задаётся в метрах. Оседание в растре пишется в миллиметрах со знаком минус, как разность отметок в журнале нивелирования, чтобы 9.01 проверялся и на знаке.\n\n**Срок между турами** и **Доля предыдущего тура** добавляют к примеру скорости. Предыдущий тур берётся как та же мульда, умноженная на долю, поэтому за срок мульда углубилась на оставшуюся часть. Скорость идёт вторым растром в миллиметрах в год и полем rate_mm_y у реперов, знак тот же, что у оседания. При доле 0 вся мульда считается образовавшейся за один срок.\n\nТретий выход это реперы двух профильных линий по главным сечениям I-I и II-II через центр мульды, с полями profile, order, reper, eta_mm, eta_prev_mm, rate_mm_y и z (относительная координата в полумульде). **Шаг реперов** по умолчанию L/10, как в п. 4.26.2 Указаний. При таком шаге наклоны и кривизна по реперам совпадают с формулами Указаний точно, а при H около 357 м (L = 500 м) и оседании 1 м повторяют таблицу 2 редакции 2014 года. В её строке z = 0.20 кривизна напечатана с ошибкой, по формуле выходит -0.450·10⁻⁴ 1/м.\n\n**Размер ячейки** растра выбирается мельче шага реперов. **Куда положить** только сдвигает пример, размер он не меняет. **СК выхода** должна быть метрической.":
        "A subsidence trough over a rectangular working, built from the typical function S(z) of the table of the Instructions. The tilt and curvature of such a trough are known in advance, so 9.01 and 9.02 are checked on it.\n\nThe **Mining depth** H, the **Working length** D11 and the **Working width** D12 set the trough. The working stands in the centre, its long side running west to east. The half-trough length L = (ctg δ₀ + ctg ψ)·H, the limit angle δ₀ is chosen by the **Boundary of the mined-out space** parameter, the angle of full subsidence ψ = 55°. The example assumes full undermining, D ≥ 1.4H. Then the trough has a flat bottom, and a half-trough of length L runs from its edge. The Instructions treat incomplete undermining differently, and the demo does not model it, it only warns.\n\n**The maximum subsidence** is given in metres. Subsidence in the raster is written in millimetres with a minus sign, as the elevation difference in a levelling log, so that 9.01 is checked on the sign as well.\n\n**Interval between surveys** and **Share of the previous survey** add rates to the example. The previous survey is taken as the same trough multiplied by the share, so over the interval the trough deepened by the remaining part. The rate goes out as a second raster in millimetres per year and as the rate_mm_y field of the benchmarks, with the same sign as subsidence. With a share of 0 the whole trough is taken to have formed within one interval.\n\nThe third output is the benchmarks of two profile lines along the main sections I-I and II-II through the trough centre, with the fields profile, order, reper, eta_mm, eta_prev_mm, rate_mm_y and z (relative coordinate in the half-trough). **Benchmark spacing** is L/10 by default, as in clause 4.26.2 of the Instructions. With this spacing the tilt and curvature by benchmarks match the formulas of the Instructions exactly, and with H about 357 m (L = 500 m) and a subsidence of 1 m they repeat table 2 of the 2014 edition. In its row z = 0.20 the curvature is misprinted, the formula gives -0.450·10⁻⁴ 1/m.\n\n**The cell size** of the raster is chosen smaller than the benchmark spacing. **Where to place it** only shifts the example and does not change its size. **The output CRS** must be metric.",
    "Наибольший наклон %.4g мм/м в точке %.1f %.1f, медиана %.4g мм/м.":
        "Largest tilt %.4g mm/m at %.1f %.1f, median %.4g mm/m.",
    "Кривизна в реперах":
        "Curvature at benchmarks",
    "Горизонтальные деформации по интервалам":
        "Horizontal strain by interval",
    "Азимут наклона, градусы":
        "Tilt azimuth, degrees",
    "Главная кривизна наибольшая, 10⁻⁶ 1/м":
        "Principal curvature, largest, 10⁻⁶ 1/m",
    "Длина выработки D11, м":
        "Working length D11, m",
    "Длина полумульды L, м (0 = по глубине)":
        "Half-trough length L, m (0 = from the depth)",
    "Горизонтальная деформация (оценка), мм/м":
        "Horizontal strain (estimate), mm/m",
    "Главная кривизна наименьшая, 10⁻⁶ 1/м":
        "Principal curvature, smallest, 10⁻⁶ 1/m",
    "Кривизна вдоль наклона от %.4g до %.4g 10⁻⁶ 1/м. Наименьший радиус %.3g км.":
        "Curvature along the tilt from %.4g to %.4g 10⁻⁶ 1/m. Smallest radius %.3g km.",
    "Формула редакции 2014 года, ε = mₑ·K·l₀ при l₀ = %.1f м. Действующие Указания дают по той же кривизне деформацию в L/l₀ раз больше.":
        "Formula of the 2014 edition, ε = mₑ·K·l₀ with l₀ = %.1f m. The current Instructions give L/l₀ times larger strain for the same curvature.",
    "Интервалы заданы, а поле текущей длины нет.":
        "Intervals are given, but the current length field is not.",
    "оседание со знаком плюс":
        "subsidence with a plus sign",
    "Подработка неполная (D/H = %.2f и %.2f, нужно не меньше 1.4). Указания уменьшают для неё максимальное оседание и меняют угол полных сдвижений, демо этого не делает.":
        "Undermining is incomplete (D/H = %.2f and %.2f, at least 1.4 is needed). The Instructions reduce the maximum subsidence and change the angle of full subsidence for it, the demo does not.",
    "Кривизна (выход 9.01), 10⁻⁶ 1/м":
        "Curvature (output of 9.01), 10⁻⁶ 1/m",
    "Растр вышел бы %d x %d ячеек. Увеличьте размер ячейки.":
        "The raster would be %d x %d cells. Increase the cell size.",
    "Реперы для сверки (точки)":
        "Benchmarks for the check (points)",
    "Приводить к 15-метровому интервалу (qᵢ, qₖ)":
        "Reduce to a 15-metre interval (qᵢ, qₖ)",
    "База %.4g м меньше ячейки %.4g м. Разности берутся внутри одной ячейки, и кривизна покажет ступени интерполяции.":
        "The base %.4g m is smaller than the cell %.4g m. Differences are taken inside one cell, and the curvature will show interpolation steps.",
    "Мульда: H = %.1f м, L = %.1f м, дно %.1f x %.1f м, растр %d x %d ячеек по %.2f м.":
        "Trough: H = %.1f m, L = %.1f m, flat bottom %.1f x %.1f m, raster %d x %d cells of %.2f m.",
    "Поле порядка реперов (пусто = по положению)":
        "Benchmark order field (empty = by position)",
    "9.01 Наклоны и кривизна по оседаниям":
        "9.01 Tilt and curvature from subsidence",
    "Приводить к 15-метровому интервалу (q_ε)":
        "Reduce to a 15-metre interval (q_ε)",
    "временная или длительно остановленная (δ₀ = 65°)":
        "temporary or long stopped (δ₀ = 65°)",
    "Наклоны по интервалам реперов":
        "Tilt by benchmark interval",
    "09. Сдвижения":
        "09. Subsidence",
    "Единицы оседаний":
        "Subsidence units",
    "Поле текущей длины":
        "Current length field",
    "Оценка деформации: сжатие до %.4g мм/м, растяжение до %.4g мм/м.":
        "Strain estimate: compression down to %.4g mm/m, extension up to %.4g mm/m.",
    "Глубина разработки H, м":
        "Mining depth H, m",
    "Не задан грид оседаний.":
        "The subsidence grid is not set.",
    "Наклон, мм/м":
        "Tilt, mm/m",
    "Ширина выработки D12, м":
        "Working width D12, m",
    "ε = mₑ·K·l₀ (редакция 2014 года)":
        "ε = mₑ·K·l₀ (2014 edition)",
    "минус, разность отметок":
        "minus, elevation difference",
    "метры":
        "metres",
    "Деформации посчитаны по %d интервалам.":
        "Strain computed over %d intervals.",
    "9.02 Горизонтальные деформации":
        "9.02 Horizontal strain",
    "База разностей, м":
        "Difference base, m",
    "Интервал l₀, м (для редакции 2014 года)":
        "Interval l₀, m (for the 2014 edition)",
    "Кривизна не посчитана ни в одной ячейке. Грид меньше двух баз или весь в пропусках.":
        "Curvature was not computed in any cell. The grid is smaller than two bases or entirely in gaps.",
    "Интервалов без длины или с нулевой начальной длиной: %d, они пропущены.":
        "Intervals without a length or with a zero initial length: %d, skipped.",
    "Шаг реперов, м (0 = L/10)":
        "Benchmark spacing, m (0 = L/10)",
    "Ни в одном профиле нет двух реперов, сверять нечего.":
        "No profile has two benchmarks, there is nothing to check.",
    "Реперы заданы, а поле оседания реперов нет.":
        "Benchmarks are given, but the benchmark subsidence field is not.",
    "Наклон и кривизна земной поверхности по гриду оседаний. Грид строится заранее по оседаниям в реперах, например кригингом 1.01 или сплайнами 1.03. Оседание берётся разностью отметок в репере, а не вычитанием двух гридов.\n\nРасчёт идёт по формулам раздела 4 Указаний по охране подрабатываемых объектов на Верхнекамском месторождении. Наклон это разность оседаний, отнесённая к расстоянию. Кривизна это разность наклонов соседних интервалов, отнесённая к средней длине интервала. Разности берутся не по соседним ячейкам, а на расстоянии, которое задаёт **База разностей**, как между реперами. Ячейка грида мельче базы только уточняет положение и на величину не влияет. Без базы кривизна по ячейке 5 м и по интервалу 15 м отличалась бы в разы, и сравнивать её с допусками было бы нельзя.\n\nФлажок **Приводить к 15-метровому интервалу** умножает наклон на qᵢ, а кривизну на qᵢ·qₖ, как требуют Указания. При базе 15 м и меньше оба коэффициента равны единице. База наблюдений, у которой приведения нет, сверяется со снятым флажком. Коэффициенты перегрузки инструмент не применяет. Для существующих объектов фактические деформации сравниваются с допусками без них.\n\n**Единицы оседаний** в растре бывают миллиметрами или метрами. **Знак оседания** определяется по данным или задаётся явно. В журналах нивелирования оседание идёт разностью отметок со знаком минус, в таблицах деформаций со знаком плюс. Принятое решение печатается в журнал.\n\nВыходы: наибольший наклон в мм/м и его азимут, кривизна вдоль направления наибольшего наклона и главные кривизны в 10⁻⁶ 1/м, как в базе наблюдений. Азимут смотрит в сторону роста оседания, к центру мульды. Кривизна отрицательна в центральной части мульды, где поверхность сжата, и положительна у края, где растянута. Радиус кривизны в километрах равен 1000, делённой на кривизну в 10⁻⁶ 1/м.\n\n**Реперы для сверки** проверяют грид по профильным линиям. **Поле профиля** делит реперы на профили, **Поле порядка реперов** выстраивает их вдоль линии, а без него реперы идут по положению. **Поле оседания реперов** задаётся в тех же единицах и с тем же знаком, что и растр. **Поле имени репера** переносится в выход. Наклон интервала идёт со знаком по ходу профиля, как в ведомости базы наблюдений. По каждому профилю наклоны и кривизна считаются дважды, по замерам в реперах и по гриду в тех же точках, и расхождение идёт в атрибуты и в журнал. Большое расхождение значит, что грид срезает мульду между профилями или ячейка слишком крупная.":
        "Tilt and curvature of the ground surface from a subsidence grid. The grid is built beforehand from subsidence at benchmarks, for example by kriging 1.01 or by splines 1.03. Subsidence is taken as the elevation difference at a benchmark, not by subtracting two grids.\n\nThe computation follows the formulas of section 4 of the Instructions on the protection of undermined objects at the Verkhnekamskoye deposit. Tilt is the subsidence difference divided by the distance. Curvature is the difference of the tilts of neighbouring intervals divided by the mean interval length. Differences are taken not between neighbouring cells but over the **Difference base**, as between benchmarks. A grid cell smaller than the base only refines the position and does not affect the value. Without the base the curvature over a 5 m cell and over a 15 m interval would differ several times, and comparing it with tolerances would be impossible.\n\nThe **Reduce to a 15-metre interval** box multiplies the tilt by qᵢ and the curvature by qᵢ·qₖ, as the Instructions require. With a base of 15 m or less both coefficients equal one. An observation database that does not apply the reduction is checked with the box cleared. The tool does not apply overload factors. For existing objects the actual deformations are compared with the tolerances without them.\n\n**Subsidence units** in the raster are millimetres or metres. **The subsidence sign** is detected from the data or given explicitly. In levelling logs subsidence goes as an elevation difference with a minus sign, in deformation tables with a plus sign. The accepted choice is printed to the log.\n\nOutputs: the largest tilt in mm/m and its azimuth, the curvature along the direction of the largest tilt and the principal curvatures in 10⁻⁶ 1/m, as in the observation database. The azimuth points to where subsidence grows, towards the trough centre. Curvature is negative in the central part of the trough, where the surface is compressed, and positive at the edge, where it is stretched. The radius of curvature in kilometres equals 1000 divided by the curvature in 10⁻⁶ 1/m.\n\n**Benchmarks for the check** test the grid along the profile lines. **The profile field** splits the benchmarks into profiles, **the benchmark order field** orders them along the line, and without it the benchmarks go by position. **The benchmark subsidence field** is given in the same units and with the same sign as the raster. **The benchmark name field** is carried into the output. The tilt of an interval goes with a sign along the profile, as in the statement of the observation database. For every profile the tilt and curvature are computed twice, from the measurements at the benchmarks and from the grid at the same points, and the difference goes into the attributes and the log. A large difference means that the grid cuts the trough between profiles or that the cell is too coarse.",
    "Граница выработанного пространства":
        "Boundary of the mined-out space",
    'GEM-15 (Google, 15 м, без России)': 'GEM-15 (Google, 15 m, no Russia)',
    'Канал GEM-15': 'GEM-15 band',
    'DTM (рельеф без леса и построек)': 'DTM (terrain without forest and buildings)',
    'DSM (поверхность по кронам и кровлям)': 'DSM (surface over canopy and roofs)',
    'Действует только для источника GEM-15. DTM - рельеф без леса и построек, в лесу он слабее. DSM - поверхность по кронам и кровлям.': 'Applies to the GEM-15 source only. DTM is the terrain without forest and buildings, weaker under forest. DSM is the surface over canopy and roofs.',
    'Данные: GEM-15, This dataset is produced by Google, CC BY 4.0.': 'Data: GEM-15, This dataset is produced by Google, CC BY 4.0.',
    'Каталог GEM-15 ответил ошибкой {}: {}': 'The GEM-15 catalogue answered with error {}: {}',
    'Не удалось прочитать каталог GEM-15 ({}). Проверьте соединение и прокси.': 'Could not read the GEM-15 catalogue ({}). Check the connection and the proxy.',
    'Неизвестный канал GEM-15: {}': 'Unknown GEM-15 band: {}',
    'Каталог GEM-15 не найден.': 'The GEM-15 catalogue was not found.',
    'Источник: GEM-15 (Google Research, экспериментальный), канал {}.': 'Source: GEM-15 (Google Research, experimental), band {}.',
    'Рамка целиком вне покрытия GEM-15. В наборе нет России, Китая, Монголии, Гренландии и Антарктиды, вода, снег и лёд вырезаны. Для этой территории возьмите источник GLO-30.': 'The extent lies entirely outside the GEM-15 coverage. The dataset has no Russia, China, Mongolia, Greenland or Antarctica, and water, snow and ice are cut out. For this territory take the GLO-30 source.',
    'Плиток GEM-15 в каталоге по рамке: {} из {} градусных ячеек.': 'GEM-15 tiles in the catalogue for the extent: {} of {} degree cells.',
    'Не удалось открыть ни одной плитки GEM-15. Проверьте соединение и прокси: плитки читаются с storage.googleapis.com.': 'Could not open a single GEM-15 tile. Check the connection and the proxy: the tiles are read from storage.googleapis.com.',
    'GEM-15: заполнено {:.1f} процента ячеек. Высоты от геоида EGM96.': 'GEM-15: {:.1f} per cent of cells filled. Heights from the EGM96 geoid.',
    'GEM-15 распространяется по лицензии CC BY 4.0. Атрибуция: {}.': 'GEM-15 is distributed under CC BY 4.0. Attribution: {}.',
    'Рамка покрыта GEM-15 частично: пусто {:.1f} процента ячеек. Вода, снег, лёд, участки без текстуры и территории вне набора остаются без значения.': 'The extent is only partly covered by GEM-15: {:.1f} per cent of cells are empty. Water, snow, ice, textureless areas and territories outside the dataset stay without a value.',
    'В рамке нет ни одной ячейки GEM-15 со значением. Для этой территории возьмите источник GLO-30.': 'The extent has no GEM-15 cell with a value. For this territory take the GLO-30 source.',
}
