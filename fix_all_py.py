import os, re

dirs = ['bot/handlers', 'bot/keyboards', 'bot']
fixed = []

for d in dirs:
    for fname in os.listdir(d):
        if not fname.endswith('.py'):
            continue
        path = os.path.join(d, fname)
        with open(path, 'r') as f:
            content = f.read()
        new = content.replace('\\"', '"')
        new = re.sub(r"'\\n\n\s*'", "'\\\\n'", new)
        new = re.sub(r"\+ '\n\s*'", "+ '\\\\n'", new)
        new = re.sub(r"\.split\('\n\s*'\)", ".split('\\\\n')", new)
        if new != content:
            with open(path, 'w') as f:
                f.write(new)
            fixed.append(path)

print("Fixed:", fixed)
