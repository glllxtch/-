"""Диалог Telegram: CRUD заметок, кнопки и постоянные настройки."""
import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters
from client import NotesError

MENU = ReplyKeyboardMarkup([['Новая заметка', 'Мои заметки'], ['Настройки', 'Отмена']], resize_keyboard=True)
HELP = ('/new Заголовок | Текст — создать\n/list — список\n/view 1 — просмотр\n'
        '/edit 1 | Заголовок | Текст — изменить\n/delete 1 — удалить с подтверждением\n'
        '/settings — сортировка списка\n/cancel — отменить ввод\n'
        'Кнопка «Новая заметка» включает пошаговый ввод.')


def note_keyboard(id):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton('Открыть', callback_data=f'view:{id}'),
        InlineKeyboardButton('Изменить', callback_data=f'edit:{id}'),
        InlineKeyboardButton('Удалить', callback_data=f'delete:{id}')]])


def note_text(note):
    return f"№{note['id']}. {note['title']}\n\n{note['text']}\n\nИзменено: {note['updated']} UTC"


def note_id(value):
    try:
        id = int(value)
        if not 1 <= id < 2**63:
            raise ValueError()
        return id
    except (ValueError, TypeError) as exc:
        raise NotesError('ID заметки должен быть положительным целым числом.') from exc


async def perform(update, context, action, argument=''):
    message, user = update.effective_message, update.effective_user.id
    api = context.application.bot_data['api']
    try:
        if action in ('start', 'help'):
            await message.reply_text('Личные заметки.\n' + HELP, reply_markup=MENU)
        elif action == 'cancel':
            context.user_data.pop('draft', None)
            await message.reply_text('Ввод отменён.', reply_markup=MENU)
        elif action == 'new':
            if not argument:
                context.user_data['draft'] = {'mode': 'new'}
                await message.reply_text('Введите заголовок новой заметки:')
            else:
                pieces = argument.split('|', 1)
                if len(pieces) != 2:
                    raise NotesError('Пример: /new Учёба | Подготовить лабораторную.')
                note = await api.request('POST', '/notes', user, dict(zip(('title', 'text'), pieces)))
                context.user_data.pop('draft', None)
                await message.reply_text('Создана заметка.\n' + note_text(note), reply_markup=note_keyboard(note['id']))
        elif action == 'list':
            notes = await api.request('GET', '/notes', user)
            if not notes:
                await message.reply_text('Заметок пока нет. Нажмите «Новая заметка».')
            # Один ответ на заметку, до 10 элементов; остальные доступны по ID.
            for note in notes[:10]:
                await message.reply_text(f"№{note['id']}. {note['title']}", reply_markup=note_keyboard(note['id']))
            if len(notes) > 10:
                await message.reply_text(f'Всего заметок: {len(notes)}. Остальные ID: ' +
                    ', '.join(str(n['id']) for n in notes[10:])[:2000])
        elif action == 'view':
            note = await api.request('GET', f'/notes/{note_id(argument)}', user)
            await message.reply_text(note_text(note), reply_markup=note_keyboard(note['id']))
        elif action == 'edit':
            pieces = argument.split('|', 2)
            id = note_id(pieces[0])
            if len(pieces) == 1:
                await api.request('GET', f'/notes/{id}', user)
                context.user_data['draft'] = {'mode': 'edit', 'id': id}
                await message.reply_text('Введите новый заголовок:')
            elif len(pieces) == 3:
                note = await api.request('PUT', f'/notes/{id}', user, {'title': pieces[1], 'text': pieces[2]})
                context.user_data.pop('draft', None)
                await message.reply_text('Изменения сохранены.\n' + note_text(note))
            else:
                raise NotesError('Пример: /edit 1 | Новый заголовок | Новый текст')
        elif action == 'delete':
            id = note_id(argument)
            note = await api.request('GET', f'/notes/{id}', user)
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton('Да, удалить', callback_data=f'confirm:{id}'),
                InlineKeyboardButton('Отмена', callback_data='cancel:0')]])
            await message.reply_text(f"Удалить заметку №{id} «{note['title']}»?", reply_markup=keyboard)
        elif action == 'confirm':
            await api.request('DELETE', f'/notes/{note_id(argument)}', user)
            context.user_data.pop('draft', None)
            await message.reply_text('Заметка удалена.')
        elif action == 'settings':
            prefs = await api.request('GET', '/settings', user)
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton('По изменению', callback_data='sort:updated'),
                InlineKeyboardButton('По названию', callback_data='sort:title')]])
            value = 'по названию' if prefs['sort'] == 'title' else 'по изменению'
            await message.reply_text('Сортировка: ' + value, reply_markup=keyboard)
        elif action == 'sort':
            await api.request('PUT', '/settings', user, {'sort': argument})
            await message.reply_text('Настройка сортировки сохранена.')
        else:
            raise NotesError('Неизвестная команда. Справка: /help.')
    except NotesError as exc:
        await message.reply_text(str(exc))


async def command(update, context):
    text = update.effective_message.text.split(maxsplit=1)
    action = text[0].split('@')[0][1:].lower()
    await perform(update, context, action, text[1] if len(text) > 1 else '')


async def text_input(update, context):
    text = update.effective_message.text
    actions = {'Новая заметка': 'new', 'Мои заметки': 'list', 'Настройки': 'settings', 'Отмена': 'cancel'}
    if text in actions:
        await perform(update, context, actions[text]); return
    draft = context.user_data.get('draft')
    if not draft:
        await update.effective_message.reply_text('Выберите действие. Справка: /help.'); return
    if 'title' not in draft:
        if not 1 <= len(text.strip()) <= 120:
            await update.effective_message.reply_text('Заголовок: от 1 до 120 символов.'); return
        draft['title'] = text
        await update.effective_message.reply_text('Теперь введите текст заметки:')
        return
    api = context.application.bot_data['api']
    try:
        data = {'title': draft['title'], 'text': text}
        path = '/notes' if draft['mode'] == 'new' else f"/notes/{draft['id']}"
        method = 'POST' if draft['mode'] == 'new' else 'PUT'
        note = await api.request(method, path, update.effective_user.id, data)
        context.user_data.pop('draft', None)
        await update.effective_message.reply_text('Сохранено.\n' + note_text(note), reply_markup=note_keyboard(note['id']))
    except NotesError as exc:
        await update.effective_message.reply_text(str(exc) + '\nПовторите ввод текста или /cancel.')


async def callback(update, context):
    await update.callback_query.answer()
    try:
        action, argument = update.callback_query.data.split(':', 1)
        if action not in ('view', 'edit', 'delete', 'confirm', 'cancel', 'sort'):
            raise ValueError()
    except (ValueError, AttributeError):
        await update.effective_message.reply_text('Кнопка недоступна. Откройте /list заново.'); return
    await perform(update, context, action, argument)


async def on_error(update, context):
    logging.error('Ошибка Telegram: %s', type(context.error).__name__)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text('Не удалось выполнить действие. Повторите позже.')
        except TelegramError:
            pass


async def shutdown(app):
    await app.bot_data['api'].close()


def build_application(token, api):
    app = Application.builder().token(token).post_shutdown(shutdown).build()
    app.bot_data['api'] = api
    app.add_handler(CommandHandler(['start', 'help', 'new', 'list', 'view', 'edit', 'delete', 'settings', 'cancel'], command))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_input))
    app.add_handler(MessageHandler(filters.COMMAND, command))
    app.add_error_handler(on_error)
    return app
