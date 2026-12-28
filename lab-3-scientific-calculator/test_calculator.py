import unittest
from calculator import ScientificCalculator, CalculationError, window_size


class CalculatorTests(unittest.TestCase):
    def setUp(self):
        self.calc = ScientificCalculator()

    def test_order(self):
        self.assertEqual(self.calc.calculate('2+3*4'), 14)
        self.assertEqual(self.calc.calculate('2^3^2'), 512)

    def test_angles(self):
        self.assertAlmostEqual(self.calc.calculate('sin(30)'), 0.5)
        self.assertAlmostEqual(self.calc.calculate('sin(pi/2)', False), 1)
        self.assertAlmostEqual(self.calc.calculate('asin(0.5)'), 30)

    def test_errors_preserve_answer(self):
        self.calc.calculate('fact(5)')
        for expr in ('1/0', 'sqrt(-1)', 'tan(90)', 'fact(171)', '2^1001',
                     'pi.real', 'sum(1)', 'True', '2+', '1+' * 40 + '1'):
            with self.subTest(expr=expr), self.assertRaises(CalculationError):
                self.calc.calculate(expr)
        self.assertEqual(self.calc.calculate('ans'), 120)

    def test_window(self):
        self.assertEqual(window_size('700', '800', 1920, 1080), (700, 800))
        for width, height in [('abc', 700), (479, 700), (700, 931)]:
            with self.assertRaises(CalculationError):
                window_size(width, height, 1600, 1000)
