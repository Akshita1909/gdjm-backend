from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from supabase import create_client
from dotenv import load_dotenv
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import bcrypt
import os
import io
from typing import Optional

load_dotenv()

router = APIRouter(prefix="/admin", tags=["admin"])

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# ── Students ──────────────────────────────────────────────────────────
class StudentIn(BaseModel):
    name:         str
    admission_no: str
    roll_no:      str
    grade:        Optional[str] = None
    section:      Optional[str] = None
    dob:          Optional[str] = None
    phone:        Optional[str] = None
    address:      Optional[str] = None

@router.get("/students")
def get_students():
    try:
        students = supabase.table("students").select("*").execute().data
        users = supabase.table("users").select("*").eq("role", "student").execute().data
        users_map = {u["id"]: u for u in users}
        combined = []
        for s in students:
            user = users_map.get(s.get("user_id"), {})
            combined.append({
                "id":           s.get("id"),
                "admission_no": s.get("admission_no"),
                "roll_no":      s.get("roll_no"),
                "grade":        s.get("grade"),
                "section":      s.get("section"),
                "dob":          s.get("dob"),
                "address":      s.get("address"),
                "name":         user.get("name", ""),
                "phone":        user.get("phone", ""),
                "user_id":      s.get("user_id"),
            })
        return combined
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/students")
def add_student(data: StudentIn):
    try:
        password_hash = bcrypt.hashpw(
            data.dob.replace('-', '').encode() if data.dob else b'123456',
            bcrypt.gensalt()
        ).decode()
        user_result = supabase.table("users").insert({
            "name":          data.name,
            "phone":         data.phone,
            "password_hash": password_hash,
            "role":          "student",
            "is_active":     True
        }).execute()
        user_id = user_result.data[0]["id"]
        student_result = supabase.table("students").insert({
            "user_id":      user_id,
            "admission_no": data.admission_no,
            "roll_no":      int(data.roll_no),
            "address":      data.address,
            "dob":          data.dob if data.dob else None,
            "grade":        data.grade,
            "section":      data.section,
        }).execute()
        return {"message": "Student added", "id": student_result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/students/{student_id}")
def delete_student(student_id: str):
    try:
        student = supabase.table("students").select("user_id").eq("id", student_id).execute().data
        if student:
            user_id = student[0]["user_id"]
            supabase.table("students").delete().eq("id", student_id).execute()
            supabase.table("users").delete().eq("id", user_id).execute()
        return {"message": "Student removed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Teachers ──────────────────────────────────────────────────────────
class TeacherIn(BaseModel):
    name:        str
    employee_id: str
    subject:     Optional[str] = None
    email:       Optional[str] = None
    phone:       Optional[str] = None
    password:    str

@router.get("/teachers")
def get_teachers():
    try:
        result = supabase.table("users").select(
            "id, name, email, phone, employee_id, subject, is_active, created_at"
        ).eq("role", "teacher").execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/teachers")
def add_teacher(data: TeacherIn):
    try:
        password_hash = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
        result = supabase.table("users").insert({
            "name":          data.name,
            "email":         data.email,
            "phone":         data.phone,
            "employee_id":   data.employee_id,
            "subject":       data.subject,
            "password_hash": password_hash,
            "role":          "teacher",
            "is_active":     True
        }).execute()
        return {"message": "Teacher added", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/teachers/{teacher_id}")
def delete_teacher(teacher_id: str):
    try:
        supabase.table("users").delete().eq("id", teacher_id).execute()
        return {"message": "Teacher removed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Classes ───────────────────────────────────────────────────────────
class ClassIn(BaseModel):
    grade:   int
    section: str

@router.get("/classes")
def get_classes():
    try:
        result = supabase.table("classes").select("*").execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/classes")
def add_class(data: ClassIn):
    try:
        result = supabase.table("classes").insert({
            "grade":   data.grade,
            "section": data.section
        }).execute()
        return {"message": "Class added", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/classes/{class_id}")
def delete_class(class_id: str):
    try:
        supabase.table("classes").delete().eq("id", class_id).execute()
        return {"message": "Class removed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Timetable ─────────────────────────────────────────────────────────
class TimetableIn(BaseModel):
    class_name: str
    timetable:  dict

@router.post("/timetable")
def save_timetable(data: TimetableIn):
    try:
        supabase.table("timetable_slots").delete().eq("class_name", data.class_name).execute()
        slots = []
        for day, periods in data.timetable.items():
            if day == '_times':
                continue
            for period_no, cell in periods.items():
                if isinstance(cell, dict) and cell.get('subject'):
                    slots.append({
                        "class_name": data.class_name,
                        "day":        day,
                        "period_no":  int(period_no),
                        "subject":    cell.get('subject'),
                        "teacher":    cell.get('teacher', ''),
                    })
        if slots:
            supabase.table("timetable_slots").insert(slots).execute()
        return {"message": "Timetable saved"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/timetable/{class_name}")
def get_timetable(class_name: str):
    try:
        result = supabase.table("timetable_slots").select("*").eq("class_name", class_name).execute()
        timetable = {}
        for slot in result.data:
            day = slot["day"]
            if day not in timetable:
                timetable[day] = {}
            timetable[day][slot["period_no"]] = {
                "subject": slot.get("subject"),
                "teacher": slot.get("teacher"),
            }
        return timetable
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Attendance ────────────────────────────────────────────────────────
class BulkAttendanceIn(BaseModel):
    records:    list
    date:       str
    subject:    str
    class_name: str

@router.post("/attendance")
def mark_attendance(data: BulkAttendanceIn):
    try:
        supabase.table("attendance").delete()\
            .eq("date", data.date)\
            .eq("subject", data.subject)\
            .eq("class_name", data.class_name)\
            .execute()
        records = []
        for r in data.records:
            records.append({
                "student_id": r["student_id"],
                "subject":    data.subject,
                "date":       data.date,
                "status":     r["status"],
                "class_name": data.class_name,
            })
        if records:
            supabase.table("attendance").insert(records).execute()
        return {"message": "Attendance marked successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/attendance/{class_name}/{date}")
def get_attendance(class_name: str, date: str):
    try:
        result = supabase.table("attendance").select("*")\
            .eq("class_name", class_name)\
            .eq("date", date)\
            .execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/attendance/student/{student_id}")
def get_student_attendance(student_id: str):
    try:
        result = supabase.table("attendance").select("*")\
            .eq("student_id", student_id)\
            .execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Grades ────────────────────────────────────────────────────────────
class GradeRecordIn(BaseModel):
    class_name: str
    subject:    str
    exam_name:  str
    max_marks:  int
    records:    list

@router.post("/grades")
def save_grades(data: GradeRecordIn):
    try:
        supabase.table("grades").delete()\
            .eq("class_name", data.class_name)\
            .eq("subject", data.subject)\
            .eq("exam_name", data.exam_name)\
            .execute()
        rows = []
        for r in data.records:
            rows.append({
                "student_id":     r["student_id"],
                "subject":        data.subject,
                "exam_name":      data.exam_name,
                "class_name":     data.class_name,
                "marks_obtained": r["marks"],
                "max_marks":      data.max_marks,
            })
        if rows:
            supabase.table("grades").insert(rows).execute()
        return {"message": "Grades saved"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/grades/{class_name}/{exam_name}")
def get_grades(class_name: str, exam_name: str):
    try:
        result = supabase.table("grades").select("*")\
            .eq("class_name", class_name)\
            .eq("exam_name", exam_name)\
            .execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/grades/student/{student_id}/{exam_name}")
def get_student_grades(student_id: str, exam_name: str):
    try:
        result = supabase.table("grades").select("*")\
            .eq("student_id", student_id)\
            .eq("exam_name", exam_name)\
            .execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── PDF Grade Card ────────────────────────────────────────────────────
@router.get("/grades/pdf/{student_id}/{exam_name}")
def generate_grade_card(student_id: str, exam_name: str):
    try:
        student = supabase.table("students").select("*").eq("id", student_id).execute().data
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        student = student[0]

        user = supabase.table("users").select("*").eq("id", student["user_id"]).execute().data
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        user = user[0]

        grades = supabase.table("grades").select("*")\
            .eq("student_id", student_id)\
            .eq("exam_name", exam_name)\
            .execute().data

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
            rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)

        styles = getSampleStyleSheet()
        elements = []

        title_style = ParagraphStyle('title',
            fontSize=18, fontName='Helvetica-Bold',
            textColor=colors.HexColor('#0B2045'),
            alignment=1, spaceAfter=4)
        sub_style = ParagraphStyle('sub',
            fontSize=11, fontName='Helvetica',
            textColor=colors.HexColor('#1A3A6E'),
            alignment=1, spaceAfter=2)

        elements.append(Paragraph("G.D.J.M. Senior Secondary School", title_style))
        elements.append(Paragraph("Chorgaliya, Dehradun, Uttarakhand", sub_style))
        elements.append(Paragraph("Grade Card", ParagraphStyle('gc',
            fontSize=14, fontName='Helvetica-Bold',
            textColor=colors.HexColor('#C9A228'),
            alignment=1, spaceAfter=16)))

        elements.append(Table([['']], colWidths=[7.2*inch],
            style=TableStyle([('LINEABOVE', (0,0), (-1,0), 1.5, colors.HexColor('#0B2045'))])))
        elements.append(Spacer(1, 10))

        info_data = [
            ['Student Name', user.get('name', '—'), 'Exam', exam_name],
            ['Admission No.', student.get('admission_no', '—'), 'Class', f"{student.get('grade', '')} - {student.get('section', '')}"],
            ['Roll No.', str(student.get('roll_no', '—')), 'Academic Year', '2025-26'],
        ]

        info_table = Table(info_data, colWidths=[1.5*inch, 2.2*inch, 1.2*inch, 2.3*inch])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
            ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
            ('FONTNAME', (2,0), (2,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('TEXTCOLOR', (0,0), (0,-1), colors.HexColor('#0B2045')),
            ('TEXTCOLOR', (2,0), (2,-1), colors.HexColor('#0B2045')),
            ('TEXTCOLOR', (1,0), (1,-1), colors.HexColor('#1A3A6E')),
            ('TEXTCOLOR', (3,0), (3,-1), colors.HexColor('#1A3A6E')),
            ('ROWBACKGROUNDS', (0,0), (-1,-1), [colors.HexColor('#F4F7FD'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D0DCF0')),
            ('PADDING', (0,0), (-1,-1), 8),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 16))

        def get_grade_letter(pct):
            if pct >= 91: return 'A1'
            if pct >= 81: return 'A2'
            if pct >= 71: return 'B1'
            if pct >= 61: return 'B2'
            if pct >= 51: return 'C1'
            if pct >= 33: return 'D'
            return 'F'

        grade_header = [['Subject', 'Marks Obtained', 'Maximum Marks', 'Percentage', 'Grade']]
        grade_rows = []
        total_obtained = 0
        total_max = 0

        for g in grades:
            obtained = float(g.get('marks_obtained', 0))
            maximum  = int(g.get('max_marks', 100))
            pct      = round((obtained / maximum) * 100) if maximum > 0 else 0
            total_obtained += obtained
            total_max      += maximum
            grade_rows.append([
                g.get('subject', '—'),
                str(int(obtained)),
                str(maximum),
                f"{pct}%",
                get_grade_letter(pct)
            ])

        total_pct = round((total_obtained / total_max) * 100) if total_max > 0 else 0
        grade_rows.append(['TOTAL', str(int(total_obtained)), str(total_max), f"{total_pct}%", get_grade_letter(total_pct)])

        all_rows = grade_header + grade_rows
        grades_table = Table(all_rows, colWidths=[2.5*inch, 1.4*inch, 1.4*inch, 1.2*inch, 0.7*inch])
        grades_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0B2045')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('ALIGN', (0,0), (-1,0), 'CENTER'),
            ('FONTNAME', (0,1), (-1,-2), 'Helvetica'),
            ('FONTSIZE', (0,1), (-1,-1), 10),
            ('ALIGN', (1,1), (-1,-1), 'CENTER'),
            ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor('#F4F7FD')]),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#C9A228')),
            ('TEXTCOLOR', (0,-1), (-1,-1), colors.HexColor('#0B2045')),
            ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,-1), (-1,-1), 10),
            ('ALIGN', (0,-1), (-1,-1), 'CENTER'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D0DCF0')),
            ('PADDING', (0,0), (-1,-1), 8),
        ]))
        elements.append(grades_table)
        elements.append(Spacer(1, 30))

        result_text = 'PASS' if total_pct >= 33 else 'FAIL'
        elements.append(Paragraph(
            f"Result: {result_text}",
            ParagraphStyle('result', fontSize=13, fontName='Helvetica-Bold',
                textColor=colors.HexColor('#16A34A') if total_pct >= 33 else colors.HexColor('#DC2626'),
                alignment=1)))

        elements.append(Spacer(1, 40))

        sig_data = [['', 'Class Teacher', '', 'Principal']]
        sig_table = Table(sig_data, colWidths=[1.5*inch, 2*inch, 1.2*inch, 2.5*inch])
        sig_table.setStyle(TableStyle([
            ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('ALIGN', (1,0), (1,0), 'CENTER'),
            ('ALIGN', (3,0), (3,0), 'CENTER'),
            ('TEXTCOLOR', (0,0), (-1,-1), colors.HexColor('#0B2045')),
            ('LINEABOVE', (1,0), (1,0), 1, colors.HexColor('#0B2045')),
            ('LINEABOVE', (3,0), (3,0), 1, colors.HexColor('#0B2045')),
        ]))
        elements.append(sig_table)
        elements.append(Spacer(1, 16))
        elements.append(Table([['']], colWidths=[7.2*inch],
            style=TableStyle([('LINEABOVE', (0,0), (-1,0), 0.5, colors.HexColor('#D0DCF0'))])))
        elements.append(Paragraph("This is a computer generated document.",
            ParagraphStyle('footer', fontSize=8, fontName='Helvetica',
                textColor=colors.HexColor('#6B7E9F'), alignment=1)))

        doc.build(elements)
        buffer.seek(0)

        return StreamingResponse(buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=grade_card_{student.get('admission_no', student_id)}_{exam_name}.pdf"})

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # ── Bus Routes ────────────────────────────────────────────────────────
class BusRouteIn(BaseModel):
    route_name:   str
    vehicle_no:   Optional[str] = None
    driver_name:  Optional[str] = None
    driver_phone: Optional[str] = None
    total_seats:  int = 40
    stops:        Optional[str] = None

class BusAllotIn(BaseModel):
    student_id: str
    route_id:   str
    stop_name:  Optional[str] = None

@router.get("/bus")
def get_bus_routes():
    try:
        result = supabase.table("bus_routes").select("*").execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/bus")
def add_bus_route(data: BusRouteIn):
    try:
        result = supabase.table("bus_routes").insert({
            "route_name":   data.route_name,
            "vehicle_no":   data.vehicle_no,
            "driver_name":  data.driver_name,
            "driver_phone": data.driver_phone,
            "total_seats":  data.total_seats,
            "stops":        data.stops,
        }).execute()
        return {"message": "Bus route added", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/bus/allot")
def allot_bus(data: BusAllotIn):
    try:
        # remove existing allotment
        supabase.table("bus_allotments").delete().eq("student_id", data.student_id).execute()
        result = supabase.table("bus_allotments").insert({
            "student_id": data.student_id,
            "route_id":   data.route_id,
            "stop_name":  data.stop_name,
        }).execute()
        return {"message": "Student allotted to bus"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/bus/student/{student_id}")
def get_student_bus(student_id: str):
    try:
        allot = supabase.table("bus_allotments").select("*").eq("student_id", student_id).execute().data
        if not allot:
            return None
        allot = allot[0]
        route = supabase.table("bus_routes").select("*").eq("id", allot["route_id"]).execute().data
        if not route:
            return None
        route = route[0]
        return {**route, "stop_name": allot.get("stop_name")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/bus/{route_id}")
def delete_bus_route(route_id: str):
    try:
        supabase.table("bus_allotments").delete().eq("route_id", route_id).execute()
        supabase.table("bus_routes").delete().eq("id", route_id).execute()
        return {"message": "Bus route removed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Document Requests ─────────────────────────────────────────────────
class DocRequestIn(BaseModel):
    student_id: str
    doc_type:   str
    reason:     Optional[str] = None
    file_url:   Optional[str] = None
    file_name:  Optional[str] = None

class DocStatusIn(BaseModel):
    status: str

@router.get("/documents")
def get_all_documents():
    try:
        result = supabase.table("document_requests").select("*").execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents/student/{student_id}")
def get_student_documents(student_id: str):
    try:
        result = supabase.table("document_requests").select("*").eq("student_id", student_id).execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/documents")
def create_document_request(data: DocRequestIn):
    try:
        student = supabase.table("students").select("user_id").eq("id", data.student_id).execute().data
        student_name = ""
        if student:
            user = supabase.table("users").select("name").eq("id", student[0]["user_id"]).execute().data
            if user:
                student_name = user[0]["name"]

        result = supabase.table("document_requests").insert({
            "student_id":   data.student_id,
            "student_name": student_name,
            "doc_type":     data.doc_type,
            "reason":       data.reason,
            "status":       "pending",
            "file_url":     data.file_url,
            "file_name":    data.file_name,
        }).execute()
        return {"message": "Request submitted", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    try:
        # get student name
        student = supabase.table("students").select("user_id").eq("id", data.student_id).execute().data
        student_name = ""
        if student:
            user = supabase.table("users").select("name").eq("id", student[0]["user_id"]).execute().data
            if user:
                student_name = user[0]["name"]

        result = supabase.table("document_requests").insert({
            "student_id":   data.student_id,
            "student_name": student_name,
            "doc_type":     data.doc_type,
            "reason":       data.reason,
            "status":       "pending",
        }).execute()
        return {"message": "Request submitted", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/documents/{request_id}")
def update_document_status(request_id: str, data: DocStatusIn):
    try:
        supabase.table("document_requests").update({"status": data.status}).eq("id", request_id).execute()
        return {"message": "Status updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Fee Management ────────────────────────────────────────────────────
class FeeIn(BaseModel):
    student_id:   str
    fee_type:     str
    amount_paid:  float
    payment_date: str
    payment_mode: str
    receipt_no:   str

@router.get("/fees")
def get_all_fees():
    try:
        result = supabase.table("fee_payments").select("*").execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/fees/student/{student_id}")
def get_student_fees(student_id: str):
    try:
        result = supabase.table("fee_payments").select("*").eq("student_id", student_id).execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/fees")
def add_fee_payment(data: FeeIn):
    try:
        # get student name
        student = supabase.table("students").select("user_id").eq("id", data.student_id).execute().data
        student_name = ""
        if student:
            user = supabase.table("users").select("name").eq("id", student[0]["user_id"]).execute().data
            if user:
                student_name = user[0]["name"]

        result = supabase.table("fee_payments").insert({
            "student_id":   data.student_id,
            "student_name": student_name,
            "fee_type":     data.fee_type,
            "amount_paid":  data.amount_paid,
            "payment_date": data.payment_date,
            "payment_mode": data.payment_mode,
            "receipt_no":   data.receipt_no,
        }).execute()
        return {"message": "Payment recorded", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # ── Announcements ─────────────────────────────────────────────────────
class AnnouncementIn(BaseModel):
    title:       str
    content:     str
    target_role: Optional[str] = 'all'

@router.get("/announcements")
def get_announcements():
    try:
        result = supabase.table("announcements").select("*").order("created_at", desc=True).execute()
        return result.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/announcements")
def create_announcement(data: AnnouncementIn):
    try:
        result = supabase.table("announcements").insert({
            "title":       data.title,
            "content":     data.content,
            "target_role": data.target_role,
        }).execute()
        return {"message": "Announcement posted", "id": result.data[0]["id"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/announcements/{announcement_id}")
def delete_announcement(announcement_id: str):
    try:
        supabase.table("announcements").delete().eq("id", announcement_id).execute()
        return {"message": "Announcement deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))