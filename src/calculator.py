"""
Калькулятор MFQI рейтинга для книг Author.Today
"""
import sys
import os
from typing import Dict, Tuple

# Імпорт конфігу
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    import config
except ImportError:
    # Fallback якщо конфіг не знайдено
    class config:
        MFQI_WEIGHTS = {
            'engagement_depth': 0.35,
            'conversion_rate': 0.30,
            'social_proof': 0.25,
            'quality_filter': 0.10
        }
        NORMALIZATION = {
            'conversion_max': 10.0,
            'social_max': 2.0,
        }


class RatingCalculator:
    """Калькулятор Multi-Factor Quality Index (MFQI)"""
    
    def __init__(self):
        # Веса компонентів з конфігу
        self.weights = getattr(config, 'MFQI_WEIGHTS', {
            'engagement_depth': 0.35,
            'conversion_rate': 0.30,
            'social_proof': 0.25,
            'quality_filter': 0.10
        })
        self.normalization = getattr(config, 'NORMALIZATION', {
            'conversion_max': 10.0,
            'social_max': 2.0,
        })
    
    def _calculate_engagement_depth(self, metrics: Dict[str, int]) -> float:
        """
        Расчет глубины вовлечения (Engagement Depth)
        
        Формула: (Прочитано×1.0 + Читаю×0.8 + Отложено×0.3) / В библиотеке
        """
        added = metrics.get('added_to_library', 0)
        if added == 0:
            return 0.0
        
        read = metrics.get('read', 0)
        reading = metrics.get('reading', 0)
        postponed = metrics.get('postponed', 0)
        
        depth = (read * 1.0 + reading * 0.8 + postponed * 0.3) / added
        
        # Нормализация к шкале 0-10
        return min(10.0, depth * 10)
    
    def _calculate_conversion_rate(self, metrics: Dict[str, int]) -> float:
        """
        Расчет конверсии (Conversion Rate)
        
        Формула: (В библиотеке + Скачали) / Просмотры × 100
        """
        views = metrics.get('views', 0)
        if views == 0:
            return 0.0
        
        added = metrics.get('added_to_library', 0)
        downloaded = metrics.get('downloaded', 0)
        
        conversion = (added + downloaded) / views * 100
        
        # Нормалізація до шкали 0-10 з конфігу
        conversion_max = self.normalization.get('conversion_max', 10.0)
        return min(10.0, conversion / (conversion_max / 10.0))
    
    def _calculate_social_proof(self, metrics: Dict[str, int]) -> float:
        """
        Расчет социального доказательства (Social Proof)
        
        Формула: (Нравится + Награды×50) / Просмотры × 1000
        """
        views = metrics.get('views', 0)
        if views == 0:
            return 0.0
        
        likes = metrics.get('likes', 0)
        awards = metrics.get('awards', 0)
        
        social = (likes + awards * 50) / views * 1000
        
        # Нормалізація до шкали 0-10 з конфігу
        social_max = self.normalization.get('social_max', 2.0)
        return min(10.0, social / (social_max * 10.0))
    
    def _calculate_quality_filter(self, metrics: Dict[str, int]) -> float:
        """
        Расчет фильтра качества (Quality Filter)
        
        Формула: 1 - (Не интересно / (В библиотеке + Не интересно))
        """
        added = metrics.get('added_to_library', 0)
        not_interesting = metrics.get('not_interesting', 0)
        
        total = added + not_interesting
        if total == 0:
            return 10.0  # Если нет данных, считаем максимальным
        
        quality = 1 - (not_interesting / total)
        
        # Нормализация к шкале 0-10
        return quality * 10
    
    def _get_letter_grade(self, score: float) -> str:
        """
        Преобразует числовой рейтинг в буквенную оценку
        
        S: 9.0-10.0 (Отлично)
        A: 7.5-8.9 (Очень хорошо)
        B: 6.0-7.4 (Хорошо)
        C: 4.0-5.9 (Удовлетворительно)
        D: 2.0-3.9 (Плохо)
        F: 0.0-1.9 (Очень плохо)
        """
        if score >= 9.0:
            return 'S'
        elif score >= 7.5:
            return 'A'
        elif score >= 6.0:
            return 'B'
        elif score >= 4.0:
            return 'C'
        elif score >= 2.0:
            return 'D'
        else:
            return 'F'
    
    def calculate_mfqi(self, metrics: Dict[str, int]) -> Dict[str, any]:
        """
        Рассчитывает MFQI рейтинг на основе метрик
        
        Args:
            metrics: Словарь с метриками книги
            
        Returns:
            Словарь с результатами расчета:
            - mfqi_score: итоговый рейтинг (0-10)
            - letter_grade: буквенная оценка
            - components: разбивка по компонентам
        """
        # Расчет компонентов
        depth = self._calculate_engagement_depth(metrics)
        conversion = self._calculate_conversion_rate(metrics)
        social = self._calculate_social_proof(metrics)
        quality = self._calculate_quality_filter(metrics)
        
        # Итоговый MFQI
        mfqi_score = (
            depth * self.weights['engagement_depth'] +
            conversion * self.weights['conversion_rate'] +
            social * self.weights['social_proof'] +
            quality * self.weights['quality_filter']
        )
        
        # Ограничиваем диапазон 0-10
        mfqi_score = max(0.0, min(10.0, mfqi_score))
        
        # Буквенная оценка
        letter_grade = self._get_letter_grade(mfqi_score)
        
        return {
            'mfqi_score': round(mfqi_score, 2),
            'letter_grade': letter_grade,
            'components': {
                'engagement_depth': {
                    'value': round(depth, 2),
                    'weight': self.weights['engagement_depth'],
                    'percentage': round(self.weights['engagement_depth'] * 100)
                },
                'conversion_rate': {
                    'value': round(conversion, 2),
                    'weight': self.weights['conversion_rate'],
                    'percentage': round(self.weights['conversion_rate'] * 100)
                },
                'social_proof': {
                    'value': round(social, 2),
                    'weight': self.weights['social_proof'],
                    'percentage': round(self.weights['social_proof'] * 100)
                },
                'quality_filter': {
                    'value': round(quality, 2),
                    'weight': self.weights['quality_filter'],
                    'percentage': round(self.weights['quality_filter'] * 100)
                }
            }
        }

