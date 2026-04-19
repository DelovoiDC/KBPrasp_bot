with open('bot/handlers/settings.py', 'rb') as f:
    content = f.read().replace(b'\r\n', b'\n').replace(b'\r', b'\n')

lines = content.decode('utf-8').split('\n')

i = 0
fixed = 0
while i < len(lines):
    line = lines[i]
    stripped = line.strip()
    # Detect unterminated f-string or regular string
    if (stripped.startswith('text = f"') or stripped.startswith('text = "')) and not stripped.endswith('"'):
        lines[i] = line + '\\n' + lines[i+1].strip()
        del lines[i+1]
        fixed += 1
    i += 1

with open('bot/handlers/settings.py', 'w') as f:
    f.write('\n'.join(lines))
print(f"Fixed {fixed} broken strings")
