"""
Парсер для извлечения метрик книг с Author.Today
"""
import re
import sys
import os
import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional

# Імпорт конфігу
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import config
except ImportError:
    # Fallback якщо конфіг не знайдено
    class config:
        REQUEST_TIMEOUT = 10
        USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


class AuthorTodayParser:
    """Парсер метрик книги с Author.Today"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': getattr(config, 'USER_AGENT', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        })
        self.timeout = getattr(config, 'REQUEST_TIMEOUT', 10)
    
    def _parse_number(self, text: str) -> int:
        """Преобразует строку с числом в int (обрабатывает пробелы и K-суффиксы)"""
        if not text:
            return 0
        
        # Убираем пробелы и извлекаем число
        text = text.strip().replace(' ', '')
        
        # Обработка K-суффиксов (164K -> 164000)
        if 'K' in text.upper():
            number = float(re.sub(r'[^\d.]', '', text))
            return int(number * 1000)
        
        # Обычное число
        number_str = re.sub(r'[^\d]', '', text)
        return int(number_str) if number_str else 0
    
    def _extract_main_metrics(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Извлекает метрики с главной страницы"""
        metrics = {}
        page_text = soup.get_text()
        
        # Просмотры - ищем более агрессивно
        # Ищем паттерны типа "164K", "164 000", "164K Просмотры" и т.д.
        views_patterns = [
            r'(\d+[K])\s*(?:Просмотр|view|👁)',  # 164K Просмотры
            r'(\d+(?:\s+\d+)*)\s*Просмотр',  # 164 000 просмотров
            r'(\d+[K])\s*$',  # 164K в конце строки
            r'(\d{3,}(?:\s+\d{3,})*[K]?)',  # Большие числа с пробелами
        ]
        
        for pattern in views_patterns:
            matches = re.finditer(pattern, page_text, re.I | re.MULTILINE)
            for match in matches:
                num = self._parse_number(match.group(1))
                if 1000 <= num <= 10000000:  # Разумный диапазон для просмотров
                    metrics['views'] = num
                    break
            if 'views' in metrics:
                break
        
        # Если не нашли, ищем по всем текстовым элементам
        if 'views' not in metrics:
            for elem in soup.find_all(['span', 'div', 'p', 'li', 'td', 'th']):
                text = elem.get_text().strip()
                # Ищем паттерн типа "164K" в тексте
                match = re.search(r'(\d+[K])', text, re.I)
                if match:
                    num = self._parse_number(match.group(1))
                    if 1000 <= num <= 10000000:
                        metrics['views'] = num
                        break
        
        # Нравится - шукаємо в JavaScript коді через likeCount
        # В HTML може бути: likeCount(): 1018 або likeCount = 1018
        html_text = str(soup)
        like_count_patterns = [
            r'likeCount[\(\)\s]*[:=][\s]*(\d+)',  # likeCount(): 1018 або likeCount = 1018
            r'likeCount[\(\)\s]*[:=][\s]*["\']?(\d+)',  # з лапками
            r'likeCount[\(\)\s]*\.[\w]+\(\)[^=]*=\s*(\d+)',  # likeCount().format() = число
        ]
        
        for pattern in like_count_patterns:
            match = re.search(pattern, html_text, re.I)
            if match:
                num = int(match.group(1))
                if num > 0:
                    metrics['likes'] = num
                    break
        
        # Якщо не знайшли в JS, пробуємо знайти span з класом like-count (динамічно завантажене)
        if 'likes' not in metrics:
            like_count_span = soup.find('span', class_='like-count')
            if like_count_span:
                likes_text = like_count_span.get_text().strip()
                metrics['likes'] = self._parse_number(likes_text)
        
        # Якщо не знайшли, пробуємо regex по всьому тексту сторінки
        if 'likes' not in metrics:
            likes_patterns = [
                r'Нравится\s*(\d+(?:\s+\d+)*)',  # "Нравится1 018" або "Нравится 1 018"
                r'❤[^\d]*(\d+(?:\s+\d+)*)',
            ]
            for pattern in likes_patterns:
                match = re.search(pattern, page_text, re.I)
                if match:
                    num = self._parse_number(match.group(1))
                    if num > 0:
                        metrics['likes'] = num
                        break
        
        # Награды (формат: "Награды 18" или "🎁 18")
        awards_patterns = [
            r'Награды\s+(\d+)',
            r'🎁[^\d]*(\d+)',
            r'(\d+)\s*Награды',
        ]
        for pattern in awards_patterns:
            match = re.search(pattern, page_text, re.I)
            if match:
                metrics['awards'] = int(match.group(1))
                break
        
        return metrics
    
    def _extract_statistics_metrics(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Извлекает метрики со вкладки Статистика"""
        metrics = {}
        
        # Ищем все метрики в формате "Название: число" или "Название число"
        # Пробуємо різні варіанти форматування
        stats_patterns = {
            'added_to_library': [
                r'Добавили\s+в\s+библиотеку[:\s]+(\d+(?:\s+\d+)*)',
                r'В\s+библиотеці[:\s]+(\d+(?:\s+\d+)*)',
            ],
            'reading': [
                r'Читаю\s*/\s*слушаю[:\s]+(\d+(?:\s+\d+)*)',
                r'Читаю[:\s]+(\d+(?:\s+\d+)*)',
            ],
            'postponed': [
                r'Отложено\s+на\s+потом[:\s]+(\d+(?:\s+\d+)*)',
                r'Відкладено[:\s]+(\d+(?:\s+\d+)*)',
            ],
            'read': [
                r'Прочитано[:\s]+(\d+(?:\s+\d+)*)',
                r'Прочитали[:\s]+(\d+(?:\s+\d+)*)',
            ],
            'not_interesting': [
                r'Не\s+интересно[:\s]+(\d+(?:\s+\d+)*)',
                r'Не\s+цікаво[:\s]+(\d+(?:\s+\d+)*)',
            ],
            'downloaded': [
                r'Скачали[:\s]+(\d+(?:\s+\d+)*)',
                r'Завантажили[:\s]+(\d+(?:\s+\d+)*)',
            ],
        }
        
        page_text = soup.get_text()
        
        for key, patterns in stats_patterns.items():
            found = False
            for pattern in patterns:
                match = re.search(pattern, page_text, re.IGNORECASE | re.MULTILINE)
                if match:
                    metrics[key] = self._parse_number(match.group(1))
                    found = True
                    break
            if not found:
                metrics[key] = 0
        
        return metrics
    
    def parse_book(self, url: str) -> Optional[Dict[str, any]]:
        """
        Парсит книгу по URL и возвращает все метрики
        
        Args:
            url: URL книги на Author.Today
            
        Returns:
            Словарь с метриками и информацией о книге
        """
        try:
            # Парсим главную страницу
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Извлекаем метрики с главной страницы
            main_metrics = self._extract_main_metrics(soup)
            
            # Извлекаем название и автора
            title = None
            author = None
            
            # Название книги
            title_elem = soup.find('h1')
            if title_elem:
                title = title_elem.get_text().strip()
            
            # Автор - ищем ссылку на автора в типичном месте
            # Обычно это ссылка рядом с названием или в метаданных
            author = None
            page_text = soup.get_text()  # Определяем page_text заранее для использования ниже
            
            # Спробуємо знайти посилання на автора (зазвичай це <a> з href що містить /u/ або /works)
            author_link = soup.find('a', href=re.compile(r'/u/[^/]+/works'))
            if author_link:
                author_text = author_link.get_text().strip()
                # Якщо текст посилання виглядає як ім'я автора (містить великі літери)
                if re.match(r'^[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)*$', author_text):
                    author = author_text
            
            # Якщо не знайшли, пробуємо regex в тексті сторінки
            if not author:
                author_patterns = [
                    r'([А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)*)\s+(?:Роман|Автор)',
                    r'Автор[:\s]+([А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)*)',
                ]
                for pattern in author_patterns:
                    author_match = re.search(pattern, page_text)
                    if author_match:
                        author = author_match.group(1).strip()
                        break
            
            # Парсим страницу статистики через API
            # Використовуємо API endpoint: /work/work-stats?workId=ID
            stats_metrics = {}
            
            # Витягуємо workId з URL
            work_id_match = re.search(r'/work/(\d+)', url)
            if work_id_match:
                work_id = work_id_match.group(1)
                try:
                    # Запит до API статистики
                    api_url = f"https://author.today/work/work-stats?workId={work_id}"
                    api_response = self.session.get(api_url, timeout=self.timeout)
                    if api_response.status_code == 200:
                        import json
                        api_data = api_response.json()
                        if api_data.get('isSuccessful') and api_data.get('data'):
                            data = api_data['data']
                            stats_metrics = {
                                'added_to_library': data.get('totalCount', 0),
                                'reading': data.get('readingCount', 0),
                                'postponed': data.get('savedCount', 0),
                                'read': data.get('finishedCount', 0),
                                'not_interesting': data.get('dislikedCount', 0),
                            }
                except Exception as e:
                    # Якщо API не працює, пробуємо парсити HTML
                    pass
            
            # Якщо API не дав результатів, пробуємо парсити HTML
            if not stats_metrics.get('added_to_library'):
                stats_metrics = self._extract_statistics_metrics(soup)
            
            # Завантаження (downloaded) - шукаємо в HTML, бо API не повертає
            if 'downloaded' not in stats_metrics:
                downloaded_match = re.search(r'Скачали[:\s]+(\d+(?:\s+\d+)*)', page_text, re.I)
                if downloaded_match:
                    stats_metrics['downloaded'] = self._parse_number(downloaded_match.group(1))
                else:
                    stats_metrics['downloaded'] = 0
            
            # Объединяем все метрики
            result = {
                'title': title,
                'author': author,
                'url': url,
                **main_metrics,
                **stats_metrics
            }
            
            return result
            
        except requests.RequestException as e:
            print(f"Ошибка при запросе: {e}")
            return None
        except Exception as e:
            print(f"Ошибка при парсинге: {e}")
            return None

