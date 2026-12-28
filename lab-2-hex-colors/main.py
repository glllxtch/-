from colors import is_valid_color, find_colors, find_colors_in_file


def main():
    while True:
        try:
            print('\n1 — Проверить цвет\n2 — Поиск в тексте\n3 — Поиск в файле\n0 — Выход')
            command = input('Действие: ').strip()
            if command == '0':
                return
            if command == '1':
                value = input('HEX-цвет: ')
                print('Корректный HEX-цвет.' if is_valid_color(value) else 'Некорректный HEX-цвет.')
            elif command in ('2', '3'):
                values = find_colors(input('Текст: ')) if command == '2' else find_colors_in_file(input('Путь: ').strip())
                print('\n'.join(values) if values else 'Цвета не найдены.')
                print('Найдено:', len(values))
            else:
                print('Выберите пункт меню.')
        except UnicodeError:
            print('Нужен текстовый файл в кодировке UTF-8.')
        except OSError:
            print('Файл недоступен. Проверьте путь и права доступа.')
        except (EOFError, KeyboardInterrupt):
            print('\nРабота завершена.')
            return


if __name__ == '__main__':
    main()
