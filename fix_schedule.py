with open('bot/handlers/schedule.py', 'r') as f:
    lines = f.readlines()
lines[167] = "    for line in message.render().split('\\n'):\n"
lines[168] = "        text += line.rstrip('\u2800') + '\\n'\n"
del lines[169]
del lines[169]
with open('bot/handlers/schedule.py', 'w') as f:
    f.writelines(lines)
print("done")
