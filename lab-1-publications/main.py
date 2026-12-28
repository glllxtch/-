from errors import LibraryError
from publications import Author, Article, ConferencePaper, PublicationLibrary
from storage import load, save

MENU = '''\n1 — Авторы
2 — Добавить автора
3 — Публикации
4 — Добавить статью
5 — Добавить доклад
6 — Поиск по названию
7 — Загрузить JSON/XML
8 — Сохранить JSON/XML
0 — Выход'''


def main():
    library = PublicationLibrary()
    while True:
        try:
            print(MENU)
            command = input('Действие: ').strip()
            if command == '0':
                return
            if command == '1':
                for a in library.authors:
                    print(f'{a.id}: {a.name}, {a.affiliation}')
                if not library.authors:
                    print('Авторов пока нет.')
            elif command == '2':
                library.add_author(Author(int(input('ID: ')), input('ФИО: '), input('Организация: ')))
                print('Автор добавлен.')
            elif command in ('3', '6'):
                rows = library.publications if command == '3' else library.search(input('Название содержит: '))
                for row in rows:
                    print(f'[{row.id}] {row.citation()}')
                if not rows:
                    print('Публикации не найдены.')
            elif command in ('4', '5'):
                id = int(input('ID публикации: '))
                title = input('Название: ')
                year = int(input('Год: '))
                authors = tuple(library.get_author(int(x)) for x in input('ID авторов через пробел: ').split())
                if command == '4':
                    publication = Article(id, title, year, authors, input('Журнал: '), input('DOI: '))
                else:
                    publication = ConferencePaper(id, title, year, authors, input('Конференция: '))
                library.add_publication(publication)
                print('Публикация добавлена.')
            elif command == '7':
                library = load(input('Путь: ').strip())
                print('Данные загружены.')
            elif command == '8':
                save(library, input('Путь: ').strip())
                print('Данные сохранены.')
            else:
                print('Выберите пункт меню.')
        except ValueError:
            print('ID и год нужно вводить целыми числами.')
        except LibraryError as exc:
            print(exc)
        except (EOFError, KeyboardInterrupt):
            print('\nРабота завершена.')
            return


if __name__ == '__main__':
    main()
