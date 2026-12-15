from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Text, DateTime, func

from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

from app.database.db import SessionLocal, engine, Base

from app.models.employee import Employee
from app.models.project import Project
from app.models.task import Task
from app.models.attendance import Attendance
from app.models.task_comment import TaskComment
from app.models.event import Event
from app.models.event_seen import EventSeen
from app.models.file_upload_notification import FileUploadNotification
from datetime import timedelta
from app.models.expense import Expense
from app.models.project_handover import ProjectHandover
from app.models.project_report import ProjectReport

from app.security import hash_password, verify_password

from app.auth import (
    create_access_token,
    get_current_user,
    admin_required
)

from app.schemas.employee import EmployeeCreate
from app.schemas.auth import ProjectCreate
from app.schemas.task import TaskCreate
from app.schemas.notification import NotificationCreate
from app.schemas.expense import ExpenseCreate
from app.schemas.project_handover import ProjectHandoverCreate
from app.schemas.login import LoginRequest
from app.models.uploaded_file import UploadedFile
from fastapi.responses import RedirectResponse, FileResponse
from app.google_drive import delete_file as drive_delete_file
from starlette.background import BackgroundTask


from app.google_drive import (
    get_authorization_url,
    complete_oauth,
    upload_file,
    download_file
)
import os
import tempfile
import shutil

from sqlalchemy import text













app = FastAPI()
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://sia.kpaindia.co.in",
        "https://sia-frontend-lemon.vercel.app",
        "https://sia-frontend.vercel.app",
        "https://sia-frontend-git-main-snehalbagals-projects.vercel.app",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


@app.get("/")
def home():
    return {"message": "SIA Running"}


@app.post("/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(
        Employee.username == data.username
    ).first()

    # Validate username
    if not employee:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    # Validate password
    if not verify_password(data.password, employee.password):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    # AUTOMATIC DAILY ATTENDANCE
    utc_now = datetime.now(ZoneInfo("UTC"))
    india_now = utc_now.astimezone(
        ZoneInfo("Asia/Kolkata")
    )
    today = india_now.date()

    today_attendance = db.query(Attendance).filter(
        Attendance.username == employee.username,
        Attendance.work_date == today
    ).first()

    if not today_attendance:
        new_attendance = Attendance(
            username=employee.username,
            work_date=today,
            login_time=utc_now
        )

        db.add(new_attendance)
        db.commit()

    # Create JWT after successful validation
    token = create_access_token({
        "sub": employee.username,
        "role": employee.role
    })

    return {
        "message": "Login Successful",
        "access_token": token,
        "token_type": "bearer",
        "user": employee.username,
        "role": employee.role
    }


@app.post("/create-project")
def create_project(
    data: ProjectCreate,
    current_user: dict = Depends(admin_required),
    db: Session = Depends(get_db)
):

    project = Project(
        project_name=data.project_name,
        description=data.description,
        created_by=data.created_by,
        assignee=data.assignee,
        reporter=data.reporter,
        start_date=data.start_date,
        due_date=data.due_date,
        status=data.status,
        priority=data.priority,
        )

    db.add(project)

    db.commit()

    db.refresh(project)

    return {
        "message": "Project Created Successfully",
        "project": project.project_name
    }

@app.post("/create-task")
def create_task(
    data: TaskCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    task = Task(
        title=data.title,
        description=data.description,
        assigned_to=data.assigned_to,
        assigned_by=current_user["username"],
        priority=data.priority,
        due_date=data.due_date
    )

    db.add(task)

    db.commit()

    db.refresh(task)

    return {
        "message": "Task Created Successfully",
        "task": task.title,
        "assigned_by": current_user["username"]
    }

@app.get("/employee-tasks/{username}")
def employee_tasks(
    username: str,
    db: Session = Depends(get_db)
):

    tasks = db.query(Task).filter(
        Task.assigned_to == username
    ).all()

    return tasks


@app.put("/update-task-status/{task_id}")
def update_task_status(
    task_id: int,
    status: str,
    db: Session = Depends(get_db)
):

    task = db.query(Task).filter(Task.id == task_id).first()

    if not task:
        return {"message": "Task not found"}

    task.status = status

    db.commit()

    return {
        "message": "Task status updated",
        "new_status": status
    }

@app.get("/tasks")
def get_tasks(
    db: Session = Depends(get_db)
):

    tasks = db.query(Task).all()

    return tasks	

@app.get("/kanban-board")
def kanban_board(
    db: Session = Depends(get_db)
):

    pending = db.query(Task).filter(
        Task.status == "Pending"
    ).all()

    in_progress = db.query(Task).filter(
        Task.status == "In Progress"
    ).all()

    testing = db.query(Task).filter(
        Task.status == "Testing"
    ).all()

    completed = db.query(Task).filter(
        Task.status == "Completed"
    ).all()

    return {
        "Pending": pending,
        "In Progress": in_progress,
        "Testing": testing,
        "Completed": completed
    }


@app.get("/dashboard")
def dashboard(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    result = {
        "total_tasks": db.query(Task).count(),
        "pending_tasks": db.query(Task)
            .filter(Task.status == "Pending")
            .count(),
        "completed_tasks": db.query(Task)
            .filter(Task.status == "Completed")
            .count()
    }

    if current_user["role"].lower() == "admin":
        result.update({
            "total_employees": db.query(Employee).count(),
            "active_employees": db.query(Employee)
                .filter(Employee.status == "Active")
                .count(),
            "inactive_employees": db.query(Employee)
                .filter(Employee.status == "Inactive")
                .count(),
            "total_projects": db.query(Project).count()
        })

    return result


@app.post("/create-first-admin")
def create_first_admin(
    db: Session = Depends(get_db)
):

    admin = db.query(Employee).filter(
        Employee.username == "admin5"
    ).first()

    if admin:
        admin.role = "admin"
        admin.status = "Active"
        admin.password = hash_password("admin123")
        admin.email = "admin@kpaindia.co.in"
        admin.department = "Management"
        admin.designation = "Administrator"

        if not admin.joining_date:
            admin.joining_date = date.today()

        db.commit()

        return {
            "message": "Existing admin fixed",
            "username": "admin5"
        }

    admin = Employee(
        full_name="Admin",
        username="admin5",
        password=hash_password("admin123"),
        email="admin@kpaindia.co.in",
        role="admin",
        department="Management",
        designation="Administrator",
        joining_date=date.today(),
        status="Active"
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return {
        "message": "Admin created",
        "username": admin.username
    }







@app.post("/login-time/{username}")
def login_time(
    username: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    logged_in_username = _sia_username(current_user)
    role = _sia_role(current_user)

    if logged_in_username != username and role != "admin":
        raise HTTPException(
            status_code=403,
            detail="You can only record your own login time"
        )

    # Current UTC time and Indian work date
    utc_now = datetime.now(ZoneInfo("UTC"))
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

    # Find ANY attendance record for this employee today.
    # Do not check logout_time here.
    existing = db.query(Attendance).filter(
        Attendance.username == username,
        Attendance.work_date == today
    ).order_by(
        Attendance.id.asc()
    ).first()

    # Keep the original first login time unchanged.
    if existing:
        return {
            "message": "First login already recorded for today",
            "username": existing.username,
            "login_time": existing.login_time,
            "logout_time": existing.logout_time,
            "work_date": existing.work_date
        }

    attendance = Attendance(
        username=username,
        login_time=utc_now,
        work_date=today
    )

    db.add(attendance)
    db.commit()
    db.refresh(attendance)

    return {
        "message": "Login time recorded",
        "username": attendance.username,
        "login_time": attendance.login_time,
        "logout_time": attendance.logout_time,
        "work_date": attendance.work_date
    }






@app.put("/logout-time/{username}")
def logout_time(
    username: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    logged_in_username = _sia_username(current_user)
    role = _sia_role(current_user)

    if logged_in_username != username and role != "admin":
        raise HTTPException(
            status_code=403,
            detail="You can only record your own logout time"
        )

    # Current date in India
    india_now = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )
    today = india_now.date()

    # Find today's attendance record, regardless of login time
    attendance = db.query(Attendance).filter(
        Attendance.username == username,
        Attendance.work_date == today
    ).order_by(
        Attendance.id.asc()
    ).first()

    if not attendance:
        raise HTTPException(
            status_code=404,
            detail="No attendance record found for today"
        )

    # Do not overwrite an already recorded logout time
    if attendance.logout_time is not None:
        return {
            "message": "Logout time already recorded for today",
            "login_time": attendance.login_time,
            "logout_time": attendance.logout_time,
            "total_hours": attendance.total_hours
        }

    # Store logout in UTC, consistent with the login endpoint
    utc_now = datetime.now(ZoneInfo("UTC"))
    attendance.logout_time = utc_now

    if attendance.login_time:
        login_time = attendance.login_time

        # Handle legacy timestamps without timezone information
        if login_time.tzinfo is None:
            login_time = login_time.replace(
                tzinfo=ZoneInfo("UTC")
            )

        diff = utc_now - login_time

        attendance.total_hours = round(
            max(0, diff.total_seconds()) / 3600,
            2
        )

    db.commit()
    db.refresh(attendance)

    return {
        "message": "Attendance logout time recorded",
        "username": attendance.username,
        "login_time": attendance.login_time,
        "logout_time": attendance.logout_time,
        "total_hours": attendance.total_hours
    }



@app.get("/attendance")
def get_attendance_old(
    username: str,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(Employee.username == username).first()

    if not employee:
        return []

    if employee.role.lower() == "admin":
        return db.query(Attendance).all()

    return db.query(Attendance).filter(
        Attendance.username == username
    ).all()


@app.put("/attendance-work/{attendance_id}")
def update_attendance_work(
    attendance_id: int,
    work_report: str,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    attendance = db.query(Attendance).filter(
        Attendance.id == attendance_id
    ).first()

    if not attendance:
        raise HTTPException(
            status_code=404,
            detail="Attendance record not found"
        )

    attendance.work_report = work_report

    db.commit()
    db.refresh(attendance)

    return {
        "message": "Daily work updated successfully",
        "work_report": attendance.work_report
    }    


@app.get("/attendance/{username}")
def get_attendance(
    username: str,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(Employee.username == username).first()

    if not employee:
        return []

    if employee.role.lower() == "admin":
        return db.query(Attendance).all()

    return db.query(Attendance).filter(
        Attendance.username == username
    ).all()


@app.delete("/attendance/{attendance_id}")
def delete_attendance(
    attendance_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user["role"].lower() != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can delete attendance."
        )

    attendance = db.query(Attendance).filter(
        Attendance.id == attendance_id
    ).first()

    if not attendance:
        return {"message": "Attendance record not found"}

    db.delete(attendance)
    db.commit()

    return {"message": "Attendance deleted successfully"}


@app.post("/employees")
def create_employee_new(
    data: EmployeeCreate,
    db: Session = Depends(get_db)
):

    employee = Employee(
        full_name=data.full_name,
        username=data.username,
        password=hash_password(data.password),
        email=data.email,
        role=data.role,
        department=data.department,
        designation=data.designation,
        joining_date=data.joining_date,
        leaving_date=data.leaving_date,
        status="Active"
    )

    db.add(employee)
    db.commit()
    db.refresh(employee)

    return {
        "message": "Employee created successfully",
        "employee_id": employee.id
    }   

@app.put("/employees/{employee_id}")
def update_employee(
    employee_id: int,
    data: EmployeeCreate,
    db: Session = Depends(get_db)
):

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        return {"message": "Employee not found"}

    employee.full_name = data.full_name
    employee.username = data.username
    employee.email = data.email
    employee.role = data.role
    employee.department = data.department
    employee.designation = data.designation
    employee.leaving_date = data.leaving_date

    if hasattr(data, "joining_date"):
        employee.joining_date = data.joining_date

    if data.password and data.password != "nochange":
        employee.password = hash_password(data.password)

    db.commit()
    db.refresh(employee)

    return {
        "message": "Employee updated successfully"
    }   


@app.get("/employees")
def get_employees(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    employees = db.query(Employee).all()

    return [
        {
            "id": employee.id,
            "full_name": employee.full_name,
            "username": employee.username,
            "role": employee.role,
            "department": employee.department,
            "designation": employee.designation,
            "status": employee.status
        }
        for employee in employees
    ]



@app.put("/employees/{employee_id}/inactive")
def make_employee_inactive(
    employee_id: int,
    db: Session = Depends(get_db)
):

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        return {"message": "Employee not found"}

    employee.status = "Inactive"

    db.commit()

    return {
        "message": "Employee marked inactive"
    }

@app.put("/employees/{employee_id}/active")
def make_employee_active(
    employee_id: int,
    db: Session = Depends(get_db)
):

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        return {"message": "Employee not found"}

    employee.status = "Active"

    db.commit()

    return {
        "message": "Employee marked active"
    }


@app.delete("/employees/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):

    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        return {"message": "Employee not found"}

    db.delete(employee)
    db.commit()

    return {
        "message": "Employee deleted"
    }   

@app.get("/projects")
def get_projects(
    db: Session = Depends(get_db)
):
    return db.query(Project).all() 


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100))
    sender_name = Column(String(100))
    message = Column(Text)
    type = Column(String(100))
    is_read = Column(Integer, default=0)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
    )

@app.put("/projects/{project_id}")
def update_project(
    project_id: int,
    data: ProjectCreate,
    current_user: dict = Depends(admin_required),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    project.project_name = data.project_name
    project.description = data.description
    project.assignee = data.assignee
    project.reporter = data.reporter
    project.start_date = data.start_date
    project.due_date = data.due_date
    project.status = data.status
    project.priority = data.priority

    db.commit()
    db.refresh(project)

    return {
        "message": "Project updated successfully",
        "project": project.project_name
    }    




@app.post("/notifications")
def create_notification(
    data: NotificationCreate,
    db: Session = Depends(get_db)
):
    # Send to all ACTIVE employees
    if data.to_user == "ALL":

        active_employees = db.query(Employee).filter(
            Employee.status == "Active"
        ).all()

        if not active_employees:
            raise HTTPException(
                status_code=404,
                detail="No active employees found"
            )

        notifications = []

        for employee in active_employees:
            notification = Notification(
                username=employee.username,
                sender_name=data.sender_name,
                message=data.message,
                type="Notification"
            )

            notifications.append(notification)

        db.add_all(notifications)
        db.commit()

        return {
            "message": "Notification sent to all active employees",
            "count": len(notifications)
        }

    # Send to one employee
    notification = Notification(
        username=data.to_user,
        sender_name=data.sender_name,
        message=data.message,
        type="Notification"
    )

    db.add(notification)
    db.commit()
    db.refresh(notification)

    return {
        "message": "Notification sent"
    }


@app.get("/notifications/{username}")
def get_notifications(
    username: str,
    db: Session = Depends(get_db)
):
    return db.query(Notification).filter(
        Notification.username == username
    ).all()






@app.delete("/notifications/{notification_id}")
def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db)
):
    notification = (
        db.query(Notification)
        .filter(Notification.id == notification_id)
        .first()
    )

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    db.delete(notification)
    db.commit()

    return {
        "message": "Notification deleted successfully"
    }

@app.post("/add-comment")
def add_comment(
    data: dict,
    db: Session = Depends(get_db)
):
    comment = TaskComment(
        task_id=data.get("task_id"),
        comment=data.get("comment"),
        comment_by=data.get("comment_by") or data.get("username")
    )

    db.add(comment)
    db.commit()
    db.refresh(comment)

    return {
        "message": "Comment added"
    }


@app.get("/task-comments/{task_id}")
def get_task_comments(
    task_id: int,
    db: Session = Depends(get_db)
):

    comments = db.query(TaskComment).filter(
        TaskComment.task_id == task_id
    ).all()

    return comments

@app.get("/all-employees")
def get_all_employees(
    db: Session = Depends(get_db)
):
    return db.query(Employee).all()      

class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100))
    leave_type = Column(String(100))
    start_date = Column(String(50))
    end_date = Column(String(50))
    reason = Column(Text)
    status = Column(String(50), default="Pending")
    applied_at = Column(DateTime, default=datetime.now)

    


@app.post("/apply-leave")
def apply_leave(
    data: dict,
    db: Session = Depends(get_db)
):
    leave = LeaveRequest(
        username=data.get("username"),
        leave_type=data.get("leave_type"),
        start_date=data.get("start_date"),
        end_date=data.get("end_date"),
        reason=data.get("reason"),
        status="Pending"
    )

    db.add(leave)
    db.commit()
    db.refresh(leave)

    return {"message": "Leave applied successfully"}


@app.get("/leaves/{username}")
def get_leaves(
    username: str,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(Employee.username == username).first()

    if not employee:
        return []

    if employee.role.lower() == "admin":
        return db.query(LeaveRequest).all()

    return db.query(LeaveRequest).filter(
        LeaveRequest.username == username
    ).all()   

@app.put("/leave/{leave_id}/status")
def update_leave_status(
    leave_id: int,
    data: dict,
    db: Session = Depends(get_db)
):
    leave = db.query(LeaveRequest).filter(
        LeaveRequest.id == leave_id
    ).first()

    if not leave:
        return {"message": "Leave not found"}

    leave.status = data.get("status")

    db.commit()

    return {"message": "Leave status updated"}      


@app.delete("/leave/{leave_id}")
def delete_leave(
    leave_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    role = _sia_role(current_user)

    if str(role).lower() != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can delete leave records"
        )

    leave = db.query(LeaveRequest).filter(
        LeaveRequest.id == leave_id
    ).first()

    if not leave:
        raise HTTPException(
            status_code=404,
            detail="Leave record not found"
        )

    db.delete(leave)
    db.commit()

    return {
        "message": "Leave record deleted successfully",
        "leave_id": leave_id
    }





@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == task_id
    ).first()

    if not task:
        return {"message": "Task not found"}

    db.delete(task)
    db.commit()

    return {"message": "Task deleted"}   

@app.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        return {"message": "Project not found"}

    db.delete(project)
    db.commit()

    return {"message": "Project deleted"}    


@app.get("/notifications/{username}/unread-count")
def unread_notification_count(
    username: str,
    db: Session = Depends(get_db)
):
    count = db.query(Notification).filter(
        Notification.username == username,
        Notification.is_read == 0
    ).count()

    return {"count": count}

@app.put("/notifications/{username}/mark-read")
def mark_notifications_read(
    username: str,
    db: Session = Depends(get_db)
):
    notifications = db.query(Notification).filter(
        Notification.username == username,
        Notification.is_read == 0
    ).all()

    for notification in notifications:
        notification.is_read = 1

    db.commit()

    return {"message": "Notifications marked as read"}       


@app.post("/events")
def create_event(
    data: dict,
    db: Session = Depends(get_db)
):
    event = Event(
        title=data.get("title"),
        event_date=data.get("event_date"),
        event_type=data.get("event_type"),
        description=data.get("description"),
        created_by=data.get("created_by")
    )

    db.add(event)
    db.commit()

    return {"message": "Event created"}

@app.get("/today-events")
def today_events(db: Session = Depends(get_db)):
    today = datetime.now().date()

    return db.query(Event).filter(
        Event.event_date == today
    ).all()       

@app.get("/events")
def get_events(
    db: Session = Depends(get_db)
):
    return db.query(Event).all()

@app.delete("/events/{event_id}")
def delete_event(
    event_id: int,
    db: Session = Depends(get_db)
):
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        return {"message": "Event not found"}

    db.delete(event)
    db.commit()

    return {"message": "Event deleted"}       



@app.get("/popup-events/{username}")
def popup_events(
    username: str,
    db: Session = Depends(get_db)
):
    cutoff_time = datetime.now() - timedelta(hours=48)

    

    today = datetime.now().date()

    today_events = db.query(Event).filter(
        Event.event_date == today
    ).all()

    unseen_events = []

    for event in today_events:
        seen = db.query(EventSeen).filter(
            EventSeen.event_id == event.id,
            EventSeen.username == username
        ).first()

        if not seen:
            unseen_events.append(event)

    return unseen_events


@app.post("/events/{event_id}/seen/{username}")
def mark_event_seen(
    event_id: int,
    username: str,
    db: Session = Depends(get_db)
):
    existing = db.query(EventSeen).filter(
        EventSeen.event_id == event_id,
        EventSeen.username == username
    ).first()

    if existing:
        return {"message": "Already seen"}

    seen = EventSeen(
        event_id=event_id,
        username=username
    )

    db.add(seen)
    db.commit()

    return {"message": "Event marked seen"}   


@app.delete("/events/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    db.delete(event)
    db.commit()

    return {"message": "Event deleted successfully"}    



@app.post("/expenses")
def create_expense(
    data: ExpenseCreate,
    db: Session = Depends(get_db)
):

    expense = Expense(
        username=data.username,
        expense_date=data.expense_date,
        expense_type=data.expense_type,
        description=data.description,
        from_location=data.from_location,
        to_location=data.to_location,
        total_km=data.total_km,
        amount=data.amount,
        remarks=data.remarks,
        status="Pending"
    )

    db.add(expense)
    db.commit()
    db.refresh(expense)

    return {
        "message": "Expense added successfully"
    } 

@app.get("/expenses")
def get_expenses(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    username = current_user["username"]
    role = current_user["role"].lower()

    if role == "admin":
        return db.query(Expense).order_by(
            Expense.expense_date.desc()
        ).all()

    return db.query(Expense).filter(
        Expense.username == username
    ).order_by(
        Expense.expense_date.desc()
    ).all()      

@app.delete("/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    role = (_sia_role(current_user) or "").lower()

    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can delete expenses"
        )

    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    db.delete(expense)
    db.commit()

    return {
        "message": "Expense deleted successfully"
    }   

@app.put("/expenses/{expense_id}/status")
def update_expense_status(
    expense_id: int,
    status: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    role = _sia_role(current_user)

    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin can update expense status"
        )

    if status not in ["Approved", "Rejected"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid expense status"
        )

    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    expense.status = status
    db.commit()

    return {"message": "Status updated"}   

@app.post("/project-handover")
def create_project_handover(
    data: ProjectHandoverCreate,
    db: Session = Depends(get_db)
):

    handover = ProjectHandover(
        project_name=data.project_name,
        customer_name=data.customer_name,
        engineer=data.engineer,

        completion_date=data.completion_date,

        plc_brand=data.plc_brand,
        plc_model=data.plc_model,
        plc_ip=data.plc_ip,
        plc_password=data.plc_password,
        plc_cpu_part_number=data.plc_cpu_part_number,
        plc_firmware_version=data.plc_firmware_version,
        rack_slot=data.rack_slot,
        plc_serial_number=data.plc_serial_number,

        scada_name=data.scada_name,
        scada_version=data.scada_version,
        scada_ip=data.scada_ip,
        scada_password=data.scada_password,

        communication_type=data.communication_type,

        remarks=data.remarks,
        commissioning_problem=data.commissioning_problem,

        solution=data.solution,

        pending_work=data.pending_work,

        engineer_notes=data.engineer_notes,

        customer_notes=data.customer_notes,


    )

    db.add(handover)
    db.commit()
    db.refresh(handover)

    return {
        "message": "Project handover saved successfully"
    }    


from sqlalchemy import text
print("Loading update-project-handover route...")

@app.get("/debug/update-project-handover")
def update_project_handover(db: Session = Depends(get_db)):

    db.execute(text("""
        ALTER TABLE project_handover
        ADD COLUMN plc_cpu_part_number VARCHAR(100),
        ADD COLUMN plc_firmware_version VARCHAR(100),
        ADD COLUMN rack_slot VARCHAR(100),
        ADD COLUMN plc_serial_number VARCHAR(100),
        ADD COLUMN commissioning_problem TEXT,
        ADD COLUMN solution TEXT,
        ADD COLUMN pending_work TEXT,
        ADD COLUMN engineer_notes TEXT,
        ADD COLUMN customer_notes TEXT;
    """))

    db.commit()

    return {"message": "Table Updated Successfully"}

@app.get("/project-handover")
def get_project_handovers(db: Session = Depends(get_db)):
    return db.query(ProjectHandover).order_by(ProjectHandover.id.desc()).all()   


@app.delete("/project-handover/{handover_id}")
def delete_project_handover(
    handover_id: int,
    db: Session = Depends(get_db)
):
    handover = (
        db.query(ProjectHandover)
        .filter(ProjectHandover.id == handover_id)
        .first()
    )

    if not handover:
        raise HTTPException(status_code=404, detail="Record not found")

    db.delete(handover)
    db.commit()

    return {"message": "Deleted Successfully"}   


@app.put("/project-handover/{handover_id}")
def update_project_handover(
    handover_id: int,
    data: ProjectHandoverCreate,
    db: Session = Depends(get_db)
):
    handover = (
        db.query(ProjectHandover)
        .filter(ProjectHandover.id == handover_id)
        .first()
    )

    if not handover:
        raise HTTPException(status_code=404, detail="Not Found")

    for key, value in data.dict().items():
        setattr(handover, key, value)

    db.commit()
    db.refresh(handover)

    return {"message": "Updated Successfully"}   


@app.get("/projects-list")
def get_projects_list(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.project_name).all()   

@app.get("/google-drive/authorize")
def google_drive_authorize():
    authorization_url = get_authorization_url()
    return RedirectResponse(url=authorization_url)


@app.get("/google-drive/callback")
def google_drive_callback(code: str, state: str):

    try:
        complete_oauth(code, state)

        return {
            "message": "Google Drive connected successfully!"
        }

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Google Drive authorization failed: {str(e)}"
        )    





def _sia_username(current_user):
    if isinstance(current_user, dict):
        return current_user.get("username") or current_user.get("sub") or current_user.get("user")
    return getattr(current_user, "username", None) or getattr(current_user, "user", None)

def _sia_role(current_user):
    if isinstance(current_user, dict):
        return current_user.get("role")
    return getattr(current_user, "role", None)

@app.post("/upload-file")
def upload_sia_file(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    username = _sia_username(current_user)
    if not username:
        raise HTTPException(status_code=401, detail="Unable to identify logged-in user")
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is missing")

    safe_filename = os.path.basename(file.filename).replace("\x00", "")
    if not safe_filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    temp_path = None
    drive_result = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(safe_filename)[1]) as temp:
            temp_path = temp.name
            shutil.copyfileobj(file.file, temp)

        if os.path.getsize(temp_path) == 0:
            raise HTTPException(status_code=400, detail="The selected file is empty")

        drive_result = upload_file(temp_path)
        record = UploadedFile(
            filename=safe_filename,
            file_path=drive_result["id"],  # Store Google Drive ID in existing column
            uploaded_by=username,
        )
        
        
        db.add(record)

        # Save the file record first to generate its database ID
        db.flush()

        # Notify all active employees about the uploaded file
        now = datetime.utcnow()

        active_employees = db.query(Employee).filter(
            func.lower(Employee.status) == "active"
        ).all()

        for employee in active_employees:
            notification = FileUploadNotification(
                filename=safe_filename,
                uploaded_by=username,
                recipient_username=employee.username,
                uploaded_file_id=record.id,
                created_at=now,
                expires_at=now + timedelta(hours=48),
                is_seen=False,
                is_downloaded=False
            )
            db.add(notification)


        db.commit()
        db.refresh(record)

        return {
            "message": "File uploaded successfully",
            "id": record.id,
            "filename": record.filename,
            "uploaded_by": record.uploaded_by,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        if drive_result and drive_result.get("id"):
            try:
                drive_delete_file(drive_result["id"])
            except Exception:
                pass
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(exc)}")
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        file.file.close()

@app.get("/files")
def get_sia_files(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    files = db.query(UploadedFile).order_by(
        UploadedFile.created_at.desc()
    ).all()

    return [
        {
            "id": item.id,
            "filename": item.filename,
            "uploaded_by": item.uploaded_by,
            "created_at": item.created_at
        }
        for item in files
    ]


@app.get("/download-file/{file_id}")
def download_sia_file(
    file_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    username = _sia_username(current_user)

    if not username:
        raise HTTPException(
            status_code=401,
            detail="User not identified"
        )

    record = db.query(UploadedFile).filter(
        UploadedFile.id == file_id
    ).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=os.path.splitext(record.filename)[1]
        ) as temp:
            temp_path = temp.name

        # Download file from Google Drive
        download_file(record.file_path, temp_path)

        # Mark only this employee's notification as downloaded
        db.query(FileUploadNotification).filter(
            FileUploadNotification.uploaded_file_id == file_id,
            FileUploadNotification.recipient_username == username
        ).update(
            {"is_downloaded": True},
            synchronize_session=False
        )

        db.commit()

        return FileResponse(
            path=temp_path,
            filename=record.filename,
            media_type="application/octet-stream",
            background=BackgroundTask(os.remove, temp_path),
        )

    except Exception as exc:
        db.rollback()

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        raise HTTPException(
            status_code=502,
            detail=f"File download failed: {str(exc)}"
        )


@app.delete("/delete-file/{file_id}")
def delete_sia_file(
    file_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="File not found")

    username = _sia_username(current_user)
    role = (_sia_role(current_user) or "").lower()
    if record.uploaded_by != username and role not in ("admin", "administrator"):
        raise HTTPException(status_code=403, detail="Not allowed to delete this file")

    try:
        drive_delete_file(record.file_path)
        db.delete(record)
        db.commit()
        return {"message": "File deleted successfully"}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=f"File deletion failed: {str(exc)}")


# --------------------------------------------------
# FILE UPLOAD NOTIFICATIONS
# --------------------------------------------------

@app.get("/file-upload-notifications")
def get_file_upload_notifications(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    username = _sia_username(current_user)

    if not username:
        raise HTTPException(status_code=401, detail="User not identified")

    now = datetime.utcnow()

    notifications = db.query(FileUploadNotification).filter(
        FileUploadNotification.recipient_username == username,
        FileUploadNotification.is_downloaded == False,
        FileUploadNotification.expires_at > now
    ).order_by(
        FileUploadNotification.created_at.desc()
    ).all()

    return [
        {
            "id": item.id,
            "filename": item.filename,
            "uploaded_by": item.uploaded_by,
            "created_at": item.created_at.isoformat(),
            "expires_at": item.expires_at.isoformat()
        }
        for item in notifications
    ]


@app.post("/file-upload-notifications/{notification_id}/seen")
def mark_file_upload_notification_seen(
    notification_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    username = _sia_username(current_user)

    if not username:
        raise HTTPException(status_code=401, detail="User not identified")

    notification = db.query(FileUploadNotification).filter(
        FileUploadNotification.id == notification_id,
        FileUploadNotification.recipient_username == username
    ).first()

    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    notification.is_seen = True
    db.commit()

    return {"message": "Notification marked as seen"}


@app.get("/debug-database")
def debug_database(db: Session = Depends(get_db)):
    result = db.execute(text("""
        SELECT
            current_database() AS database_name,
            current_schema() AS schema_name,
            current_user AS database_user,
            inet_server_addr()::text AS server_address
    """)).mappings().first()

    return dict(result)

