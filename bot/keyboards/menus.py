\"\"\"Inline keyboard builders for all bot menus.\"\"\"
from telethon import Button
from ..config import MESSAGES

# ── Main menu ─────────────────────────────────────────────────────────
def main_menu():
    return [
        [Button.inline(MESSAGES['buttons']['menu']['rasp'], data=\"menu:rasp\")],
        [Button.inline(MESSAGES['buttons']['menu']['ej'], data=\"menu:ej\")],
        [Button.inline(MESSAGES['buttons']['menu']['absences'], data=\"menu:absences\")],
        [Button.inline(MESSAGES['buttons']['menu']['subs'], data=\"menu:subs\")],
        [Button.inline(MESSAGES['buttons']['menu']['settings'], data=\"menu:settings\")],
        [Button.inline(MESSAGES['buttons']['menu']['feedback'], data=\"menu:feedback\")],
    ]

# ── Schedule menu ─────────────────────────────────────────────────────
def rasp_menu():
    return [
        [Button.inline(MESSAGES['buttons']['rasp']['my'], data=\"rasp:my\")],
        [Button.inline(MESSAGES['buttons']['rasp']['search'], data=\"rasp:search\")],
        [Button.inline(MESSAGES['buttons']['rasp']['set_entity'], data=\"rasp:set_entity\")],
        [Button.inline(MESSAGES['buttons']['back'], data=\"menu:main\")],
    ]

def rasp_nav_buttons():
    return [
        Button.inline(MESSAGES['buttons']['rasp']['prev'], data=\"rasp_nav:prev\"),
        Button.inline(MESSAGES['buttons']['rasp']['update'], data=\"rasp_nav:update\"),
        Button.inline(MESSAGES['buttons']['rasp']['next'], data=\"rasp_nav:next\"),
    ]

def rasp_entity_buttons(entities):
    buttons = []
    for e in entities:
        label = f\"{e.name}\"
        if e.type:
            label += f\" ({MESSAGES['rasp_entity_labels'].get(e.type, e.type)})\"
        buttons.append([Button.inline(label, data=f\"rasp:entity:{e.id}\")])
    buttons.append([Button.inline(MESSAGES['buttons']['back'], data=\"menu:rasp\")])
    return buttons

# ── EJ menu ───────────────────────────────────────────────────────────
def ej_menu():
    return [
        [Button.inline(MESSAGES['buttons']['ej']['marks'], data=\"ej:marks\")],
        [Button.inline(MESSAGES['buttons']['ej']['average'], data=\"ej:average\")],
        [Button.inline(MESSAGES['buttons']['ej']['delete'], data=\"ej:delete\")],
        [Button.inline(MESSAGES['buttons']['back'], data=\"menu:main\")],
    ]

def ej_privacy_buttons():
    return [
        [Button.inline(MESSAGES['buttons']['ej']['privacy_yes'], data=\"ej:privacy_yes\")],
        [Button.inline(MESSAGES['buttons']['ej']['privacy_no'], data=\"ej:privacy_no\")],
    ]

def ej_confirm_delete():
    return [
        [Button.inline(MESSAGES['buttons']['ej']['confirm_delete'], data=\"ej:del_confirm\")],
        [Button.inline(MESSAGES['buttons']['ej']['cancel_delete'], data=\"ej:del_cancel\")],
    ]

# ── Absences menu ─────────────────────────────────────────────────────
def absences_menu():
    return [
        [Button.inline(MESSAGES['buttons']['abs']['view'], data=\"abs:view\")],
        [Button.inline(MESSAGES['buttons']['abs']['summary'], data=\"abs:summary\")],
        [Button.inline(MESSAGES['buttons']['abs']['sync'], data=\"abs:sync\")],
        [Button.inline(MESSAGES['buttons']['back'], data=\"menu:main\")],
    ]

# ── Subscriptions menu ────────────────────────────────────────────────
def subs_menu(has_rasp=False, has_ej=False):
    return [
        [Button.inline(MESSAGES['buttons']['subs']['unsub_rasp'] if has_rasp else MESSAGES['buttons']['subs']['sub_rasp'], 
                       data=\"subs:unsub_rasp\" if has_rasp else \"subs:sub_rasp\")],
        [Button.inline(MESSAGES['buttons']['subs']['unsub_ej'] if has_ej else MESSAGES['buttons']['subs']['sub_ej'], 
                       data=\"subs:unsub_ej\" if has_ej else \"subs:sub_ej\")],
        [Button.inline(MESSAGES['buttons']['back'], data=\"menu:main\")],
    ]

# ── Settings menu ─────────────────────────────────────────────────────
def settings_menu():
    return [
        [Button.inline(MESSAGES['buttons']['settings']['show_timestamps'], data=\"setting:show_timestamps\")],
        [Button.inline(MESSAGES['buttons']['settings']['show_extended_info'], data=\"setting:show_extended_info\")],
        [Button.inline(MESSAGES['buttons']['back'], data=\"menu:main\")],
    ]

def setting_toggle(setting_key, enabled):
    text = MESSAGES['buttons']['disable'] if enabled else MESSAGES['buttons']['enable']
    action = 'disable' if enabled else 'enable'
    return [
        [Button.inline(text, data=f\"toggle:{setting_key}:{action}\")],
        [Button.inline(MESSAGES['buttons']['back'], data=\"menu:settings\")],
    ]

# ── Common ────────────────────────────────────────────────────────────
def back_to_main():
    return [Button.inline(MESSAGES['buttons']['back_to_main'], data=\"menu:main\")]

def cancel_button():
    return [Button.inline(MESSAGES['buttons']['cancel'], data=\"menu:main\")]

def feedback_confirm():
    return [
        [Button.inline(MESSAGES['buttons']['confirm'], data=\"feedback:send\")],
        [Button.inline(MESSAGES['buttons']['cancel'], data=\"feedback:cancel\")],
    ]
