"""Inline keyboard builders for all bot menus."""
from telethon import Button


def main_menu():
    return [
        [Button.inline("📅 Расписание", b"menu:schedule")],
        [Button.inline("📓 Журнал", b"menu:journal")],
        [Button.inline("❌ Пропуски", b"menu:absences")],
        [Button.inline("🔔 Подписки", b"menu:subscriptions")],
        [Button.inline("⚙️ Настройки", b"menu:settings")],
        [Button.inline("💬 Отзыв", b"menu:feedback")],
    ]


def back_to_main():
    return [[Button.inline("🏠 Главное меню", b"menu:main")]]


def cancel_button():
    return [[Button.inline("❌ Отмена", b"action:cancel")]]


def feedback_confirm():
    return [
        [Button.inline("✅ Отправить", b"feedback:send")],
        [Button.inline("❌ Отмена", b"feedback:cancel")],
    ]


def absences_menu():
    return [
        [Button.inline("📋 Посмотреть пропуски", b"abs:view")],
        [Button.inline("📊 Сводка по предметам", b"abs:summary")],
        [Button.inline("🔄 Синхронизировать с журналом", b"abs:sync")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def schedule_menu():
    return [
        [Button.inline("📅 На сегодня", b"schedule:today")],
        [Button.inline("📅 На завтра", b"schedule:tomorrow")],
        [Button.inline("📅 На неделю", b"schedule:week")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def journal_menu():
    return [
        [Button.inline("📝 Оценки", b"journal:marks")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def subscriptions_menu():
    return [
        [Button.inline("🔔 Расписание", b"sub:schedule")],
        [Button.inline("🔔 Журнал", b"sub:journal")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def settings_menu():
    return [
        [Button.inline("👤 Профиль", b"settings:profile")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]
