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


def rasp_entity_buttons(entities, action: str):
    buttons = [[Button.inline(e.name, data=f"{action}:{e.type.value}:{e.id}")] for e in entities[:5]]
    if len(entities) > 5:
        buttons.append([Button.inline("...", data="noop")])
    buttons.append([Button.inline("🔙 Назад", data="menu:rasp")])
    return buttons


# ── Journal menu ──────────────────────────────────────────────────────

def ej_menu():
    return [
        [Button.inline("📝 Новые оценки", data="ej:marks")],
        [Button.inline("📊 Средний балл", data="ej:average")],
        [Button.inline("🗑 Удалить данные ЭЖ", data="ej:delete")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]


def ej_privacy_buttons():
    return [
        [Button.inline("✅ Да, разрешаю", data="ej:privacy_yes")],
        [Button.inline("❌ Нет", data="ej:privacy_no")],
    ]


def ej_confirm_delete():
    return [
        [Button.inline("✅ Да, удалить", data="ej:del_confirm")],
        [Button.inline("❌ Отмена", data="ej:del_cancel")],
    ]


# ── Absences (н-ки) menu ─────────────────────────────────────────────

def absences_menu():
    return [
        [Button.inline("📋 Мои пропуски", data="abs:view")],
        [Button.inline("📊 Сводка по предметам", data="abs:summary")],
        [Button.inline("➕ Добавить пропуск", data="abs:add")],
        [Button.inline("🔄 Обновить из журнала", data="abs:sync")],
        [Button.inline("🗑 Очистить все пропуски", data="abs:clear")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]


def absences_confirm_clear():
    return [
        [Button.inline("✅ Да, очистить", data="abs:clear_confirm")],
        [Button.inline("❌ Отмена", data="abs:clear_cancel")],
    ]


# ── Subscriptions menu ───────────────────────────────────────────────

def subs_menu(has_rasp_sub: bool = False, has_ej_sub: bool = False):
    rasp_text = "🔕 Отписаться от расписания" if has_rasp_sub else "🔔 Подписаться на расписание"
    rasp_data = "subs:unsub_rasp" if has_rasp_sub else "subs:sub_rasp"
    ej_text = "🔕 Отписаться от журнала" if has_ej_sub else "🔔 Подписаться на журнал"
    ej_data = "subs:unsub_ej" if has_ej_sub else "subs:sub_ej"
    return [
        [Button.inline(rasp_text, data=rasp_data)],
        [Button.inline(ej_text, data=ej_data)],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]


# ── Settings menu ────────────────────────────────────────────────────

def settings_menu():
    return [
        [Button.inline("🕰 Временные отметки", data="setting:show_timestamps")],
        [Button.inline("📊 Расширенная информация", data="setting:show_extended_info")],
        [Button.inline("🔙 Назад", data="menu:main")],
    ]


def setting_toggle(setting: str, enabled: bool):
    action = "disable" if enabled else "enable"
    label = "❌ Отключить" if enabled else "✅ Включить"
    return [
        [Button.inline(label, data=f"toggle:{setting}:{action}")],
        [Button.inline("🔙 Назад", data="menu:settings")],
    ]


# ── Feedback ──────────────────────────────────────────────────────────

def feedback_confirm():
    return [
        [Button.inline("✅ Отправить", data="feedback:send")],
        [Button.inline("❌ Отмена", data="feedback:cancel")],
    ]


# ── Common ────────────────────────────────────────────────────────────

def cancel_button():
    return [[Button.inline("❌ Отмена", data="action:cancel")]]


def back_to_main():
    return [[Button.inline("🔙 В главное меню", data="menu:main")]]
