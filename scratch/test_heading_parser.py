import re

sample_text = """Employee Handbook 2026

Company Information

Company Name: Future Tech Solutions

Location: Dubai, UAE

HR Director: Sarah Johnson

Annual Leave Policy

Employees with less than one year of service are entitled to 14 days of annual leave.

Employees with one to three years of service are entitled to 21 days of annual leave.

Employees with more than three years of service are entitled to 30 days of annual leave.

Working Hours

Sunday to Thursday

Start Time: 9:00 AM

End Time: 5:00 PM

IT Support Contacts

Department	Contact Person	Email
IT Support	Michael Brown	michael@futuretech.com
HR	Sarah Johnson	sarah@futuretech.com
Finance	David Smith	david@futuretech.com

Employee Records

Employee ID	Name	Department	Years of Service
EMP-001	John Carter	Engineering	2
EMP-002	Emma Wilson	HR	4
EMP-003	Daniel Green	Finance	1
EMP-004	Olivia Taylor	Engineering	5

Maintenance Procedures

If an employee reports a laptop issue:

Open a support ticket.

Assign the ticket to the IT department.

Perform diagnostics within 24 hours.

Replace hardware if necessary.

Close the ticket after employee confirmation.

Security Policy

Passwords must be changed every 90 days.

Two-factor authentication is mandatory.

Employees must not share company credentials.

Emergency Procedures

In case of fire:

Evacuate immediately.

Use the nearest emergency exit.

Assemble in the designated safe area.

Contact emergency services.
"""

def parse_sections(text: str):
    lines = text.split("\n")
    sections = []
    heading_parts = {}
    current_lines = []

    heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$')
    sec_title_pattern = re.compile(r'^([A-Z\u0600-\u06FF][A-Za-z0-9\u0600-\u06FF\s&]{2,45}):?$')

    exclude_starts = ('If ', 'In case', 'When ', 'Do ', 'The ', 'An ', 'A ', 'Employees', 'Passwords', 'Open ', 'Assign ', 'Perform ', 'Replace ', 'Close ', 'Evacuate ', 'Use ', 'Assemble ', 'Contact ')

    def is_standalone_header(line: str) -> bool:
        line_str = line.strip()
        if not line_str or len(line_str) > 45 or len(line_str) < 3:
            return False
        if line_str.startswith(exclude_starts):
            return False
        if '\t' in line_str or '|' in line_str:
            return False
        if any(p in line_str for p in ['.', ',', ';', '!', '?', '$', '@', 'http', '=']):
            return False
        if ':' in line_str and not line_str.endswith(':'):
            return False
        return sec_title_pattern.match(line_str) is not None

    for line in lines:
        line_str = line.strip()
        md_match = heading_pattern.match(line_str)
        is_hdr = md_match or is_standalone_header(line_str)

        if is_hdr:
            if current_lines:
                content = "\n".join(current_lines).strip()
                if content:
                    sections.append((heading_parts.get(2, "General"), content))
                current_lines = []

            title = md_match.group(2).strip() if md_match else line_str.rstrip(':').strip()
            heading_parts[2] = title
            current_lines.append(f"## {title}")
        else:
            current_lines.append(line)

    if current_lines:
        content = "\n".join(current_lines).strip()
        if content:
            sections.append((heading_parts.get(2, "General"), content))

    return sections

sec_list = parse_sections(sample_text)
print(f"Total sections extracted: {len(sec_list)}")
for title, text in sec_list:
    print(f"\n--- SECTION: {title} ---")
    print(text)
