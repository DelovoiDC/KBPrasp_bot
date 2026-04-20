"""Inline keyboard builders for all bot menus."""
from telethon import Button


def main_menu():
    return [
        [Button.inline("📅 Расписание", b"menu:rasp")],
        [Button.inline("📓 Электронный журнал", b"menu:ej")],
        [Button.inline("❌ Пропуски (н-ки)", b"menu:absences")],
        [Button.inline("🔔 Подписки", b"menu:subs")],
        [Button.inline("⚙️ Настройки", b"menu:settings")],
        [Button.inline("⏰ Когда Кончится?", b"menu:when_end")],
        [Button.inline("📆 Че По Выходным?", b"menu:weekends")],
        [Button.inline("💬 Отзыв", b"menu:feedback")],
    ]


def back_to_main():
    return [[Button.inline("🔙 В главное меню", b"menu:main")]]


def cancel_button():
    return [[Button.inline("❌ Отмена", b"action:cancel")]]


def feedback_confirm():
    return [
        [Button.inline("✅ Отправить", b"feedback:send")],
        [Button.inline("❌ Отмена", b"feedback:cancel")],
    ]


def absences_menu():
    return [
        [Button.inline("📋 Просмотреть пропуски", b"abs:view")],
        [Button.inline("📊 Сводка по предметам", b"abs:summary")],
        [Button.inline("🔄 Синхронизировать с журналом", b"abs:sync")],
        [Button.inline("🔙 В главное меню", b"menu:main")],
    ]


def rasp_menu():
    return [
        [Button.inline("📅 Моё расписание", b"rasp:my")],
        [Button.inline("🔍 Поиск расписания", b"rasp:search")],
        [Button.inline("📌 Выбрать группу / преподавателя", b"rasp:set_entity")],
        [Button.inline("🔙 В главное меню", b"menu:main")],
    ]


def rasp_nav_buttons():
    return [
        Button.inline("◀️", b"rasp_nav:prev"),
        Button.inline("▶️", b"rasp_nav:next"),
    ]


def rasp_entity_buttons(entities, action: str):
    buttons = []
    for entity in entities:
        buttons.append([Button.inline(
            f"{entity.type.alias()}: {entity.name}",
            f"{action}:{entity.type.value}:{entity.id}".encode()
        )])
    buttons.append([Button.inline("❌ Отмена", b"action:cancel")])
    return buttons


def ej_menu():
    return [
        [Button.inline("📊 Все оценки", b"ej:marks")],
        [Button.inline("📈 Средний балл", b"ej:average")],
        [Button.inline("🚪 Выйти из профиля", b"ej:logout")],
        [Button.inline("🔙 В главное меню", b"menu:main")],
    ]


def ej_logout_confirm():
    return [
        [Button.inline("✅ Да, выйти", b"ej:logout_confirm")],
        [Button.inline("❌ Отмена", b"menu:ej")],
    ]


def subs_menu(has_rasp: bool = False, has_ej: bool = False):
    return [
        [Button.inline("📅 Подписаться на расписание", b"subs:sub_rasp")],
        [Button.inline("❌ Отписаться от расписания", b"subs:unsub_rasp")],
        [Button.inline("📓 Подписаться на журнал", b"subs:sub_ej")],
        [Button.inline("❌ Отписаться от журнала", b"subs:unsub_ej")],
        [Button.inline("🔙 В главное меню", b"menu:main")],
    ]


def settings_menu():
    return [
        [Button.inline("🕰 Временные отметки", b"setting:show_timestamps")],
        [Button.inline("📊 Расширенная информация", b"setting:show_extended_info")],
        [Button.inline("🔙 В главное меню", b"menu:main")],
    ]


def setting_toggle(setting: str, enabled: bool):
    label = "❌ Отключить" if enabled else "✅ Включить"
    return [
        [Button.inline(label, f"toggle:{setting}:{'disable' if enabled else 'enable'}".encode())],
        [Button.inline("🔙 В главное меню", b"menu:main")],
    ]
