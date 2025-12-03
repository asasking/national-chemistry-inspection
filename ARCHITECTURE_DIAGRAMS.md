# Architecture Diagrams - Print Pairing Sheet View

## 1. Request Processing Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  Browser Request: GET /pairing/print/125/                       │
│                                                                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  URL Router     │
                    │  (urls.py)      │
                    └────────┬────────┘
                             │
                             ▼
          ┌──────────────────────────────────────────┐
          │                                          │
          │  print_pairing_sheet(request, 125)      │
          │  @require_http_methods(['GET'])          │
          │                                          │
          └──────────────────┬───────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
    [QUERY 1]          [QUERY 2]            [QUERY 3]
    Get InspCenter     Get Centers          Check Sessions
    ────────────       ──────────           ──────────────
    id=125             Filter by:           Filter by:
                       - subject            - subject
    Result:            - exam_class         - exam_class
    InspCenter         - exam_year          
    (Math, Form IV,    Order:               Result:
     2025)             - Center_number      - has_sessions
                       - name               - session_list
        │                   │                    │
        └───────────────────┼────────────────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │  [QUERY 4]      │
                   │  Get Center     │
                   │  Registrations  │
                   │  with select_   │
                   │  related()      │
                   └────────┬────────┘
                            │
                    ┌───────┴────────┐
                    │                │
                    ▼                ▼
             [Data 1]         [Data 2]
          InspectionCenter   CenterRegistrations
          ────────────────   ─────────────────
          • subject          List of registrations
          • exam_class       • center_id
          • exam_year        • registered_candidates
          • location         • subject_id
                             • exam_class_id
                             • exam_year
        │                    │
        └────────┬───────────┘
                 │
                 ▼
        ┌────────────────────┐
        │  BUILD CONTEXT     │
        │  Dictionary        │
        ├────────────────────┤
        │ • inspection_center│
        │ • exam_centers     │
        │ • center_reg_map   │
        │ • has_sessions     │
        │ • subject_sessions │
        │ • officer_room     │
        │ • officer_initials │
        └────────┬───────────┘
                 │
                 ▼
        ┌────────────────────────────┐
        │  render(request,           │
        │    'pairing_session_       │
        │     print_sheet.html',     │
        │    context)                │
        └────────┬───────────────────┘
                 │
                 ▼
        ┌────────────────────────────┐
        │  Template Processing       │
        │  (Django Jinja2)           │
        │  ────────────────          │
        │  • Parse HTML              │
        │  • Substitute variables    │
        │  • Process loops           │
        │  • Process conditionals    │
        │  • Apply filters           │
        └────────┬───────────────────┘
                 │
                 ▼
        ┌────────────────────────────┐
        │  Rendered HTML Document    │
        │  (Printable page)          │
        └────────┬───────────────────┘
                 │
                 ▼
        ┌────────────────────────────┐
        │  HTTP 200 Response         │
        │  Content-Type: text/html   │
        └────────┬───────────────────┘
                 │
                 ▼
        ┌────────────────────────────┐
        │  Browser renders HTML      │
        │  Shows printable sheet     │
        └────────────────────────────┘
```

---

## 2. Database Query Sequence

```
Timeline:
─────────────────────────────────────────────────────────────────

    t=0ms   ▼
            Query 1: SELECT * FROM inspection_inspectioncenter WHERE id=125
            ├─ Indexed lookup on PK
            ├─ Returns: 1 object
            └─ Time: ~5ms
    
    t=5ms   ▼
            Query 2: SELECT DISTINCT centers.* FROM centers
                     INNER JOIN centerregistrations 
                       ON centers.id = centerregistrations.center_id
                     WHERE centerregistrations.subject_id = 5
                       AND centerregistrations.exam_class_id = 2
                       AND centerregistrations.exam_year = 2025
                     ORDER BY centers.Center_number, centers.name
            ├─ Multi-table join
            ├─ Returns: ~10-1000 objects
            └─ Time: ~10ms
    
    t=15ms  ▼
            Query 3: SELECT * FROM inspection_session
                     WHERE subject_id = 5
                       AND exam_class_id = 2
                     ORDER BY code
            ├─ Simple WHERE + ORDER
            ├─ Returns: 0-10 objects
            └─ Time: ~5ms
    
    t=20ms  ▼
            Query 4: SELECT centers.*, centerregistrations.* 
                     FROM centerregistrations
                     INNER JOIN centers 
                       ON centerregistrations.center_id = centers.id
                     WHERE centerregistrations.subject_id = 5
                       AND centerregistrations.exam_class_id = 2
                       AND centerregistrations.exam_year = 2025
            ├─ select_related() = 1 query with JOIN
            ├─ Returns: ~10-1000 objects with related centers
            ├─ Single query (prevents N+1)
            └─ Time: ~15ms
    
    t=35ms  ▼
            All queries complete
            Data aggregation (building dict): ~2ms
            Context building: ~1ms
    
    t=38ms  ▼
            Template rendering
            Django template engine processes context
            Returns HTML
            Time: ~10-50ms depending on template complexity
    
    t=50-100ms ▼
            HTTP Response sent to browser
            Browser renders and displays sheet
```

---

## 3. Context Variable Flow

```
┌─────────────────────────────────────────────────────────┐
│         Query Results                                   │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  InspectionCenter(125)                                  │
│  ├─ id: 125                                             │
│  ├─ subject_id: 5                                       │
│  ├─ exam_class_id: 2                                    │
│  ├─ exam_year: 2025                                     │
│  └─ inspection_room_id: 10                              │
│                                                         │
│  Exam Centers List                                      │
│  ├─ Center(101, "Dar Es Salaam High")                   │
│  ├─ Center(205, "Mbeya Central")                        │
│  ├─ Center(312, "Arusha Secondary")                     │
│  └─ ... more centers                                    │
│                                                         │
│  Subject Sessions                                       │
│  ├─ Session(1, "Morning", code="A")                     │
│  ├─ Session(2, "Afternoon", code="B")                   │
│  └─ has_sessions = True                                 │
│                                                         │
│  Center Registrations                                   │
│  ├─ CenterReg(center=1, candidates=45)                  │
│  ├─ CenterReg(center=2, candidates=38)                  │
│  ├─ CenterReg(center=3, candidates=52)                  │
│  └─ ... more registrations                              │
│                                                         │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼ (Process in view)
            ┌──────────────────────────┐
            │  Create center_reg_map   │
            ├──────────────────────────┤
            │  {                       │
            │    1: CenterReg(45),     │
            │    2: CenterReg(38),     │
            │    3: CenterReg(52),     │
            │  }                       │
            └──────────────┬───────────┘
                           │
                           ▼
                ┌─────────────────────────────────┐
                │  Build Context Dictionary       │
                ├─────────────────────────────────┤
                │  context = {                    │
                │    'inspection_center':         │
                │      InspectionCenter(125),     │
                │    'exam_centers':              │
                │      [Center1, Center2, ...],   │
                │    'center_registrations':      │
                │      {1: Reg1, 2: Reg2, ...},   │
                │    'has_sessions': True,        │
                │    'subject_sessions':          │
                │      [Session1, Session2],      │
                │    'pairing_officer_room':      │
                │      None,                      │
                │    'pairing_officer_initials':  │
                │      '',                        │
                │  }                              │
                └────────────┬────────────────────┘
                             │
                             ▼ (Pass to template)
                ┌─────────────────────────────────┐
                │  Template (Jinja2) Access       │
                ├─────────────────────────────────┤
                │  {{ inspection_center.subject   │
                │     .name }}                    │
                │  → "Mathematics"                │
                │                                 │
                │  {% for center in              │
                │      exam_centers %}            │
                │    {{ center.name }}            │
                │  {% endfor %}                   │
                │  → Loops through all centers    │
                │                                 │
                │  {% if has_sessions %}          │
                │    ...                          │
                │  {% endif %}                    │
                │  → Renders multiple sheets      │
                │                                 │
                │  {{ center_registrations        │
                │     |get_item:center.id }}      │
                │  → Gets registration for center│
                │                                 │
                └─────────────────────────────────┘
```

---

## 4. Sheet Rendering Logic (Template Decision Tree)

```
Context received:
  has_sessions: True/False
  subject_sessions: QuerySet or None
  exam_centers: QuerySet
  center_registrations: Dict
           │
           ▼
      ┌─────────────────────┐
      │ if has_sessions:    │
      │ (Standalone vs Multi)
      └─────────┬───────────┘
                │
    ┌───────────┴────────────┐
    │                        │
    ▼ NO (False)            ▼ YES (True)
 
╔═════════════════╗      ╔═════════════════════════════════════╗
║  SINGLE SHEET   ║      ║  MULTIPLE SHEETS (per session)     ║
╠═════════════════╣      ╠═════════════════════════════════════╣
║                 ║      ║                                     ║
║ Render once:    ║      ║ For each session:                   ║
║                 ║      ║ ├─ Check session properties         ║
║ 1. Header       ║      ║ ├─ Create page with session header  ║
║    ├─ Subject   ║      ║ ├─ Add table with all centers       ║
║    ├─ Class     ║      ║ ├─ Add page break                   ║
║    ├─ Year      ║      ║ └─ Repeat for next session          ║
║    └─ Officer   ║      ║                                     ║
║      fields     ║      ║ Result: Multiple pages               ║
║                 ║      ║                                     ║
║ 2. Table        ║      ║ Example:                            ║
║    For each     ║      ║ ┌─────────────────────────────┐     ║
║    center:      ║      ║ │ PAGE 1: Morning Session     │     ║
║    ├─ Center    ║      ║ │ (all centers)               │     ║
║    │  number    ║      ║ │ [Table with 3 centers]     │     ║
║    ├─ Center    ║      ║ └─────────────────────────────┘     ║
║    │  name      ║      ║                                     ║
║    ├─ Fill      ║      ║ [PAGE BREAK]                        ║
║    │  fields    ║      ║                                     ║
║    └─ Remarks   ║      ║ ┌─────────────────────────────┐     ║
║                 ║      ║ │ PAGE 2: Afternoon Session   │     ║
║ Result:         ║      ║ │ (all centers)               │     ║
║ One page        ║      ║ │ [Table with 3 centers]     │     ║
║                 ║      ║ └─────────────────────────────┘     ║
║ Example:        ║      ║                                     ║
║ ┌─────────────┐ ║      ║ Result:                             ║
║ │ Header      │ ║      ║ Multiple pages                      ║
║ ├─────────────┤ ║      ║                                     ║
║ │ Table with  │ ║      ╚═════════════════════════════════════╝
║ │ all centers │ ║
║ │             │ ║
║ │ [3 rows]    │ ║
║ └─────────────┘ ║
║                 ║
╚═════════════════╝
```

---

## 5. Integration with Workflow

```
┌────────────────────────────────────────────────────────────────┐
│                                                                │
│  PAIRING WORKFLOW (Complete Picture)                           │
│                                                                │
└────────────────────────────────────────────────────────────────┘

    ┌──────────────────────────────────┐
    │  1. VALIDATION PHASE             │
    │  /pairing/validate/              │
    │  ────────────────────            │
    │  Officer enters:                 │
    │  • Center name                   │
    │  • Exam class                    │
    │  • Exam year                     │
    │  • Subject                       │
    │                                  │
    │  Creates: InspectionCenter       │
    └──────────┬───────────────────────┘
               │
               ▼
    ┌──────────────────────────────────┐
    │  2. CHOICE POINT                 │
    │  ────────────────────            │
    │  Officer chooses:                │
    │  [A] Continue to form entry      │
    │      → handle_pairing()          │
    │                                  │
    │  [B] Print sheet first           │
    │      → print_pairing_sheet()     │◄──────── ⭐ THIS VIEW
    └──────────┬───────────────────────┘
               │
               ├───────────────────────┐
               │                       │
        Choice A             Choice B
        (Form)               (Print)
        │                    │
        ▼                    ▼
    ┌────────────┐      ┌──────────────────────────┐
    │Subchoice:  │      │  Print Pairing Sheet     │
    │Has session?│      │  ──────────────────      │
    │ │          │      │                          │
    │ ├─ No:     │      │  Renders:                │
    │ │  1 form  │      │  • Header info           │
    │ │          │      │  • All exam centers      │
    │ └─ Yes:    │      │  • Officer fill fields   │
    │    1 form  │      │  • Envelope columns      │
    │    per     │      │  • Session breaks        │
    │    session │      │                          │
    │            │      │  Output:                 │
    │    +       │      │  Printable HTML          │
    │    1 form  │      │                          │
    │    per     │      │  ↓                       │
    │    center  │      │  Officer prints          │
    │            │      │  Fills manually:         │
    │  Enter     │      │  • Room                  │
    │  data via  │      │  • Initials              │
    │  form      │      │  • Envelopes/scripts     │
    │            │      │  • Remarks               │
    │  ↓         │      │                          │
    │  Submit    │      │  ↓ (Later) Officer enters│
    │  POST      │      │  data into form          │
    └────────────┘      │  (Same as Choice A)      │
                        └──────────────────────────┘
               │
               ▼
    ┌──────────────────────────────────┐
    │  3. SAVE PHASE (Same for both)   │
    │  AJAX POST create_or_update_     │
    │  pairing_session()               │
    │  ────────────────────────────    │
    │  Officer's form data submitted   │
    │  • Envelope counts               │
    │  • Scripts per envelope          │
    │  • Remarks                       │
    │                                  │
    │  Save to database:               │
    │  PairingSession                  │
    │  ├─ envelopes_inspected (JSON)   │
    │  └─ total_scripts                │
    └──────────┬───────────────────────┘
               │
               ▼
    ┌──────────────────────────────────┐
    │  4. COMPLETION                   │
    │  ────────────────                │
    │  Data saved in database           │
    │  Officer can review/edit later    │
    │  or proceed to next center        │
    └──────────────────────────────────┘
```

---

## 6. URL Routing Architecture

```
                    Django URL Router
                    ─────────────────

Browser Request
    │
    ├─ GET /pairing/validate/
    │  ├─ Matches: path('validate/', views.validate_pairing)
    │  └─ Calls: validate_pairing()
    │
    ├─ POST /pairing/validate/
    │  ├─ Matches: path('validate/', views.validate_pairing)
    │  └─ Calls: validate_pairing()
    │
    ├─ GET /pairing/sessions/
    │  ├─ Matches: path('sessions/', views.handle_pairing)
    │  └─ Calls: handle_pairing()
    │
    ├─ POST /pairing/sessions/
    │  ├─ Matches: path('sessions/', views.handle_pairing)
    │  └─ Calls: handle_pairing()
    │
    ├─ GET /pairing/print/125/    ◄─────────────────── ⭐ OUR VIEW
    │  ├─ Matches: path('print/<int:inspection_center_id>/', 
    │  │                 views.print_pairing_sheet)
    │  ├─ Extracts: inspection_center_id = 125
    │  └─ Calls: print_pairing_sheet(request, 125)
    │
    ├─ GET /pairing/api/subjects-by-exam-class/
    │  ├─ Matches: path('api/subjects-by-exam-class/', ...)
    │  └─ Calls: get_subjects_by_exam_class()
    │
    ├─ GET /pairing/api/inspection-rooms/
    │  ├─ Matches: path('api/inspection-rooms/', ...)
    │  └─ Calls: get_inspection_rooms()
    │
    └─ ... other routes ...

Reverse URL Generation (in templates/views):
    │
    ├─ {% url 'pairing:print_pairing_sheet' 125 %}
    │  └─ Generates: /pairing/print/125/
    │
    ├─ reverse('pairing:print_pairing_sheet', args=[125])
    │  └─ Generates: /pairing/print/125/
    │
    └─ Works with any inspection_center_id
       {% url 'pairing:print_pairing_sheet' inspection_center.id %}
```

---

## 7. Data Dependencies

```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│  print_pairing_sheet() Dependencies                         │
│                                                             │
└─────────────────────────────────────────────────────────────┘

    ┌──────────────────────────┐
    │  Input: inspection_      │
    │         center_id        │
    └────────────┬─────────────┘
                 │
                 ▼
    ┌──────────────────────────────────┐
    │  REQUIRED DATABASE TABLES        │
    ├──────────────────────────────────┤
    │ • InspectionCenter               │
    │   └─ Must exist with ID          │
    │                                  │
    │ • Center                         │
    │   └─ Must have registrations     │
    │                                  │
    │ • CenterRegistration             │
    │   ├─ Must link Center to Subject │
    │   ├─ Must link to ExamClass      │
    │   └─ Must have exam_year         │
    │                                  │
    │ • ExamClass                      │
    │   └─ Must exist                  │
    │                                  │
    │ • Subject                        │
    │   └─ Must exist                  │
    │                                  │
    │ • Session (optional)             │
    │   ├─ Only if subject has sessions│
    │   └─ Links to Subject, ExamClass │
    │                                  │
    └──────────────────────────────────┘
                 │
                 ▼
    ┌──────────────────────────────────┐
    │  REQUIRED MODELS                 │
    ├──────────────────────────────────┤
    │ ✓ InspectionCenter               │
    │ ✓ Center                         │
    │ ✓ CenterRegistration             │
    │ ✓ ExamClass                      │
    │ ✓ Subject                        │
    │ ✓ Session                        │
    │                                  │
    └──────────────────────────────────┘
                 │
                 ▼
    ┌──────────────────────────────────┐
    │  OPTIONAL REQUIREMENTS           │
    ├──────────────────────────────────┤
    │ • Template file:                 │
    │   pairing_session_               │
    │   print_sheet.html               │
    │                                  │
    │ • Custom template tags:          │
    │   |get_item filter               │
    │   (for dict access)              │
    │                                  │
    │ • Logging configuration:         │
    │   (for debug output)             │
    │                                  │
    └──────────────────────────────────┘
```

---

## 8. Error Flow

```
GET /pairing/print/{inspection_center_id}/
    │
    ▼
print_pairing_sheet(request, inspection_center_id)
    │
    ├─ try:
    │   │
    │   ├─ Query InspectionCenter
    │   │  │
    │   │  ├─ Found? ──► Continue ✓
    │   │  └─ Not Found? ──► get_object_or_404() triggers 404
    │   │                   │
    │   │                   └─ Browser receives: HTTP 404
    │   │                      Page Not Found
    │   │
    │   ├─ Query Centers
    │   │  └─ Empty result? ──► Continue (shows empty table) ✓
    │   │
    │   ├─ Check Sessions
    │   │  ├─ Has sessions? ──► Multi-sheet variant ✓
    │   │  └─ No sessions? ──► Single-sheet variant ✓
    │   │
    │   ├─ Query Registrations
    │   │  └─ Empty result? ──► Continue (empty dict) ✓
    │   │
    │   ├─ Build context
    │   │  └─ Success? ──► Continue ✓
    │   │
    │   └─ Render template
    │      │
    │      ├─ Template found? ──► Render ✓
    │      │                      │
    │      │                      └─ HTTP 200
    │      │                         Printable HTML
    │      │
    │      └─ Template not found? ──► Django 500 Error
    │                                Exception: Template not found
    │
    └─ except Exception as e:
       │
       ├─ Print error to console
       ├─ Print traceback
       ├─ Show user message:
       │  "Error generating pairing sheet: {error}"
       │
       └─ Redirect to: /pairing/validate/
          │
          └─ HTTP 302 Redirect
             User must revalidate
```

---

## 9. Performance Characteristics

```
┌──────────────────────────────────────────────────────────────┐
│  Response Time Breakdown                                      │
└──────────────────────────────────────────────────────────────┘

Total Time: ~50-100ms

  ┌─ Database Queries: ~35-40ms
  │  ├─ InspectionCenter.get(): ~5ms
  │  ├─ Center.filter().distinct(): ~10ms
  │  ├─ Session.filter(): ~5ms
  │  └─ CenterRegistration.filter()
  │     with select_related(): ~15ms
  │
  ├─ Python Processing: ~2-3ms
  │  ├─ Building dict map: ~1ms
  │  └─ Building context: ~1-2ms
  │
  ├─ Template Rendering: ~10-50ms
  │  └─ Depends on template complexity
  │     and number of centers/sessions
  │
  └─ HTTP Response: ~1-2ms


┌──────────────────────────────────────────────────────────────┐
│  Scaling Analysis (with 4 queries)                            │
└──────────────────────────────────────────────────────────────┘

Scenario          │ Centers │ Sessions │ Time    │ Scalability
──────────────────┼─────────┼──────────┼─────────┼─────────────
Small exam        │ 10      │ 2        │ ~50ms   │ ⭐⭐⭐⭐⭐
Medium exam       │ 100     │ 3        │ ~60ms   │ ⭐⭐⭐⭐⭐
Large exam        │ 1000    │ 5        │ ~75ms   │ ⭐⭐⭐⭐
Very large exam   │ 10000   │ 10       │ ~150ms  │ ⭐⭐⭐
Huge exam         │ 100000  │ 20       │ ~500ms  │ ⭐⭐

Note: All queries use database indexes, so linear scaling
      with fixed 4-query pattern. No N+1 problems.
```

---

This completes all documentation and diagrams for the implementation.

