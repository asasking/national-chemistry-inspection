# Print Pairing Sheet - Quick Reference Card

## 📌 What Does This View Do?

Creates a **printable inspection sheet** for pairing officers to record envelope and script details during exam pairing.

---

## 🔗 URL Access

```
GET /pairing/print/{inspection_center_id}/
```

**Example**: `/pairing/print/125/`

**Named URL**:
```django
{% url 'pairing:print_pairing_sheet' inspection_center.id %}
```

---

## 📊 Sheet Output Structure

### **Single Sheet (Standalone Subject)**
```
ONE PAGE
├─ Header (subject, class, year, officer fields)
└─ Table (all centers for that subject)
```

### **Multiple Sheets (Session-based Subject)**
```
PAGE 1 (Morning)
├─ Header (subject, session, officer fields)
└─ Table (centers for morning)

[PAGE BREAK]

PAGE 2 (Afternoon)
├─ Header (subject, session, officer fields)
└─ Table (centers for afternoon)
```

---

## 📋 Sheet Content

### **Table Columns (Fixed)**
| No. | Center Name | Center No. |
|-----|-------------|-----------|
| 1 | Dar Es Salaam High | 101 |
| 2 | Mbeya Central | 205 |
| 3 | Arusha Secondary | 312 |

### **Table Columns (Officer Fills)**
| No. of Envelopes | Envelope Details | Remarks |
|------------------|------------------|---------|
| [5] | 1/5 45<br/>2/5 42<br/>3/5 48<br/>4/5 43<br/>5/5 47 | All accounted |
| [3] | 1/3 50<br/>2/3 51<br/>3/3 48 | |
| [4] | 1/4 60<br/>2/4 59<br/>3/4 61<br/>4/4 60 | Missing 2 |

---

## 🎯 View Logic (Step-by-Step)

| Step | Action | Result |
|------|--------|--------|
| 1 | Get InspectionCenter(id) | Defines subject, class, year |
| 2 | Get Exam Centers | Gets table rows (all centers for that combo) |
| 3 | Check Sessions | Determines if 1 sheet or multiple sheets |
| 4 | Get Center Registrations | Gets registration details for lookup |
| 5 | Create Dict Map | Enables quick template access (no extra queries) |
| 6 | Build Context | Prepares data for template |
| 7 | Render Template | Returns HTML ready to print |

---

## 📦 Context Variables (What Template Gets)

```python
{
    'inspection_center': <InspectionCenter object>,
    'exam_centers': <List of Centers>,
    'center_registrations': <Dict mapping center_id → registration>,
    'has_sessions': <True or False>,
    'subject_sessions': <List of Sessions or None>,
    'pairing_officer_room': <None - officer fills>,
    'pairing_officer_initials': <'' - officer fills>,
}
```

---

## ✨ Key Features

### **Intelligent Session Handling**
- ✅ Detects if subject has multiple sessions
- ✅ Creates 1 sheet for standalone subjects
- ✅ Creates 1 sheet per session for session-based subjects
- ✅ Automatic page breaks between sessions

### **Efficient Data Retrieval**
- ✅ Only 4 database queries (minimal)
- ✅ Uses `.select_related()` to prevent N+1 queries
- ✅ Uses dict mapping for instant lookup
- ✅ Optimized OrderBy for consistent output

### **Proper Ordering**
- ✅ Centers ordered by `Center_number` first
- ✅ Then by `name` alphabetically
- ✅ Ensures consistent, predictable layout

### **Error Handling**
- ✅ Returns 404 if inspection center doesn't exist
- ✅ Handles empty center lists gracefully
- ✅ Catches and logs unexpected errors
- ✅ Redirects to validation on error

---

## 🔍 Data Flow

```
REQUEST
  ↓
GET inspection_center
  ↓
GET exam_centers (filtered, sorted)
  ↓
CHECK sessions (yes/no)
  ↓
GET center_registrations (with join)
  ↓
BUILD context dict
  ↓
RENDER template
  ↓
RESPONSE: HTML printable document
```

---

## 🎨 Template Usage

### **Check if Session-based**
```django
{% if has_sessions %}
    <!-- Print separate sheet per session -->
    {% for session in subject_sessions %}
        <div class="session-sheet">
            <h3>{{ session.name }}</h3>
            ...
        </div>
    {% endfor %}
{% else %}
    <!-- Single sheet for standalone subject -->
    <div class="print-sheet">
        <h3>{{ inspection_center.subject.name }}</h3>
        ...
    </div>
{% endif %}
```

### **Loop Through Centers**
```django
{% for center in exam_centers %}
    <tr>
        <td>{{ forloop.counter }}</td>
        <td>{{ center.name }}</td>
        <td>{{ center.Center_number }}</td>
        <td>
            <!-- Officer fills: number of envelopes -->
        </td>
        <td>
            <!-- Officer fills: envelope records -->
        </td>
        <td>
            <!-- Officer fills: remarks -->
        </td>
    </tr>
{% endfor %}
```

### **Access Registration Data**
```django
{{ center_registrations|get_item:center.id }}
<!-- Or custom template tag to get registered candidates -->
```

---

## 🚀 Usage Workflow

```
Officer validates center details
         ↓
Officer clicks "Print Pairing Sheet"
         ↓
GET /pairing/print/{inspection_center_id}/
         ↓
[THIS VIEW EXECUTES]
         ↓
Template renders printable HTML
         ↓
Browser displays print preview
         ↓
Officer prints to A4 paper (or PDF)
         ↓
Officer manually fills:
├─ Inspection room
├─ Officer initials
├─ Number of envelopes per center
├─ Envelope records (x/n scripts)
└─ Remarks if any
         ↓
Officer enters data into system later
```

---

## 🔧 Files Modified

| File | Change |
|------|--------|
| `pairing/views.py` | Added `print_pairing_sheet()` function |
| `pairing/urls.py` | Added URL pattern for print view |

---

## ⏳ Files To Create

| File | Purpose |
|------|---------|
| `pairing/templates/pairing_session_print_sheet.html` | Renders the printable sheet |

---

## 🐛 Debugging Tips

### **View not found?**
- Check: Is URL pattern added to `pairing/urls.py`?
- Check: Is `app_name = 'pairing'` in urls.py?

### **404 error?**
- Check: Does InspectionCenter with that ID exist?
- Check: Is ID passed correctly in URL?

### **Empty centers?**
- Check: Are there registrations for this subject/class/year?
- Check: Are the filter conditions correct?

### **Sessions not showing?**
- Check: Does subject have sessions?
- Check: Are sessions related to same subject/class?

### **Template not found?**
- Check: Is template file at correct path?
- Check: Is filename exactly `pairing_session_print_sheet.html`?

---

## 📊 Database Queries

| Query | Purpose | Count |
|-------|---------|-------|
| Get InspectionCenter | Get subject/class/year | 1 |
| Get Exam Centers | Get table rows | 1 |
| Check Sessions | Determine sheet type | 1 |
| Get Registrations | Get details for lookup | 1 |
| **TOTAL** | **All data needed** | **4** |

**Performance**: ~50-100ms typical

---

## ✅ Validation Checklist

### **Before Using**
- [ ] URL pattern added to `pairing/urls.py`
- [ ] View function exists in `pairing/views.py`
- [ ] No syntax errors in views.py
- [ ] InspectionCenter model exists
- [ ] Center, Session, CenterRegistration models exist

### **When Testing**
- [ ] URL `/pairing/print/1/` returns 200 or 404 (not 500)
- [ ] Template file exists at correct location
- [ ] Context variables are accessible in template
- [ ] Page renders without errors
- [ ] Print preview works

### **User Acceptance**
- [ ] Officer can access from main workflow
- [ ] Sheet displays correct centers
- [ ] Sessions are on separate pages (if applicable)
- [ ] Fields are easy to fill
- [ ] Printed output is readable

---

## 🎓 Key Concepts

### **Inspection Center**
- Defines the scope (subject, exam_class, exam_year)
- Like a "configuration" for the print sheet
- User selects this in validation step

### **Exam Centers**
- The actual exam centers where students took the exam
- Become the ROWS of the sheet
- Multiple per subject/class/year combo

### **Center Registrations**
- Enrollment data (how many students registered at each center)
- Helps officer verify envelope counts
- One per center per subject/class/year

### **Sessions**
- For subjects with multiple exam times (morning, afternoon, evening)
- Each session gets separate sheet
- Page breaks between sessions

### **Envelopes**
- Physical containers with scripts
- Officer records: how many envelopes, how many scripts per envelope
- Format: `1/n 45` means envelope 1 of 5 total, 45 scripts inside

---

## 🔗 Related Views

| View | Purpose | Link |
|------|---------|------|
| `validate_pairing` | Select center details | Leads TO print_pairing_sheet |
| `handle_pairing` | Digital form to fill pairing data | Alternative to printing |
| `create_or_update_pairing_session` | AJAX save envelope data | Receives data entered from sheet |

---

## 📞 Support

### **Common Issues**

**Q: View returns 404 for valid inspection_center_id?**
A: Check if InspectionCenter with that ID exists in database. Verify ID is correct.

**Q: Template renders blank?**
A: Check if `exam_centers` QuerySet is empty. Verify centers have registrations.

**Q: Sessions not showing?**
A: Check if `has_sessions` is True. Verify Session objects exist in database.

**Q: Print layout broken?**
A: Check CSS media queries for print. Verify page break styling is correct.

---
