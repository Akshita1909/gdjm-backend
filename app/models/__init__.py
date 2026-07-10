from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Enum, Date, Time, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import enum
from datetime import datetime
from app.database import Base

class RoleEnum(str, enum.Enum):
    admin   = "admin"
    teacher = "teacher"
    student = "student"
    parent  = "parent"

class User(Base):
    __tablename__ = "users"
    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name          = Column(String, nullable=False)
    email         = Column(String, unique=True, nullable=True)
    phone         = Column(String, nullable=True)
    password_hash = Column(String, nullable=False)
    role          = Column(Enum(RoleEnum), nullable=False)
    is_active     = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

class AcademicYear(Base):
    __tablename__ = "academic_years"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    year_label = Column(String, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date   = Column(Date, nullable=False)
    is_current = Column(Boolean, default=False)

class Class(Base):
    __tablename__ = "classes"
    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    grade            = Column(Integer, nullable=False)
    section          = Column(String, nullable=False)
    academic_year_id = Column(UUID(as_uuid=True), ForeignKey("academic_years.id"))

class Subject(Base):
    __tablename__ = "subjects"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name       = Column(String, nullable=False)
    code       = Column(String, nullable=True)
    class_id   = Column(UUID(as_uuid=True), ForeignKey("classes.id"))
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))

class Student(Base):
    __tablename__ = "students"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id      = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    class_id     = Column(UUID(as_uuid=True), ForeignKey("classes.id"))
    roll_no      = Column(Integer, nullable=False)
    admission_no = Column(String, unique=True, nullable=False)
    parent_id    = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    dob          = Column(Date, nullable=True)
    address      = Column(String, nullable=True)

class TimetableSlot(Base):
    __tablename__ = "timetable_slots"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id   = Column(UUID(as_uuid=True), ForeignKey("classes.id"))
    subject_id = Column(UUID(as_uuid=True), ForeignKey("subjects.id"))
    day        = Column(String, nullable=False)
    period_no  = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time   = Column(Time, nullable=False)

class Attendance(Base):
    __tablename__ = "attendance"
    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"))
    subject_id = Column(UUID(as_uuid=True), ForeignKey("subjects.id"))
    date       = Column(Date, nullable=False)
    status     = Column(String, nullable=False)
    marked_by  = Column(UUID(as_uuid=True), ForeignKey("users.id"))

class Exam(Base):
    __tablename__ = "exams"
    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name             = Column(String, nullable=False)
    class_id         = Column(UUID(as_uuid=True), ForeignKey("classes.id"))
    academic_year_id = Column(UUID(as_uuid=True), ForeignKey("academic_years.id"))
    start_date       = Column(Date, nullable=True)
    end_date         = Column(Date, nullable=True)

class Grade(Base):
    __tablename__ = "grades"
    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id     = Column(UUID(as_uuid=True), ForeignKey("students.id"))
    subject_id     = Column(UUID(as_uuid=True), ForeignKey("subjects.id"))
    exam_id        = Column(UUID(as_uuid=True), ForeignKey("exams.id"))
    marks_obtained = Column(Numeric, nullable=False)
    max_marks      = Column(Integer, nullable=False)

class BusRoute(Base):
    __tablename__ = "bus_routes"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    route_name   = Column(String, nullable=False)
    vehicle_no   = Column(String, nullable=True)
    driver_name  = Column(String, nullable=True)
    driver_phone = Column(String, nullable=True)
    total_seats  = Column(Integer, nullable=False)

class DocumentRequest(Base):
    __tablename__ = "document_requests"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id   = Column(UUID(as_uuid=True), ForeignKey("students.id"))
    doc_type     = Column(String, nullable=False)
    reason       = Column(String, nullable=True)
    status       = Column(String, default="pending")
    requested_at = Column(DateTime, default=datetime.utcnow)
    resolved_at  = Column(DateTime, nullable=True)

class FeePayment(Base):
    __tablename__ = "fee_payments"
    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id   = Column(UUID(as_uuid=True), ForeignKey("students.id"))
    amount_paid  = Column(Numeric, nullable=False)
    payment_date = Column(Date, nullable=False)
    payment_mode = Column(String, nullable=False)
    receipt_no   = Column(String, unique=True, nullable=False)

class Announcement(Base):
    __tablename__ = "announcements"
    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title       = Column(String, nullable=False)
    content     = Column(String, nullable=False)
    target_role = Column(String, nullable=True)
    created_by  = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at  = Column(DateTime, default=datetime.utcnow)
    expires_at  = Column(DateTime, nullable=True)