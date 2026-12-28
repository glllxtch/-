"""Вычисление арифметических выражений по ограниченному AST, без eval()."""
import ast
import math
import operator


class CalculationError(Exception):
    pass


class ScientificCalculator:
    def __init__(self):
        self.answer = 0.0

    def calculate(self, expression, degrees=True):
        expression = expression.strip().replace('^', '**')
        if not expression or len(expression) > 240:
            raise CalculationError('Введите выражение длиной от 1 до 240 символов.')
        try:
            tree = ast.parse(expression, mode='eval')
            if sum(1 for _ in ast.walk(tree)) > 80:
                raise CalculationError('Выражение слишком сложное.')
            result = self._evaluate(tree.body, degrees)
            if not math.isfinite(result):
                raise CalculationError('Результат должен быть конечным числом.')
        except ZeroDivisionError as exc:
            raise CalculationError('Деление на ноль.') from exc
        except (ValueError, SyntaxError, TypeError) as exc:
            raise CalculationError('Проверьте синтаксис и область определения функции.') from exc
        except (OverflowError, RecursionError) as exc:
            raise CalculationError('Слишком большое число или сложное выражение.') from exc
        self.answer = result
        return result

    def _evaluate(self, node, degrees):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in ('pi', 'e', 'ans'):
            return {'pi': math.pi, 'e': math.e, 'ans': self.answer}[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = self._evaluate(node.operand, degrees)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left = self._evaluate(node.left, degrees)
            right = self._evaluate(node.right, degrees)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 1000:
                    raise CalculationError('Модуль показателя степени не должен превышать 1000.')
                return math.pow(left, right)
            operations = {ast.Add: operator.add, ast.Sub: operator.sub,
                          ast.Mult: operator.mul, ast.Div: operator.truediv,
                          ast.Mod: operator.mod}
            if type(node.op) in operations:
                return operations[type(node.op)](left, right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if len(node.args) != 1 or node.keywords:
                raise CalculationError('Функция принимает один аргумент.')
            value = self._evaluate(node.args[0], degrees)
            name = node.func.id
            if name in ('sin', 'cos', 'tan'):
                angle = math.radians(value) if degrees else value
                if name == 'tan' and abs(math.cos(angle)) < 1e-12:
                    raise CalculationError('Тангенс не определён для этого угла.')
                return getattr(math, name)(angle)
            if name in ('asin', 'acos', 'atan'):
                result = getattr(math, name)(value)
                return math.degrees(result) if degrees else result
            functions = {'sqrt': math.sqrt, 'ln': math.log,
                         'log': math.log10, 'exp': math.exp, 'abs': abs}
            if name in functions:
                return functions[name](value)
            if name == 'fact':
                if not value.is_integer() or not 0 <= value <= 170:
                    raise CalculationError('Факториал принимает целое число от 0 до 170.')
                return float(math.factorial(int(value)))
        raise CalculationError('Недопустимый оператор, имя или функция.')


def window_size(width, height, screen_width, screen_height):
    try:
        width, height = int(width), int(height)
    except (ValueError, TypeError) as exc:
        raise CalculationError('Размеры должны быть целыми числами.') from exc
    if not 480 <= width <= min(1200, screen_width) or not 620 <= height <= min(1000, screen_height - 70):
        raise CalculationError('Ширина от 480, высота от 620; окно должно помещаться на экране.')
    return width, height
