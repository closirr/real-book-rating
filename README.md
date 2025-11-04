# Author.Today Real Rating Calculator

Программа для автоматического расчета реального рейтинга книг на Author.Today на основе Multi-Factor Quality Index (MFQI).

## Установка

```bash
pip install -r requirements.txt
```

## Использование

1. Встановіть залежності:
```bash
pip install -r requirements.txt
```

2. Запустіть програму:
```bash
python main.py
```

3. Введіть URL книги, коли програма попросить.

Програма автоматично:
- Парсить дані з сайту Author.Today
- Розраховує MFQI рейтинг
- Зберігає результат у папці `output` у форматі JSON (ім'я файлу = назва книги)

## Методология

MFQI использует 4 компонента:
- **Engagement Depth** (35%) - глубина вовлечения читателей
- **Conversion Rate** (30%) - конверсия просмотров в действия
- **Social Proof** (25%) - социальное доказательство (лайки, награды)
- **Quality Filter** (10%) - фильтр качества (негативные сигналы)

