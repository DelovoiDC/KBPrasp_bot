with open('bot/handlers/settings.py', 'rb') as f:
    content = f.read()

# Remove \r (Windows line endings)
content = content.replace(b'\r\n', b'\n').replace(b'\r', b'\n')

with open('bot/handlers/settings.py', 'wb') as f:
    f.write(content)

# Now fix the split f-string on lines 65-66
with open('bot/handlers/settings.py', 'r') as f:
    lines = f.readlines()

for i, line in enumerate(lines[62:70], start=63):
    print(f"{i}: {repr(line)}")

# Join line 65 and 66 (index 64 and 65)
if lines[64].rstrip('\n').endswith("}") is False and '{status}' in lines[65]:
    lines[64] = lines[64].rstrip('\n') + '\\n' + lines[65].lstrip()
    del lines[65]

with open('bot/handlers/settings.py', 'w') as f:
    f.writelines(lines)
print("done")
