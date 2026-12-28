import sys
import traceback
from calculator import ScientificCalculator, CalculationError, window_size

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
except ImportError:
    print('Нужен Python с Tkinter. Для Homebrew Python 3.13: brew install python-tk@3.13')
    raise SystemExit(1)


class CalculatorApp:
    def __init__(self, root):
        self.root = root
        root.title('Научный калькулятор')
        root.geometry('620x760')
        root.minsize(480, 620)
        root.resizable(True, True)
        root.report_callback_exception = self.callback_error
        self.calculator = ScientificCalculator()
        self.expression = tk.StringVar()
        self.result = tk.StringVar(value='Результат появится здесь')
        self.degrees = tk.BooleanVar(value=True)
        menu = tk.Menu(root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label='Очистить историю', command=lambda: self.history.delete(0, 'end'))
        file_menu.add_command(label='Выход', command=root.destroy)
        menu.add_cascade(label='Файл', menu=file_menu)
        view = tk.Menu(menu, tearoff=False)
        view.add_command(label='Размер окна…', command=self.size_dialog)
        menu.add_cascade(label='Вид', menu=view)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label='Функции', command=self.help)
        menu.add_cascade(label='Справка', menu=help_menu)
        root.configure(menu=menu)
        body = ttk.Frame(root, padding=16)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text='Научный калькулятор', font=('Arial', 21, 'bold')).pack(anchor='w')
        self.entry = ttk.Entry(body, textvariable=self.expression, font=('Arial', 18))
        self.entry.pack(fill='x', pady=(14, 8))
        self.entry.focus_set()
        ttk.Label(body, textvariable=self.result, wraplength=440).pack(anchor='w', pady=4)
        mode = ttk.Frame(body); mode.pack(fill='x', pady=8)
        ttk.Radiobutton(mode, text='Градусы (DEG)', variable=self.degrees, value=True).pack(side='left')
        ttk.Radiobutton(mode, text='Радианы (RAD)', variable=self.degrees, value=False).pack(side='left')
        controls = ttk.Frame(body); controls.pack(fill='x')
        ttk.Button(controls, text='Очистить', command=self.clear).pack(side='left')
        ttk.Button(controls, text='Размер окна…', command=self.size_dialog).pack(side='left', padx=8)
        grid = ttk.Frame(body); grid.pack(fill='both', expand=True, pady=10)
        rows = [
            ['sin', 'cos', 'tan', 'sqrt', '(', ')'],
            ['asin', 'acos', 'atan', 'ln', 'log', 'exp'],
            ['7', '8', '9', '/', '^', 'fact'],
            ['4', '5', '6', '*', '%', 'abs'],
            ['1', '2', '3', '-', 'pi', 'e'],
            ['0', '.', 'ans', '+', '←', '='],
        ]
        for r, labels in enumerate(rows):
            grid.rowconfigure(r, weight=1)
            for c, label in enumerate(labels):
                grid.columnconfigure(c, weight=1, uniform='keys')
                ttk.Button(grid, text=label, command=lambda s=label: self.press(s)).grid(
                    row=r, column=c, sticky='nsew', padx=2, pady=2)
        ttk.Label(body, text='История: двойной щелчок возвращает выражение').pack(anchor='w')
        self.history = tk.Listbox(body, height=5, font=('Arial', 11))
        self.history.pack(fill='x', pady=5)
        self.history.bind('<Double-Button-1>', self.restore)
        root.bind('<Return>', lambda event: self.calculate())
        root.bind('<Escape>', lambda event: self.clear())

    def clear(self):
        self.expression.set('')
        self.result.set('Введите новое выражение')
        self.entry.focus_set()

    def press(self, label):
        if label == '=':
            self.calculate(); return
        self.entry.focus_set()
        if label == '←':
            if self.entry.selection_present():
                self.entry.delete('sel.first', 'sel.last')
            else:
                position = self.entry.index('insert')
                if position:
                    self.entry.delete(position - 1, position)
            return
        if self.entry.selection_present():
            self.entry.delete('sel.first', 'sel.last')
        value = label + '(' if label in ('sin', 'cos', 'tan', 'asin', 'acos', 'atan',
                                         'sqrt', 'ln', 'log', 'exp', 'fact', 'abs') else label
        self.entry.insert('insert', value)

    def calculate(self):
        try:
            expression = self.expression.get()
            value = self.calculator.calculate(expression, self.degrees.get())
            result = format(value, '.12g')
            self.result.set('Результат: ' + result)
            mode = 'DEG' if self.degrees.get() else 'RAD'
            self.history.insert(0, f'{expression} = {result} [{mode}]')
            if self.history.size() > 20:
                self.history.delete(20, 'end')
        except CalculationError as exc:
            self.result.set('Ошибка: ' + str(exc))

    def restore(self, event):
        selection = self.history.curselection()
        if selection:
            self.expression.set(self.history.get(selection[0]).split(' = ', 1)[0])

    def size_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('Размер окна')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        body = ttk.Frame(dialog, padding=18); body.pack()
        width = tk.StringVar(value=str(self.root.winfo_width()))
        height = tk.StringVar(value=str(self.root.winfo_height()))
        for i, (name, variable) in enumerate((('Ширина', width), ('Высота', height))):
            ttk.Label(body, text=name).grid(row=i, column=0, pady=5)
            ttk.Entry(body, textvariable=variable).grid(row=i, column=1, padx=8)
        error = tk.StringVar()
        ttk.Label(body, textvariable=error, wraplength=340).grid(row=2, column=0, columnspan=2)

        def apply():
            try:
                w, h = window_size(width.get(), height.get(),
                                   self.root.winfo_screenwidth(), self.root.winfo_screenheight())
                self.root.geometry(f'{w}x{h}')
                dialog.destroy()
            except (CalculationError, tk.TclError) as exc:
                error.set(str(exc))
        ttk.Button(body, text='Применить', command=apply).grid(row=3, column=0, pady=8)
        ttk.Button(body, text='Отмена', command=dialog.destroy).grid(row=3, column=1)
        dialog.bind('<Escape>', lambda event: dialog.destroy())
        dialog.grab_set()

    def help(self):
        messagebox.showinfo('Функции', 'sin, cos, tan и обратные функции: режим DEG/RAD.\n'
                            'sqrt — корень; ln — натуральный логарифм; log — логарифм по основанию 10.\n'
                            'exp — экспонента; fact — факториал 0…170; abs — модуль.\n'
                            'pi, e — константы; ans — последний успешный результат.\n'
                            '^ или ** — степень; % — остаток от деления.\n'
                            'Дроби вводятся с точкой. Enter — вычислить, Esc — очистить.', parent=self.root)

    def callback_error(self, kind, value, tb):
        traceback.print_exception(kind, value, tb)
        messagebox.showerror('Ошибка', 'Не удалось выполнить действие. Повторите ввод.', parent=self.root)


def main():
    try:
        root = tk.Tk()
        CalculatorApp(root)
        root.mainloop()
    except tk.TclError:
        print('Не удалось открыть окно Tkinter. Проверьте установку: python3 -m tkinter')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
