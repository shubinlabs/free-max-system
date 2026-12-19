import unittest
from freemax.router import classify, route_task

class RouterTests(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(classify("Write Python code and debug a bug"), "coding")
        self.assertEqual(classify("Find research sources and citations"), "research")
        self.assertEqual(classify("Analyze this CSV spreadsheet"), "documents")
        self.assertEqual(classify("Help me learn algebra"), "learning")
        self.assertEqual(classify("Generate an illustration"), "image")
        self.assertEqual(classify("Help me think through a decision"), "general")

    def test_russian_categories(self):
        self.assertEqual(classify("Помоги написать код на Python"), "coding")
        self.assertEqual(classify("Найди источники для исследования"), "research")
        self.assertEqual(classify("Проанализируй таблицу Excel"), "documents")

    def test_learning_intent_for_python_study_program(self):
        self.assertEqual(classify("Составь программу изучения Python"), "learning")

    def test_learning_vs_coding_boundary_cases(self):
        learning_cases = [
            "Составь план обучения Python с нуля",
            "Научи меня программировать на Python",
            "Объясни циклы и функции в Python",
            "Помоги разобраться в основах программирования",
            "Составь учебный курс по JavaScript",
        ]
        coding_cases = [
            "Разработай REST API на Python",
            "Напиши Python скрипт для обработки CSV",
            "Исправь ошибку в программе на Python",
            "Создай приложение на JavaScript",
            "Отладь функцию сортировки на Python",
        ]
        for task in learning_cases:
            with self.subTest(task=task):
                self.assertEqual(classify(task), "learning")
        for task in coding_cases:
            with self.subTest(task=task):
                self.assertEqual(classify(task), "coding")

    def test_empty_task(self):
        with self.assertRaises(ValueError):
            route_task("  ")

    def test_route_has_fallback_and_verification(self):
        route = route_task("Research the history of computing")
        self.assertTrue(route.primary)
        self.assertTrue(route.fallback)
        self.assertTrue(route.verification)

if __name__ == "__main__":
    unittest.main()
