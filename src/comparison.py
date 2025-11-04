"""
Скрипт для генерації порівняльної таблиці книг
"""
import json
import os
import glob
from typing import List, Dict
from pathlib import Path


def format_number(num: int) -> str:
    """Форматує число з пробілами для кращої читабельності"""
    if num >= 1000000:
        return f"{num / 1000000:.1f}M".replace('.0', '')
    elif num >= 1000:
        return f"{num / 1000:.1f}K".replace('.0', '')
    return str(num)


def load_books_from_output(output_dir: str = "output") -> List[Dict]:
    """Завантажує дані про книги з JSON файлів"""
    books = []
    json_files = glob.glob(os.path.join(output_dir, "*.json"))
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                books.append(data)
        except Exception as e:
            print(f"Помилка при завантаженні {json_file}: {e}")
    
    return books


def calculate_rankings(books: List[Dict]) -> Dict[str, List[tuple]]:
    """Розраховує рейтинги за різними характеристиками"""
    rankings = {
        'mfqi_score': [],
        'views': [],
        'likes': [],
        'awards': [],
        'added_to_library': [],
        'read': [],
        'engagement_depth': [],
        'conversion_rate': [],
        'social_proof': [],
        'quality_filter': [],
        'read_completion_rate': [],  # % прочитаних від доданих у бібліотеку
        'like_ratio': [],  # % лайків від переглядів
        'download_ratio': [],  # % скачаних від переглядів
    }
    
    for book in books:
        title = book['book']['title']
        metrics = book['metrics']
        components = book['components']
        rating = book['rating']
        
        # Основні рейтинги
        rankings['mfqi_score'].append((title, rating['mfqi_score']))
        rankings['views'].append((title, metrics.get('views', 0)))
        rankings['likes'].append((title, metrics.get('likes', 0)))
        rankings['awards'].append((title, metrics.get('awards', 0)))
        rankings['added_to_library'].append((title, metrics.get('added_to_library', 0)))
        rankings['read'].append((title, metrics.get('read', 0)))
        
        # Компоненти MFQI
        rankings['engagement_depth'].append((title, components['engagement_depth']['value']))
        rankings['conversion_rate'].append((title, components['conversion_rate']['value']))
        rankings['social_proof'].append((title, components['social_proof']['value']))
        rankings['quality_filter'].append((title, components['quality_filter']['value']))
        
        # Розрахункові рейтинги
        added = metrics.get('added_to_library', 0)
        read = metrics.get('read', 0)
        views = metrics.get('views', 0)
        likes = metrics.get('likes', 0)
        downloaded = metrics.get('downloaded', 0)
        
        if added > 0:
            read_completion = (read / added) * 100
            rankings['read_completion_rate'].append((title, read_completion))
        else:
            rankings['read_completion_rate'].append((title, 0))
        
        if views > 0:
            like_ratio = (likes / views) * 100
            download_ratio = (downloaded / views) * 100
            rankings['like_ratio'].append((title, like_ratio))
            rankings['download_ratio'].append((title, download_ratio))
        else:
            rankings['like_ratio'].append((title, 0))
            rankings['download_ratio'].append((title, 0))
    
    # Сортуємо всі рейтинги за спаданням
    for key in rankings:
        rankings[key].sort(key=lambda x: x[1], reverse=True)
    
    return rankings


def generate_comparison_table(books: List[Dict], rankings: Dict, output_file: str = "output/Порівняльна таблиця.txt"):
    """Генерує порівняльну таблицю книг"""
    lines = []
    
    # Заголовок
    lines.append("=" * 100)
    lines.append("📊 ПОРІВНЯЛЬНА ТАБЛИЦЯ КНИГ")
    lines.append("=" * 100)
    lines.append("")
    
    # Основна таблиця
    lines.append("ОСНОВНІ ДАНІ:")
    lines.append("-" * 100)
    lines.append(f"{'Книга':<40} {'Автор':<25} {'MFQI':<8} {'Оцінка':<8}")
    lines.append("-" * 100)
    
    for book in books:
        title = book['book']['title']
        author = book['book']['author']
        mfqi = book['rating']['mfqi_score']
        grade = book['rating']['letter_grade']
        lines.append(f"{title:<40} {author:<25} {mfqi:<8.2f} {grade:<8}")
    
    lines.append("")
    lines.append("=" * 100)
    
    # Метрики
    lines.append("")
    lines.append("МЕТРИКИ:")
    lines.append("-" * 100)
    header = f"{'Книга':<40} {'Перегляди':<12} {'Лайки':<10} {'Нагороди':<10} {'В бібліотеці':<15} {'Прочитано':<12} {'Скачали':<12}"
    lines.append(header)
    lines.append("-" * 100)
    
    for book in books:
        title = book['book']['title']
        m = book['metrics']
        views = format_number(m.get('views', 0))
        likes = format_number(m.get('likes', 0))
        awards = str(m.get('awards', 0))
        added = format_number(m.get('added_to_library', 0))
        read = format_number(m.get('read', 0))
        downloaded = format_number(m.get('downloaded', 0))
        
        lines.append(f"{title:<40} {views:<12} {likes:<10} {awards:<10} {added:<15} {read:<12} {downloaded:<12}")
    
    lines.append("")
    lines.append("=" * 100)
    
    # Компоненти MFQI
    lines.append("")
    lines.append("КОМПОНЕНТИ MFQI:")
    lines.append("-" * 100)
    header = f"{'Книга':<40} {'Глибина залучення':<20} {'Конверсія':<15} {'Соц. підтвердж.':<18} {'Фільтр якості':<15}"
    lines.append(header)
    lines.append("-" * 100)
    
    for book in books:
        title = book['book']['title']
        c = book['components']
        engagement = f"{c['engagement_depth']['value']:.2f}"
        conversion = f"{c['conversion_rate']['value']:.2f}"
        social = f"{c['social_proof']['value']:.2f}"
        quality = f"{c['quality_filter']['value']:.2f}"
        
        lines.append(f"{title:<40} {engagement:<20} {conversion:<15} {social:<18} {quality:<15}")
    
    lines.append("")
    lines.append("=" * 100)
    
    # Рейтинги за характеристиками
    lines.append("")
    lines.append("РЕЙТИНГИ ЗА ХАРАКТЕРИСТИКАМИ:")
    lines.append("-" * 100)
    
    rating_names = {
        'mfqi_score': 'MFQI Рейтинг',
        'views': 'Перегляди',
        'likes': 'Лайки',
        'awards': 'Нагороди',
        'added_to_library': 'В бібліотеці',
        'read': 'Прочитано',
        'engagement_depth': 'Глибина залучення',
        'conversion_rate': 'Конверсія',
        'social_proof': 'Соціальне підтвердження',
        'quality_filter': 'Фільтр якості',
        'read_completion_rate': 'Відсоток прочитаних (%)',
        'like_ratio': 'Відсоток лайків (%)',
        'download_ratio': 'Відсоток скачаних (%)',
    }
    
    for key, name in rating_names.items():
        lines.append("")
        lines.append(f"🏆 {name}:")
        lines.append("-" * 100)
        for rank, (title, value) in enumerate(rankings[key], 1):
            # Відсотки показуємо тільки для read_completion_rate, like_ratio, download_ratio
            if key in ['read_completion_rate', 'like_ratio', 'download_ratio']:
                value_str = f"{value:.2f}%"
            # Компоненти MFQI та MFQI score - це значення з шкали 0-10
            elif key in ['mfqi_score', 'engagement_depth', 'conversion_rate', 'social_proof', 'quality_filter']:
                value_str = f"{value:.2f}"
            # Інші метрики - це числа
            else:
                value_str = format_number(int(value))
            lines.append(f"  {rank}. {title:<50} {value_str}")
    
    lines.append("")
    lines.append("=" * 100)
    
    # Загальний рейтинг
    lines.append("")
    lines.append("📈 ЗАГАЛЬНИЙ РЕЙТИНГ:")
    lines.append("-" * 100)
    lines.append("(Розраховано на основі середнього місця у всіх рейтингах)")
    lines.append("-" * 100)
    
    # Розраховуємо загальний рейтинг
    total_ranks = {}
    for key in rankings:
        for rank, (title, _) in enumerate(rankings[key], 1):
            if title not in total_ranks:
                total_ranks[title] = []
            total_ranks[title].append(rank)
    
    # Середнє місце
    avg_ranks = []
    for title, ranks in total_ranks.items():
        avg_rank = sum(ranks) / len(ranks)
        avg_ranks.append((title, avg_rank))
    
    avg_ranks.sort(key=lambda x: x[1])
    
    for rank, (title, avg_rank) in enumerate(avg_ranks, 1):
        lines.append(f"  {rank}. {title:<50} Середнє місце: {avg_rank:.2f}")
    
    lines.append("")
    lines.append("=" * 100)
    
    # Зберігаємо файл
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    print(f"✅ Порівняльна таблиця збережена: {output_file}")


def main():
    """Головна функція"""
    print("📊 Генерація порівняльної таблиці...")
    
    books = load_books_from_output()
    if not books:
        print("❌ Не знайдено жодного JSON файлу в папці output")
        return
    
    print(f"✅ Завантажено {len(books)} книг")
    
    rankings = calculate_rankings(books)
    generate_comparison_table(books, rankings)
    
    print("✅ Готово!")


if __name__ == '__main__':
    main()

