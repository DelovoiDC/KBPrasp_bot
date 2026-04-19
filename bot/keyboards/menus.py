"""Inline keyboard builders for all bot menus."""
from telethon import Button

# ── Main menu ─────────────────────────────────────────────────────────
def main_menu():
    return [
        [Button.inline("📅 Расписание", data="menu:rasp")],
        [Button.inline("📖 Электронный журнал", data="menu:ej")],
        [Button.inline("❌ Пропуски (н-ки)", data="menu:absences")],
        [Button.inline("🔔 Подписки", data="menu:subs")],
        [Button.inline("⚙️ Настройки", data="menu:settings")],
        [Button.inline("💬 Отзыв", data="menu:feedback")],
    ]

# ── Schedule menu ─────────────────────────────────────────────────────
def rasp_menu():
    return [
        [Button.inline("📅 Моё расписание", data="rasp:my")],
        [Button.inline("🔍 Поиск расписания", data="rasp:search")],
        [Button.inline("📌 Выбрать группу/предмет", data="rasp:set_entity")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]

def rasp_nav_buttons():
    return [
        Button.inline("◀️", data="rasp_nav:prev"),
        Button.inline("🔄", data="rasp_nav:update"),
        Button.inline("▶️", data="rasp_nav:next"),
    ]

# ── EJ menu ───────────────────────────────────────────────────────────
def ej_menu():
    return [
        [Button.inline("📊 Оценки", data="ej:marks")],
        [Button.inline("📈 Средний балл", data="ej:average")],
        [Button.inline("🗑 Удалить данные", data="ej:delete")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]

def ej_privacy_buttons():
    return [
        [Button.inline("✅ Согласен", data="ej:privacy_yes")],
        [Button.inline("❌ Не согласен", data="ej:privacy_no")],
    ]

def ej_confirm_delete():
    return [
        [Button.inline("🗑 Да, удалить", data="ej:del_confirm")],
        [Button.inline("🔙 Отмена", data="ej:del_cancel")],
    ]

# ── Absences menu ─────────────────────────────────────────────────────
def absences_menu():
    return [
        [Button.inline("📋 Просмотреть пропуски", data="abs:view")],
        [Button.inline("📊 Сводка по предметам", data="abs:summary")],
        [Button.inline("🔄 Синхронизировать с журналом", data="abs:sync")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]

# ── Settings menu ─────────────────────────────────────────────────────
def settings_menu(user):
    ts_text = "✅ Временные метки" if user.show_timestamps else "❌ Временные метки"
    ext_text = "✅ Расширенная инфо" if user.show_extended_info else "❌ Расширенная инфо"
    return [
        [Button.inline(ts_text, data="settings:timestamps")],
        [Button.inline(ext_text, data="settings:extended_info")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]

# ── Common ────────────────────────────────────────────────────────────
def back_to_main():
    return [Button.inline("🔙 Назад в меню", data="menu:main")]

def cancel_button():
    return [Button.inline("❌ Отмена", data="menu:main")]
