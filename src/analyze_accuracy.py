"""
Аналіз точності оцінки книг
"""
import json
import glob
import os
from typing import Dict, List


def load_books(output_dir: str = "output") -> List[Dict]:
    """Завантажує дані про книги"""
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


def analyze_rating_accuracy(books: List[Dict]) -> str:
    """Аналізує точність оцінки"""
    lines = []
    
    lines.append("=" * 100)
    lines.append("📊 АНАЛІЗ ТОЧНОСТІ ОЦІНКИ КНИГ")
    lines.append("=" * 100)
    lines.append("")
    
    # 1. Порівняння MFQI з реальними метриками
    lines.append("1. ПОРІВНЯННЯ MFQI РЕЙТИНГУ З РЕАЛЬНИМИ МЕТРИКАМИ:")
    lines.append("-" * 100)
    lines.append("")
    
    # Сортуємо за MFQI
    books_by_mfqi = sorted(books, key=lambda x: x['rating']['mfqi_score'], reverse=True)
    lines.append("MFQI Рейтинг (за спаданням):")
    for i, book in enumerate(books_by_mfqi, 1):
        title = book['book']['title']
        mfqi = book['rating']['mfqi_score']
        lines.append(f"  {i}. {title:<50} MFQI: {mfqi:.2f}")
    lines.append("")
    
    # Сортуємо за реальною популярністю (перегляди + лайки + нагороди)
    def popularity_score(book):
        m = book['metrics']
        return (
            m.get('views', 0) * 0.1 +
            m.get('likes', 0) * 10 +
            m.get('awards', 0) * 100 +
            m.get('added_to_library', 0) * 2
        )
    
    books_by_popularity = sorted(books, key=popularity_score, reverse=True)
    lines.append("Реальна популярність (перегляди + лайки + нагороди + бібліотека):")
    for i, book in enumerate(books_by_popularity, 1):
        title = book['book']['title']
        score = popularity_score(book)
        m = book['metrics']
        lines.append(f"  {i}. {title:<50} Оцінка: {score:.0f} (Перегляди: {m.get('views', 0):,}, Лайки: {m.get('likes', 0):,}, Нагороди: {m.get('awards', 0)})")
    lines.append("")
    
    # 2. Аналіз розбіжностей
    lines.append("2. АНАЛІЗ РОЗБІЖНОСТЕЙ:")
    lines.append("-" * 100)
    lines.append("")
    
    # Знаходимо книги, де MFQI не відповідає популярності
    mfqi_ranks = {book['book']['title']: i for i, book in enumerate(books_by_mfqi, 1)}
    pop_ranks = {book['book']['title']: i for i, book in enumerate(books_by_popularity, 1)}
    
    discrepancies = []
    for book in books:
        title = book['book']['title']
        mfqi_rank = mfqi_ranks[title]
        pop_rank = pop_ranks[title]
        diff = abs(mfqi_rank - pop_rank)
        if diff > 0:
            discrepancies.append((title, mfqi_rank, pop_rank, diff))
    
    discrepancies.sort(key=lambda x: x[3], reverse=True)
    
    if discrepancies:
        lines.append("Книги з розбіжностями між MFQI та реальною популярністю:")
        for title, mfqi_rank, pop_rank, diff in discrepancies:
            direction = "занижується" if mfqi_rank > pop_rank else "завищується"
            lines.append(f"  - {title}:")
            lines.append(f"    MFQI місце: {mfqi_rank}, Популярність місце: {pop_rank}, Різниця: {diff}")
            lines.append(f"    Висновок: MFQI {direction} порівняно з реальною популярністю")
    else:
        lines.append("Розбіжностей не виявлено")
    lines.append("")
    
    # 3. Детальний аналіз кожної книги
    lines.append("3. ДЕТАЛЬНИЙ АНАЛІЗ КОЖНОЇ КНИГИ:")
    lines.append("-" * 100)
    lines.append("")
    
    for book in books_by_mfqi:
        title = book['book']['title']
        mfqi = book['rating']['mfqi_score']
        m = book['metrics']
        c = book['components']
        
        lines.append(f"📖 {title}:")
        lines.append(f"   MFQI: {mfqi:.2f} ({book['rating']['letter_grade']})")
        lines.append(f"   Перегляди: {m.get('views', 0):,} ({mfqi_ranks[title]} місце за MFQI, {pop_ranks[title]} місце за популярністю)")
        lines.append(f"   Лайки: {m.get('likes', 0):,}")
        lines.append(f"   Нагороди: {m.get('awards', 0)}")
        lines.append(f"   В бібліотеці: {m.get('added_to_library', 0):,}")
        lines.append(f"   Прочитано: {m.get('read', 0):,}")
        
        # Аналіз компонентів
        lines.append(f"   Компоненти:")
        lines.append(f"     - Глибина залучення: {c['engagement_depth']['value']:.2f}/10")
        lines.append(f"     - Конверсія: {c['conversion_rate']['value']:.2f}/10")
        lines.append(f"     - Соціальне підтвердження: {c['social_proof']['value']:.2f}/10")
        lines.append(f"     - Фільтр якості: {c['quality_filter']['value']:.2f}/10")
        
        # Оцінка справедливості
        if mfqi_ranks[title] == pop_ranks[title]:
            lines.append(f"   ✅ Оцінка справедлива: MFQI відповідає реальній популярності")
        elif mfqi_ranks[title] > pop_ranks[title]:
            lines.append(f"   ⚠️  MFQI занижує: книга популярніша за оцінку")
        else:
            lines.append(f"   ⚠️  MFQI завищує: книга менш популярна за оцінку")
        lines.append("")
    
    # 4. Загальні висновки
    lines.append("4. ЗАГАЛЬНІ ВИСНОВКИ:")
    lines.append("-" * 100)
    lines.append("")
    
    # Розраховуємо кореляцію
    mfqi_scores = [book['rating']['mfqi_score'] for book in books]
    pop_scores = [popularity_score(book) for book in books]
    
    # Нормалізуємо популярність до шкали 0-10 для порівняння
    max_pop = max(pop_scores) if pop_scores else 1
    normalized_pop = [score / max_pop * 10 for score in pop_scores]
    
    # Розраховуємо середню різницю
    avg_diff = sum(abs(mfqi - norm_pop) for mfqi, norm_pop in zip(mfqi_scores, normalized_pop)) / len(books)
    
    lines.append(f"Середня різниця між MFQI та нормалізованою популярністю: {avg_diff:.2f} балів")
    lines.append("")
    
    # Оцінка точності
    if avg_diff < 1.0:
        accuracy = "Відмінна"
        emoji = "✅"
    elif avg_diff < 2.0:
        accuracy = "Добра"
        emoji = "✅"
    elif avg_diff < 3.0:
        accuracy = "Задовільна"
        emoji = "⚠️"
    else:
        accuracy = "Низька"
        emoji = "❌"
    
    lines.append(f"{emoji} Загальна точність оцінки: {accuracy}")
    lines.append("")
    
    # Рекомендації
    lines.append("РЕКОМЕНДАЦІЇ:")
    lines.append("-" * 100)
    
    if avg_diff >= 2.0:
        lines.append("1. Розглянути коригування ваг компонентів MFQI")
        lines.append("2. Додати більше ваги до соціального підтвердження (лайки, нагороди)")
        lines.append("3. Перевірити нормалізацію метрик конверсії")
    else:
        lines.append("1. Система оцінки працює добре")
        lines.append("2. Можна розглянути невеликі коригування для покращення точності")
    
    lines.append("")
    lines.append("=" * 100)
    
    return "\n".join(lines)


def main():
    """Головна функція"""
    print("📊 Аналіз точності оцінки...")
    
    books = load_books()
    if not books:
        print("❌ Не знайдено жодного JSON файлу в папці output")
        return
    
    analysis = analyze_rating_accuracy(books)
    
    output_file = "output/Аналіз точності оцінки.txt"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(analysis)
    
    print(f"✅ Аналіз збережено: {output_file}")
    print("\n" + analysis)


if __name__ == '__main__':
    main()

