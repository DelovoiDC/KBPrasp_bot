with open('bot/handlers/settings.py', 'rb') as f:
    content = f.read().replace(b'\r\n', b'\n').replace(b'\r', b'\n')

lines = content.decode('utf-8').split('\n')

# Find and fix the split f-string
for i, line in enumerate(lines):
    if line.strip().startswith('text = f"') and not line.strip().endswith('"'):
        print(f"Found broken fstring at line {i+1}: {repr(line)}")
        # Join with next line
        lines[i] = line + '\\n' + lines[i+1]
        del lines[i+1]
        print(f"Fixed: {repr(lines[i])}")
        break

with open('bot/handlers/settings.py', 'w') as f:
    f.write('\n'.join(lines))
print("done")
