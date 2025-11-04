"""
CLI інтерфейс для розрахунку рейтингу книг Author.Today
"""
import sys
import os
import json
import re

# Додаємо шлях до модулів
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Імпорт конфігу
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import config
except ImportError:
    print("⚠️  Помилка: не знайдено config.py")
    sys.exit(1)

from parser import AuthorTodayParser
from calculator import RatingCalculator

# Імпорт для автоматичного оновлення порівняльної таблиці
try:
    from comparison import load_books_from_output, calculate_rankings, generate_comparison_table
    COMPARISON_AVAILABLE = True
except ImportError:
    COMPARISON_AVAILABLE = False


def sanitize_filename(filename: str) -> str:
    """Очищает имя файла от недопустимых символов"""
    # Заменяем недопустимые символы на подчеркивания
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Убираем пробелы в начале и конце
    filename = filename.strip()
    # Если пустое, используем по умолчанию
    if not filename:
        filename = "book_rating"
    return filename


def ensure_output_dir():
    """Создает папку output если её нет"""
    output_dir = getattr(config, 'OUTPUT_DIR', 'output')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"📁 Создана папка: {output_dir}")
    return output_dir


def format_number(num: int) -> str:
    """Форматує число з роздільниками тисяч"""
    return f"{num:,}".replace(',', ' ')


def generate_text_report(metrics: dict, result: dict) -> str:
    """Генерує текстовий звіт українською мовою"""
    lines = []
    
    # Заголовок
    title = metrics.get('title', 'Невідомо')
    author = metrics.get('author', 'Невідомо')
    url = metrics.get('url', '')
    
    lines.append("=" * 70)
    lines.append(f"📖 {title}")
    if author != 'Невідомо':
        lines.append(f"👤 Автор: {author}")
    if url:
        lines.append(f"🔗 URL: {url}")
    lines.append("=" * 70)
    lines.append("")
    
    # Підсумковий рейтинг
    score = result['mfqi_score']
    grade = result['letter_grade']
    
    grade_descriptions = {
        'S': 'Відмінно - книга найвищої якості',
        'A': 'Дуже добре - висока якість та популярність',
        'B': 'Добре - якісна книга з гарними показниками',
        'C': 'Задовільно - середні показники якості',
        'D': 'Погано - низькі показники якості',
        'F': 'Дуже погано - критично низькі показники'
    }
    
    grade_desc = grade_descriptions.get(grade, '')
    lines.append(f"📊 MFQI РЕЙТИНГ: {score}/10 ({grade})")
    if grade_desc:
        lines.append(f"   {grade_desc}")
    lines.append("   Комплексна оцінка якості книги на основі множини факторів")
    lines.append("")
    
    # Компоненти з описом
    lines.append("КОМПОНЕНТИ РЕЙТИНГУ:")
    lines.append("-" * 70)
    components = result['components']
    
    comp_descriptions_ua = {
        'engagement_depth': {
            'name': 'Глибина залучення',
            'description': 'Показує, наскільки читачі дочитують книгу до кінця. Враховує кількість прочитаних, тих хто читає зараз, та відкладених на потім.'
        },
        'conversion_rate': {
            'name': 'Конверсія',
            'description': 'Відсоток користувачів, які додали книгу в бібліотеку або скачали від загальної кількості переглядів. Показує реальний інтерес до книги.'
        },
        'social_proof': {
            'name': 'Соціальне підтвердження',
            'description': 'Активне схвалення читачів через лайки та нагороди. Високий показник означає, що книга справді подобається читачам.'
        },
        'quality_filter': {
            'name': 'Фільтр якості',
            'description': 'Показує співвідношення негативних відгуків (не цікаво) до загальної кількості доданих у бібліотеку. Високий показник = низька кількість негативних відгуків.'
        }
    }
    
    for key, comp in components.items():
        desc_info = comp_descriptions_ua.get(key, {'name': key, 'description': ''})
        desc_name = desc_info['name']
        desc_text = desc_info['description']
        value = comp['value']
        percentage = comp['percentage']
        lines.append(f"\n{desc_name}: {value}/10 ({percentage}%)")
        if desc_text:
            lines.append(f"  → {desc_text}")
    
    lines.append("")
    lines.append("-" * 70)
    
    # Метрики
    lines.append("\nМЕТРИКИ КНИГИ:")
    lines.append("-" * 70)
    
    if metrics.get('views'):
        lines.append(f"👁  Перегляди: {format_number(metrics['views'])}")
    if metrics.get('likes'):
        lines.append(f"❤️  Подобається: {format_number(metrics['likes'])}")
    if metrics.get('awards'):
        lines.append(f"🎁 Нагороди: {metrics['awards']}")
    if metrics.get('added_to_library'):
        lines.append(f"📚 В бібліотеці: {format_number(metrics['added_to_library'])}")
    if metrics.get('reading'):
        lines.append(f"📖 Читаю/слухаю: {format_number(metrics['reading'])}")
    if metrics.get('read'):
        lines.append(f"✅ Прочитано: {format_number(metrics['read'])}")
    if metrics.get('postponed'):
        lines.append(f"⏰ Відкладено: {format_number(metrics['postponed'])}")
    if metrics.get('downloaded'):
        lines.append(f"💾 Скачали: {format_number(metrics['downloaded'])}")
    if metrics.get('not_interesting'):
        lines.append(f"❌ Не цікаво: {format_number(metrics['not_interesting'])}")
    
    lines.append("")
    lines.append("=" * 70)
    
    return "\n".join(lines)


def print_results(metrics: dict, result: dict):
    """Выводит результаты расчета в читаемом формате"""
    
    # Заголовок
    title = metrics.get('title', 'Неизвестно')
    author = metrics.get('author', 'Неизвестно')
    print(f"\n📚 {title}")
    if author != 'Неизвестно':
        print(f"👤 Автор: {author}")
    
    # Итоговый рейтинг
    score = result['mfqi_score']
    grade = result['letter_grade']
    print(f"\n📊 MFQI Рейтинг: {score}/10 ({grade})")
    print("   Комплексная оценка качества книги на основе множества факторов")
    
    # Компоненты с описаниями
    print("\nКомпоненты:")
    components = result['components']
    
    comp_descriptions = {
        'engagement_depth': {
            'name': 'Глубина вовлечения',
            'description': 'Показывает, насколько читатели дочитывают книгу до конца (прочитано, читают, отложено)'
        },
        'conversion_rate': {
            'name': 'Конверсия',
            'description': 'Процент пользователей, которые добавили книгу в библиотеку или скачали от общего числа просмотров'
        },
        'social_proof': {
            'name': 'Социальное подтверждение',
            'description': 'Активное одобрение читателей через лайки и награды'
        },
        'quality_filter': {
            'name': 'Фильтр качества',
            'description': 'Показывает соотношение негативных отзывов (не интересно) к общему числу добавивших в библиотеку'
        }
    }
    
    for key, comp in components.items():
        desc_info = comp_descriptions.get(key, {'name': key, 'description': ''})
        desc_name = desc_info['name']
        desc_text = desc_info['description']
        value = comp['value']
        percentage = comp['percentage']
        print(f"├─ {desc_name}: {value}/10 ({percentage}%)")
        if desc_text:
            print(f"│  └─ {desc_text}")
    
    # Метрики
    print("\nМетрики:")
    metrics_list = []
    if metrics.get('views'):
        metrics_list.append(f"├─ Просмотры: {format_number(metrics['views'])}")
    if metrics.get('likes'):
        metrics_list.append(f"├─ Нравится: {format_number(metrics['likes'])}")
    if metrics.get('awards'):
        metrics_list.append(f"├─ Награды: {metrics['awards']}")
    if metrics.get('added_to_library'):
        metrics_list.append(f"├─ В библиотеке: {format_number(metrics['added_to_library'])}")
    if metrics.get('reading'):
        metrics_list.append(f"├─ Читаю/слушаю: {format_number(metrics['reading'])}")
    if metrics.get('read'):
        metrics_list.append(f"├─ Прочитано: {format_number(metrics['read'])}")
    if metrics.get('postponed'):
        metrics_list.append(f"├─ Отложено: {format_number(metrics['postponed'])}")
    if metrics.get('downloaded'):
        metrics_list.append(f"├─ Скачали: {format_number(metrics['downloaded'])}")
    if metrics.get('not_interesting'):
        metrics_list.append(f"└─ Не интересно: {format_number(metrics['not_interesting'])}")
    
    if metrics_list:
        for metric in metrics_list:
            print(metric)
    else:
        print("└─ (метрики не найдены)")
    
    print()


def main():
    """Главная функция"""
    print("=" * 60)
    print("📖 Author.Today Real Rating Calculator")
    print("=" * 60)
    
    # Получаем URL из конфига или запрашиваем интерактивно
    url = getattr(config, 'DEFAULT_URL', None)
    
    if not url:
        print("\nВведите URL книги на Author.Today:")
        print("Пример: https://author.today/work/14133")
        url = input("URL: ").strip()
    else:
        print(f"\n📖 Используется URL из конфига: {url}")
    
    if not url:
        print("❌ Ошибка: URL не может быть пустым")
        sys.exit(1)
    
    # Валидация URL
    if 'author.today' not in url:
        print("❌ Ошибка: URL должен быть с сайта author.today")
        sys.exit(1)
    
    # Парсинг
    print("\n🔍 Парсинг данных с сайта...")
    book_parser = AuthorTodayParser()
    metrics = book_parser.parse_book(url)
    
    if not metrics:
        print("❌ Ошибка: не удалось получить данные с сайта")
        sys.exit(1)
    
    # Проверка наличия минимальных метрик
    if not metrics.get('views'):
        print("⚠️  Предупреждение: не найдено просмотров, расчет может быть неточным")
    
    # Расчет рейтинга
    print("📈 Расчет рейтинга...")
    calculator = RatingCalculator()
    result = calculator.calculate_mfqi(metrics)
    
    # Вывод результатов
    print_results(metrics, result)
    
    # Сохранение в файлы
    output_dir = ensure_output_dir()
    title = metrics.get('title', 'book_rating')
    base_filename = sanitize_filename(title)
    
    # Сохранение JSON
    json_path = os.path.join(output_dir, base_filename + '.json')
    output_data = {
        'book': {
            'title': metrics.get('title'),
            'author': metrics.get('author'),
            'url': metrics.get('url')
        },
        'rating': {
            'mfqi_score': result['mfqi_score'],
            'letter_grade': result['letter_grade']
        },
        'components': result['components'],
        'metrics': {k: v for k, v in metrics.items() if k not in ['title', 'author', 'url']}
    }
    
    try:
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        print(f"💾 JSON сохранен: {json_path}")
    except Exception as e:
        print(f"❌ Ошибка при сохранении JSON: {e}")
    
    # Сохранение текстового отчета
    txt_path = os.path.join(output_dir, base_filename + '.txt')
    try:
        text_report = generate_text_report(metrics, result)
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(text_report)
        print(f"📄 Текстовий звіт збережено: {txt_path}")
    except Exception as e:
        print(f"❌ Помилка при збереженні текстового звіту: {e}")
    
    # Автоматичне оновлення порівняльної таблиці
    if COMPARISON_AVAILABLE:
        try:
            print("\n🔄 Оновлення порівняльної таблиці...")
            books = load_books_from_output(output_dir)
            if books:
                rankings = calculate_rankings(books)
                comparison_path = os.path.join(output_dir, "Порівняльна таблиця.txt")
                generate_comparison_table(books, rankings, comparison_path)
                print(f"✅ Порівняльна таблиця оновлена")
            else:
                print("ℹ️  Порівняльна таблиця не оновлена (не знайдено книг для порівняння)")
        except Exception as e:
            print(f"⚠️  Помилка при оновленні порівняльної таблиці: {e}")
            print("   (основний аналіз завершено успішно)")


if __name__ == '__main__':
    main()
