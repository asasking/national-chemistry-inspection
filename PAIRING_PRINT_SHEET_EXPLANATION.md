# Pairing Session Print Sheet - Complete Documentation

## Overview

The `print_pairing_sheet` view generates a printable inspection sheet for pairing officers to record envelope and script details during the exam pairing process. It's similar to the inspection sheet but specifically designed for the pairing workflow.

---

## Function Signature

```python
@require_http_methods(['GET'])
def print_pairing_sheet(request, inspection_center_id):
```

**Method**: GET only (read-only, no state changes)

**Parameter**:
- `inspection_center_id` (int): The ID of the InspectionCenter which contains:
  - Subject
  - Exam Class
  - Exam Year
  - Inspection Room location

---

## What This View Does (Step-by-Step)

### 1. **Validates and Retrieves Inspection Center**
```python
inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
```
- Ensures the inspection center exists, or returns 404
- The inspection center defines the "scope" of the pairing sheet:
  - Which subject
  - Which exam class
  - Which exam year

### 2. **Fetches All Exam Centers for the Sheet**
```python
exam_centers = Center.objects.filter(
    registrations__subject=inspection_center.subject,
    registrations__exam_class=inspection_center.exam_class,
    registrations__exam_year=inspection_center.exam_year
).distinct().order_by('Center_number', 'name')
```

**Purpose**: These become the ROWS of the pairing sheet table

**Filtering Logic**:
- Only centers that have registrations for this subject
- Only centers registered in this exam class
- Only registrations from this exam year
- `.distinct()` removes duplicates (a center might have multiple registrations for the same combo)

**Ordering**: 
- Primary: `Center_number` (numerical order)
- Secondary: `name` (alphabetical within same number)

**Result**: An ordered list of exam centers where students took the exam

### 3. **Determines if Subject Has Multiple Sessions**
```python
subject_sessions = Session.objects.filter(
    subject=inspection_center.subject,
    exam_class=inspection_center.exam_class
).order_by('code')
has_sessions = subject_sessions.exists()
```

**Purpose**: Determines sheet VARIANT

**Two Scenarios**:

#### **Scenario A: Standalone Subject (no sessions)**
- Single sheet with all centers
- All centers in one table
- Officer fills envelope data for all centers on one sheet

**Example**: English Language (one-time exam)

#### **Scenario B: Session-based Subject (has sessions)**
- Separate sheet per session
- Each session gets its own page with all centers
- Page breaks between sessions for printing
- Allows office to organize data by session time

**Example**: Mathematics (Morning session, Afternoon session)

### 4. **Gets Center Registration Details**
```python
center_registrations = CenterRegistration.objects.filter(
    subject=inspection_center.subject,
    exam_class=inspection_center.exam_class,
    exam_year=inspection_center.exam_year
).select_related('center')
```

**Purpose**: Provides registration details for each center

**Why `.select_related('center')`**: Optimizes database queries by fetching related Center objects in one query

**Information Included**:
- `registered_candidates`: Number of candidates registered at each center (helps officer verify envelope count)
- Center details (name, number, location)

### 5. **Creates Center Registration Map**
```python
center_reg_map = {reg.center_id: reg for reg in center_registrations}
```

**Purpose**: Quick lookup from template

**Usage in Template**: 
```html
{{ center_reg_map|get_item:center.id }}
```
This retrieves the registration for each center row

### 6. **Prepares Context for Template**
```python
context = {
    'inspection_center': inspection_center,
    'exam_centers': exam_centers,
    'center_registrations': center_reg_map,
    'has_sessions': has_sessions,
    'subject_sessions': subject_sessions if has_sessions else None,
    'pairing_officer_room': None,
    'pairing_officer_initials': '',
}
```

**Context Variables Explained**:

| Variable | Type | Purpose |
|----------|------|---------|
| `inspection_center` | InspectionCenter | Header info (subject, class, year) |
| `exam_centers` | QuerySet[Center] | Table rows (sorted by number/name) |
| `center_registrations` | Dict | Lookup for registration details |
| `has_sessions` | Boolean | Determines sheet variant |
| `subject_sessions` | QuerySet[Session] \| None | List of sessions (if applicable) |
| `pairing_officer_room` | None (or filled later) | Officer's room/location |
| `pairing_officer_initials` | String | Officer's initials (to be written) |

### 7. **Renders Template**
```python
return render(request, 'pairing_session_print_sheet.html', context)
```

**Template Name**: `pairing_session_print_sheet.html` (to be created)

---

## Sheet Structure (What Officer Sees)

### **HEADER SECTION**
```
═══════════════════════════════════════════
        NECTA PAIRING SESSION SHEET
═══════════════════════════════════════════

Subject:              [Mathematics]
Exam Class:           [Form IV]
Exam Year:            [2025]
Date:                 [____________________]

Session (if applicable): [Morning Session (Code: A)]
```

**Officer fills in:**
- Inspection Room (e.g., "Room 201")
- Pairing Officer Initials (e.g., "JDK")

---

### **TABLE SECTION**

#### **Column Group 1: Exam Center Details (Fixed)**
```
┌─────┬──────────────────────┬─────────────┐
│ No. │ Center Name          │ Center No.  │
├─────┼──────────────────────┼─────────────┤
│  1  │ Dar Es Salaam High   │     101     │
│  2  │ Mbeya Central School │     205     │
│  3  │ Arusha Secondary     │     312     │
└─────┴──────────────────────┴─────────────┘
```

**Data Source**: `exam_centers` QuerySet

**Ordering**: Center_number (101, 205, 312...), then name alphabetically

---

#### **Column Group 2: Envelope Details (Variable)**
```
┌────────────────────────────────────────────────────────┐
│             ENVELOPE DETAILS                           │
├──────────────┬──────────────────┬──────────────────────┤
│ No. of       │ Envelopes        │ Remark               │
│ Envelopes    │ (x/n scripts)    │ (Optional)           │
├──────────────┼──────────────────┼──────────────────────┤
│   [5]        │ 1/5  42          │ [              ]     │
│              │ 2/5  45          │                      │
│              │ 3/5  41          │                      │
│              │ 4/5  43          │                      │
│              │ 5/5  44          │                      │
├──────────────┼──────────────────┼──────────────────────┤
│   [3]        │ 1/3  50          │ Missing 2 scripts    │
│              │ 2/3  48          │                      │
│              │ 3/3  46          │                      │
└──────────────┴──────────────────┴──────────────────────┘
```

**Officer writes**:
- No. of Envelopes: Total count for that center (e.g., 5, 3)
- Envelope Details: 
  - Format: `x/n scripts_count`
  - x = envelope number (1, 2, 3...)
  - n = total envelopes
  - scripts_count = number of scripts in that envelope
  - Example: `1/5 42` means Envelope 1 of 5 total, containing 42 scripts
- Remark: Optional notes (missing scripts, irregularities, etc.)

---

## Sheet Variants

### **VARIANT 1: Standalone Subject (No Sessions)**
```
SINGLE SHEET
├─ Header (subject info, officer details)
└─ Table (all centers in one table)
```

**Example Subject**: English Language (one-time exam)

**Use Case**: Officer fills one sheet for all centers

---

### **VARIANT 2: Session-based Subject (Multiple Sessions)**
```
SHEET 1 (Morning Session)
├─ Header (subject + session info, officer details)
└─ Table (all centers for morning session)

[PAGE BREAK]

SHEET 2 (Afternoon Session)
├─ Header (subject + session info, officer details)
└─ Table (all centers for afternoon session)

[PAGE BREAK]

SHEET 3 (Evening Session)
├─ Header (subject + session info, officer details)
└─ Table (all centers for evening session)
```

**Example Subject**: Mathematics (Morning, Afternoon sessions)

**Use Case**: Officer prints separate pages per session, one session per page

---

## Data Flow Diagram

```
REQUEST: /pairing/print/125/
         (inspection_center_id = 125)
            ↓
        [View Function]
            ↓
    1. Fetch InspectionCenter (125)
       ├─ Subject: Mathematics
       ├─ ExamClass: Form IV
       ├─ ExamYear: 2025
       └─ InspectionRoom: Room 201
            ↓
    2. Fetch Exam Centers
       └─ SELECT centers WHERE registrations.subject=Mathematics
                              AND exam_class=Form IV
                              AND exam_year=2025
            ↓
    3. Check Sessions
       └─ SELECT sessions WHERE subject=Mathematics
                          AND exam_class=Form IV
            ↓
    4. Fetch Center Registrations
       └─ SELECT registrations WHERE subject=Mathematics
                                AND exam_class=Form IV
                                AND exam_year=2025
            ↓
    5. Build Context Dict
       ├─ inspection_center
       ├─ exam_centers (list)
       ├─ center_registrations (dict map)
       ├─ has_sessions (boolean)
       └─ subject_sessions (list if applicable)
            ↓
    6. Render Template
       └─ pairing_session_print_sheet.html
            ↓
    RESPONSE: HTML document (ready to print)
```

---

## Query Optimization

**Queries Executed**:
1. `InspectionCenter.objects.get()` - 1 query
2. `Center.objects.filter()...distinct()` - 1 query (multiple centers)
3. `Session.objects.filter()` - 1 query (multiple sessions)
4. `CenterRegistration.objects.filter()...select_related('center')` - 1 query with join

**Total Queries**: ~4 (minimal)

**Why Efficient**:
- `.select_related('center')` prevents N+1 queries
- `.distinct()` handled at database level
- QuerySets are only evaluated when rendered in template

---

## Error Handling

### **Scenario 1: Invalid Inspection Center ID**
```python
inspection_center = get_object_or_404(InspectionCenter, id=inspection_center_id)
```
- Returns 404 error automatically
- Django handles with custom 404 page

### **Scenario 2: No Centers Found**
- Template receives empty `exam_centers` list
- Shows empty table (officer knows no centers for this combo)

### **Scenario 3: No Sessions Found**
- `has_sessions = False`
- Template renders single sheet variant

### **Scenario 4: Unexpected Exception**
```python
except Exception as e:
    messages.error(request, f'Error generating pairing sheet: {str(e)}')
    return redirect(reverse('pairing:validate_pairing'))
```
- Error message shown to user
- Redirects back to validation step
- Debug logging with stack trace

---

## URL Routing

**URL Pattern**:
```python
path('print/<int:inspection_center_id>/', views.print_pairing_sheet, name='print_pairing_sheet')
```

**Example URLs**:
- `/pairing/print/125/` - Print sheet for inspection center 125
- `/pairing/print/1/` - Print sheet for inspection center 1

**Named Reverse URL** (for templates/views):
```python
reverse('pairing:print_pairing_sheet', args=[inspection_center_id])
```

**Template Link**:
```html
<a href="{% url 'pairing:print_pairing_sheet' inspection_center.id %}">
    Print Pairing Sheet
</a>
```

---

## How Officer Uses This

### **Step 1: Validate**
Officer accesses `/pairing/validate/` and selects:
- Center Name
- Exam Class
- Exam Year
- Subject

### **Step 2: Get Inspection Center**
System creates/retrieves InspectionCenter record

### **Step 3: Generate Print Sheet**
Officer clicks "Print Pairing Sheet"
→ Calls `/pairing/print/{inspection_center_id}/`
→ This view executes
→ Generates HTML sheet with all centers

### **Step 4: Print and Fill**
Officer prints sheet and manually writes:
- Inspection Room
- Pairing Officer Initials
- Number of envelopes per center
- Envelope records (x/n scripts format)
- Remarks

### **Step 5: Later Entry**
Officer (or assistant) enters data from sheet into system via `/pairing/sessions/` form

---

## Next: Template Design

The template (`pairing_session_print_sheet.html`) will:

1. Display header with:
   - NECTA logo
   - Subject, Exam Class, Exam Year
   - Session info (if applicable)
   - Officer details fields to fill

2. For each session (or single sheet if no sessions):
   - Create table with exam centers
   - Include envelope details columns
   - Format for printing (page breaks, fonts, margins)

3. CSS print styles for:
   - Black and white printing
   - Clear borders and spacing
   - Proper page breaks
   - Readable on A4 paper

---

## Summary

**What the view does**:
1. ✅ Retrieves inspection center (defines scope)
2. ✅ Finds all exam centers for that subject/class/year
3. ✅ Determines if subject has multiple sessions
4. ✅ Fetches center registration details
5. ✅ Builds context dictionary
6. ✅ Renders template with proper structure
7. ✅ Returns printable HTML

**Data structure**:
- Single sheet for standalone subjects
- Multiple sheets (one per session) for session-based subjects
- Each sheet has all registered centers
- Officer fills envelope and script data

**Next steps**:
- Design template with proper HTML structure
- Add CSS for print-friendly formatting
- Add page breaks between sessions
- Test printing on A4 paper
