"""
Точка входу для Author.Today Rating Calculator
"""
import sys
import os

# Додаємо src до шляху
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Імпортуємо та запускаємо головну функцію
from main import main

if __name__ == '__main__':
    main()

