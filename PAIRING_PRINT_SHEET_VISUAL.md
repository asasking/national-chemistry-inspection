# Print Pairing Sheet View - Visual Architecture

## Function Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│  HTTP GET Request: /pairing/print/{inspection_center_id}/          │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│  print_pairing_sheet(request, inspection_center_id)                 │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
        ▼                      ▼                      ▼
    [STEP 1]             [STEP 2]              [STEP 3]
    Validate             Fetch Centers        Check Sessions
    Inspection           ─────────────        ──────────────
    Center               Filter by:           Filter by:
    (404 if             - subject            - subject
     missing)            - exam_class         - exam_class
                         - exam_year          Determine:
                         Order:               - has_sessions?
                         - Center_number     - session_list
                         - name
        │                      │                      │
        └──────────────────────┼──────────────────────┘
                               ▼
                    ┌──────────────────────┐
                    │   [STEP 4]           │
                    │   Fetch Center       │
                    │   Registrations      │
                    │   ─────────────────  │
                    │   Create center_reg  │
                    │   map (dict)         │
                    └──────────────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │   [STEP 5]           │
                    │   Build Context      │
                    │   Dictionary         │
                    └──────────────────────┘
                               │
        ┌──────────────────────┴──────────────────────┐
        │                                             │
        ▼                                             ▼
    ┌─────────────────────┐                  ┌────────────────────┐
    │ Context keys:       │                  │ Context values:    │
    ├─────────────────────┤                  ├────────────────────┤
    │ • inspection_center │───────────────→  │ InspectionCenter   │
    │ • exam_centers      │───────────────→  │ QuerySet[Centers]  │
    │ • center_registrat..│───────────────→  │ {center_id: reg}   │
    │ • has_sessions      │───────────────→  │ True/False         │
    │ • subject_sessions  │───────────────→  │ QuerySet[Sessions] │
    │ • pairing_officer.. │───────────────→  │ None / String      │
    └─────────────────────┘                  └────────────────────┘
        │                                             │
        └─────────────────────┬──────────────────────┘
                              │
                              ▼
                   ┌─────────────────────────┐
                   │  render(request,        │
                   │  'pairing_session_..    │
                   │   print_sheet.html',    │
                   │  context)               │
                   └────────────┬────────────┘
                                │
                                ▼
              ┌──────────────────────────────────────┐
              │ Rendered HTML (printable document)   │
              └──────────────────────────────────────┘
```

---

## Data Retrieval Hierarchy

```
InspectionCenter (inspection_center_id=125)
│
├─ subject_id: 5 (Mathematics)
├─ exam_class_id: 2 (Form IV)
├─ exam_year: 2025
└─ inspection_room_id: 10 (Room 201)
    │
    ├──────────────────────────────────────────┐
    │                                          │
    ▼                                          ▼
[QUERY 2]                              [QUERY 3]
Centers (Exam Centers)                 Sessions
────────────────────────────           ────────────────
Filter:                                Filter:
  subject=Math                          subject=Math
  exam_class=Form IV                    exam_class=Form IV
  exam_year=2025                        
                                        Result: 2 Sessions
Result: 3 Centers                       - Morning (code: A)
- Dar Es Salaam High (101)              - Afternoon (code: B)
- Mbeya Central School (205)            
- Arusha Secondary (312)                has_sessions = True
                                        (will create 2 sheets)
    │
    └──────────────────────┬───────────────────────┘
                           │
                           ▼
                    [QUERY 4]
                    CenterRegistrations
                    ──────────────────
                    Filter:
                      subject=Math
                      exam_class=Form IV
                      exam_year=2025
                    select_related('center')
                    
                    Result: 3 registrations
                    - Dar Es Salaam High: 45 candidates
                    - Mbeya Central: 38 candidates
                    - Arusha Secondary: 52 candidates
                    
                    Create map:
                    {
                      1: <CenterRegistration 101>,
                      2: <CenterRegistration 205>,
                      3: <CenterRegistration 312>
                    }
```

---

## Template Rendering Logic

```
Context received with:
  - inspection_center
  - exam_centers [list]
  - center_registrations {dict}
  - has_sessions: True
  - subject_sessions [list]
                                │
                                ▼
                    ┌─────────────────────┐
                    │ if not has_sessions │
                    │ (Standalone)        │
                    └────────────┬────────┘
                                 │
                        ┌────────┴────────┐
                        │                 │
                    NO  ▼                 ▼  YES
                   ┌──────────┐    ┌─────────────────┐
                   │ Render   │    │ For each        │
                   │ SINGLE   │    │ session in      │
                   │ SHEET    │    │ subject_        │
                   │ with all │    │ sessions:       │
                   │ centers  │    └────────┬────────┘
                   └──────────┘             │
                        ▲                   ▼
                        │         ┌──────────────────────┐
                        │         │ Render SESSION SHEET │
                        │         │ with centers for     │
                        │         │ that session         │
                        │         │ + PAGE BREAK         │
                        │         └──────────────────────┘
                        │                   │
                        │                   ▼
                        │         [Repeat for next session]
                        │
                        └─── Combine all into one HTML
                             (printed doc)
```

---

## Sheet Structure (Rendered Output)

### **For Standalone Subject (no sessions)**

```
╔══════════════════════════════════════════════════════════════╗
║                    NECTA PAIRING SESSION SHEET                ║
║                                                                ║
║  Subject:      Mathematics                                    ║
║  Exam Class:   Form IV                                        ║
║  Exam Year:    2025                                           ║
║  Date:         _______________________                        ║
║                                                                ║
║  Inspection Room: ___________  Officer Initials: ___          ║
╚══════════════════════════════════════════════════════════════╝

┌───┬────────────────────────┬──────────────┬────────┬──────────┐
│#  │ Center Name            │ Center No.   │ No. of │ Envelope │
│   │                        │              │ Envel. │ Details  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 1 │ Dar Es Salaam High     │ 101          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
│   │                        │              │        │          │
│   │                        │              │        │ Remark   │
│   │                        │              │        │          │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 2 │ Mbeya Central School   │ 205          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
│   │                        │              │        │          │
│   │                        │              │        │ Remark   │
│   │                        │              │        │          │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 3 │ Arusha Secondary       │ 312          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
│   │                        │              │        │          │
│   │                        │              │        │ Remark   │
│   │                        │              │        │          │
└───┴────────────────────────┴──────────────┴────────┴──────────┘
```

---

### **For Session-based Subject (multiple sessions)**

```
[PAGE 1]
╔══════════════════════════════════════════════════════════════╗
║                    NECTA PAIRING SESSION SHEET                ║
║          Session: Morning (Code: A)                           ║
║                                                                ║
║  Subject:      Mathematics                                    ║
║  Exam Class:   Form IV                                        ║
║  Exam Year:    2025                                           ║
║  Date:         _______________________                        ║
║  Time:         _______________________                        ║
║                                                                ║
║  Inspection Room: ___________  Officer Initials: ___          ║
╚══════════════════════════════════════════════════════════════╝

┌───┬────────────────────────┬──────────────┬────────┬──────────┐
│#  │ Center Name            │ Center No.   │ No. of │ Envelope │
│   │                        │              │ Envel. │ Details  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 1 │ Dar Es Salaam High     │ 101          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 2 │ Mbeya Central School   │ 205          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 3 │ Arusha Secondary       │ 312          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
└───┴────────────────────────┴──────────────┴────────┴──────────┘

[PAGE BREAK]

[PAGE 2]
╔══════════════════════════════════════════════════════════════╗
║                    NECTA PAIRING SESSION SHEET                ║
║          Session: Afternoon (Code: B)                         ║
║                                                                ║
║  Subject:      Mathematics                                    ║
║  Exam Class:   Form IV                                        ║
║  Exam Year:    2025                                           ║
║  Date:         _______________________                        ║
║  Time:         _______________________                        ║
║                                                                ║
║  Inspection Room: ___________  Officer Initials: ___          ║
╚══════════════════════════════════════════════════════════════╝

┌───┬────────────────────────┬──────────────┬────────┬──────────┐
│#  │ Center Name            │ Center No.   │ No. of │ Envelope │
│   │                        │              │ Envel. │ Details  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 1 │ Dar Es Salaam High     │ 101          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 2 │ Mbeya Central School   │ 205          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
├───┼────────────────────────┼──────────────┼────────┼──────────┤
│ 3 │ Arusha Secondary       │ 312          │ [  ]   │ x/n      │
│   │                        │              │        │ scripts  │
└───┴────────────────────────┴──────────────┴────────┴──────────┘
```

---

## Key Features

### **1. Dynamic Column Groups**
```
FIXED COLUMNS              VARIABLE COLUMNS
(Same for all)             (Officer fills in)
┌──────────┐              ┌────────────────────┐
│ No.      │              │ No. of Envelopes   │
├──────────┤              │ [5]                │
│ Center   │              │ Envelope Records   │
│ Name     │              │ 1/5 42             │
├──────────┤              │ 2/5 45             │
│ Center   │              │ 3/5 41             │
│ Number   │              │ 4/5 43             │
└──────────┘              │ 5/5 44             │
                          │ Remark:            │
                          │ [All accounted]    │
                          └────────────────────┘
```

### **2. Session Intelligence**
- Automatically detects if subject has sessions
- Creates multiple sheets (one per session)
- Each sheet filtered to that session's centers
- Proper page breaks for printing

### **3. Center Ordering**
- First by Center Number (101, 205, 312...)
- Then by Name (alphabetical)
- Consistent, predictable order

### **4. Registration Mapping**
- Quick template lookup without extra queries
- Avoids N+1 query problem
- Efficient dictionary access

---

## Database Queries Executed

```python
# Query 1: Get Inspection Center (1 query)
InspectionCenter.objects.get(id=inspection_center_id)

# Query 2: Get Exam Centers (1 query)
Center.objects.filter(
    registrations__subject=...,
    registrations__exam_class=...,
    registrations__exam_year=...
).distinct().order_by('Center_number', 'name')

# Query 3: Get Sessions (1 query)
Session.objects.filter(
    subject=...,
    exam_class=...
).order_by('code')

# Query 4: Get Center Registrations (1 query with join)
CenterRegistration.objects.filter(
    subject=...,
    exam_class=...,
    exam_year=...
).select_related('center')

TOTAL: 4 queries (efficient)
```

---

## Error Scenarios Handled

```
┌─────────────────────────────────┐
│  Request to print sheet         │
└──────────────────┬──────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
        ▼                     ▼
    Valid ID?           Valid ID?
        │                     │
      YES                     NO
        │                     │
        ▼                     ▼
   [CONTINUE]          [404 Error]
        │              (InspectionCenter
        │               not found)
        ▼
   Try to render
        │
        ├─ No centers?
        │  ▼
        │ [EMPTY TABLE]
        │ (Shows 0 rows,
        │  officer knows
        │  no data)
        │
        ├─ No sessions?
        │  ▼
        │ [SINGLE SHEET]
        │ (Standalone)
        │
        └─ Unexpected error?
           ▼
        [ERROR MESSAGE]
        [REDIRECT to validate]
```

---

## Officer Workflow

```
1. Visit /pairing/validate/
   │
   ├─ Select center name
   ├─ Select exam class
   ├─ Select exam year
   ├─ Select subject
   │
   └─► InspectionCenter created/retrieved
   
2. System redirects to /pairing/sessions/
   │
   ├─ Shows form with centers
   └─► Officer can fill envelope data digitally
   
3. OR: Officer clicks "Print Pairing Sheet"
   │
   ├─ GET /pairing/print/{inspection_center_id}/
   │
   └─► [THIS VIEW EXECUTES]
       │
       ├─ Fetches all data
       ├─ Builds context
       ├─ Renders template
       │
       └─► HTML ready to print
   
4. Officer prints on A4 paper
   │
   └─ Manually fills:
      ├─ Inspection room
      ├─ Officer initials
      ├─ Number of envelopes
      ├─ Envelope records (x/n scripts)
      └─ Remarks
   
5. Officer enters data back into system
   │
   └─► Via /pairing/sessions/ form
```

---

## Code Quality

✅ **Efficient**: Minimal database queries (4)
✅ **Readable**: Clear variable names, comments
✅ **Safe**: 404 handling, error catching
✅ **Performant**: QuerySet optimization (.select_related, .distinct)
✅ **Debuggable**: Console logging for troubleshooting
✅ **Maintainable**: Follows Django conventions
✅ **RESTful**: GET-only, no state changes

---

## Next: Template Implementation

The template will implement:

1. **HTML Structure**
   - Header with logos, titles, info
   - Session loop (if applicable)
   - Table with proper columns

2. **CSS Styling**
   - Print-friendly (black/white)
   - Page breaks between sessions
   - Readable fonts and spacing

3. **Django Template Tags**
   - {% if %} for conditional rendering
   - {% for %} for loops
   - |get_item for dict access
   - {% load %} for custom filters

---
