# 📊 PAIRING SHEET - VISUAL REFERENCE & DIAGRAMS

## Template Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              PAIRING SESSION PRINT SHEET                    │
│         (pairing_session_print_sheet.html - 315 lines)      │
└─────────────────────────────────────────────────────────────┘
                           │
                    ┌──────┴──────┐
                    ▼             ▼
        ┌───────────────────┐ ┌──────────────────────┐
        │   Standalone      │ │  Session-based       │
        │   Subjects        │ │  Subjects            │
        │                   │ │                      │
        │  has_sessions     │ │  has_sessions        │
        │  = FALSE          │ │  = TRUE              │
        │                   │ │                      │
        │  → Single Sheet   │ │  → Multiple Sheets   │
        │    (1 page)       │ │    (N pages)         │
        │                   │ │    (with breaks)     │
        └───────────────────┘ └──────────────────────┘
```

---

## Data Flow Diagram

```
┌──────────────────────────────────────────────────────────────────────┐
│  Officer Workflow                                                    │
└──────────────────────────────────────────────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │ Load Sheet     │
                    │ /pairing/      │
                    │ print/{id}/    │
                    └───────┬────────┘
                            │
                ┌───────────▼───────────┐
                │                       │
        ┌───────▼────────┐     ┌───────▼────────┐
        │ Check          │     │ Fetch Context  │
        │ Inspection     │     │ Variables      │
        │ Center         │     │                │
        └───────┬────────┘     └───────┬────────┘
                │                      │
        ┌───────▼──────────────────────▼───────┐
        │  Render Template                      │
        │  - Header with logo                   │
        │  - Officer fields                     │
        │  - Data table (8 columns)             │
        │  - Signature areas                    │
        └───────┬──────────────────────────────┘
                │
        ┌───────▼──────────────┐
        │ Apply CSS            │
        │ - Screen styling     │
        │ - Print styling      │
        │ - Page breaks        │
        └───────┬──────────────┘
                │
        ┌───────▼──────────────┐
        │ Browser Output       │
        ├──────────────────────┤
        │ [Print Button]       │
        │ [Back Button]        │
        │ [Data Form]          │
        │ [Signature Lines]    │
        └───────┬──────────────┘
                │
        ┌───────▼──────────────┐
        │ Officer Actions      │
        ├──────────────────────┤
        │ 1. Fill room/date    │
        │ 2. Enter data        │
        │ 3. Click Print       │
        │ 4. Save as PDF       │
        │ 5. Sign document     │
        └──────────────────────┘
```

---

## Template Structure (Visual)

```
┌─────────────────────────────────────────────────────────────────┐
│                          HEADER SECTION                         │
├─────────────────────────────────────────────────────────────────┤
│  [NECTA Logo]                                                   │
│  NECTA PAIRING DATA COLLECTION SHEET                            │
│  Session: [Session Name] (Code) - if has_sessions              │
├─────────────────────────────────────────────────────────────────┤
│              OFFICER INFORMATION SECTION                        │
├─────────────────────────────────────────────────────────────────┤
│  Room: [________]  Initials: [____]  Date: [__________]        │
├─────────────────────────────────────────────────────────────────┤
│                    DATA COLLECTION TABLE                        │
├───┬──────────────┬────────┬──────┬─────────┬─────────┬─────┬──┤
│ # │Center Name   │Center# │Reg   │Env.Cnt  │Env.Rec  │Scr │Rm│
├───┼──────────────┼────────┼──────┼─────────┼─────────┼─────┼──┤
│ 1 │Lincoln       │1001    │45    │______   │1/3 ___  │___  │__│
│ 2 │Central       │1002    │38    │______   │1/2 ___  │___  │__│
│ 3 │St. Mary's    │1003    │52    │______   │1/4 ___  │___  │__│
├───┴──────────────┴────────┴──────┴─────────┴─────────┴─────┴──┤
│                      SIGNATURE SECTION                         │
├─────────────────────────────────────────────────────────────────┤
│ Pairing Officer: ______________  Inspector: ______________    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Column Structure

```
┌──────────────────────────────────────────────────────────────────────┐
│                         TABLE COLUMNS                                │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  FIXED COLUMNS (Display Only)         VARIABLE COLUMNS (Input)     │
│  ┌──────────────────────────────┐     ┌──────────────────────────┐ │
│  │ 1. # (auto counter)          │     │ 5. Envelopes Count       │ │
│  │    Row number (1, 2, 3...)   │     │    (officer fills)       │ │
│  │                              │     │                          │ │
│  │ 2. Center Name (display)     │     │ 6. Envelope Records      │ │
│  │    From Center.name          │     │    (format: x/n)         │ │
│  │                              │     │    Example: 1/5 45       │ │
│  │ 3. Center Number (display)   │     │                          │ │
│  │    From Center.Center_number │     │ 7. Scripts (input)       │ │
│  │                              │     │    Number of scripts     │ │
│  │ 4. Registered (display)      │     │                          │ │
│  │    From Registration.count   │     │ 8. Remarks (optional)    │ │
│  │                              │     │    Notes/issues          │ │
│  └──────────────────────────────┘     └──────────────────────────┘ │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Template Logic Flow

```
START
  │
  ├─ Load Static Files (Bootstrap, Font Awesome, Fonts)
  ├─ Load Template Tags (pairing_tags)
  │
  ├─ {% if not has_sessions %}
  │   │
  │   ├─ RENDER SINGLE SHEET
  │   │  ├─ Header (subject name only)
  │   │  ├─ Officer Fields
  │   │  ├─ {% for center in exam_centers %}
  │   │  │   ├─ Display: name, number, registered
  │   │  │   ├─ Input: envelopes, records, scripts, remarks
  │   │  │   └─ {% endfor %}
  │   │  └─ Signature Area
  │   │
  │   └─ END SINGLE SHEET
  │
  │ {% else %}
  │   │
  │   ├─ RENDER MULTIPLE SHEETS
  │   │  └─ {% for session in subject_sessions %}
  │   │     ├─ [PAGE BREAK via CSS]
  │   │     │
  │   │     ├─ Header (session name + code)
  │   │     ├─ Officer Fields
  │   │     ├─ {% for center in exam_centers %}
  │   │     │   ├─ Display: name, number, registered
  │   │     │   ├─ Input: envelopes, records, scripts, remarks
  │   │     │   └─ {% endfor %}
  │   │     └─ Signature Area
  │   │
  │   └─ {% endfor %}
  │
  │ {% endif %}
  │
  ├─ Apply Screen CSS (responsive)
  ├─ Apply Print CSS (A4 optimized)
  ├─ Add JavaScript (auto-fill, validation)
  │
  └─ RENDER HTML
       └─ Print Button (onclick="window.print()")
       └─ Back Button (href validate_pairing)
```

---

## Context Variables Usage

```
┌────────────────────────────────────────────────────────────────────┐
│              CONTEXT VARIABLES IN TEMPLATE                        │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  inspection_center                                                 │
│  ├─ subject.name          → {{ inspection_center.subject.name }}  │
│  ├─ exam_class.name       → {{ inspection_center.exam_class.name }}
│  ├─ exam_year             → {{ inspection_center.exam_year }}     │
│  └─ inspection_room       → Optional (not in template)            │
│                                                                    │
│  exam_centers (QuerySet)                                          │
│  ├─ {% for center in exam_centers %}                              │
│  │  ├─ center.name            → Display                           │
│  │  ├─ center.Center_number   → Display                           │
│  │  └─ ...                                                         │
│  └─ {% endfor %}                                                  │
│                                                                    │
│  center_registrations (Dict)                                      │
│  ├─ {{ center_registrations|get_item:center.id }}                │
│  │  └─ registration.registered_candidates → Display              │
│  └─                                                                │
│                                                                    │
│  has_sessions (Boolean)                                           │
│  ├─ True  → {% if has_sessions %} MULTI-SHEET                    │
│  └─ False → {% else %} SINGLE-SHEET                              │
│                                                                    │
│  subject_sessions (QuerySet or None)                             │
│  ├─ {% for session in subject_sessions %}                        │
│  │  ├─ session.name → Display                                    │
│  │  ├─ session.code → Display                                    │
│  │  └─ ...                                                        │
│  └─ {% endfor %}                                                 │
│                                                                    │
│  pairing_officer_room (None)                                      │
│  └─ Placeholder (not displayed, filled by officer)               │
│                                                                    │
│  pairing_officer_initials ('')                                    │
│  └─ Placeholder (not displayed, filled by officer)               │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

---

## Print vs Screen Styling

```
┌──────────────────────────────────────────────────────────────────┐
│                    STYLING COMPARISON                            │
├──────────────────────────┬──────────────────────────────────────┤
│        SCREEN            │           PRINT                      │
├──────────────────────────┼──────────────────────────────────────┤
│                          │                                      │
│ Font Size:               │ Font Size:                           │
│ - Body: 10pt            │ - Body: 9pt                          │
│ - Table: 10pt           │ - Table: 8pt                         │
│ - Header: 16pt-18pt     │ - Header: 14pt                       │
│                          │                                      │
│ Colors:                  │ Colors:                              │
│ - Header: Blue/Gray     │ - All: Black/White                   │
│ - Section: Light Blue   │ - No background colors               │
│ - Striped: Alternating  │ - High contrast                      │
│                          │                                      │
│ Spacing:                 │ Spacing:                             │
│ - Generous margins      │ - Minimal margins                    │
│ - Large padding         │ - Tight packing                      │
│ - 20px gaps             │ - 3px padding                        │
│                          │                                      │
│ Buttons:                 │ Buttons:                             │
│ - Visible               │ - Hidden (display: none)             │
│ - Clickable             │ - Not printed                        │
│                          │                                      │
│ Page Break:              │ Page Break:                          │
│ - Continuous scroll     │ - After each session                 │
│ - No breaks             │ - page-break-before: always          │
│                          │                                      │
│ Signatures:              │ Signatures:                          │
│ - Lines visible         │ - Lines prominent                    │
│ - Simple border         │ - 1px solid black                    │
│                          │                                      │
└──────────────────────────┴──────────────────────────────────────┘
```

---

## File Structure

```
pairing/
├── views.py
│   └─ print_pairing_sheet(request, inspection_center_id)
│      ├─ Query InspectionCenter
│      ├─ Query Exam Centers
│      ├─ Check Sessions
│      ├─ Query Registrations
│      ├─ Build Context (7 variables)
│      └─ Render template
│
├── urls.py
│   └─ path('print/<int:inspection_center_id>/', ...)
│
├── templates/
│   └─ pairing_session_print_sheet.html (315 lines)
│      ├─ HTML structure
│      ├─ Template logic (if/for)
│      ├─ CSS styling (inline)
│      └─ JavaScript (inline)
│
└── templatetags/
    └─ pairing_tags.py
       └─ @register.filter(name='get_item')
```

---

## Access Patterns

```
┌─────────────────────────────────────────────────────────────────┐
│                   HOW TO ACCESS TEMPLATE                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. Direct URL                                                  │
│     /pairing/print/42/                                          │
│     └─ Shows sheet for inspection_center_id = 42               │
│                                                                 │
│  2. Django Template Tag                                        │
│     {% url 'pairing:print_pairing_sheet' center.id %}          │
│     └─ Generates URL dynamically                               │
│                                                                 │
│  3. Python Reverse                                             │
│     reverse('pairing:print_pairing_sheet', args=[42])          │
│     └─ Returns: /pairing/print/42/                             │
│                                                                 │
│  4. JavaScript Redirect                                        │
│     window.location = '/pairing/print/42/'                     │
│     └─ Browser navigates to URL                                │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Envelope Format Examples

```
┌────────────────────────────────────────────────────────────────┐
│              ENVELOPE FORMAT: x/n scripts                       │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Standard Format: x/n scripts_count                            │
│                                                                 │
│  x           = Envelope number (1, 2, 3, ...)                 │
│  /           = Separator                                       │
│  n           = Total envelopes for this center                 │
│  scripts_count = Number of scripts (optional)                 │
│                                                                 │
│  EXAMPLES:                                                      │
│  ─────────                                                      │
│                                                                 │
│  Center 1 (Lincoln High):                                      │
│  ├─ Envelope 1: 1/3 45     (1 of 3, 45 scripts)               │
│  ├─ Envelope 2: 2/3 40     (2 of 3, 40 scripts)               │
│  └─ Envelope 3: 3/3 50     (3 of 3, 50 scripts)               │
│     Total: 3 envelopes, 135 scripts                           │
│                                                                 │
│  Center 2 (Central School):                                    │
│  ├─ Envelope 1: 1/2 50     (1 of 2, 50 scripts)               │
│  └─ Envelope 2: 2/2 48     (2 of 2, 48 scripts)               │
│     Total: 2 envelopes, 98 scripts                            │
│                                                                 │
│  Center 3 (St. Mary's):                                        │
│  ├─ Envelope 1: 1/4 55     (1 of 4, 55 scripts)               │
│  ├─ Envelope 2: 2/4 60     (2 of 4, 60 scripts)               │
│  ├─ Envelope 3: 3/4 58     (3 of 4, 58 scripts)               │
│  └─ Envelope 4: 4/4 52     (4 of 4, 52 scripts)               │
│     Total: 4 envelopes, 225 scripts                           │
│                                                                 │
│  VALIDATION RULES:                                             │
│  ────────────────                                              │
│  ✓ 1/5        (envelope count only)                           │
│  ✓ 1/5 45     (with script count)                             │
│  ✗ 1-5        (wrong separator)                               │
│  ✗ 15 45      (missing separator)                             │
│  ✗ a/b        (non-numeric)                                   │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
```

---

## Template Initialization Flow

```
Browser Request
     │
     ▼
/pairing/print/42/
     │
     ▼
print_pairing_sheet(request, 42)
     │
     ├─ validate inspection_center_id (get_object_or_404)
     ├─ fetch exam centers
     ├─ check sessions
     ├─ fetch registrations
     ├─ build context dict
     │
     ▼
render('pairing_session_print_sheet.html', context)
     │
     ├─ load static files (CDN)
     ├─ load template tags
     │
     ├─ {% if not has_sessions %}
     │   ├─ render SINGLE SHEET TEMPLATE
     │   │  ├─ FOR EACH center IN exam_centers
     │   │  │  └─ render table row with inputs
     │   │  └─ END FOR
     │   └─ END IF
     │
     │ {% else %}
     │   ├─ render MULTI SHEET TEMPLATE
     │   │  ├─ FOR EACH session IN subject_sessions
     │   │  │  ├─ render sheet header (with session)
     │   │  │  ├─ FOR EACH center IN exam_centers
     │   │  │  │  └─ render table row with inputs
     │   │  │  └─ render signature area
     │   │  │  └─ [PAGE BREAK CSS]
     │   │  └─ END FOR
     │   └─ END IF
     │
     ├─ apply screen CSS (responsive)
     ├─ apply print CSS (@media print)
     ├─ inject JavaScript (auto-fill, validation)
     │
     ▼
HTML Output
     │
     ├─ [Print Button]
     ├─ [Back Button]
     ├─ [Header Section]
     ├─ [Officer Fields]
     ├─ [Data Table]
     └─ [Signature Area]
     │
     ▼
Browser Display
     │
     ├─ Screen Preview (responsive)
     └─ Print Output (A4 optimized)
```

---

## Session Sheet Variants

```
┌──────────────────────────────────────────────────────────────┐
│           SHEET VARIANT DECISION LOGIC                       │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  {% if not has_sessions %}                                  │
│  ├─ Subject has NO sessions                                │
│  ├─ Example: Mathematics (standalone)                      │
│  │                                                          │
│  │  OUTPUT: Single Sheet                                   │
│  │  ┌────────────────────────────────┐                     │
│  │  │ NECTA PAIRING SHEET            │                     │
│  │  │ Mathematics - Form IV - 2025   │                     │
│  │  │                                │                     │
│  │  │ ALL CENTERS IN ONE TABLE       │                     │
│  │  │ ├─ Lincoln High                │                     │
│  │  │ ├─ Central School              │                     │
│  │  │ └─ St. Mary's                  │                     │
│  │  │                                │                     │
│  │  │ Signatures & Date              │                     │
│  │  └────────────────────────────────┘                     │
│  │                                                          │
│  └─ Pages: 1                                               │
│                                                              │
│  {% else %}                                                 │
│  ├─ Subject HAS sessions                                   │
│  ├─ Example: English (Morning/Afternoon)                   │
│  │                                                          │
│  │  OUTPUT: Multiple Sheets (One Per Session)             │
│  │                                                          │
│  │  PAGE 1:                                                │
│  │  ┌────────────────────────────────┐                     │
│  │  │ Session 1: Morning (09:00-12:00)│                    │
│  │  │ Mathematics - Form IV - 2025   │                     │
│  │  │                                │                     │
│  │  │ CENTERS FOR THIS SESSION       │                     │
│  │  │ ├─ Lincoln High                │                     │
│  │  │ ├─ Central School              │                     │
│  │  │ └─ St. Mary's                  │                     │
│  │  │                                │                     │
│  │  │ Signatures & Date              │                     │
│  │  └────────────────────────────────┘                     │
│  │         [PAGE BREAK via CSS]                            │
│  │                                                          │
│  │  PAGE 2:                                                │
│  │  ┌────────────────────────────────┐                     │
│  │  │ Session 2: Afternoon (14:00-17:00)
│  │  │ Mathematics - Form IV - 2025   │                     │
│  │  │                                │                     │
│  │  │ CENTERS FOR THIS SESSION       │                     │
│  │  │ ├─ Lincoln High                │                     │
│  │  │ ├─ Central School              │                     │
│  │  │ └─ St. Mary's                  │                     │
│  │  │                                │                     │
│  │  │ Signatures & Date              │                     │
│  │  └────────────────────────────────┘                     │
│  │         [PAGE BREAK via CSS]                            │
│  │                                                          │
│  │  PAGE N: (if more sessions)                             │
│  │  ...                                                     │
│  │                                                          │
│  └─ Pages: N (one per session)                             │
│                                                              │
│  {% endif %}                                                │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

**Template Status**: ✅ Complete
**Visualization**: ✅ Comprehensive
**Ready for**: Implementation & Testing

---
