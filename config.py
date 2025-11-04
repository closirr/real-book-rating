"""
Конфігураційний файл для Author.Today Rating Calculator
"""

# URL книги (якщо встановлено, буде використано автоматично, інакше програма запитає інтерактивно)
DEFAULT_URL = "https://author.today/work/292377"  # Артем Кам'яністий - Дев'ятий

# Налаштування виводу
OUTPUT_DIR = "output"  # Папка для збереження результатів
OUTPUT_FORMAT = "json"  # Формат виводу (json)

# Налаштування парсера
REQUEST_TIMEOUT = 10  # Таймаут запитів в секундах
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# Налаштування калькулятора (ваги компонентів MFQI)
MFQI_WEIGHTS = {
    'engagement_depth': 0.35,
    'conversion_rate': 0.30,
    'social_proof': 0.25,
    'quality_filter': 0.10
}

# Налаштування нормалізації
NORMALIZATION = {
    'conversion_max': 10.0,  # Максимальна конверсия для нормалізації (10%)
    'social_max': 2.0,  # Максимальний social proof для нормалізації
}

