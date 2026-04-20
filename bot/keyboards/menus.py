"""Inline keyboard builders for all bot menus."""
from telethon import Button


def main_menu():
    return [
        [Button.inline("📅 Расписание", b"menu:rasp")],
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


def rasp_menu():
    return [
        [Button.inline("📅 Моё расписание", b"rasp:my")],
        [Button.inline("🔍 Поиск", b"rasp:search")],
        [Button.inline("⚙️ Установить объект", b"rasp:set_entity")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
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
        [Button.inline("📝 Оценки", b"ej:marks")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def subs_menu():
    return [
        [Button.inline("📅 Подписка на расписание", b"sub:rasp")],
        [Button.inline("📓 Подписка на журнал", b"sub:ej")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def settings_menu():
    return [
        [Button.inline("🕐 Время пар", b"setting:show_timestamps")],
        [Button.inline("📋 Расширенная инфо", b"setting:show_extended_info")],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]


def setting_toggle(setting: str, enabled: bool):
    label = "🔴 Выключить" if enabled else "🟢 Включить"
    return [
        [Button.inline(label, f"toggle:{setting}:{'disable' if enabled else 'enable'}".encode())],
        [Button.inline("🏠 Главное меню", b"menu:main")],
    ]
