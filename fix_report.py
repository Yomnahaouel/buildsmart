# Fix script
import re

with open('generate_report.py', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace("styles['BodyText']", "styles['BodyJustified']")
content = content.replace("styles['Code']", "styles['CodeBlock']")

with open('generate_report.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed!")
