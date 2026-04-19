import re

with open('bot/handlers/schedule.py', 'r') as f:
    content = f.read()

# Fix all split string literals: '...\n...' where \n is a real newline inside a string
# Pattern: a quote followed by real newline that continues on next line ending with quote
content = re.sub(r"'\\n\n'", "'\\\\n'", content)
content = re.sub(r"'\n'", "'\\\\n'", content)

# Fix split lines like: foo) + '\n and next line: '
content = re.sub(r"\+ '\n([ ]*)'", r"+ '\\n'", content)
content = re.sub(r"\.split\('\n([ ]*)'", r".split('\\n'", content)
content = re.sub(r"\.strip\('\n([ ]*)'", r".strip('\\n'", content)

with open('bot/handlers/schedule.py', 'w') as f:
    f.write(content)

print("done")
